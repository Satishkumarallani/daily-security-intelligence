import smtplib
import ssl
from unittest.mock import Mock

import pytest

from src.publishing import gmail, notifications


@pytest.fixture
def smtp(monkeypatch):
    monkeypatch.delenv("SEND_GMAIL_TEST", raising=False)
    monkeypatch.setenv("GMAIL_ADDRESS", "test.user@gmail.com")
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "abcd efgh ijkl mnop")
    monkeypatch.setenv("NOTIFY_TO", "other@example.invalid")
    factory = Mock()
    monkeypatch.setattr(smtplib, "SMTP_SSL", factory)
    factory.return_value.send_message.return_value = {}
    return factory


def test_login_only(smtp):
    assert gmail.main() == 0
    assert smtp.call_args.args == ("smtp.gmail.com", 465)
    context = smtp.call_args.kwargs["context"]
    assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
    smtp.return_value.login.assert_called_once_with(
        "test.user@gmail.com", "abcdefghijklmnop"
    )
    assert not smtp.return_value.send_message.called
    assert smtp.return_value.close.called


def test_self_notification(smtp):
    notifications.send(
        *notifications.notification(
            "2026-12-25",
            dict(
                status="PUBLISHED",
                confirmed="test",
                link="https://www.linkedin.com/feed/update/urn:li:share:1/",
                used=[{"title": "Topic"}],
                items=[{}],
            ),
        )
    )
    msg = smtp.return_value.send_message.call_args
    email = msg.args[0]
    assert email["To"] == email["From"] == "test.user@gmail.com"
    assert msg.kwargs["to_addrs"] == ["test.user@gmail.com"]
    assert (
        "Topic" in email.get_content() and "Published Successfully" in email["Subject"]
    )


@pytest.mark.parametrize(
    "error",
    [
        smtplib.SMTPAuthenticationError(535, b"private-value"),
        TimeoutError("private-value"),
    ],
)
def test_sanitized_error(smtp, error, capsys):
    smtp.return_value.login.side_effect = error
    assert gmail.main() == 1
    output = capsys.readouterr().out
    assert "private-value" not in output and "abcdefghijklmnop" not in output
    assert not smtp.return_value.send_message.called


@pytest.mark.parametrize(
    "address",
    [
        "someone@example.org",
        "one@gmail.com,other@gmail.com",
        "one@gmail.com\r\nBcc: another@gmail.com",
        "",
    ],
)
def test_invalid_destination(smtp, monkeypatch, address):
    monkeypatch.setenv("GMAIL_ADDRESS", address)
    with pytest.raises(gmail.MailError):
        gmail.send("test", "body")
    assert not smtp.called


def test_explicit_one_time_delivery(smtp, monkeypatch):
    monkeypatch.setenv("SEND_GMAIL_TEST", "true")
    assert gmail.main() == 0
    assert smtp.return_value.send_message.call_count == 1
    call = smtp.return_value.send_message.call_args
    assert "notification test" in call.args[0]["Subject"]
    assert call.kwargs["to_addrs"] == ["test.user@gmail.com"]
