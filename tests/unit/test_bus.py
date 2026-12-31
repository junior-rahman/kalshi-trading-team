"""
Tests for engine/core/bus.py — EventBus pub/sub, history, sensitive masking.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "engine"))

from core.bus import EventBus, mask_sensitives, Message


# ---------- mask_sensitives ----------

def test_mask_api_key():
    data = {"api_key": "secret123", "name": "test"}
    result = mask_sensitives(data)
    assert result["api_key"] == "********"
    assert result["name"] == "test"


def test_mask_nested():
    data = {"outer": {"private_key": "abc"}}
    result = mask_sensitives(data)
    assert result["outer"]["private_key"] == "********"


def test_mask_list():
    data = [{"token": "xyz"}, {"safe": "ok"}]
    result = mask_sensitives(data)
    assert result[0]["token"] == "********"
    assert result[1]["safe"] == "ok"


def test_mask_no_sensitive():
    data = {"market": "AAPL", "price": 100}
    assert mask_sensitives(data) == data


# ---------- EventBus ----------

@pytest.mark.asyncio
async def test_publish_subscribe():
    """Subscriber receives published messages on matching topic."""
    bus = EventBus()
    received = []

    async def handler(msg):
        received.append(msg)

    await bus.subscribe("TEST_TOPIC", handler)
    await bus.publish("TEST_TOPIC", {"value": 42}, "TEST")

    assert len(received) == 1
    assert received[0].payload["value"] == 42
    assert received[0].sender == "TEST"


@pytest.mark.asyncio
async def test_no_crosstalk():
    """Subscriber does NOT fire on unrelated topics."""
    bus = EventBus()
    received = []

    async def handler(msg):
        received.append(msg)

    await bus.subscribe("TOPIC_A", handler)
    await bus.publish("TOPIC_B", {"value": 1}, "TEST")

    assert len(received) == 0


@pytest.mark.asyncio
async def test_multiple_subscribers():
    """Multiple subscribers on same topic all fire."""
    bus = EventBus()
    count = {"a": 0, "b": 0}

    async def handler_a(msg):
        count["a"] += 1

    async def handler_b(msg):
        count["b"] += 1

    await bus.subscribe("SHARED", handler_a)
    await bus.subscribe("SHARED", handler_b)
    await bus.publish("SHARED", {}, "TEST")

    assert count["a"] == 1
    assert count["b"] == 1


@pytest.mark.asyncio
async def test_history_recorded():
    """Published messages are stored in history."""
    bus = EventBus()
    await bus.publish("LOG", {"msg": "hello"}, "SYS")

    history = bus.get_history()
    assert len(history) == 1
    assert history[0].topic == "LOG"


@pytest.mark.asyncio
async def test_history_cap():
    """History never exceeds 1000 messages."""
    bus = EventBus()
    for i in range(1050):
        await bus.publish("FLOOD", {"i": i}, "TEST")

    assert len(bus.get_history()) <= 1000


@pytest.mark.asyncio
async def test_sensitive_masking_in_system_log():
    """SYSTEM_LOG payloads get sensitive keys masked."""
    bus = EventBus()
    received = []

    async def handler(msg):
        received.append(msg)

    await bus.subscribe("SYSTEM_LOG", handler)
    await bus.publish("SYSTEM_LOG", {"api_key": "secret123", "message": "ok"}, "TEST")

    assert received[0].payload["api_key"] == "********"
    assert received[0].payload["message"] == "ok"


@pytest.mark.asyncio
async def test_failing_subscriber_doesnt_crash_bus():
    """A subscriber that raises an exception doesn't break other subscribers."""
    bus = EventBus()
    results = []

    async def bad_handler(msg):
        raise RuntimeError("boom")

    async def good_handler(msg):
        results.append("ok")

    await bus.subscribe("TOPIC", bad_handler)
    await bus.subscribe("TOPIC", good_handler)
    await bus.publish("TOPIC", {}, "TEST")

    assert "ok" in results


@pytest.mark.asyncio
async def test_sync_subscriber():
    """EventBus handles non-async (sync) subscribers."""
    bus = EventBus()
    results = []

    def sync_handler(msg):
        results.append(msg.topic)

    await bus.subscribe("SYNC", sync_handler)
    await bus.publish("SYNC", {}, "TEST")

    assert results == ["SYNC"]
