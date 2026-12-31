"""
Shared pytest fixtures for the Ghost Engine test suite.
All fixtures use mocks — no real API calls or database writes.
"""

import asyncio
import os
import sys
import tempfile

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

# Add engine to sys.path so we can import modules directly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "engine"))


@pytest.fixture
def event_loop():
    """Create a fresh event loop for each test."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_bus():
    """A mock EventBus with async publish/subscribe."""
    bus = MagicMock()
    bus.publish = AsyncMock()
    bus.subscribe = AsyncMock()
    bus.get_history = MagicMock(return_value=[])
    return bus


@pytest.fixture
def mock_vault():
    """A mock RecursiveVault with sensible defaults."""
    vault = MagicMock()
    vault.PRINCIPAL_CAPITAL_CENTS = 30000
    vault.DAILY_PROFIT_THRESHOLD_CENTS = 5000
    vault.KILL_SWITCH_THRESHOLD_PCT = 0.85
    vault.current_balance = 30000
    vault.start_of_day_balance = 30000
    vault.is_locked = False
    vault.kill_switch_active = False
    vault.initialized = True
    vault.initialize = AsyncMock()
    vault.update_balance = AsyncMock()
    vault.get_tradeable_capital = AsyncMock(return_value=30000)
    return vault


@pytest.fixture
def mock_synapse(tmp_path):
    """A mock Synapse with async queue operations."""
    synapse = MagicMock()
    synapse.opportunities = MagicMock()
    synapse.opportunities.push = AsyncMock()
    synapse.opportunities.pop = AsyncMock(return_value=None)
    synapse.opportunities.size = AsyncMock(return_value=0)
    synapse.executions = MagicMock()
    synapse.executions.push = AsyncMock()
    synapse.executions.pop = AsyncMock(return_value=None)
    synapse.executions.size = AsyncMock(return_value=0)
    synapse.clear_all = AsyncMock()
    return synapse


@pytest.fixture
def mock_kalshi_client():
    """A mock KalshiClient that returns canned responses."""
    client = MagicMock()
    client.request = AsyncMock(return_value={"orders": []})
    client.is_logged_in = True
    return client


@pytest.fixture
def tmp_db(tmp_path):
    """Provide a temporary SQLite database path."""
    return str(tmp_path / "test_ghost.db")
