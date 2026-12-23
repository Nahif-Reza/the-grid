import smtplib
from email.message import EmailMessage

from app.config import settings


def connect() -> smtplib.SMTP_SSL:
    """A signed-in Gmail connection. Use it with `with`, for as many emails as needed."""
    smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30)
    try:
        smtp.login(settings.gmail_address, settings.gmail_app_password)
    except BaseException:
        smtp.close()
        raise
    return smtp


def send(smtp: smtplib.SMTP_SSL, to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = f"The Grid <{settings.gmail_address}>"
    message["To"] = to
    message["Subject"] = " ".join(subject.split())  # a line break in a header is an error
    message.set_content(body)
    smtp.send_message(message)
