"""
Simplified Display System for Ghost Engine
Basic console logging for the 4 Mega-Agents.
"""
import os
from datetime import UTC, datetime

from core.logger import AgentType
from core.logger import log_error as _log_error
from core.logger import log_info as _log_info
from core.logger import log_success as _log_success
from core.logger import log_warning as _log_warning
from rich.console import Console

# Initialize Rich Console
if os.name == "nt":
    import sys
    # Force UTF-8 encoding for Windows
    if sys.stdout.encoding != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.stderr.encoding != "utf-8":
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

console = Console(force_terminal=True)


class GhostDisplay:
    """
    Simplified display manager for Ghost Engine.
    """

    def __init__(self):
        self.console = console
        self.agent_status: dict[int, str] = dict.fromkeys(range(1, 6), "IDLE")

    def show_startup_banner(self) -> None:
        """Display startup banner"""
        self.console.print("\n[bold cyan]GHOST ENGINE v3.0[/bold cyan]")
        self.console.print("[dim cyan]Codename: Sentient Alpha[/dim cyan]")
        self.console.print("[bold white]4 Mega-Agent Architecture[/bold white]\n")

        for agent_id in range(1, 6):
            agent = self._get_agent_info(agent_id)
            self.console.print(f"  {agent['emoji']} {agent['name']}: {agent['description']}")

        self.console.print("")

    def _get_agent_info(self, agent_id: int) -> dict:
        """Get agent information"""
        agents = {
            1: {"name": "SOUL", "description": "System, Memory & Evolution", "emoji": "👻"},
            2: {"name": "SENSES", "description": "Surveillance & Signal Detection", "emoji": "👁️"},
            3: {"name": "BRAIN", "description": "Intelligence & Decision", "emoji": "🧠"},
            4: {"name": "HAND", "description": "Precision Strike & Budget Sentinel", "emoji": "✋"},
            5: {"name": "GATEWAY", "description": "HTTP Interface & Communication", "emoji": "🌐"},
        }
        return agents.get(
            agent_id,
            {"name": f"AGENT-{agent_id}", "description": "Unknown", "emoji": "⚙️"}
        )

    def update_agent_status(self, agent_id: int, status: str) -> None:
        """Update agent status display"""
        self.agent_status[agent_id] = status

    def log(self, message: str, level: str = "INFO") -> None:
        """Log a message with level"""
        colors = {
            "INFO": "white",
            "SUCCESS": "green",
            "WARN": "yellow",
            "ERROR": "red",
            "DEBUG": "dim",
        }

        color = colors.get(level, "white")
        timestamp = datetime.now(UTC).strftime("%H:%M:%S")

        self.console.print(f"[dim]{timestamp}[/dim] [{color}]{level}[/{color}] {message}")

    def show_cycle_complete(self, cycle_num: int) -> None:
        """Display cycle completion message"""
        self.console.print(f"\n[green]✓ Cycle {cycle_num} complete[/green]")
        self.console.print("[dim]Waiting for next cycle...[/dim]\n")

    def show_agent_status(self) -> None:
        """Display current agent status"""
        self.console.print("\n[bold]Agent Status:[/bold]")
        for agent_id, status in self.agent_status.items():
            agent = self._get_agent_info(agent_id)
            self.console.print(f"  {agent['emoji']} {agent['name']}: {status}")

    def show_error(self, error: str, agent: str = "SYSTEM") -> None:
        """Display error message"""
        self.console.print(f"[red][{agent}] ERROR: {error}[/red]\n")

    def show_success(self, message: str) -> None:
        """Display success message"""
        self.console.print(f"[green]✓ {message}[/green]\n")

    def show_warning(self, message: str) -> None:
        """Display warning message"""
        self.console.print(f"[yellow]⚠ {message}[/yellow]\n")


# Convenience functions for backward compatibility
def show_startup_banner():
    """Display startup banner"""
    get_display().show_startup_banner()

def show_agent_status():
    """Display current agent status"""
    get_display().show_agent_status()

def update_agent_status(agent_type: AgentType, status: str):
    """Update agent status display"""
    get_display().update_agent_status(int(agent_type), status)

def log_info(message: str, agent: AgentType = None):
    """Log an info message"""
    _log_info(message, agent)

def log_success(message: str, agent: AgentType = None):
    """Log a success message"""
    _log_success(message, agent)

def log_warning(message: str, agent: AgentType = None):
    """Log a warning message"""
    _log_warning(message, agent)

def log_error(message: str, agent: AgentType = None):
    """Log an error message"""
    _log_error(message, agent)

def log_critical(message: str, agent: AgentType = None):
    """Log a critical message"""
    _log_error(f"CRITICAL: {message}", agent)

def show_error(error: str, agent: str = "SYSTEM", **_kwargs):
    """Display error message"""
    get_display().show_error(error, agent)


# Global display instance
_global_display: GhostDisplay | None = None


def get_display() -> GhostDisplay:
    """Get global display instance"""
    global _global_display
    if _global_display is None:
        _global_display = GhostDisplay()
    return _global_display


def set_display(display: GhostDisplay) -> None:
    """Set global display instance"""
    global _global_display
    _global_display = display
