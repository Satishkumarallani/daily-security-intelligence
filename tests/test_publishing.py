from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests
from pydantic import ValidationError

from src.intelligence import summarize as ai
from src.main import Config, Store
from src.publishing import linkedin, outlook

from .demo import NOW
from .samples import plan
from .test_collectors import record


def response(status, headers=None, data=None):
    return Mock(status_code=status, headers=headers or {}, json=lambda: data)


@pytest.fixture
def http(monkeypatch):
    for k in (
        "LINKEDIN_ACCESS_TOKEN",
        "LINKEDIN_PERSON_ID",
        "GRAPH_CLIENT_ID",
        "GRAPH_CLIENT_SECRET",
        "GRAPH_TENANT_ID",
        "GRAPH_SENDER",
        "OPENAI_API_KEY",
    ):
        monkeypatch.setenv(k, "mock_value")
    monkeypatch.setenv("GRAPH_TENANT_ID", "example.invalid")
    monkeypatch.setenv("NOTIFY_TO", "mock@example.invalid")
    post = Mock()
    monkeypatch.setattr(requests, "post", post)
    return post


@pytest.mark.parametrize(
    "code,unknown",
    [
        (401, False),
        (403, False),
        (429, False),
        (500, True),
        (201, True),
        (202, True),
        (409, True),
    ],
)
def test_rejections(http, code, unknown):
    http.return_value = response(code)
    with pytest.raises(linkedin.PublicationError) as info:
        linkedin.publish("hello")
    assert (
        info.value.ambiguous is unknown
        and http.call_count == 1
        and "mock_value" not in str(info.value)
    )


def test_confirm(http):
    http.return_value = response(201, {"x-restli-id": "urn:li:share:123"})
    assert linkedin.publish("hello").endswith("urn:li:share:123/")
    assert http.call_args.kwargs["json"]["author"] == "urn:li:person:mock_value"


def test_graph(http):
    http.side_effect = [response(200, data={"access_token": "mock"}), response(202)]
    outlook.send("test", "test")
    assert http.call_args.args[0].endswith("/sendMail")


@pytest.mark.parametrize("status", [400, 403, 500])
def test_graph_errors(http, status):
    http.side_effect = [response(200, data={"access_token": "mock"}), response(status)]
    with pytest.raises(RuntimeError):
        outlook.send("a", "b")


@pytest.mark.parametrize("uncertain", [True, False])
def test_fallback(worker, uncertain):
    tick, _, post, mail, cfg = worker
    post.side_effect = linkedin.PublicationError("authorization", uncertain)
    for _ in range(2):
        assert tick()["status"] == ("UNKNOWN" if uncertain else "MANUAL")
    assert post.call_count == mail.call_count == 1
    assert ("Key Security Developments" in mail.call_args.args[1]) is not uncertain


def test_notification_retry(worker):
    tick, _, post, mail, cfg = worker
    mail.side_effect = [TimeoutError(), None]
    with pytest.raises(TimeoutError):
        tick()
    assert tick(NOW + timedelta(minutes=6))["notified"]
    assert post.call_count == 1 and mail.call_count == 2


def test_plan_validation():
    with pytest.raises(ValidationError):
        ai.Choice(index=0, action="wipe server", include_detail=True)
    bad = ai.Plan(
        sections=[ai.Choice(index=99, action="access", include_detail=True)],
        leadership="owners",
    )
    assert not ai.select([record()], bad, set())


def test_sdk_cache(http, monkeypatch):
    sdk = Mock()
    sdk.return_value.__enter__ = lambda _: sdk
    sdk.return_value.__exit__ = lambda *args: False
    monkeypatch.setattr(ai, "OpenAI", sdk)
    items = [record()]
    sdk.responses.parse.return_value = SimpleNamespace(
        usage=SimpleNamespace(input_tokens=500, output_tokens=80),
        output_parsed=plan(items),
    )
    db = Store(":memory:")
    with db.transaction():
        for _ in range(2):
            assert ai.analyze(items, set(), Config(), db) == plan(items)
    assert sdk.responses.parse.call_count == 1
    db.close()


