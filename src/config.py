import os
from dataclasses import dataclass, field
from datetime import date
from zoneinfo import ZoneInfo

CENTRAL = ZoneInfo("America/Chicago")
MODEL = "gpt-5.4-mini"


def enabled(name, default=False):
    flag = os.environ.get(name, "").strip().lower()
    if not flag:
        return default
    if flag not in ("true", "false"):
        raise ValueError(name)
    return flag == "true"


@dataclass(frozen=True)
class Config:
    dry: bool = True
    auto: bool = False
    database: str = field(default="brief.db", repr=False)
    model: str = MODEL
    alert: float = 5
    window: int = 72
    kev: bool = True
    first_live_day: date | None = None
    email: bool = True

    @property
    def mode(self):
        return "preview" if self.dry else "live"

    @classmethod
    def read(cls, preview=False):
        cfg = cls(
            preview or enabled("DRY_RUN", True),
            enabled("AUTO_PUBLISH"),
            os.getenv("DATABASE_URL") or "brief.db",
            os.getenv("OPENAI_MODEL") or MODEL,
            float(os.getenv("BUDGET_ALERT_USD") or 5),
            int(os.getenv("LOOKBACK_HOURS") or 72),
            enabled("USE_KEV", True),
            date.fromisoformat(os.environ["FIRST_LIVE_DAY"])
            if os.getenv("FIRST_LIVE_DAY")
            else None,
            enabled("EMAIL_ENABLED", True),
        )
        if not 1 <= cfg.window <= 72 or not 0 < cfg.alert < 1e6:
            raise ValueError("bounds")
        if os.getenv("GITHUB_ACTIONS") and not cfg.database.startswith("postgresql://"):
            raise ValueError("PostgreSQL required")
        if cfg.model != MODEL and not all(
            os.getenv(k) for k in ("INPUT_PER_MILLION", "OUTPUT_PER_MILLION")
        ):
            raise ValueError("model pricing required")
        return cfg
