import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings
from app.core.errors import ApiError

log = logging.getLogger("likhta.email")


async def send(to: str, subject: str, text: str) -> None:
    if not settings.has_email:
        # Lets whoever runs the server pass on recovery links and codes.
        log.warning("Email is not set up. Message for %s:\n%s\n\n%s", to, subject, text)
        return
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM or settings.SMTP_USER
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)
    try:
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER or None,
            password=settings.SMTP_PASSWORD or None,
            use_tls=settings.SMTP_TLS,
            timeout=20,
        )
    except (aiosmtplib.SMTPException, OSError) as error:
        log.error("Could not send an email: %s", error)
        raise ApiError("email_failed", "The server could not send the email. Please try again later.", 502) from error
