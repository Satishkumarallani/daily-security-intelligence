"""Central-time catch-up worker. All wall clock gates are checked inside the lock."""

import argparse
import json
import logging
import os
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv

from .collectors import URLS, collect, fresh
from .config import CENTRAL, Config
from .intelligence.editorial import excluded
from .intelligence.education import daily_lesson, educational_post
from .intelligence.normalize import Item
from .intelligence.prioritize import shortlist
from .intelligence.summarize import Plan, analyze, render, select
from .intelligence.verify import recheck
from .publishing import linkedin, notifications
from .storage.database import Store, log

GATES = {"NEW": 420, "COLLECTED": 435, "FILTERED": 450, "ANALYZED": 465, "READY": 480}
STAGES = dict(
    zip(GATES, ("collect", "normalize", "analyze", "verify", "publish"), strict=True)
)


def encode(items):
    return [x.model_dump(mode="json") for x in items]


def decode(rows):
    return [Item.model_validate(x) for x in rows]


def clock():
    return datetime.now(UTC)


def minutes(now):
    ct = now.astimezone(CENTRAL)
    return ct.hour * 60 + ct.minute


def build(s, now, cfg, db, day):
    status = s["status"]
    if status == "NEW":
        rows, kev, stats, _ = collect(now, cfg.window, cfg.kev)
        log("sources", counts_or_errors=stats, recent=len(rows))
        if not any(isinstance(stats.get(v), int) for v in URLS):
            raise RuntimeError("all sources unavailable")
        s.update(
            status="COLLECTED",
            raw=encode(rows),
            stats=stats,
            kev=sorted(kev.intersection(c for x in rows for c in x.cves)),
        )
    elif status == "COLLECTED":
        rows = decode(s["raw"])
        items = shortlist(rows, set(s["kev"]), db.seen(rows))
        s.update(status="FILTERED", items=encode(items))
    elif status == "FILTERED":
        items = decode(s["items"])
        plan = (
            analyze(items, set(s["kev"]), cfg, db)
            if items
            else Plan(sections=[], leadership="owners")
        )
        s.update(status="ANALYZED", plan=plan.model_dump())
    else:
        plan = Plan.model_validate(s["plan"])
        picks = select(decode(s["items"]), plan, set(s["kev"]))
        if status == "READY":
            accepted = {x.digest() for x in decode(s["used"])}
            picks = [p for p in picks if p[0].digest() in accepted]
        candidates = [x for x, _ in picks]
        seen = db.seen(candidates)
        # A catch-up run often validates and publishes in the same minute.
        # Reuse that exact snapshot briefly to respect source crawl delays.
        if status == "READY" and timedelta(0) <= now - datetime.fromisoformat(
            s["verified_at"]
        ) < timedelta(seconds=90):
            valid = [x for x in candidates if fresh(x, now, cfg.window)]
            stats = s["verification"]
        else:
            valid, stats = (
                recheck(candidates, now, cfg.window) if candidates else ([], {})
            )
        verified = {x.digest() for x in valid}
        picks = [
            (x, c)
            for x, c in picks
            if x.digest() in verified and not seen.intersection(x.keys())
        ]
        local_day = datetime.fromisoformat(day).date()
        post, used = render(picks, plan, local_day)
        s["educational"] = not post or excluded(post)
        if s["educational"]:
            post, used = educational_post(local_day), []
        if excluded(post):
            raise ValueError("excluded editorial topic")
        s["editorial_theme"] = daily_lesson(local_day)[0]
        log("validation", accepted=len(used), candidates=len(candidates), sources=stats)
        s.update(
            post=post,
            used=encode(used),
            verified_at=now.isoformat(),
            verification=stats,
        )
        if status == "ANALYZED":
            s["status"] = "READY"
        elif cfg.dry:
            s["status"] = "DRY_RUN"
        else:
            db.reserve(used, day)
            if cfg.auto:
                s.update(status="RESERVED", reserved=now.isoformat())
            else:
                s.update(status="MANUAL", error="automatic publishing disabled")


