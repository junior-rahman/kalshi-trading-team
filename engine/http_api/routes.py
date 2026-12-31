"""
HTTP route handlers for Ghost Engine.
Extracted from main.py for better organization.
"""
import asyncio
import json
import os
import re
import sqlite3
from datetime import UTC, datetime

from agents.hand.execution import (
    cancel_all_orders,
    cancel_order,
    get_all_orders,
    get_order_status,
    modify_order,
)
from aiohttp import web
from core.auth import get_auth_manager, login_handler, logout_handler, verify_handler
from core.constants import AGENT_NAME_TO_ID, AGENT_TO_PHASE, MAX_EXECUTION_QUEUE_SIZE
from core.http_utils import kalshi_circuit_breaker, rate_limiter
from core.logger import get_logger
from core.safety import execute_ragnarok
from core.synapse import ExecutionSignal, Opportunity

logger = get_logger("ROUTES")

# Display constants
REASONING_TRUNCATION_LENGTH = 100  # Max length for reasoning in UI


# Event formatter functions (inlined from deleted event_formatter.py)
def format_log_event(payload: dict, cycle_id: int, phase_mapping: dict) -> dict:
    """Format a log event for the frontend."""
    agent_name = payload.get("agent_name", "UNKNOWN")
    return {
        "timestamp": payload.get("timestamp", ""),
        "level": payload.get("level", "INFO"),
        "agent": agent_name,
        "agentId": payload.get("agent_id", 0),
        "phase": phase_mapping.get(agent_name, "UNKNOWN"),
        "message": payload.get("message", ""),
        "cycleId": cycle_id,
    }


def format_vault_event(payload: dict) -> dict:
    """Format a vault event for the frontend."""
    return {
        "timestamp": payload.get("timestamp", ""),
        "balance": payload.get("balance", 0),
        "hardFloor": payload.get("hard_floor", 0),
        "maxStake": payload.get("max_stake", 0),
        "dailyPnl": payload.get("daily_pnl", 0),
        "lifetimePnl": payload.get("lifetime_pnl", 0),
    }


def format_simulation_event(payload: dict) -> dict:
    """Format a simulation event for the frontend."""
    return {
        "ticker": payload.get("ticker", ""),
        "winRate": payload.get("win_rate", 0),
        "evScore": payload.get("ev_score", 0),
        "variance": payload.get("variance", 0),
        "iterations": payload.get("iterations", 0),
        "veto": payload.get("veto", False),
    }


def format_state_event(payload: dict) -> dict:
    """Format a state event for the frontend."""
    return {
        "isProcessing": payload.get("isProcessing", False),
        "activeAgentId": payload.get("activeAgentId"),
        "cycleCount": payload.get("cycleCount", 0),
    }


def format_error_event(
    payload: dict,
    cycle_id: int,
    phase_mapping: dict,
    agent_name_to_id: dict
) -> dict:
    """Format an error event for the frontend."""
    agent_name = payload.get("agent", "SYSTEM")
    return {
        "timestamp": payload.get("timestamp", ""),
        "level": "ERROR",
        "agent": agent_name,
        "agentId": agent_name_to_id.get(agent_name, 0),
        "phase": phase_mapping.get(agent_name, "UNKNOWN"),
        "message": payload.get("message", ""),
        "code": payload.get("code", "UNKNOWN"),
        "cycleId": cycle_id,
    }


