"""Union two prediction databases at the row level.

The dataset is a binary SQLite file committed to git, because the runners are
ephemeral and the repository is the persistence layer. That works until a run's
branch moves underneath it: `git pull --rebase` then tries to rebase a binary
file, which git cannot merge, and the run dies holding data it already paid a
model to produce. Run 99 lost five predictions that way.

Rows, unlike bytes, merge cleanly. `predictions` carries
UNIQUE (ticker, variant, asked_at), so a union is idempotent: inserting the
same row twice is a no-op, and the merge can be re-run safely.

Settlements are carried across in both directions. Either side may hold the
outcome for a row the other recorded, since settling and collecting happen in
different runs.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

# Every column except the autoincrement id, which is local to each file.
_COLUMNS = (
    "ticker",
    "title",
    "variant",
    "asked_at",
    "close_time",
    "market_prob",
    "yes_bid",
    "yes_ask",
    "no_bid",
    "no_ask",
    "volume",
    "model_prob",
    "model_conf",
    "model_name",
    "grounded",
    "reasoning",
    "outcome",
    "settled_at",
)

_KEY = "ticker = s.ticker AND variant = s.variant AND asked_at = s.asked_at"


def merge(source: Path, target: Path) -> dict[str, int]:
    """Merge `source` rows into `target`. Returns what changed.

    `target` is modified in place; `source` is only read.
    """
    columns = ", ".join(_COLUMNS)
    conn = sqlite3.connect(target)
    try:
        conn.execute("ATTACH DATABASE ? AS src", (str(source),))

        before = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]

        conn.execute(
            f"INSERT OR IGNORE INTO predictions ({columns}) "
            f"SELECT {columns} FROM src.predictions"
        )
        inserted = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] - before

        # A row may exist in both while only one side knows the outcome.
        settled = conn.execute("""
            UPDATE predictions AS t
               SET outcome = (
                       SELECT s.outcome FROM src.predictions s
                        WHERE s.ticker = t.ticker AND s.variant = t.variant
                          AND s.asked_at = t.asked_at
                   ),
                   settled_at = (
                       SELECT s.settled_at FROM src.predictions s
                        WHERE s.ticker = t.ticker AND s.variant = t.variant
                          AND s.asked_at = t.asked_at
                   )
             WHERE t.outcome IS NULL
               AND EXISTS (
                       SELECT 1 FROM src.predictions s
                        WHERE s.ticker = t.ticker AND s.variant = t.variant
                          AND s.asked_at = t.asked_at
                          AND s.outcome IS NOT NULL
                   )
            """).rowcount
        conn.commit()
        total = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
    finally:
        conn.close()

    return {"inserted": inserted, "settled": max(0, settled), "total": total}


def main() -> None:
    """Entry point: merge_db <source.db> <target.db>."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="database to read rows from")
    parser.add_argument("target", type=Path, help="database to merge into, in place")
    args = parser.parse_args()

    result = merge(args.source, args.target)
    print(
        f"merged: {result['inserted']} new rows, "
        f"{result['settled']} settlements carried across, "
        f"{result['total']} total"
    )


if __name__ == "__main__":
    main()