def deliver(db, mode, day, now):
    with db.transaction():
        s = db.load(mode, day)
        if s.get("notified") or s["status"] not in (
            "PUBLISHED",
            "SKIP_PUBLICATION",
            "MANUAL",
            "UNKNOWN",
        ):
            return s
        if s.get("mail_attempts", 0) >= 4:
            raise RuntimeError("mail retry limit")
        if s.get("mail_after", "") > now.isoformat():
            return s
        s.update(
            mail_attempts=s.get("mail_attempts", 0) + 1,
            mail_after=(now + timedelta(minutes=5)).isoformat(),
        )
        db.save(mode, day, s)
    notifications.send(*notifications.notification(day, s))
    with db.transaction():
        s = db.load(mode, day)
        s["notified"] = True
        db.save(mode, day, s)
    return s


def run(cfg, db, *, preview=False, now_fn=clock):
    if preview and not cfg.dry:
        raise ValueError("preview requires dry mode")
    mode = "manual-preview" if preview else cfg.mode
    today = now_fn().astimezone(CENTRAL).date()
    if not cfg.dry and cfg.first_live_day and today < cfg.first_live_day:
        return {
            "status": "WAITING_FOR_START",
            "first_live_day": cfg.first_live_day.isoformat(),
        }
    day = today.isoformat()
    while True:
        send = False
        with db.transaction():
            now = now_fn()
            if now.astimezone(CENTRAL).date().isoformat() != day:
                raise RuntimeError("day changed")
            s = db.load(mode, day)
            status = s["status"]
            # Recollect a pre-upgrade empty day only while it is still publishable.
            if (
                status == "SKIP_PUBLICATION"
                and s.get("verified_at")
                and not any(
                    s.get(k) for k in ("reserved", "confirmed", "link", "post", "used")
                )
                and not cfg.dry
                and cfg.auto
                and 480 <= minutes(now) < 1430
            ):
                s = {"status": "NEW"}
                status = "NEW"
            if status not in GATES:
                if status == "RESERVED" and now - datetime.fromisoformat(
                    s["reserved"]
                ) > timedelta(minutes=10):
                    s.update(status="UNKNOWN", error="interrupted_attempt")
                    db.save(mode, day, s)
                break
            if not preview and minutes(now) < GATES[status]:
                break
            log("stage", stage=STAGES[status], day=day, mode=mode)
            if status == "READY" and minutes(now) >= 23 * 60 + 50 and not cfg.dry:
                s.update(status="SKIP_PUBLICATION", post="", used=[])
            else:
                build(s, now, cfg, db, day)
            db.save(mode, day, s)
            send = s["status"] == "RESERVED"
        # Only the connection that just committed the reservation may send once.
        if send:
            try:
                at = now_fn()
                if (
                    at.astimezone(CENTRAL).date().isoformat() != day
                    or not 480 <= minutes(at) < 1430
                ):
                    raise linkedin.PublicationError("outside_window", True)
                link = linkedin.publish(s["post"])
                s.update(status="PUBLISHED", link=link, confirmed=now_fn().isoformat())
            except linkedin.PublicationError as e:
                s.update(
                    status="UNKNOWN" if e.ambiguous else "MANUAL", error=e.category
                )
            with db.transaction():
                db.save(mode, day, s)
            break
    if not cfg.dry and cfg.email:
        s = deliver(db, mode, day, now_fn())
    elif not cfg.dry and s["status"] in (
        "PUBLISHED",
        "MANUAL",
        "UNKNOWN",
        "SKIP_PUBLICATION",
    ):
        log("email_disabled", status=s["status"])
    return s


def wait_for_release(now, sleep=time.sleep):
    # A prewarmed scheduled runner can absorb startup time. No locks while waiting.
    local = now.astimezone(CENTRAL)
    delay = (
        local.replace(hour=8, minute=0, second=0, microsecond=0) - local
    ).total_seconds()
    if 0 < delay <= 480:
        sleep(delay)
        return True
    return False