def register_all_routes(app, engine):
    """
    Register all HTTP routes for the Ghost Engine.

    Args:
        app: aiohttp Application
        engine: GhostEngine instance
    """
    # Cycle control routes
    app.router.add_post("/trigger", trigger_cycle(engine))
    app.router.add_post("/cancel", cancel_cycle(engine))
    app.router.add_post("/api/trigger", trigger_cycle(engine))
    app.router.add_post("/api/cancel", cancel_cycle(engine))

    # Kill switch routes
    app.router.add_post("/kill-switch", activate_kill_switch(engine))
    app.router.add_post("/deactivate-kill-switch", deactivate_kill_switch(engine))
    app.router.add_post("/api/kill-switch", activate_kill_switch(engine))
    app.router.add_post("/api/deactivate-kill-switch", deactivate_kill_switch(engine))

    # System control routes
    app.router.add_post("/reset", reset_system(engine))
    app.router.add_get("/health", health_check(engine))
    app.router.add_post("/api/reset", reset_system(engine))
    app.router.add_get("/api/health", health_check(engine))

    # Autopilot routes
    app.router.add_post("/autopilot/start", start_autopilot(engine))
    app.router.add_post("/autopilot/stop", stop_autopilot(engine))
    app.router.add_get("/autopilot/status", autopilot_status(engine))
    app.router.add_post("/api/autopilot/start", start_autopilot(engine))
    app.router.add_post("/api/autopilot/stop", stop_autopilot(engine))
    app.router.add_get("/api/autopilot/status", autopilot_status(engine))

    # Data routes
    app.router.add_get("/pnl", get_pnl(engine))
    app.router.add_get("/pnl/heatmap", get_pnl_heatmap(engine))
    app.router.add_get("/api/pnl", get_pnl(engine))
    app.router.add_get("/api/pnl/heatmap", get_pnl_heatmap(engine))

    # SSE stream
    app.router.add_get("/stream", stream_logs(engine))
    app.router.add_get("/api/stream", stream_logs(engine))

    # Synapse routes
    app.router.add_get("/synapse/queues", get_synapse_queues(engine))
    app.router.add_get("/api/synapse/queues", get_synapse_queues(engine))

    # Environment routes
    app.router.add_get("/env-health", get_env_health(engine))
    app.router.add_get("/api/env-health", get_env_health(engine))

    # Emergency routes
    app.router.add_post("/ragnarok", trigger_ragnarok(engine))
    app.router.add_post("/api/ragnarok", trigger_ragnarok(engine))

    # Auth routes
    app.router.add_post("/auth/login", login_handler)
    app.router.add_get("/auth/verify", verify_handler)
    app.router.add_post("/auth/logout", logout_handler)
    app.router.add_post("/api/auth/login", login_handler)
    app.router.add_get("/api/auth/verify", verify_handler)
    app.router.add_post("/api/auth/logout", logout_handler)

    # Legacy auth endpoint
    app.router.add_post("/auth", auth_handler(engine))
    app.router.add_post("/api/auth", auth_handler(engine))

    # Order management routes (ENG-004)
    app.router.add_get("/orders", list_orders(engine))
    app.router.add_get("/api/orders", list_orders(engine))
    app.router.add_get("/orders/{order_id}/status", get_order_status_handler(engine))
    app.router.add_get("/api/orders/{order_id}/status", get_order_status_handler(engine))
    app.router.add_post("/orders/{order_id}/cancel", cancel_order_handler(engine))
    app.router.add_post("/api/orders/{order_id}/cancel", cancel_order_handler(engine))
    app.router.add_post("/orders/{order_id}/modify", modify_order_handler(engine))
    app.router.add_post("/api/orders/{order_id}/modify", modify_order_handler(engine))
    app.router.add_post("/orders/cancel-all", cancel_all_orders_handler(engine))
    app.router.add_post("/api/orders/cancel-all", cancel_all_orders_handler(engine))

    # Position routes (ENG-002)
    app.router.add_get("/positions", get_positions(engine))
    app.router.add_get("/api/positions", get_positions(engine))

    # Execution analytics routes (ENG-005)
    app.router.add_get("/analytics/execution", get_execution_analytics(engine))
    app.router.add_get("/api/analytics/execution", get_execution_analytics(engine))

    # Rate limit status (ENG-001)
    app.router.add_get("/rate-limits", get_rate_limit_status(engine))
    app.router.add_get("/api/rate-limits", get_rate_limit_status(engine))


# ==============================================================================
# Input Validation Helpers
# ==============================================================================

# Valid ticker pattern: alphanumeric, hyphens, underscores, max 32 chars
TICKER_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")
MAX_TICKER_LENGTH = 32


def validate_bool(value, field_name: str) -> tuple[bool, str]:
    """Validate that value is a boolean."""
    if not isinstance(value, bool):
        return False, f"{field_name} must be a boolean, got {type(value).__name__}"
    return True, ""


