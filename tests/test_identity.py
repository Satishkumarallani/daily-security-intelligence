from unittest.mock import Mock

import pytest
import requests

from src.publishing import check_linkedin


@pytest.mark.parametrize(
    ("code", "profile", "expected"),
    [
        (200, {"sub": "member123", "name": "Example User"}, 0),
        (200, {"sub": "member123", "given_name": "Example", "family_name": "User"}, 0),
        (200, {"sub": "other_member", "name": "Example User"}, 1),
        (200, {"sub": "member123", "name": "Another User"}, 1),
        (200, {}, 1),
        (401, {}, 1),
        (302, {}, 1),
        (429, {}, 1),
    ],
)
def test_read_only(monkeypatch, code, profile, expected, capsys):
    monkeypatch.setenv("LINKEDIN_ACCESS_TOKEN", "example-only-token")
    monkeypatch.setenv("LINKEDIN_PERSON_ID", "member123")
    monkeypatch.setenv("EXPECTED_LINKEDIN_NAME", "Example User")
    read = Mock(return_value=Mock(status_code=code, json=lambda: profile))
    monkeypatch.setattr(requests, "get", read)
    write = Mock()
    monkeypatch.setattr(requests, "post", write)
    assert check_linkedin.main() == expected
    assert not write.called and read.call_count == 1
    assert read.call_args.args[0] == "https://api.linkedin.com/v2/userinfo"
    assert read.call_args.kwargs["allow_redirects"] is False
    captured = capsys.readouterr().out
    assert all(
        s not in captured
        for s in ("member123", "example-only-token", "Example User", "Another User")
    )


def test_empty_token(monkeypatch):
    get = Mock()
    monkeypatch.setattr(requests, "get", get)
    assert check_linkedin.verify("", "abc", "Example") and not get.called