def report(s):
    path = Path("out")
    path.mkdir(mode=0o700, exist_ok=True)
    fields = {
        k: s[k]
        for k in (
            "status",
            "stats",
            "verification",
            "notified",
            "verified_at",
            "educational",
            "editorial_theme",
            "error",
            "first_live_day",
            "link",
            "confirmed",
        )
        if k in s
    }
    fields["analyzed"] = len(s.get("items", []))
    fields["included"] = len(s.get("used", []))
    log("result", **fields)
    (path / "status.json").write_text(json.dumps(fields, indent=2) + "\n")
    (path / "brief.txt").write_text(
        (s.get("post") or s["status"]) + "\n", encoding="utf-8"
    )


def main():
    os.umask(0o077)
    logging.disable(logging.CRITICAL)
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=["tick", "preview", "probe"],
        nargs="?",
        default="tick",
    )
    parser.add_argument("--vendor", choices=list(URLS))
    args = parser.parse_args()
    db = None
    day = clock().astimezone(CENTRAL).date().isoformat()
    stage = "startup"
    try:
        if args.command == "probe":
            rows, _, stats, _ = collect(
                clock(), 72, not args.vendor, [args.vendor] if args.vendor else None
            )
            log("probe", sources=stats, recent=len(rows))
            return int(any(not isinstance(v, int) for v in stats.values()))
        cfg = Config.read(args.command == "preview")
        db = Store(cfg.database)
        stage = "worker"
        s = run(cfg, db, preview=args.command == "preview")
        if (
            args.command == "tick"
            and os.getenv("GITHUB_EVENT_NAME") in {"schedule", "workflow_dispatch"}
            and s["status"] == "READY"
        ):
            # A serverless database can suspend during the wait. Release the
            # connection and reload the daily reservation before publishing.
            db.close()
            db = None
            if wait_for_release(clock()) or minutes(clock()) >= GATES["READY"]:
                db = Store(cfg.database)
                s = run(cfg, db)
        report(s)
        return int(s["status"] == "UNKNOWN" or (s["status"] == "MANUAL" and cfg.auto))
    except Exception as e:
        if db:
            try:
                with db.transaction():
                    s = db.load(
                        "manual-preview" if args.command == "preview" else cfg.mode, day
                    )
                    stage = STAGES.get(s["status"], "notification")
            except Exception:
                stage = "database"
        log("failure", stage=stage, category=type(e).__name__)
        if os.getenv("GITHUB_ACTIONS"):
            # Raw SDK or driver messages can contain keys and database URLs.
            message = str(e).lower()
            labels = {
                "password authentication failed": "database_authentication",
                "channel binding": "database_channel_binding",
                "permission denied": "database_permissions",
                "certificate verify failed": "untrusted_server_certificate",
                "does not match host name": "database_hostname",
                "root certificate file": "missing_ca_file",
                "certificate": "database_tls",
                "could not translate": "database_dns",
                "failed to resolve": "database_dns",
                "timeout": "timeout",
                "sslmode": "database_sslmode",
                "invalid connection option": "database_options",
                "does not exist": "missing_resource",
                "insufficient_quota": "model_quota",
                "invalid_api_key": "model_key",
                "model_not_found": "model_unavailable",
            }
            category = next(
                (label for term, label in labels.items() if term in message),
                "unspecified",
            )
            code = str(getattr(e, "sqlstate", "") or getattr(e, "status_code", ""))
            if not (code.isalnum() and len(code) <= 5):
                code = "none"
            print(
                f"::error::Stage {stage} failed ({type(e).__name__}, {category}, code {code})"
            )
        Path("out").mkdir(mode=0o700, exist_ok=True)
        Path("out/status.json").write_text(
            json.dumps(dict(status="ERROR", stage=stage, category=type(e).__name__))
        )
        Path("out/brief.txt").write_text("ERROR — no new draft released.\n")
        if (
            args.command == "tick"
            and os.getenv("DRY_RUN", "").lower() == "false"
            and os.getenv("EMAIL_ENABLED", "true").lower() == "true"
            and stage != "notification"
        ):
            try:
                notifications.alert(day, stage, type(e).__name__)
            except Exception:
                log("alert_failed")
        return 1
    finally:
        if db:
            db.close()


if __name__ == "__main__":
    sys.exit(main())