def validate_ticker(ticker: str | None) -> tuple[bool, str]:
    """Validate ticker symbol format to prevent injection."""
    if ticker is None:
        return True, ""  # Optional field
    if not isinstance(ticker, str):
        return False, f"ticker must be a string, got {type(ticker).__name__}"
    if len(ticker) > MAX_TICKER_LENGTH:
        return False, (
            f"ticker exceeds maximum length of {MAX_TICKER_LENGTH} characters"
        )
    if not TICKER_PATTERN.match(ticker):
        return False, "ticker contains invalid characters (allowed: alphanumeric, hyphens, underscores)"
    return True, ""


async def validate_json_body(request) -> tuple[dict, web.Response | None]:
    """Validate and parse JSON body. Returns (data, error_response)."""
    try:
        data = await request.json()
        if not isinstance(data, dict):
            return {}, web.json_response(
                {"success": False, "error": "Request body must be a JSON object"},
                status=400
            )
        return data, None
    except json.JSONDecodeError as e:
        return {}, web.json_response(
            {"success": False, "error": f"Invalid JSON: {e!s}"},
            status=400
        )
    except (OSError, ValueError, RuntimeError) as e:
        return {}, web.json_response(
            {"success": False, "error": f"Failed to parse request body: {e!s}"},
            status=400
        )


# ==============================================================================
# Route Handlers
# ==============================================================================

def trigger_cycle(engine):
    async def handler(request):
        data, error = await validate_json_body(request)
        if error:
            return error

        is_paper = data.get("isPaperTrading", True)
        valid, msg = validate_bool(is_paper, "isPaperTrading")
        if not valid:
            return web.json_response({"success": False, "error": msg}, status=400)

        _ = asyncio.create_task(engine.execute_single_cycle(is_paper))
        return web.json_response(
            {
                "status": "triggered",
                "cycleId": engine.cycle_count + 1,
                "isProcessing": engine.is_processing,
            }
        )
    return handler


def activate_kill_switch(engine):
    async def handler(_request):
        engine.manual_kill_switch = True
        # FIX: Immediate Halt (Atomicity)
        engine.is_processing = False
        engine.cycle_count = 0
        engine.last_cycle_time = None  # Rate limit tracking
        engine.running = False

        await engine.bus.publish(
            "SYSTEM_LOG",
            {
                "level": "ERROR",
                "message": "[GHOST] MANUAL KILL SWITCH ACTIVATED - Engine Halted",
                "agent_id": 1,
                "timestamp": datetime.now(UTC).isoformat(),
            },
            "GHOST",
        )
        return web.json_response(
            {"status": "killed", "message": "Manual Kill Switch Activated. Engine Halted."}
        )
    return handler


def deactivate_kill_switch(engine):
    async def handler(_request):
        engine.manual_kill_switch = False
        await engine.bus.publish(
            "SYSTEM_LOG",
            {
                "level": "INFO",
                "message": "[GHOST] MANUAL KILL SWITCH DEACTIVATED",
                "agent_id": 1,
                "timestamp": datetime.now(UTC).isoformat(),
            },
            "GHOST",
        )
        return web.json_response(
            {"status": "active", "message": "Manual Kill Switch Deactivated."}
        )
    return handler


def reset_system(engine):
    async def handler(_request):
        engine.manual_kill_switch = False
        engine.is_processing = False
        engine.running = False
        return web.json_response({"status": "reset"})
    return handler


def cancel_cycle(engine):
    async def handler(_request):
        """Gracefully cancel the current cycle and disable autopilot."""
        # Always allow cancellation to ensure we can stop runaway loops
        engine.is_processing = False

        # 1. Stop Autopilot (Critical fix for "runaway train")
        await engine.bus.publish("SYSTEM_CONTROL", {"action": "STOP_AUTOPILOT"}, "HTTP")
        engine.running = False

        # --- HARDENING: Emergency Rollback on Cancellation ---
        engine.vault.release_all_reservations()

        # 2. Reset System State
        await engine.bus.publish(
            "SYSTEM_STATE",
            {"isProcessing": False, "activeAgentId": None},
            "GHOST",
        )

        # 3. Log Cancellation
        await engine.bus.publish(
            "SYSTEM_LOG",
            {
                "level": "WARN",
                "message": "[GHOST] Cycle cancelled by user. Autopilot DISABLED.",
                "agent_id": 1,
                "timestamp": datetime.now(UTC).isoformat(),
            },
            "GHOST",
        )

        return web.json_response({
            "status": "cancelled",
            "message": "Cycle cancelled and Autopilot disabled."
        })
    return handler


