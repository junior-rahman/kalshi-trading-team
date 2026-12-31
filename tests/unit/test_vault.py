"""
Tests for engine/core/vault.py — RecursiveVault initialization, kill switch, profit lock, tradeable capital.
"""

import pytest
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "engine"))

from core.vault import RecursiveVault


@pytest.fixture
def vault():
    """Fresh vault with default $300 principal."""
    with patch.dict(os.environ, {"VAULT_PRINCIPAL_CENTS": "30000", "VAULT_PROFIT_THRESHOLD_CENTS": "5000"}):
        v = RecursiveVault()
    return v


# ---------- Initialization ----------

@pytest.mark.asyncio
async def test_initialize_sets_balance(vault):
    await vault.initialize(30000)
    assert vault.current_balance == 30000
    assert vault.start_of_day_balance == 30000
    assert vault.initialized is True


@pytest.mark.asyncio
async def test_initialize_no_kill_switch(vault):
    """At exactly principal, kill switch should NOT activate (100% > 85%)."""
    await vault.initialize(30000)
    assert vault.kill_switch_active is False


# ---------- Kill Switch ----------

@pytest.mark.asyncio
async def test_kill_switch_activates_below_threshold(vault):
    """Kill switch fires when balance drops below 85% of principal."""
    await vault.initialize(30000)
    # 85% of 30000 = 25500. Set balance to 25000 (below threshold).
    await vault.update_balance(25000)
    assert vault.kill_switch_active is True


@pytest.mark.asyncio
async def test_kill_switch_deactivates_above_threshold(vault):
    """Kill switch deactivates when balance recovers above threshold."""
    await vault.initialize(30000)
    await vault.update_balance(25000)
    assert vault.kill_switch_active is True

    await vault.update_balance(26000)
    assert vault.kill_switch_active is False


@pytest.mark.asyncio
async def test_kill_switch_exact_threshold(vault):
    """At exactly 85% of principal, kill switch should NOT activate."""
    await vault.initialize(30000)
    threshold = int(30000 * 0.85)  # 25500
    await vault.update_balance(threshold)
    assert vault.kill_switch_active is False


# ---------- Profit Lock ----------

@pytest.mark.asyncio
async def test_profit_lock_engages(vault):
    """Vault locks when daily profit >= $50 (5000 cents)."""
    await vault.initialize(30000)
    await vault.update_balance(35000)  # +$50 profit
    assert vault.is_locked is True


@pytest.mark.asyncio
async def test_no_lock_below_threshold(vault):
    """Vault stays unlocked when profit < $50."""
    await vault.initialize(30000)
    await vault.update_balance(34000)  # +$40
    assert vault.is_locked is False


# ---------- Tradeable Capital ----------

@pytest.mark.asyncio
async def test_tradeable_capital_unlocked(vault):
    """When unlocked, full balance is tradeable."""
    await vault.initialize(30000)
    capital = await vault.get_tradeable_capital()
    assert capital == 30000


@pytest.mark.asyncio
async def test_tradeable_capital_locked(vault):
    """When locked, only house money (balance - principal) is tradeable."""
    await vault.initialize(30000)
    await vault.update_balance(36000)  # Triggers lock (+$60 profit)
    assert vault.is_locked is True

    capital = await vault.get_tradeable_capital()
    assert capital == 6000  # 36000 - 30000


@pytest.mark.asyncio
async def test_tradeable_capital_locked_at_principal(vault):
    """When locked but balance equals principal, tradeable capital is 0."""
    await vault.initialize(30000)
    # Force lock manually for edge case
    vault.is_locked = True
    capital = await vault.get_tradeable_capital()
    assert capital == 0
