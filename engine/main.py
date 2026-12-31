"""
GHOST ENGINE v3.0 - 4 MEGA-AGENT ARCHITECTURE
Codename: Sentient Alpha (Consolidated)

The 4 Pillars of Profit:
1. SOUL - System, Memory & Evolution
2. SENSES - Surveillance & Signal Detection
3. BRAIN - Intelligence & Mathematical Verification
4. HAND - Precision Strike & Budget Sentinel
"""

import asyncio
import os
import signal
import sys
from datetime import datetime

from colorama import Fore, Style, init
from dotenv import load_dotenv

# Load Env BEFORE imports
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from agents.base import BaseAgent
from agents.brain import BrainAgent
from agents.gateway import GatewayAgent
from agents.hand import HandAgent
from agents.senses import SensesAgent

# Import 4 Mega-Agents
from agents.soul import SoulAgent
from core.bus import EventBus
from core.network import kalshi_client
from core.server import HttpServer
from core.synapse import Synapse
from core.vault import RecursiveVault

# Initialize Colorama
init()


class GhostEngine:
    """
    The Ghost Orchestrator v3.0 (4 Mega-Agent Architecture)
    Codename: Sentient Alpha
    """

    def __init__(self):
        self.bus: EventBus = EventBus()
        self.synapse: Synapse = Synapse()
        self.vault: RecursiveVault = RecursiveVault()
        self.running: bool = True
        self.agents: list[BaseAgent] = []
        self.cycle_count: int = 0
        self.is_processing: bool = False
        self.manual_kill_switch: bool = False

        # HTTP Server (initialized later)
        self.http_server: HttpServer = None

        # Double-Entry Queues
        self.opp_queue: asyncio.Queue = asyncio.Queue()
        self.exec_queue: asyncio.Queue = asyncio.Queue()



    async def initialize_system(self):
        print(f"{Fore.MAGENTA}=========================================={Style.RESET_ALL}")
        print(f"{Fore.MAGENTA}   GHOST ENGINE v3.0 (4 MEGA-AGENTS)     {Style.RESET_ALL}")
        print(f"{Fore.MAGENTA}=========================================={Style.RESET_ALL}")

        # Custom Event Handlers
        await self.bus.subscribe("REQUEST_CYCLE", self._handle_cycle_request)

        # Initialize Synapse (Passive Listener)
        await self.synapse.listen_to_bus(self.bus)

        # Initialize 4 Mega-Agents
        print(f"{Fore.CYAN}[GHOST] Initializing 4 Mega-Agent Pillars...{Style.RESET_ALL}")

        try:
            # 1. SOUL - Executive Director
            self.soul = SoulAgent(1, self.bus, vault=self.vault)
            await self.soul.start()
            self.agents.append(self.soul)

            # 2. SENSES - Surveillance
            self.senses = SensesAgent(2, self.bus, kalshi_client=kalshi_client)
            await self.senses.start()
            self.agents.append(self.senses)

            # 3. BRAIN - Intelligence (needs reference to Senses for legacy fallback if any)
            self.brain = BrainAgent(3, self.bus, senses_agent=self.senses)
            await self.brain.start()
            self.agents.append(self.brain)

            # 4. HAND - Execution (needs reference to Brain and Vault)
            self.hand = HandAgent(
                4, self.bus, vault=self.vault, brain_agent=self.brain, kalshi_client=kalshi_client
            )
            await self.hand.start()
            self.agents.append(self.hand)

            # Gateway for SSE streaming (kept for backend communication)
            gateway = GatewayAgent(5, self.bus, vault=self.vault)
            await gateway.start()
            self.agents.append(gateway)

        except Exception as e:
            print(f"{Fore.RED}[GHOST] Failed to initialize agents: {e}{Style.RESET_ALL}")

        # Initialize Vault with Real Balance
        try:
            real_balance = await kalshi_client.get_balance()
            print(f"{Fore.GREEN}[SOUL] Fetched Real Balance: ${real_balance/100:.2f}{Style.RESET_ALL}")
            await self.vault.initialize(real_balance)
        except Exception as e:
            print(f"{Fore.RED}[SOUL] Failed to fetch balance: {e}. Defaulting to $0 (Safety Mode).{Style.RESET_ALL}")
            await self.vault.initialize(0)

        print(f"{Fore.GREEN}[GHOST] SYSTEM ONLINE - 4 Pillars Active.{Style.RESET_ALL}")



    def authorize_cycle(self) -> bool:
        """
        SOUL: Strategic Authorization
        Checks Kill Switch and safety conditions.
        """
        # Temporarily disabled for manual testing
        if self.manual_kill_switch:
            print(f"{Fore.RED}[GHOST] 💀 MANUAL KILL SWITCH ACTIVE. HALTING.{Style.RESET_ALL}")
            return False

        if os.getenv("KILL_SWITCH") == "true":
            print(f"{Fore.RED}[GHOST] ENV KILL SWITCH ACTIVE. HALTING.{Style.RESET_ALL}")
            return False

        if self.vault.kill_switch_active:
            print(f"{Fore.RED}[GHOST] VAULT KILL SWITCH ACTIVE. HALTING.{Style.RESET_ALL}")
            return False

        # Hard floor check ($255)
        if self.vault.current_balance < 25500:
            print(
                f"{Fore.RED}[GHOST] HARD FLOOR BREACH ($255). EMERGENCY LOCKDOWN.{Style.RESET_ALL}"
            )
            return False

        return True

    async def execute_single_cycle(self, is_paper_trading: bool = True):
        """Execute a single trading cycle with 4 Mega-Agents."""
        if self.is_processing:
            print(f"{Fore.YELLOW}[GHOST] Cycle already in progress. Ignoring.{Style.RESET_ALL}")
            return

        self.is_processing = True
        try:
            # SOUL: Authorization Check
            if not self.authorize_cycle():
                msg = f"Cycle {self.cycle_count + 1} not authorized."
                print(f"{Fore.YELLOW}[GHOST] {msg}{Style.RESET_ALL}")
                await self.bus.publish(
                    "SYSTEM_LOG",
                    {
                        "level": "WARN",
                        "message": msg,
                        "agent_id": 1,
                        "timestamp": datetime.now().isoformat(),
                    },
                    "GHOST",
                )
                return

            self.cycle_count += 1

            # Cycle Start
            await self.bus.publish(
                "SYSTEM_LOG",
                {
                    "level": "INFO",
                    "message": f"[GHOST] CYCLE #{self.cycle_count} START - 4 Pillars Activated",
                    "agent_id": 1,
                    "timestamp": datetime.now().isoformat(),
                },
                "GHOST",
            )

            # Trigger CYCLE_START for SOUL
            await self.bus.publish(
                "CYCLE_START",
                {"cycle": self.cycle_count, "isPaperTrading": is_paper_trading},
                "GHOST",
            )

            # Allow agents to process
            await asyncio.sleep(0.5)

            # Broadcast TICK for periodic updates
            await self.bus.publish(
                "TICK", {"cycle": self.cycle_count, "isPaperTrading": is_paper_trading}, "GHOST"
            )

            # Cycle Complete
            await self.bus.publish(
                "SYSTEM_LOG",
                {
                    "level": "SUCCESS",
                    "message": f"✓ CYCLE #{self.cycle_count} COMPLETE",
                    "agent_id": 1,
                    "timestamp": datetime.now().isoformat(),
                },
                "GHOST",
            )

            print(f"{Fore.GREEN}[GHOST] Cycle {self.cycle_count} complete.{Style.RESET_ALL}")

        except Exception as e:
            print(f"{Fore.RED}[GHOST] Cycle {self.cycle_count} failed: {e}{Style.RESET_ALL}")

        finally:
            self.is_processing = False
            await self.bus.publish(
                "SYSTEM_STATE",
                {"isProcessing": False, "activeAgentId": None},
                "GHOST",
            )
            # Notify Soul that cycle is finished
            await self.bus.publish("CYCLE_COMPLETE", {"cycle": self.cycle_count}, "GHOST")

    async def _handle_cycle_request(self, message):
        """Handle incoming request to start a new cycle"""
        if not self.is_processing and self.running:
             # Default to live trading unless specified
             is_paper = message.payload.get("isPaperTrading", True)
             # Use ensure_future or call directly (it's already guarded by is_processing)
             asyncio.create_task(self.execute_single_cycle(is_paper_trading=is_paper))

    async def shutdown(self):
        print(f"\n{Fore.RED}[GHOST] SHUTDOWN PROTOCOL INITIATED.{Style.RESET_ALL}")
        self.running = False

        # Stop HTTP server if running
        if self.http_server:
            await self.http_server.stop()

        await kalshi_client.close()
        print(f"{Fore.RED}[GHOST] ALL SYSTEMS OFFLINE.{Style.RESET_ALL}")

    async def start_http_server(self):
        """Initialize and start the HTTP server."""
        self.http_server = HttpServer(
            bus=self.bus,
            vault=self.vault,
            execute_cycle_fn=self.execute_single_cycle,
            cycle_count_fn=lambda: self.cycle_count,
            is_processing_fn=lambda: self.is_processing,
            set_kill_switch_fn=lambda value: setattr(self, 'manual_kill_switch', value),
            reset_system_fn=lambda: setattr(self, 'is_processing', False),
            cancel_cycle_fn=lambda: setattr(self, 'is_processing', False),
            kalshi_client=kalshi_client,
        )
        await self.http_server.start()

    async def run(self):
        """Main event loop."""
        await self.initialize_system()
        await self.start_http_server()

        while self.running:
            await asyncio.sleep(1)

    def start(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # Signal handlers only work on Unix-like systems
        if sys.platform != "win32":
            for sig in (signal.SIGINT, signal.SIGTERM):
                loop.add_signal_handler(sig, lambda: asyncio.create_task(self.shutdown()))

        try:
            loop.run_until_complete(self.run())
        except (KeyboardInterrupt, asyncio.CancelledError):
            pass
        finally:
            loop.run_until_complete(self.shutdown())
            loop.close()


if __name__ == "__main__":
    engine = GhostEngine()
    engine.start()