def health_check(engine):
    async def handler(_request):
        return web.json_response(
            {
                "status": "healthy",
                "agents": 4,
                "cycle": engine.cycle_count,
                "balance": engine.vault.current_balance / 100,
            }
        )
    return handler


def start_autopilot(engine):
    async def handler(request):
        """Enable autonomous cycle looping."""
        data, error = await validate_json_body(request)
        if error:
            return error

        is_paper = data.get("isPaperTrading", True)
        valid, msg = validate_bool(is_paper, "isPaperTrading")
        if not valid:
            return web.json_response({"success": False, "error": msg}, status=400)

        await engine.bus.publish(
            "SYSTEM_CONTROL",
            {"action": "START_AUTOPILOT", "isPaperTrading": is_paper},
            "HTTP"
        )
        return web.json_response({
            "status": "autopilot_started",
            "mode": "AUTOPILOT"
        })
    return handler


def stop_autopilot(engine):
    async def handler(_request):
        """Disable autonomous cycle looping (Graceful Pause)."""
        await engine.bus.publish("SYSTEM_CONTROL", {"action": "STOP_AUTOPILOT"}, "HTTP")
        return web.json_response({"status": "autopilot_stopped", "mode": "MANUAL"})
    return handler


def autopilot_status(engine):
    async def handler(_request):
        """Get current autopilot status."""
        return web.json_response({
            "autopilot_enabled": engine.soul.autopilot_enabled if hasattr(engine, "soul") else False,
            "is_paper_trading": engine.soul.is_paper_trading if hasattr(engine, "soul") else True,
            "is_locked_down": engine.soul.is_locked_down if hasattr(engine, "soul") else False,
            "is_processing": engine.is_processing,
            "cycle_count": engine.cycle_count,
        })
    return handler


def stream_logs(engine):
    async def handler(request):
        """SSE stream for real-time logs with proper error handling."""
        response = web.StreamResponse(
            status=200,
            reason="OK",
            headers={
                "Content-Type": "text/event-stream",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                # CORS handled by middleware
            },
        )

        try:
            await response.prepare(request)
        except (ConnectionResetError, asyncio.CancelledError, OSError) as e:
            logger.warning("SSE connection error: %s", e)
            return response

        queue = asyncio.Queue()
        engine.sse_clients.add(queue)

        try:
            while True:
                event = await queue.get()
                data = json.dumps(event)
                try:
                    await response.write(f"data: {data}\n\n".encode())
                except (ConnectionResetError, asyncio.CancelledError, OSError):
                    # Client disconnected - benign error
                    break
        except asyncio.CancelledError:
            pass
        finally:
            try:
                engine.sse_clients.remove(queue)
            except KeyError:
                pass  # Already removed

        return response
    return handler


def auth_handler(_engine):
    async def handler(_request):
        """Handle authentication check."""
        auth_mgr = get_auth_manager()

        # Return actual session data from auth_manager
        # In 2-tier architecture, we check the auth_manager session state
        if auth_mgr.authenticated:
            return web.json_response({
                "isAuthenticated": True,
                "user": {
                    "id": "user_1",
                    "email": (
                        "trader@sentient-alpha.com"
                        if auth_mgr.is_production
                        else "demo@kalshi.com"
                    ),
                    "name": (
                        "Sentient Trader"
                        if auth_mgr.is_production
                        else "Demo Trader"
                    )
                },
                "mode": auth_mgr.mode,
                "is_production": auth_mgr.is_production
            })
        return web.json_response({
            "isAuthenticated": False,
            "user": None,
            "mode": "demo",
            "is_production": False
        })
    return handler