def test_real_sdk_mock_transport(http, monkeypatch):
    """Exercise the installed SDK's serializer and Pydantic response parser offline."""
    import json

    import httpx2
    from openai import OpenAI

    items = [record()]

    def respond(request):
        assert request.url.path.endswith("/responses")
        data = json.loads(request.content)
        assert (
            data["store"] is False and data["text"]["format"]["type"] == "json_schema"
        )
        return httpx2.Response(
            200,
            json={
                "id": "resp_mock",
                "object": "response",
                "created_at": 1760000000,
                "status": "completed",
                "model": data["model"],
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "id": "msg_test",
                        "status": "completed",
                        "content": [
                            {
                                "type": "output_text",
                                "annotations": [],
                                "text": plan(items).model_dump_json(),
                            }
                        ],
                    }
                ],
                "usage": {
                    "input_tokens": 520,
                    "output_tokens": 85,
                    "total_tokens": 605,
                    "input_tokens_details": {"cached_tokens": 0},
                    "output_tokens_details": {"reasoning_tokens": 0},
                },
            },
        )

    def client(**kwargs):
        return OpenAI(
            http_client=httpx2.Client(transport=httpx2.MockTransport(respond)), **kwargs
        )

    monkeypatch.setattr(ai, "OpenAI", client)
    db = Store(":memory:")
    with db.transaction():
        assert ai.analyze(items, set(), Config(), db) == plan(items)
    db.close()


def test_oauth_state_and_private_file(tmp_path, http, monkeypatch, capsys):
    import json

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LINKEDIN_CLIENT_ID", "mock")
    monkeypatch.setenv("LINKEDIN_CLIENT_SECRET", "mock")
    monkeypatch.setenv("LINKEDIN_REDIRECT_URI", "http://localhost:8765/callback")
    monkeypatch.setattr(linkedin.secrets, "token_urlsafe", lambda n: "test_state")
    monkeypatch.setattr(
        linkedin, "getpass", lambda _: "http://localhost:8765/callback?state=bad&code=x"
    )
    with pytest.raises(ValueError):
        linkedin.authorize()
    assert not http.called
    monkeypatch.setattr(
        linkedin,
        "getpass",
        lambda _: "http://localhost:8765/callback?state=test_state&code=x",
    )
    http.return_value = response(200, data={"access_token": "mock-private"})
    monkeypatch.setattr(
        requests, "get", lambda *a, **kw: response(200, data={"sub": "test_person"})
    )
    linkedin.authorize()
    path = next(tmp_path.glob(".linkedin-*.json"))
    assert path.stat().st_mode & 0o777 == 0o600
    assert json.loads(path.read_text())["person_id"] == "test_person"
    assert "mock-private" not in capsys.readouterr().out


def test_network_timeout_not_retried(http):
    http.side_effect = requests.Timeout()
    with pytest.raises(linkedin.PublicationError) as exc:
        linkedin.publish("hello")
    assert exc.value.ambiguous and http.call_count == 1


def test_identity_change_stops_release(http, monkeypatch):
    monkeypatch.setenv("EXPECTED_LINKEDIN_NAME", "Example Member")
    monkeypatch.setattr(
        requests,
        "get",
        lambda *a, **kw: response(
            200, data={"sub": "wrongid", "name": "Example Member"}
        ),
    )
    with pytest.raises(linkedin.PublicationError, match="identity_check_failed"):
        linkedin.publish("hello")
    assert not http.called


def test_verified_release_uses_checked_member(http, monkeypatch):
    monkeypatch.setenv("EXPECTED_LINKEDIN_NAME", "Example Member")
    monkeypatch.setattr(
        requests,
        "get",
        lambda *a, **kw: response(
            200, data={"sub": "mock_value", "name": "Example Member"}
        ),
    )
    http.return_value = response(201, {"x-restli-id": "urn:li:share:123"})
    assert linkedin.publish("hello").endswith("urn:li:share:123/")
    assert http.call_count == 1
