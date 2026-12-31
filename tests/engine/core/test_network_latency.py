import pytest
import socket
import time
from engine.core.network import kalshi_client


def is_network_available():
    try:
        socket.create_connection(("api.kalshi.co", 443), timeout=5)
        return True
    except OSError:
        return False


@pytest.mark.asyncio
@pytest.mark.network
async def test_network_ping_latency():
    """Verify market data fetch latency stays within reasonable bounds."""
    if not is_network_available():
        pytest.skip("Network unavailable - api.kalshi.co cannot be reached")

    start_time = time.time()

    # Fetch a known stable ticker or just the balance
    await kalshi_client.get_balance()
    
    latency = (time.time() - start_time) * 1000 # ms
    print(f"\n[NETWORK] Ping Latency: {latency:.2f}ms")
    
    # Threshold for concern (adjust as needed)
    assert latency < 2000, "Network latency too high (>2s)"
