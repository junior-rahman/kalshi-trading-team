"""
API Routes Module
"""
import asyncio
import json
from datetime import datetime
from aiohttp import web
from .auth import auth_handler
# from core.safety import execute_ragnarok # We need to import this inside handler or fix path

async def trigger_cycle(request):
    """Trigger a single trading cycle."""
    server = request.app['server']
    data = await request.json()
    is_paper = data.get("isPaperTrading", True)
    asyncio.create_task(server.execute_cycle(is_paper))
    return web.json_response(
        {
            "status": "triggered",
            "cycleId": server.get_cycle_count() + 1,
            "isProcessing": server.get_is_processing(),
        }
    )

async def activate_kill_switch(request):
    """Activate the manual kill switch."""
    server = request.app['server']
    server.set_kill_switch(True)
    await server.bus.publish(
        "SYSTEM_LOG",
        {
            "level": "ERROR",
            "message": "[GHOST] 💀 MANUAL KILL SWITCH ACTIVATED",
            "agent_id": 1,
            "timestamp": datetime.now().isoformat(),
        },
        "GHOST",
    )
    return web.json_response(
        {"status": "killed", "message": "Manual Kill Switch Activated."}
    )

async def deactivate_kill_switch(request):
    """Deactivate the manual kill switch."""
    server = request.app['server']
    server.set_kill_switch(False)
    await server.bus.publish(
        "SYSTEM_LOG",
        {
            "level": "INFO",
            "message": "[GHOST] 🟢 MANUAL KILL SWITCH DEACTIVATED",
            "agent_id": 1,
            "timestamp": datetime.now().isoformat(),
        },
        "GHOST",
    )
    return web.json_response(
        {"status": "active", "message": "Manual Kill Switch Deactivated."}
    )

async def reset_system(request):
    """Reset the system state."""
    server = request.app['server']
    server.set_kill_switch(False)
    server.reset_system()
    return web.json_response({"status": "reset"})

async def cancel_cycle(request):
    """Gracefully cancel the current cycle without emergency procedures."""
    server = request.app['server']
    if not server.get_is_processing():
        return web.json_response({"status": "no_cycle", "message": "No cycle in progress."})

    server.cancel_cycle()
    await server.bus.publish(
        "SYSTEM_LOG",
        {
            "level": "WARN",
            "message": "[GHOST] Cycle cancelled by user request.",
            "agent_id": 1,
            "timestamp": datetime.now().isoformat(),
        },
        "GHOST",
    )
    return web.json_response({"status": "cancelled", "message": "Cycle cancelled gracefully."})

async def health_check(request):
    """Return system health status."""
    server = request.app['server']
    return web.json_response(
        {
            "status": "healthy",
            "agents": 4,
            "cycle": server.get_cycle_count(),
            "balance": server.vault.current_balance / 100,
        }
    )

async def start_autopilot(request):
    """Enable autonomous cycle looping."""
    server = request.app['server']
    data = await request.json()
    is_paper = data.get("isPaperTrading", True)
    await server.bus.publish("SYSTEM_CONTROL", {"action": "START_AUTOPILOT", "isPaperTrading": is_paper}, "HTTP")
    return web.json_response({"status": "autopilot_started", "mode": "AUTOPILOT"})

async def stop_autopilot(request):
    """Disable autonomous cycle looping (Graceful Pause)."""
    server = request.app['server']
    await server.bus.publish("SYSTEM_CONTROL", {"action": "STOP_AUTOPILOT"}, "HTTP")
    return web.json_response({"status": "autopilot_stopped", "mode": "MANUAL"})

async def get_pnl(request):
    """Get PnL history (simulated for now)."""
    server = request.app['server']
    current_balance = server.vault.current_balance / 100

    # Generate mock history for the last 24h
    now = datetime.now()
    history = []
    for i in range(24):
        ts = now.timestamp() - (i * 3600)
        # Simulated fluctuation
        val = current_balance - (i * 5)
        history.append({
            "timestamp": datetime.fromtimestamp(ts).isoformat(),
            "balance": val
        })

    return web.json_response({
        "currentBalance": current_balance,
        "history": history[::-1]  # Oldest first
    })

async def get_pnl_heatmap(request):
    """Get daily PnL heatmap."""
    # Mock data for heatmap
    import random
    heatmap = []
    today = datetime.now()
    for i in range(30):  # Last 30 days
        date = today.timestamp() - (i * 86400)
        heatmap.append({
            "date": datetime.fromtimestamp(date).strftime("%Y-%m-%d"),
            "pnl": random.uniform(-50, 100),
            "count": random.randint(1, 10)
        })
    return web.json_response({"heatmap": heatmap})

async def trigger_ragnarok(request):
    """Emergency liquidation protocol."""
    server = request.app['server']
    
    try:
        # Dynamic import to avoid circular dependencies if any
        # We wrap this in try-except to ensure server doesn't crash if safety module is broken
        from core.safety import execute_ragnarok
        
        await server.bus.publish(
            "SYSTEM_LOG",
            {
                "level": "ERROR",
                "message": "[GHOST] 🔥 RAGNAROK PROTOCOL INITIATED",
                "agent_id": 1,
                "timestamp": datetime.now().isoformat(),
            },
            "GHOST",
        )
        
        # Pass the server's specific client instance to ensure we use the active session
        result = await execute_ragnarok(server.kalshi_client, server.vault)
        
        return web.json_response(result)
        
    except ImportError as e:
        error_msg = f"Ragnarok Failed: Core Safety module missing or broken. {e}"
        print(f"[CRITICAL] {error_msg}")
        return web.json_response({"status": "error", "message": error_msg}, status=500)
        
    except Exception as e:
        error_msg = f"Ragnarok Failed: {e}"
        print(f"[CRITICAL] {error_msg}")
        return web.json_response({"status": "error", "message": error_msg}, status=500)

def register_routes(app):
    """Register all HTTP routes."""
    app.router.add_post("/trigger", trigger_cycle)
    app.router.add_post("/kill-switch", activate_kill_switch)
    app.router.add_post("/deactivate-kill-switch", deactivate_kill_switch)
    app.router.add_post("/reset", reset_system)
    app.router.add_post("/cancel", cancel_cycle)
    app.router.add_post("/auth", auth_handler)
    app.router.add_get("/pnl", get_pnl)
    app.router.add_get("/pnl/heatmap", get_pnl_heatmap)
    app.router.add_post("/ragnarok", trigger_ragnarok)
    app.router.add_get("/health", health_check)
    app.router.add_post("/autopilot/start", start_autopilot)
    app.router.add_post("/autopilot/stop", stop_autopilot)
    # Stream is handled specially in server.py due to connection queue management
    # app.router.add_get("/stream", stream_logs)