def get_pnl(engine):
    async def handler(_request):
        """Get PnL history from database."""
        current_balance = engine.vault.current_balance / 100
        history = []

        # Query real balance history from database
        try:
            conn = sqlite3.connect(engine.vault.DB_PATH)
            cursor = conn.cursor()

            # Get daily PnL records for the last 30 days
            cursor.execute("""
                SELECT date, starting_balance_cents, realized_pnl_cents, trades_count
                FROM daily_pnl
                ORDER BY date DESC
                LIMIT 30
            """)

            for row in cursor.fetchall():
                date, starting_balance_cents, realized_pnl_cents, trades_count = row
                history.append({
                    "date": date,
                    "starting_balance": starting_balance_cents / 100,
                    "realized_pnl": realized_pnl_cents / 100,
                    "trades_count": trades_count
                })

            conn.close()
        except (OSError, ValueError, RuntimeError):
            # Log error but return current balance at minimum
            logger.exception("Failed to load PnL history")

        return web.json_response({
            "currentBalance": current_balance,
            "history": history
        })
    return handler


def get_pnl_heatmap(engine):
    async def handler(_request):
        """Get daily PnL heatmap from database."""
        heatmap = []

        try:
            conn = sqlite3.connect(engine.vault.DB_PATH)
            cursor = conn.cursor()

            # Get daily PnL records for heatmap
            cursor.execute("""
                SELECT date, realized_pnl_cents, trades_count
                FROM daily_pnl
                ORDER BY date DESC
                LIMIT 90
            """)

            for row in cursor.fetchall():
                date, realized_pnl_cents, trades_count = row
                heatmap.append({
                    "date": date,
                    "pnl": realized_pnl_cents / 100,
                    "count": trades_count or 0
                })

            conn.close()
        except (OSError, ValueError, RuntimeError):
            # Log error but return empty heatmap
            logger.exception("Failed to load PnL heatmap")

        return web.json_response({"heatmap": heatmap})
    return handler


def get_synapse_queues(engine):
    async def handler(_request):
        """Get current Synapse queue states for real-time logistics visualization."""
        # Get queue sizes
        opp_size = await engine.synapse.opportunities.size()
        exec_size = await engine.synapse.executions.size()

        # Snapshot opportunity queue (peek without consuming)
        opportunities = []
        executions = []

        # Peek at opportunities (read from DB without popping)
        conn = sqlite3.connect(engine.synapse.db_path)
        try:
            cursor = conn.cursor()
            # Get last 10 opportunities
            cursor.execute("""
                SELECT payload FROM queue_opportunities
                WHERE status='QUEUED'
                ORDER BY priority DESC, timestamp ASC
                LIMIT 10
            """)
            for row in cursor.fetchall():
                opp = Opportunity.model_validate_json(row[0])
                opportunities.append({
                    "id": opp.id,
                    "ticker": opp.ticker,
                    "title": opp.market_data.title,
                    "subtitle": opp.market_data.subtitle,
                    "yes_price": opp.market_data.yes_price,
                    "no_price": opp.market_data.no_price,
                    "volume": opp.market_data.volume,
                    "expiration": opp.market_data.expiration,
                    "timestamp": opp.timestamp.isoformat()
                })

            # Get last 10 executions
            cursor.execute("""
                SELECT payload FROM queue_executions
                WHERE status='QUEUED'
                ORDER BY priority DESC, timestamp ASC
                LIMIT 10
            """)
            for row in cursor.fetchall():
                exec_sig = ExecutionSignal.model_validate_json(row[0])
                executions.append({
                    "id": exec_sig.id,
                    "ticker": exec_sig.target_opportunity.ticker,
                    "title": exec_sig.target_opportunity.market_data.title,
                    "subtitle": exec_sig.target_opportunity.market_data.subtitle,
                    "action": exec_sig.action,
                    "side": exec_sig.side,
                    "confidence": exec_sig.confidence,
                    "suggested_count": exec_sig.suggested_count,
                    "reasoning": (
                        exec_sig.reasoning[:REASONING_TRUNCATION_LENGTH] + "..."
                        if len(exec_sig.reasoning) > REASONING_TRUNCATION_LENGTH
                        else exec_sig.reasoning
                    ),
                    "timestamp": exec_sig.target_opportunity.timestamp.isoformat()
                })
        finally:
            conn.close()

        return web.json_response({
            "opportunities": {
                "size": opp_size,
                "items": opportunities
            },
            "executions": {
                "size": exec_size,
                "items": executions
            },
            "flow_control": {
                "execution_queue_at_limit": exec_size >= MAX_EXECUTION_QUEUE_SIZE,
                "limit": MAX_EXECUTION_QUEUE_SIZE
            }
        })
    return handler


