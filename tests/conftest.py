import socket
from unittest.mock import Mock

import pytest

from src import collectors, main
from src.config import Config
from src.storage.database import Store

from .demo import NOW
from .samples import FakeWeb, plan


@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    def blocked(*a, **kw):
        raise AssertionError("network forbidden")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(collectors, "Web", FakeWeb)
    for key in (
        "GITHUB_ACTIONS",
        "EXPECTED_LINKEDIN_NAME",
        "EMAIL_ENABLED",
        "FIRST_LIVE_DAY",
        "DRY_RUN",
        "AUTO_PUBLISH",
        "DATABASE_URL",
        "OPENAI_API_KEY",
        "LINKEDIN_ACCESS_TOKEN",
        "LINKEDIN_PERSON_ID",
        "LINKEDIN_VERSION",
    ):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def worker(tmp_path, monkeypatch):
    cfg = Config(False, True, str(tmp_path / "test.db"), kev=False)
    ai = Mock(side_effect=plan)
    post = Mock(return_value="https://www.linkedin.com/feed/update/urn:li:share:123/")
    mail = Mock()
    monkeypatch.setattr(main, "analyze", ai)
    monkeypatch.setattr(main.linkedin, "publish", post)
    monkeypatch.setattr(main.notifications, "send", mail)

    def tick(at=NOW, config=cfg):
        db = Store(config.database)
        try:
            return main.run(config, db, now_fn=lambda: at)
        finally:
            db.close()

    return tick, ai, post, mail, cfg
