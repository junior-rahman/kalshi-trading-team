import os
import sys

# Set test environment variables BEFORE any engine imports
os.environ.setdefault("GHOST_API_KEY", "test-key-for-testing-only")

import pytest
import asyncio
import sqlite3
import pytest_asyncio
from dotenv import load_dotenv

# Ensure we are loading the engine environment
engine_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../engine"))
sys.path.append(engine_path)
load_dotenv(os.path.join(engine_path, ".env"))

from engine.core.bus import EventBus
from engine.core.synapse import Synapse
from engine.core.network import kalshi_client
from engine.core.vault import RecursiveVault

@pytest.fixture(scope="session")
def event_loop():
    """Create a session-scoped event loop."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest_asyncio.fixture(scope="function")
async def test_db():
    """Create a temporary SQLite database for testing isolation."""
    import uuid
    db_path = f"test_ghost_memory_{uuid.uuid4().hex[:8]}.db"

    yield db_path

    # Clean up WAL files and main DB
    for ext in ["", "-wal", "-shm"]:
        file_path = db_path + ext
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except (PermissionError, OSError):
                pass  # DB might still be locking on some systems

@pytest_asyncio.fixture(scope="function")
async def bus():
    return EventBus()

@pytest_asyncio.fixture(scope="function")
async def synapse(test_db):
    """Create a synapse with proper cleanup."""
    s = Synapse(db_path=test_db)
    yield s
    # Close database connections to allow file deletion
    s.close()

@pytest_asyncio.fixture(scope="function")
async def vault(test_db):
    """Create a vault in test mode (no persistence)."""
    v = RecursiveVault(test_mode=True)  # Enable test mode
    # Initialize with a safe test amount (in cents)
    await v.initialize(100000)  # $1000
    yield v

@pytest_asyncio.fixture(scope="function")
async def k_client():
    """Real Kalshi client authenticated with Demo credentials from .env."""
    # Ensure we ARE in paper trading mode for safety
    os.environ["IS_PRODUCTION"] = "false"
    
    # Check if we have credentials
    if not os.getenv("KALSHI_DEMO_KEY_ID") or not os.getenv("KALSHI_DEMO_PRIVATE_KEY"):
        pytest.skip("Kalshi Demo credentials not found in engine/.env")
        
    # Re-initialize to ensure it picks up the latest env (if needed)
    # kalshi_client is a singleton, so we just use the existing one
    # but we should ensure it's logged in.
    try:
        await kalshi_client.get_balance()
    except Exception as e:
        pytest.skip(f"Failed to authenticate with Kalshi: {e}")
        
    yield kalshi_client
    # We don't close the client here as it might be used by other tests 
    # and it's a singleton in the engine.
