"""
Tests for engine/agents/hand.py — Kelly sizing, stake caps, snipe checks.
"""

import pytest
import sys
import os
from unittest.mock import MagicMock, AsyncMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "engine"))

from agents.hand import HandAgent


@pytest.fixture
def hand_agent():
    bus = MagicMock()
    bus.publish = AsyncMock()
    bus.subscribe = AsyncMock()

    vault = MagicMock()
    vault.current_balance = 30000  # $300
    vault.is_locked = False

    with patch.dict(os.environ, {}, clear=True):
        agent = HandAgent(
            agent_id=4,
            bus=bus,
            vault=vault,
            brain_agent=None,
            kalshi_client=None,
            synapse=None,
        )
    return agent


# ---------- Kelly Sizing ----------

def test_kelly_positive_ev(hand_agent):
    """Positive EV and high confidence → positive stake."""
    stake = hand_agent.calculate_kelly_stake(confidence=0.85, ev=0.2)
    assert stake > 0
    assert stake <= hand_agent.MAX_STAKE_CENTS


def test_kelly_max_cap(hand_agent):
    """Stake never exceeds MAX_STAKE_CENTS ($75)."""
    # Very high confidence to maximize fraction
    hand_agent.vault.current_balance = 1_000_000  # $10,000
    stake = hand_agent.calculate_kelly_stake(confidence=0.99, ev=0.5)
    assert stake <= hand_agent.MAX_STAKE_CENTS


def test_kelly_negative_ev(hand_agent):
    """Negative EV → zero stake (don't bet)."""
    stake = hand_agent.calculate_kelly_stake(confidence=0.8, ev=-0.1)
    assert stake == 0


def test_kelly_low_confidence(hand_agent):
    """50% confidence → zero stake (coin flip)."""
    stake = hand_agent.calculate_kelly_stake(confidence=0.5, ev=0.1)
    assert stake == 0


def test_kelly_barely_above_threshold(hand_agent):
    """Confidence just above 50% → very small stake."""
    stake = hand_agent.calculate_kelly_stake(confidence=0.55, ev=0.1)
    # Quarter-Kelly: f = (0.55 - 0.5) * 0.5 * 0.25 = 0.00625
    # Stake = min(30000, 7500) * 0.00625 = ~46 cents
    assert 0 < stake < 100


# ---------- Snipe Check ----------

@pytest.mark.asyncio
async def test_snipe_check_no_client(hand_agent):
    """Without Kalshi client, returns simulated valid entry."""
    result = await hand_agent.snipe_check("TEST-TICKER")
    assert result["valid"] is True
    assert result["entry_price"] == 50


@pytest.mark.asyncio
async def test_snipe_check_tight_spread(hand_agent):
    """Tight spread (≤5¢) → valid entry."""
    mock_client = MagicMock()
    mock_client.get_orderbook = AsyncMock(return_value={
        "bids": [{"price": 48}],
        "asks": [{"price": 52}],
    })
    hand_agent.kalshi_client = mock_client

    result = await hand_agent.snipe_check("TIGHT")
    assert result["valid"] is True
    assert result["spread"] == 4


@pytest.mark.asyncio
async def test_snipe_check_wide_spread(hand_agent):
    """Wide spread (>5¢) → invalid entry."""
    mock_client = MagicMock()
    mock_client.get_orderbook = AsyncMock(return_value={
        "bids": [{"price": 40}],
        "asks": [{"price": 60}],
    })
    hand_agent.kalshi_client = mock_client

    result = await hand_agent.snipe_check("WIDE")
    assert result["valid"] is False
    assert "Spread too wide" in result["reason"]


@pytest.mark.asyncio
async def test_snipe_check_error(hand_agent):
    """Network error → invalid entry with reason."""
    mock_client = MagicMock()
    mock_client.get_orderbook = AsyncMock(side_effect=Exception("Timeout"))
    hand_agent.kalshi_client = mock_client

    result = await hand_agent.snipe_check("ERROR")
    assert result["valid"] is False
    assert "Timeout" in result["reason"]


# ---------- Constants ----------

def test_max_stake_constant(hand_agent):
    """Max stake is $75 (7500 cents)."""
    assert hand_agent.MAX_STAKE_CENTS == 7500