def get_env_health(_engine):
    async def handler(_request):
        """Verify 'Stay Alive' environment integrity."""
        # 1. Symlink Integrity
        opencode_skills_ok = os.path.islink(".opencode/skills")
        agent_workflows_ok = os.path.islink(".agent/workflows")

        # 2. Project Soul Status
        soul_path = "ai-env/soul/identity.md"
        soul_exists = os.path.exists(soul_path)
        last_snapshot = "No snapshot found."

        if soul_exists:
            try:
                with open(soul_path) as f:
                    lines = f.readlines()
                    # Find the last snapshot (lines starting with **Snapshot**)
                    snapshots = [l for l in lines if l.startswith("**Snapshot**")]
                    if snapshots:
                        last_snapshot = snapshots[-1].replace("**Snapshot**: ", "").strip()
            except (OSError, ValueError) as e:
                last_snapshot = f"Error reading soul: {e}"

        return web.json_response({
            "symlinks": {
                "opencode_skills": "OK" if opencode_skills_ok else "BROKEN",
                "agent_workflows": "OK" if agent_workflows_ok else "BROKEN"
            },
            "project_soul": {
                "exists": soul_exists,
                "last_intuition": last_snapshot
            },
            "status": (
                "HEALTHY"
                if (opencode_skills_ok and agent_workflows_ok and soul_exists)
                else "DEGRADED"
            )
        })
    return handler


def trigger_ragnarok(engine):
    async def handler(_request):
        """Emergency protocol to liquidate all positions and lock the vault."""
        await execute_ragnarok()
        engine.manual_kill_switch = True
        await engine.bus.publish(
            "SYSTEM_LOG",
            {
                "level": "ERROR",
                "message": "[GHOST] RAGNAROK EXECUTED - All positions liquidated",
                "agent_id": 1,
                "timestamp": datetime.now(UTC).isoformat(),
            },
            "GHOST",
        )
        return web.json_response({
            "status": "ragnarok_executed",
            "message": "Emergency liquidation complete. Vault locked."
        })
    return handler


# ==============================================================================
# Order Management Handlers (ENG-004)
# ==============================================================================

def list_orders(_engine):
    async def handler(_request):
        """List all orders with optional filtering."""
        active_only = _request.query.get("active", "false").lower() == "true"
        result = get_all_orders(active_only=active_only)
        return web.json_response(result)
    return handler


def get_order_status_handler(_engine):
    async def handler(request):
        """Get status of a specific order."""
        order_id = request.match_info.get("order_id")
        result = await get_order_status(order_id)
        return web.json_response(result)
    return handler


