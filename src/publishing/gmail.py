"""Gmail SMTP over verified TLS, always addressed to the authenticated mailbox."""

import os
import re
import smtplib
import ssl
import sys
from email.message import EmailMessage
from email.utils import formatdate, make_msgid


class MailError(RuntimeError):
    """Messages must be safe for GitHub annotations."""


def settings():
    address = os.environ.get("GMAIL_ADDRESS", "").strip()
    password = "".join(os.environ.get("GMAIL_APP_PASSWORD", "").split())
    if not re.fullmatch(r"[a-zA-Z0-9._+-]+@(?:gmail|googlemail)\.com", address, re.I):
        raise MailError("Check GMAIL_ADDRESS. Use a personal Gmail address.")
    if not re.fullmatch(r"[a-zA-Z0-9]{16}", password):
        raise MailError("Check GMAIL_APP_PASSWORD. Use a Google app password.")
    return address, password


def _smtp(message=None):
    address, password = settings()
    try:
        # Close without QUIT to avoid a lost QUIT response converting a successful
        # SMTP acceptance into an apparent failure and duplicate retries.
        client = smtplib.SMTP_SSL(
            "smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=20
        )
        try:
            client.login(address, password)
            if message is not None:
                subject, body = message
                mail = EmailMessage()
                mail["From"] = mail["To"] = address
                mail["Subject"] = subject
                mail["Date"] = formatdate(localtime=False)
                mail["Message-ID"] = make_msgid(domain=address.split("@")[1])
                mail.set_content(body)
                if client.send_message(mail, from_addr=address, to_addrs=[address]):
                    raise MailError("Gmail recipient refused")
        finally:
            client.close()
    except smtplib.SMTPAuthenticationError:
        raise MailError("Gmail rejected the address or app password.") from None
    except (OSError, smtplib.SMTPException):
        raise MailError("Gmail SMTP connection or delivery failed.") from None


def send(subject, body):
    _smtp((subject, body))


def main():
    try:
        if os.getenv("SEND_GMAIL_TEST") == "true":
            send(
                "Daily Cybersecurity Intelligence - Gmail notification test",
                "Hi Satish,\n\nThis is the one-time delivery test for your daily cloud and cybersecurity brief. "
                "Notifications will go to this Gmail address. The LinkedIn schedule targets 8:00 AM Chicago time. "
                "This test did not publish anything on LinkedIn.\n",
            )
            print("::notice::Gmail accepted one self-addressed test notification.")
            return 0
        _smtp()
    except MailError as err:
        print("::error::" + str(err))
        return 1
    print("::notice::Gmail SMTP sign-in succeeded. No email was sent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
