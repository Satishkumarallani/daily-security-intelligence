"""Editorial regressions use synthetic evidence and the offline worker only."""

from datetime import date, timedelta

import pytest

from src import main
from src.intelligence.editorial import excluded
from src.intelligence.education import daily_lesson, educational_post
from src.intelligence.prioritize import shortlist
from src.intelligence.summarize import ACTIONS, render, select
from src.publishing.linkedin import escape

from .samples import plan
from .test_collectors import record

START = date(2026, 12, 30)


def test_calendar_for_a_year():
    items = [record()]
    summary = plan(items)
    pairs = select(items, summary, set())
    lessons = set()
    exercises = set()
    for week in range(52):
        references = set()
        for offset in range(7):
            day = START + timedelta(days=7 * week + offset)
            _, tag, lesson, _ = daily_lesson(day)
            lessons.add(lesson)
            quiet = educational_post(day)
            exercises.add(quiet)
            assert educational_post(day) == quiet
            assert "http" not in quiet
            brief, used = render(pairs, summary, day)
            assert used == items and items[0].url in brief
            references.add(lesson.reference)
            for text in (brief, quiet):
                assert not excluded(text)
                assert lesson.reference in text and lesson.question in text
                assert "#HealthcareCybersecurity " + tag in text
                assert len(text.split()) <= 315
                assert len(text.encode("utf-16-le")) // 2 <= 2950
                assert len(escape(text).encode("utf-16-le")) // 2 <= 3000
                assert not any(
                    term in text.casefold()
                    for term in (
                        "follow me",
                        "like and share",
                        "comment below",
                        "5,000",
                        "hippa",
                        "guarantees compliance",
                    )
                )
        for family in (
            "ISO/IEC 27001:2022",
            "CIS Controls v8.1",
            "NIST ",
            "HIPAA Security Rule",
        ):
            assert any(family in ref for ref in references)
    assert len(exercises) == 364
    assert len(lessons) == 49


@pytest.mark.parametrize(
    "topic",
    [
        "ISACA Journal",
        "I.S.A.C.A.",
        "#ISACAChicago",
        "https://www.isaca.org/resources",
        "https://www.%69saca.org/resources",
        "Information Systems Audit and Control Association",
        "Information Systems Audit & Control Association",
        "iSaCa Now",
        "COBIT training",
        "CISM certification",
        "When a Critical Vulnerability Lands",
        "Harnessing AI for Patch Prioritization and Zero-Day Response",
    ],
)
def test_excluded_source_stays_out_even_with_a_cached_plan(topic):
    original = record()
    flagged = original.model_copy(update={"description": topic})
    clean = record("AWS")
    items = [flagged, clean]
    summary = plan(items)
    assert shortlist(items, set(), set()) == [clean]
    picks = select(items, summary, set())
    assert [item for item, _ in picks] == [clean]
    post, used = render(list(zip(items, summary.sections, strict=True)), summary, START)
    assert used == [clean] and clean.url in post and original.url not in post
    assert not excluded(post)
    assert not excluded("CISA Known Exploited Vulnerabilities catalog")
    assert not excluded("This is a case study in change management.")


def test_finished_copy_guard_uses_clean_fallback(worker, monkeypatch):
    tick, _, post, _, _ = worker
    monkeypatch.setattr(main, "render", lambda *a: ("ISACA Journal", [record()]))
    state = tick()
    assert state["educational"] and state["used"] == []
    assert not excluded(state["post"])
    assert "CIS Controls" in state["post"]
    post.assert_called_once_with(state["post"])


def test_unsafe_fallback_stops_before_publication(worker, monkeypatch):
    tick, _, post, _, _ = worker
    monkeypatch.setattr(main, "render", lambda *a: ("", []))
    monkeypatch.setattr(main, "educational_post", lambda *a: "isaca.org")
    with pytest.raises(ValueError, match="excluded editorial topic"):
        tick()
    assert not post.called


def test_escaped_length_and_duplicate_actions():
    # Reserved characters can expand beyond the API limit after escaping.
    base = record("VMware")
    items = [
        base.model_copy(update={"title": f"Example {i} " + "()" * 160})
        for i in range(6)
    ]
    summary = plan(items)
    text, used = render(select(items, summary, set()), summary, START)
    assert 1 < len(used) < len(items)
    assert len(escape(text).encode("utf-16-le")) // 2 <= 3000
    assert text.count(ACTIONS["exposure"]) == 1
    assert text.count(base.url) == len(used)
