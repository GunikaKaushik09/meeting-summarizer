"""
Automatic Speech Recognition (transcription) module.

Two interchangeable providers, selected via ASR_PROVIDER in .env:

  - "local"  : uses faster-whisper, runs fully on-device, no API key required.
               Good default for development and demos.
  - "openai" : uses OpenAI's hosted Whisper API (requires OPENAI_API_KEY).
               Swap in for higher throughput / no local GPU.

Both paths return a plain transcript string. Extending to Google Speech-to-Text
or Azure Speech is a matter of adding another branch in transcribe_audio().
"""

from functools import lru_cache

from .config import settings


class ASRError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _local_model():
    """Lazily load the local whisper model once per process."""
    from faster_whisper import WhisperModel

    # "tiny" is ~75MB and downloads fast/reliably; good for demos and testing.
    # Bump to "base"/"small"/"medium" for better accuracy once things are working,
    # at the cost of a larger download and slower transcription.
    return WhisperModel("tiny", device="cpu", compute_type="int8")


def _transcribe_local(file_path: str) -> str:
    model = _local_model()
    segments, _info = model.transcribe(file_path, beam_size=5)
    return " ".join(segment.text.strip() for segment in segments).strip()


def _transcribe_openai(file_path: str) -> str:
    from openai import OpenAI

    if not settings.openai_api_key:
        raise ASRError("OPENAI_API_KEY is not set but ASR_PROVIDER=openai")

    client = OpenAI(api_key=settings.openai_api_key)
    with open(file_path, "rb") as audio_file:
        result = client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
        )
    return result.text.strip()


def transcribe_audio(file_path: str) -> str:
    """Transcribe an audio file to plain text using the configured provider."""
    provider = settings.asr_provider.lower()

    if provider == "local":
        return _transcribe_local(file_path)
    elif provider == "openai":
        return _transcribe_openai(file_path)
    else:
        raise ASRError(f"Unknown ASR_PROVIDER: {provider!r}")
