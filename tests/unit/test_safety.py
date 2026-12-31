"""
Tests for engine/core/safety.py — execute_ragnarok with mock clients.
"""

import pytest
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "engine"))

from core.safety import execute_ragnarok


@pytest.mark.asyncio
async def test_ragnarok_no_orders():
    """Ragnarok with empty portfolio completes cleanly."""
    client = MagicMock()
    client.request = AsyncMock(return_value={"orders": []})

    result = await execute_ragnarok(client=client)

    assert result["orders_cancelled"] == 0
    client.request.assert_called_once()


@pytest.mark.asyncio
async def test_ragnarok_cancels_orders():
    """Ragnarok cancels all active orders."""
    client = MagicMock()
    client.request = AsyncMock(side_effect=[
        # First call: GET /portfolio/orders -> 2 active orders
        {"orders": [
            {"order_id": "order-1"},
            {"order_id": "order-2"},
        ]},
        # Second call: DELETE order-1 -> success
        {"status": "cancelled"},
        # Third call: DELETE order-2 -> success
        {"status": "cancelled"},
    ])

    result = await execute_ragnarok(client=client)

    assert result["orders_cancelled"] == 2
    assert client.request.call_count == 3  # 1 GET + 2 DELETEs


@pytest.mark.asyncio
async def test_ragnarok_uses_passed_client():
    """When client is explicitly passed, the global singleton is NOT used."""
    custom_client = MagicMock()
    custom_client.request = AsyncMock(return_value={"orders": []})

    # Patch the global kalshi_client to a different mock
    with patch("core.safety.kalshi_client") as global_client:
        global_client.request = AsyncMock(return_value={"orders": [{"order_id": "X"}]})
        result = await execute_ragnarok(client=custom_client)

    # Should have used the custom client, not the global
    custom_client.request.assert_called_once()
    assert result["orders_cancelled"] == 0


@pytest.mark.asyncio
async def test_ragnarok_propagates_cancel_failure():
    """Ragnarok propagates cancellation errors (no internal try/except)."""
    client = MagicMock()
    client.request = AsyncMock(side_effect=[
        # GET orders
        {"orders": [{"order_id": "fail-order"}]},
        # DELETE fails
        Exception("Network error"),
    ])

    with pytest.raises(Exception, match="Network error"):
        await execute_ragnarok(client=client)
