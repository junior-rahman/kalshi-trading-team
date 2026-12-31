"""
Tests for engine/agents/senses.py — Market context fetching via DuckDuckGo.
"""

import pytest
import sys
import os
from unittest.mock import MagicMock, AsyncMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "engine"))

from agents.senses import SensesAgent


@pytest.fixture
def senses_agent():
    bus = MagicMock()
    bus.publish = AsyncMock()
    bus.subscribe = AsyncMock()
    with patch.dict(os.environ, {}, clear=True):
        agent = SensesAgent(agent_id=2, bus=bus)
    with patch("agents.senses.DDGS_AVAILABLE", True):
        yield agent


# ---------- fetch_market_context ----------

@pytest.mark.asyncio
async def test_fetch_market_context_success(senses_agent):
    """Context fetching returns news snippets from DDGS."""
    with patch("agents.senses.DDGS") as MockDDGS:
        mock_instance = MockDDGS.return_value
        mock_instance.text.return_value = [
            {"body": "News Item 1"},
            {"body": "News Item 2"},
        ]

        results = await senses_agent.fetch_market_context("TICKER", "Market Title")

        assert len(results) == 2
        assert "News Item 1" in results
        assert "News Item 2" in results


@pytest.mark.asyncio
async def test_fetch_market_context_failure(senses_agent):
    """Context fetching returns empty list on DDGS exception."""
    with patch("agents.senses.DDGS") as MockDDGS:
        mock_instance = MockDDGS.return_value
        mock_instance.text.side_effect = Exception("Search failed")

        results = await senses_agent.fetch_market_context("TICKER", "Market Title")

        assert results == []


@pytest.mark.asyncio
async def test_fetch_market_context_empty_results(senses_agent):
    """Context fetching handles zero results gracefully."""
    with patch("agents.senses.DDGS") as MockDDGS:
        mock_instance = MockDDGS.return_value
        mock_instance.text.return_value = []

        results = await senses_agent.fetch_market_context("TICKER", "Market Title")

        assert results == []
