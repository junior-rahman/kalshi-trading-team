"""
Tests for engine/core/synapse.py — PersistentQueue push/pop/size/priority, Synapse wiring.
"""

import pytest
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "engine"))

from core.synapse import PersistentQueue, Synapse, MarketData, Opportunity, ExecutionSignal


# ---------- PersistentQueue ----------

@pytest.fixture
def opp_queue(tmp_path):
    """Fresh PersistentQueue[Opportunity] backed by temp SQLite DB."""
    db = str(tmp_path / "test.db")
    return PersistentQueue[Opportunity](db, "test_opps", Opportunity)


def _make_opportunity(ticker: str = "TEST-TICKER") -> Opportunity:
    """Factory for test Opportunity objects."""
    return Opportunity(
        ticker=ticker,
        market_data=MarketData(
            ticker=ticker,
            title="Test Market",
            subtitle="Sub",
            yes_price=50,
            no_price=50,
            volume=1000,
            expiration="2026-12-31",
        ),
    )


@pytest.mark.asyncio
async def test_push_pop_fifo(opp_queue):
    """Items come out in FIFO order (same priority)."""
    opp1 = _make_opportunity("AAA")
    opp2 = _make_opportunity("BBB")

    await opp_queue.push(opp1)
    await opp_queue.push(opp2)

    result1 = await opp_queue.pop()
    result2 = await opp_queue.pop()

    assert result1.ticker == "AAA"
    assert result2.ticker == "BBB"


@pytest.mark.asyncio
async def test_pop_empty_returns_none(opp_queue):
    """Popping from empty queue returns None."""
    result = await opp_queue.pop()
    assert result is None


@pytest.mark.asyncio
async def test_size_tracks_count(opp_queue):
    """Size reflects the number of queued items."""
    assert await opp_queue.size() == 0

    await opp_queue.push(_make_opportunity())
    assert await opp_queue.size() == 1

    await opp_queue.push(_make_opportunity())
    assert await opp_queue.size() == 2

    await opp_queue.pop()
    assert await opp_queue.size() == 1


@pytest.mark.asyncio
async def test_priority_ordering(opp_queue):
    """Higher priority items are popped first."""
    low = _make_opportunity("LOW")
    high = _make_opportunity("HIGH")

    await opp_queue.push(low, priority=1)
    await opp_queue.push(high, priority=10)

    result = await opp_queue.pop()
    assert result.ticker == "HIGH"


@pytest.mark.asyncio
async def test_data_survives_roundtrip(opp_queue):
    """Pydantic model data survives SQLite serialization."""
    opp = _make_opportunity("ROUND")
    opp.vegas_odds = 0.75
    opp.priority = 5

    await opp_queue.push(opp)
    result = await opp_queue.pop()

    assert result.ticker == "ROUND"
    assert result.vegas_odds == 0.75
    assert result.market_data.yes_price == 50


# ---------- Synapse ----------

def test_synapse_creates_queues(tmp_path):
    """Synapse initializes with opportunity and execution queues."""
    db = str(tmp_path / "synapse.db")
    synapse = Synapse(db_path=db)

    assert synapse.opportunities is not None
    assert synapse.executions is not None


@pytest.mark.asyncio
async def test_synapse_opportunity_flow(tmp_path):
    """End-to-end: push opportunity, pop from synapse."""
    db = str(tmp_path / "synapse_flow.db")
    synapse = Synapse(db_path=db)

    opp = _make_opportunity("FLOW")
    await synapse.opportunities.push(opp)

    result = await synapse.opportunities.pop()
    assert result.ticker == "FLOW"
