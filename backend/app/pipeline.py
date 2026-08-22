from .asr import transcribe_audio
from .database import SessionLocal
from .models import Meeting, MeetingStatus
from .summarizer import summarize_transcript


def process_meeting(meeting_id: str) -> None:
    """Runs in a background task: transcribe audio, then summarize.
    Uses its own DB session since it runs outside the request lifecycle.
    """
    db = SessionLocal()
    try:
        meeting = db.get(Meeting, meeting_id)
        if meeting is None:
            return

        try:
            meeting.status = MeetingStatus.TRANSCRIBING
            db.commit()

            transcript = transcribe_audio(meeting.file_path)
            meeting.transcript = transcript
            meeting.status = MeetingStatus.SUMMARIZING
            db.commit()

            result = summarize_transcript(transcript)
            meeting.summary = result["summary"]
            meeting.key_decisions = result["key_decisions"]
            meeting.action_items = result["action_items"]
            meeting.status = MeetingStatus.DONE
            db.commit()

        except Exception as exc:  # noqa: BLE001 - surface any failure to the user
            meeting.status = MeetingStatus.FAILED
            meeting.error = str(exc)
            db.commit()
    finally:
        db.close()
