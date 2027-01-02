"""The dataset must survive two runs writing at once.

A binary SQLite file in git cannot be rebased. Run 99 collected five
predictions, found main had moved, and died in `git pull --rebase` with
"Cannot merge binary files" -- losing data a model had already been paid to
produce. These tests cover the row-level union that replaces the rebase.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from research import store
from research.merge_db import merge


def _db(path: Path, rows: list[dict]) -> Path:
    with store.connect(path) as conn:
        for row in rows:
            store.record_prediction(conn, row)
    return path


def _row(ticker: str, *, variant: str = "blind", outcome: int | None = None, **over) -> dict:
    row = {
        "ticker": ticker,
        "variant": variant,
        "asked_at": "2026-12-22T10:00:00+00:00",
        "market_prob": 0.5,
        "model_prob": 0.55,
        "outcome": outcome,
    }
    row.update(over)
    return row


def _tickers(path: Path) -> set[str]:
    conn = sqlite3.connect(path)
    try:
        return {r[0] for r in conn.execute("SELECT ticker FROM predictions")}
    finally:
        conn.close()


def test_rows_from_both_sides_survive(tmp_path):
    """The whole point: neither run's work is lost."""
    ours = _db(tmp_path / "ours.db", [_row("A"), _row("B")])
    theirs = _db(tmp_path / "theirs.db", [_row("C")])

    result = merge(ours, theirs)

    assert _tickers(theirs) == {"A", "B", "C"}
    assert result["inserted"] == 2
    assert result["total"] == 3


def test_merging_twice_changes_nothing(tmp_path):
    """Idempotent, so a retried run cannot duplicate rows."""
    ours = _db(tmp_path / "ours.db", [_row("A")])
    theirs = _db(tmp_path / "theirs.db", [_row("B")])

    merge(ours, theirs)
    second = merge(ours, theirs)

    assert second["inserted"] == 0
    assert second["total"] == 2


def test_the_same_market_in_both_is_not_duplicated(tmp_path):
    ours = _db(tmp_path / "ours.db", [_row("A")])
    theirs = _db(tmp_path / "theirs.db", [_row("A")])

    result = merge(ours, theirs)

    assert result["total"] == 1
    assert result["inserted"] == 0


def test_a_settlement_is_carried_across(tmp_path):
    """Settling and collecting happen in different runs, so either side may
    hold the outcome for a row the other recorded."""
    ours = _db(tmp_path / "ours.db", [_row("A", outcome=1, settled_at="2026-12-22T20:00:00Z")])
    theirs = _db(tmp_path / "theirs.db", [_row("A")])

    result = merge(ours, theirs)

    conn = sqlite3.connect(theirs)
    outcome, settled_at = conn.execute(
        "SELECT outcome, settled_at FROM predictions WHERE ticker = 'A'"
    ).fetchone()
    conn.close()

    assert outcome == 1
    assert settled_at == "2026-12-22T20:00:00Z"
    assert result["settled"] == 1


def test_an_existing_settlement_is_not_overwritten_by_an_unsettled_row(tmp_path):
    """A resolved outcome is the more informative value; merging must not
    blank it just because the other side has not settled that row yet."""
    ours = _db(tmp_path / "ours.db", [_row("A")])  # no outcome
    theirs = _db(tmp_path / "theirs.db", [_row("A", outcome=0, settled_at="2026-12-22T20:00:00Z")])

    merge(ours, theirs)

    conn = sqlite3.connect(theirs)
    outcome = conn.execute("SELECT outcome FROM predictions WHERE ticker = 'A'").fetchone()[0]
    conn.close()

    assert outcome == 0, "a known outcome was overwritten with NULL"


def test_variants_are_kept_apart(tmp_path):
    """Same ticker under blind and anchored are two observations, not one."""
    ours = _db(tmp_path / "ours.db", [_row("A", variant="anchored")])
    theirs = _db(tmp_path / "theirs.db", [_row("A", variant="blind")])

    result = merge(ours, theirs)

    assert result["total"] == 2


def test_the_source_is_left_untouched(tmp_path):
    ours = _db(tmp_path / "ours.db", [_row("A")])
    theirs = _db(tmp_path / "theirs.db", [_row("B")])

    merge(ours, theirs)

    assert _tickers(ours) == {"A"}, "the source database was modified"
