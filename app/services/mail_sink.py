import os
from pathlib import Path

from app.config import settings  


class MailDeliveryError(Exception):
    """Raised when writing an email to the mail sink fails or is forced to fail."""


def send_email(
    to_email: str,
    subject: str,
    body: str,
    sender_name: str,
    sender_email: str,
    job_id: int,
) -> None:
    if settings.mail_sink_force_fail:
        raise MailDeliveryError("Forced mail delivery failure via MAIL_SINK_FORCE_FAIL.")

    sink_dir = Path(settings.mail_sink_dir)
    file_path = sink_dir / f"job_{job_id}.txt"

    content = "\n".join(
        [
            f"From: {sender_name} <{sender_email}>",
            f"To: {to_email}",
            f"Subject: {subject}",
            "",
            body,
        ]
    )

    try:
        os.makedirs(sink_dir, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise MailDeliveryError("Failed to write digest email file.") from exc