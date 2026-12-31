"""
HTTP Server Module for Ghost Engine
Handles all HTTP routes, SSE streaming, and API endpoints.
"""

import asyncio
import json
from datetime import datetime
from typing import Callable, Awaitable

from aiohttp import web
from colorama import Fore, Style

from api.routes import register_routes


class HttpServer:
    """
    HTTP server for Ghost Engine API endpoints and SSE streaming.
    """

    def __init__(
        self,
        bus,
        vault,
        execute_cycle_fn: Callable[[bool], Awaitable[None]],
        cycle_count_fn: Callable[[], int],
        is_processing_fn: Callable[[], bool],
        set_kill_switch_fn: Callable[[bool], None],
        reset_system_fn: Callable[[], None],
        cancel_cycle_fn: Callable[[], None],
        kalshi_client,
    ):
        self.bus = bus
        self.vault = vault
        self.execute_cycle = execute_cycle_fn
        self.get_cycle_count = cycle_count_fn
        self.get_is_processing = is_processing_fn
        self.set_kill_switch = set_kill_switch_fn
        self.reset_system = reset_system_fn
        self.cancel_cycle = cancel_cycle_fn
        self.kalshi_client = kalshi_client

        self.sse_clients: list[asyncio.Queue] = []
        self.runner = None
        self.site = None

    async def start(self):
        """Start the HTTP server."""
        app = web.Application()
        
        # Inject server instance into app context for routes to access
        app['server'] = self

        # CORS middleware
        async def cors_middleware(app, handler):
            async def middleware_handler(request):
                if request.method == "OPTIONS":
                    response = web.Response(status=200)
                else:
                    response = await handler(request)
                response.headers["Access-Control-Allow-Origin"] = "*"
                response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
                response.headers["Access-Control-Allow-Headers"] = "Content-Type"
                return response
            return middleware_handler

        app.middlewares.append(cors_middleware)

        # Register modular routes
        register_routes(app)
        
        # Register stream locally as it depends on self.sse_clients
        app.router.add_get("/stream", self._stream_logs)

        self.runner = web.AppRunner(app)
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, "0.0.0.0", 3002)
        await self.site.start()

        print(f"{Fore.CYAN}[GHOST] HTTP Server online at http://0.0.0.0:3002{Style.RESET_ALL}")

        # Subscribe to bus events for SSE broadcast
        await self.bus.subscribe("SYSTEM_LOG", self._broadcast_to_sse)
        await self.bus.subscribe("VAULT_UPDATE", self._broadcast_to_sse)
        await self.bus.subscribe("SIM_RESULT", self._broadcast_to_sse)
        await self.bus.subscribe("SYSTEM_STATE", self._broadcast_to_sse)

    async def stop(self):
        """Stop the HTTP server."""
        if self.runner:
            await self.runner.cleanup()

    async def _stream_logs(self, request):
        """SSE endpoint for streaming system logs."""
        response = web.StreamResponse(
            status=200,
            reason="OK",
            headers={
                "Content-Type": "text/event-stream",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
            },
        )
        await response.prepare(request)

        queue = asyncio.Queue()
        self.sse_clients.append(queue)

        try:
            while True:
                event = await queue.get()
                data = json.dumps(event)
                await response.write(f"data: {data}\n\n".encode())
        except asyncio.CancelledError:
            pass
        finally:
            self.sse_clients.remove(queue)

        return response

    async def _broadcast_to_sse(self, message):
        """Broadcast bus events to all SSE clients."""
        event_type = message.topic
        payload = message.payload

        formatted_event = None

        # 4-Agent Phase Mapping
        AGENT_TO_PHASE = {
            1: 1,  # SOUL
            2: 2,  # SENSES
            3: 3,  # BRAIN
            4: 4,  # HAND
            5: 4,  # Gateway (part of Hand output)
        }

        if event_type == "SYSTEM_LOG":
            agent_id = payload.get("agent_id", 1)
            phase_id = AGENT_TO_PHASE.get(agent_id, 1)

            formatted_event = {
                "type": "LOG",
                "log": {
                    "id": f"log-{datetime.now().timestamp()}",
                    "timestamp": payload.get("timestamp", datetime.now().isoformat()),
                    "agentId": agent_id,
                    "cycleId": self.get_cycle_count(),
                    "phaseId": phase_id,
                    "message": payload.get("message", ""),
                    "level": payload.get("level", "INFO"),
                },
            }
        elif event_type == "VAULT_UPDATE":
            formatted_event = {"type": "VAULT", "state": payload}
        elif event_type == "SIM_RESULT":
            formatted_event = {"type": "SIMULATION", "state": payload}
        elif event_type == "SYSTEM_STATE":
            formatted_event = {"type": "STATE", "state": payload}

        if formatted_event:
            for queue in self.sse_clients:
                try:
                    await queue.put(formatted_event)
                except:
                    pass