def cancel_order_handler(engine):
    async def handler(request):
        """Cancel a specific order."""
        order_id = request.match_info.get("order_id")

        kalshi_client = getattr(engine, "kalshi_client", None)

        result = await cancel_order(
            kalshi_client=kalshi_client,
            vault=engine.vault,
            order_id=order_id
        )

        if result["success"]:
            await engine.bus.publish(
                "SYSTEM_LOG",
                {
                    "level": "INFO",
                    "message": f"[GHOST] Order {order_id} cancelled",
                    "agent_id": 4,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
                "GHOST",
            )

        return web.json_response(result)
    return handler


def modify_order_handler(engine):
    async def handler(request):
        """Modify a specific order."""
        order_id = request.match_info.get("order_id")
        data = await request.json()

        new_price = data.get("new_price")
        new_quantity = data.get("new_quantity")

        kalshi_client = getattr(engine, "kalshi_client", None)

        result = await modify_order(
            kalshi_client=kalshi_client,
            vault=engine.vault,
            order_id=order_id,
            new_price=new_price,
            new_quantity=new_quantity
        )

        if result["success"]:
            await engine.bus.publish(
                "SYSTEM_LOG",
                {
                    "level": "INFO",
                    "message": f"[GHOST] Order {order_id} modified",
                    "agent_id": 4,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
                "GHOST",
            )

        return web.json_response(result)
    return handler


def cancel_all_orders_handler(engine):
    async def handler(request):
        """Cancel all active orders."""
        data = await request.json() if request.body_exists else {}
        ticker = data.get("ticker")

        # Validate ticker if provided
        valid, msg = validate_ticker(ticker)
        if not valid:
            return web.json_response({"success": False, "error": msg}, status=400)

        kalshi_client = getattr(engine, "kalshi_client", None)

        result = await cancel_all_orders(
            kalshi_client=kalshi_client,
            vault=engine.vault,
            ticker=ticker
        )

        await engine.bus.publish(
            "SYSTEM_LOG",
            {
                "level": "WARN",
                "message": f"[GHOST] Cancelled {result.get('cancelled_count', 0)} orders",
                "agent_id": 4,
                "timestamp": datetime.now(UTC).isoformat(),
            },
            "GHOST",
        )

        return web.json_response(result)
    return handler


# ==============================================================================
# Position Handlers (ENG-002)
# ==============================================================================

def get_positions(engine):
    async def handler(_request):
        """Get all positions and summary."""
        summary = engine.vault.get_position_summary()

        # Add daily P&L info
        if engine.vault.daily_pnl:
            summary["daily_pnl"] = {
                "date": engine.vault.daily_pnl.date,
                "realized_pnl_cents": engine.vault.daily_pnl.realized_pnl_cents,
                "unrealized_pnl_cents": engine.vault.daily_pnl.unrealized_pnl_cents,
                "trades_count": engine.vault.daily_pnl.trades_count,
            }

        # Add trading status
        summary["trading_allowed"] = engine.vault.is_trading_allowed()
        summary["trading_suspended"] = engine.vault.trading_suspended

        return web.json_response({"success": True, **summary})
    return handler


# ==============================================================================
# Analytics Handlers (ENG-005)
# ==============================================================================

def get_execution_analytics(engine):
    async def handler(_request):
        """Get execution quality analytics."""
        analytics = engine.vault.get_execution_analytics()
        return web.json_response({"success": True, "analytics": analytics})
    return handler


# ==============================================================================
# Rate Limit Status (ENG-001)
# ==============================================================================

def get_rate_limit_status(_engine):
    async def handler(_request):
        """Get current rate limiting status."""
        return web.json_response({
            "success": True,
            "rate_limits": rate_limiter.get_status(),
            "circuit_breaker": kalshi_circuit_breaker.get_status(),
        })
    return handler


def register_sse_subscriptions(engine):
    """
    Register SSE event subscriptions.

    Args:
        engine: GhostEngine instance
    """
    async def _broadcast_to_sse(message):
        """Broadcast bus events to all SSE clients."""
        event_type = message.topic
        payload = message.payload

        formatted_event = None

        if event_type == "SYSTEM_LOG":
            formatted_event = format_log_event(payload, engine.cycle_count, AGENT_TO_PHASE)
        elif event_type == "VAULT_UPDATE":
            formatted_event = format_vault_event(payload)
        elif event_type == "SIM_RESULT":
            formatted_event = format_simulation_event(payload)
        elif event_type == "SYSTEM_STATE":
            formatted_event = format_state_event(payload)
        elif event_type == "SYSTEM_ERROR":
            formatted_event = format_error_event(
                payload,
                engine.cycle_count,
                AGENT_TO_PHASE,
                AGENT_NAME_TO_ID
            )

        if formatted_event:
            # Use list() to create a snapshot since we might modify during iteration
            for queue in list(engine.sse_clients):
                try:
                    await queue.put(formatted_event)
                except (OSError, RuntimeError):
                    # Client disconnected, remove from set
                    engine.sse_clients.discard(queue)

    # Subscribe to bus events for SSE broadcast
    engine.background_tasks.add(asyncio.create_task(engine.bus.subscribe("SYSTEM_LOG", _broadcast_to_sse)))
    engine.background_tasks.add(asyncio.create_task(engine.bus.subscribe("VAULT_UPDATE", _broadcast_to_sse)))
    engine.background_tasks.add(asyncio.create_task(engine.bus.subscribe("SIM_RESULT", _broadcast_to_sse)))
    engine.background_tasks.add(asyncio.create_task(engine.bus.subscribe("SYSTEM_STATE", _broadcast_to_sse)))
    engine.background_tasks.add(asyncio.create_task(engine.bus.subscribe("SYSTEM_ERROR", _broadcast_to_sse)))
