import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from src import main
from src.main import Config, Store, minutes

from .demo import NOW, demo


@pytest.mark.parametrize(
    "stamp",
    [
        "2026-03-07T14:00:00+00:00",
        "2026-03-08T13:00:00+00:00",
        "2026-10-31T13:00:00+00:00",
        "2026-11-01T14:00:00+00:00",
    ],
)
def test_dst(stamp):
    assert minutes(datetime.fromisoformat(stamp)) == 480


def test_defaults(monkeypatch):
    assert Config.read().dry and not Config.read().auto
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    with pytest.raises(ValueError):
        Config.read()


def test_schedule(worker):
    tick, ai, post, mail, cfg = worker
    for ago, status in [
        (66, "NEW"),
        (65, "COLLECTED"),
        (50, "FILTERED"),
        (35, "ANALYZED"),
        (20, "READY"),
        (6, "READY"),
        (5, "PUBLISHED"),
    ]:
        assert tick(NOW - timedelta(minutes=ago))["status"] == status
        assert post.call_count == int(ago == 5)
    assert mail.call_count == ai.call_count == 1


def test_delayed_concurrent_and_next_day(worker):
    tick, ai, post, mail, cfg = worker
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(tick, [NOW + timedelta(hours=3)] * 5))
    assert post.call_count == mail.call_count == ai.call_count == 1
    assert tick(NOW + timedelta(days=1))["status"] == "SKIP_PUBLICATION"
    assert post.call_count == 1


def test_postgres(worker):
    url = os.getenv("TEST_POSTGRES")
    if not url:
        pytest.skip(
            "Set TEST_POSTGRES to a disposable empty local Unix socket database"
        )
    assert url.startswith("postgresql:///") and "?host=/" in url
    tick, ai, post, mail, cfg = worker
    cfg = replace(cfg, database=url)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda _: tick(config=cfg), range(3)))
    assert post.call_count == ai.call_count == mail.call_count == 1
    assert tick(config=cfg)["status"] == "PUBLISHED"


def test_dry_isolated(worker):
    tick, ai, post, mail, cfg = worker
    assert tick(config=replace(cfg, dry=True))["status"] == "DRY_RUN"
    assert not post.called and not mail.called
    assert tick()["status"] == "PUBLISHED"


def test_crash_after_reserve(worker):
    tick, _, post, mail, cfg = worker
    post.side_effect = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        tick()
    assert tick(NOW + timedelta(minutes=11))["status"] == "UNKNOWN"
    assert post.call_count == mail.call_count == 1


def test_demo():
    s = demo()
    assert len(s["used"]) == 6 and 200 <= len(s["post"].split()) <= 300


def test_no_verified_items(worker, monkeypatch):
    tick, ai, post, mail, cfg = worker
    monkeypatch.setattr(main, "recheck", lambda *a: ([], {}))
    assert tick()["status"] == "SKIP_PUBLICATION"
    assert not post.called and "Skipped" in mail.call_args.args[0]


def test_error_openai(worker):
    tick, ai, post, mail, cfg = worker
    ai.side_effect = TimeoutError
    with pytest.raises(TimeoutError):
        tick()
    db = Store(cfg.database)
    with db.transaction():
        assert db.load("live", "2026-05-06")["status"] == "FILTERED"
    db.close()
    assert not post.called


def test_manual(worker):
    tick, ai, post, mail, cfg = worker
    assert tick(config=replace(cfg, auto=False))["status"] == "MANUAL"
    assert tick()["status"] == "MANUAL"
    assert not post.called and mail.call_count == 1
    assert "Key Security Developments" in mail.call_args.args[1]


def test_changed_before_release(worker, monkeypatch):
    tick, _, post, mail, _ = worker
    assert tick(NOW - timedelta(minutes=20))["status"] == "READY"
    monkeypatch.setattr(main, "recheck", lambda *args: ([], {}))
    assert tick()["status"] == "SKIP_PUBLICATION"
    assert not post.called and mail.call_count == 1


def test_vendor_outage_preserves_others(worker, monkeypatch):
    from src.collectors import URLS

    from .samples import FakeWeb

    original = FakeWeb.get

    def partial(self, url, *args, **kwargs):
        if url == URLS["Azure"]:
            raise TimeoutError
        return original(self, url, *args, **kwargs)

    monkeypatch.setattr(FakeWeb, "get", partial)
    tick, _, post, _, _ = worker
    s = tick()
    assert post.call_count == 1 and s["status"] == "PUBLISHED"
    assert len(s["used"]) == 5 and "Azure" not in s["post"]
