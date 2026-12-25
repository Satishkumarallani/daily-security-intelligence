"""Synthetic end-to-end preview. No API credentials or outbound connections."""

from datetime import UTC, datetime
from unittest.mock import patch

from src import collectors
from src.main import Config, Store, report, run

from .samples import FakeWeb, plan

NOW = datetime(2026, 5, 6, 13, 5, tzinfo=UTC)


def demo():
    db = Store(":memory:")
    try:
        with (
            patch.object(collectors, "Web", FakeWeb),
            patch("src.main.analyze", side_effect=plan),
        ):
            state = run(Config(kev=False), db, preview=True, now_fn=lambda: NOW)
        assert state["status"] == "DRY_RUN"
        state["post"] = (
            "SYNTHETIC TRAINING EXAMPLE • DO NOT PUBLISH\n\n" + state["post"]
        )
        return state
    finally:
        db.close()


if __name__ == "__main__":
    state = demo()
    report(state)
    print(state["post"])
