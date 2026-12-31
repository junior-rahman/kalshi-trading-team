"""
Tests for engine/agents/soul.py — Pre-flight checks, lockdown, autopilot.
"""

import pytest
import sys
import os
from unittest.mock import MagicMock, AsyncMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "engine"))

from core.bus import EventBus
from agents.soul import SoulAgent


@pytest.fixture
def soul_agent():
    bus = EventBus()
    vault = MagicMock()
    vault.PRINCIPAL_CAPITAL_CENTS = 30000
    vault.DAILY_PROFIT_THRESHOLD_CENTS = 5000
    vault.current_balance = 30000
    vault.start_of_day_balance = 30000
    vault.is_locked = False
    vault.kill_switch_active = False

    with patch.dict(os.environ, {}, clear=True):
        agent = SoulAgent(agent_id=1, bus=bus, vault=vault)
    return agent


# ---------- Pre-flight ----------

@pytest.mark.asyncio
async def test_preflight_normal(soul_agent):
    """Normal pre-flight publishes PREFLIGHT_COMPLETE."""
    await soul_agent.setup()

    received = []

    async def capture(msg):
        received.append(msg)

    await soul_agent.bus.subscribe("PREFLIGHT_COMPLETE", capture)

    # Simulate cycle start
    msg = MagicMock()
    msg.payload = {}
    await soul_agent.on_cycle_start(msg)

    assert len(received) == 1
    assert received[0].payload["balance"] == 30000


@pytest.mark.asyncio
async def test_preflight_lockdown(soul_agent):
    """Balance below hard floor triggers lockdown."""
    soul_agent.vault.current_balance = 20000  # Below $255 floor (25500)

    await soul_agent.setup()

    lockdown_msgs = []

    async def capture(msg):
        lockdown_msgs.append(msg)

    await soul_agent.bus.subscribe("SYSTEM_LOCKDOWN", capture)

    msg = MagicMock()
    msg.payload = {}
    await soul_agent.on_cycle_start(msg)

    assert soul_agent.is_locked_down is True
    assert len(lockdown_msgs) == 1


# ---------- Autopilot ----------

@pytest.mark.asyncio
async def test_autopilot_start(soul_agent):
    """START_AUTOPILOT command enables autopilot and requests a cycle."""
    await soul_agent.setup()

    cycle_requests = []

    async def capture(msg):
        cycle_requests.append(msg)

    await soul_agent.bus.subscribe("REQUEST_CYCLE", capture)

    msg = MagicMock()
    msg.payload = {"action": "START_AUTOPILOT", "isPaperTrading": True}
    await soul_agent.on_system_control(msg)

    assert soul_agent.autopilot_enabled is True
    assert soul_agent.is_paper_trading is True
    assert len(cycle_requests) == 1


@pytest.mark.asyncio
async def test_autopilot_stop(soul_agent):
    """STOP_AUTOPILOT command disables autopilot."""
    soul_agent.autopilot_enabled = True

    msg = MagicMock()
    msg.payload = {"action": "STOP_AUTOPILOT"}
    await soul_agent.on_system_control(msg)

    assert soul_agent.autopilot_enabled is False


# ---------- Trade Learning ----------

@pytest.mark.asyncio
async def test_win_recorded(soul_agent):
    """Wins are appended to strengths list."""
    msg = MagicMock()
    msg.payload = {"outcome": "win", "details": "Good entry on AAPL"}
    await soul_agent.on_trade_result(msg)

    assert len(soul_agent.strengths_list) == 1
    assert "AAPL" in soul_agent.strengths_list[0]


@pytest.mark.asyncio
async def test_loss_recorded(soul_agent):
    """Losses are appended to mistakes log."""
    msg = MagicMock()
    msg.payload = {"outcome": "loss", "details": "Bad timing on TSLA"}
    await soul_agent.on_trade_result(msg)

    assert len(soul_agent.mistakes_log) == 1
    assert "TSLA" in soul_agent.mistakes_log[0]
