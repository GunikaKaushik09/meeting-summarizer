"""
LLM-based summarization module.

Takes a raw meeting transcript and returns a structured result:
  {
    "summary": str,
    "key_decisions": [str, ...],
    "action_items": [{"task": str, "owner": str|None, "due": str|None}, ...]
  }

The prompt asks the model to respond with JSON only, which we parse directly.
Swap LLM_PROVIDER / model name in .env to change providers.
"""

import json
import re

from .config import settings


class SummarizationError(RuntimeError):
    pass


SYSTEM_PROMPT = (
    "You are an assistant that turns raw meeting transcripts into clear, "
    "action-oriented summaries for busy professionals. Be concise, factual, "
    "and never invent information that isn't in the transcript."
)

USER_PROMPT_TEMPLATE = """Summarize this meeting transcript into key decisions and action items.

Respond with ONLY a JSON object (no markdown fences, no preamble) matching exactly
this schema:

{{
  "summary": "2-4 sentence plain-language overview of the meeting",
  "key_decisions": ["decision 1", "decision 2", ...],
  "action_items": [
    {{"task": "what needs to be done", "owner": "person responsible or null", "due": "deadline mentioned or null"}}
  ]
}}

If the transcript contains no clear decisions or action items, return empty lists
for those fields rather than guessing.

Transcript:
\"\"\"
{transcript}
\"\"\"
"""


def _extract_json(text: str) -> dict:
    """Best-effort extraction of a JSON object from model output."""
    text = text.strip()
    # Strip markdown code fences if the model added them anyway.
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Fall back to grabbing the first {...} block.
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise SummarizationError(f"Could not parse LLM output as JSON: {text[:200]}")


def _summarize_anthropic(transcript: str) -> dict:
    import anthropic

    if not settings.anthropic_api_key:
        raise SummarizationError("ANTHROPIC_API_KEY is not set but LLM_PROVIDER=anthropic")

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    message = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": USER_PROMPT_TEMPLATE.format(transcript=transcript)}
        ],
    )
    text = "".join(block.text for block in message.content if block.type == "text")
    return _extract_json(text)


def _summarize_gemini(transcript: str) -> dict:
    """Uses Google's Gemini API (google-genai SDK). Has a genuine free tier
    (rate-limited, no credit card required) via a Google AI Studio key.
    """
    from google import genai

    if not settings.gemini_api_key:
        raise SummarizationError("GEMINI_API_KEY is not set but LLM_PROVIDER=gemini")

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = f"{SYSTEM_PROMPT}\n\n{USER_PROMPT_TEMPLATE.format(transcript=transcript)}"

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
    )
    return _extract_json(response.text)


def summarize_transcript(transcript: str) -> dict:
    provider = settings.llm_provider.lower()

    if not transcript.strip():
        return {"summary": "", "key_decisions": [], "action_items": []}

    if provider == "anthropic":
        result = _summarize_anthropic(transcript)
    elif provider == "gemini":
        result = _summarize_gemini(transcript)
    else:
        raise SummarizationError(f"Unknown LLM_PROVIDER: {provider!r}")

    # Defensive defaults in case the model omits a field.
    result.setdefault("summary", "")
    result.setdefault("key_decisions", [])
    result.setdefault("action_items", [])
    return result
