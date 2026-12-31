#!/usr/bin/env python3
"""
Agent status check script for Sentient Alpha trading engine.
Quick status check for Soul, Senses, Brain, Hand agents.
"""

import argparse
import json
import sys
from datetime import datetime
from typing import Any, Dict, Optional

try:
    import requests
except ImportError:
    print("Error: requests library not available")
    requests = None

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    Console = None
    Table = None
    Panel = None


ENGINE_URL = "http://localhost:3002"


class SimpleConsole:
    """Fallback console when rich is not available."""

    def print(self, text: str, **kwargs) -> None:
        print(text)


def get_console() -> Any:
    """Get rich console or fallback."""
    if RICH_AVAILABLE:
        return Console()
    return SimpleConsole()


def fetch_status(endpoint: str) -> Optional[Dict]:
    """Fetch status from engine API."""
    if not requests:
        return None

    try:
        response = requests.get(f"{ENGINE_URL}{endpoint}", timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        return None
    except requests.exceptions.Timeout:
        return None
    except Exception:
        return None


def format_status(value: Any) -> str:
    """Format a status value for display."""
    if isinstance(value, bool):
        return "✓ YES" if value else "✗ NO"
    if isinstance(value, float):
        return f"${value:,.2f}"
    return str(value)


def get_status_color(value: Any) -> str:
    """Get color for status value."""
    if isinstance(value, bool):
        return "green" if value else "red"
    return "white"


def show_full_status(console: Any, json_output: bool = False) -> None:
    """Show full status of all agents."""
    autopilot = fetch_status("/api/autopilot/status") or fetch_status("/autopilot/status")
    health = fetch_status("/api/health") or fetch_status("/health")
    queues = fetch_status("/api/synapse/queues") or fetch_status("/synapse/queues")

    if not autopilot and not health:
        if json_output:
            print(json.dumps({"error": "Engine not running on port 3002"}))
        else:
            console.print("[red]✗ Engine not running on port 3002[/red]" if RICH_AVAILABLE else "✗ Engine not running on port 3002")
            console.print("\nStart the engine with:")
            console.print("  cd engine && python main.py")
        sys.exit(1)

    if json_output:
        output = {
            "timestamp": datetime.now().isoformat(),
            "autopilot": autopilot,
            "health": health,
            "queues": queues,
        }
        print(json.dumps(output, indent=2))
        return

    if RICH_AVAILABLE:
        # Autopilot Status Panel
        if autopilot:
            table = Table(show_header=False, box=None)
            table.add_column("Property", style="cyan")
            table.add_column("Value")

            table.add_row("Autopilot Enabled", format_status(autopilot.get("autopilot_enabled")))
            table.add_row("Paper Trading", format_status(autopilot.get("is_paper_trading")))
            table.add_row("Locked Down", format_status(autopilot.get("is_locked_down")))
            table.add_row("Processing", format_status(autopilot.get("is_processing")))
            table.add_row("Cycle Count", str(autopilot.get("cycle_count", 0)))

            console.print(Panel(table, title="[bold]Autopilot Status[/bold]", border_style="blue"))

        # Health Panel
        if health:
            table = Table(show_header=False, box=None)
            table.add_column("Property", style="cyan")
            table.add_column("Value")

            table.add_row("Status", f"[green]{health.get('status', 'unknown')}[/green]")
            table.add_row("Active Agents", str(health.get("agents", 0)))
            table.add_row("Current Cycle", str(health.get("cycle", 0)))
            table.add_row("Vault Balance", f"${health.get('balance', 0):,.2f}")

            console.print(Panel(table, title="[bold]System Health[/bold]", border_style="green"))

        # Queues Panel
        if queues:
            table = Table(show_header=False, box=None)
            table.add_column("Property", style="cyan")
            table.add_column("Value")

            opportunities = queues.get("opportunities", {})
            executions = queues.get("executions", {})
            flow = queues.get("flow_control", {})

            table.add_row("Opportunities Queue", str(opportunities.get("size", 0)))
            table.add_row("Executions Queue", str(executions.get("size", 0)))
            table.add_row("Queue at Limit", format_status(flow.get("execution_queue_at_limit", False)))

            console.print(Panel(table, title="[bold]Synapse Queues[/bold]", border_style="yellow"))

        # Agent Summary
        console.print("\n[bold]Agent Summary[/bold]")
        agents_table = Table()
        agents_table.add_column("Agent", style="cyan")
        agents_table.add_column("ID")
        agents_table.add_column("Purpose")
        agents_table.add_column("Status")

        agents = [
            ("SOUL", "1", "System, Memory & Evolution", "Active"),
            ("SENSES", "2", "Surveillance & Signal Detection", "Active"),
            ("BRAIN", "3", "Intelligence & Verification", "Active"),
            ("HAND", "4", "Precision Strike & Budget", "Active"),
        ]

        for name, id_, purpose, status in agents:
            agents_table.add_row(name, id_, purpose, f"[green]{status}[/green]")

        console.print(agents_table)

    else:
        # Plain text output
        print("=" * 50)
        print("SENTIENT ALPHA - AGENT STATUS")
        print("=" * 50)

        if autopilot:
            print("\n[Autopilot]")
            print(f"  Autopilot Enabled: {format_status(autopilot.get('autopilot_enabled'))}")
            print(f"  Paper Trading: {format_status(autopilot.get('is_paper_trading'))}")
            print(f"  Locked Down: {format_status(autopilot.get('is_locked_down'))}")
            print(f"  Cycle Count: {autopilot.get('cycle_count', 0)}")

        if health:
            print("\n[Health]")
            print(f"  Status: {health.get('status', 'unknown')}")
            print(f"  Agents: {health.get('agents', 0)}")
            print(f"  Balance: ${health.get('balance', 0):,.2f}")

        if queues:
            print("\n[Queues]")
            print(f"  Opportunities: {queues.get('opportunities', {}).get('size', 0)}")
            print(f"  Executions: {queues.get('executions', {}).get('size', 0)}")

        print("\n[Agents]")
        print("  SOUL   (1) - System, Memory & Evolution - Active")
        print("  SENSES (2) - Surveillance & Signal Detection - Active")
        print("  BRAIN  (3) - Intelligence & Verification - Active")
        print("  HAND   (4) - Precision Strike & Budget - Active")


def show_quick_status(console: Any) -> None:
    """Show quick status summary."""
    autopilot = fetch_status("/api/autopilot/status") or fetch_status("/autopilot/status")

    if not autopilot:
        console.print("[red]✗[/red] Engine offline" if RICH_AVAILABLE else "✗ Engine offline")
        return

    if RICH_AVAILABLE:
        status = "[green]●[/green]" if autopilot.get("autopilot_enabled") else "[yellow]●[/yellow]"
        mode = "paper" if autopilot.get("is_paper_trading") else "live"
        locked = "[red]LOCKED[/red]" if autopilot.get("is_locked_down") else ""

        print(f"{status} Engine: {mode} | Cycles: {autopilot.get('cycle_count', 0)} {locked}")
    else:
        status = "ON" if autopilot.get("autopilot_enabled") else "OFF"
        mode = "paper" if autopilot.get("is_paper_trading") else "live"
        print(f"Engine: {status} ({mode}) | Cycles: {autopilot.get('cycle_count', 0)}")


def show_agent_status(console: Any, agent: str) -> None:
    """Show status for a specific agent."""
    agent = agent.upper()

    if agent not in ["SOUL", "SENSES", "BRAIN", "HAND"]:
        console.print(f"Unknown agent: {agent}")
        return

    # Fetch general status
    autopilot = fetch_status("/api/autopilot/status") or fetch_status("/autopilot/status")
    queues = fetch_status("/api/synapse/queues") or fetch_status("/synapse/queues")

    if RICH_AVAILABLE:
        table = Table(title=f"{agent} Agent Status")
        table.add_column("Property", style="cyan")
        table.add_column("Value")

        if agent == "SOUL":
            table.add_row("Role", "System, Memory & Evolution")
            table.add_row("Autopilot", format_status(autopilot.get("autopilot_enabled") if autopilot else False))
            table.add_row("Paper Trading", format_status(autopilot.get("is_paper_trading") if autopilot else False))
            table.add_row("Lockdown", format_status(autopilot.get("is_locked_down") if autopilot else False))
        elif agent == "SENSES":
            table.add_row("Role", "Surveillance & Signal Detection")
            if queues:
                table.add_row("Opportunities", str(queues.get("opportunities", {}).get("size", 0)))
        elif agent == "BRAIN":
            table.add_row("Role", "Intelligence & Verification")
            if queues:
                table.add_row("Executions", str(queues.get("executions", {}).get("size", 0)))
        elif agent == "HAND":
            table.add_row("Role", "Precision Strike & Budget")
            table.add_row("Status", "Active")

        console.print(table)
    else:
        print(f"\n{agent} Agent")
        print("-" * 30)

        if agent == "SOUL":
            print("Role: System, Memory & Evolution")
            if autopilot:
                print(f"Autopilot: {format_status(autopilot.get('autopilot_enabled'))}")
                print(f"Paper Trading: {format_status(autopilot.get('is_paper_trading'))}")
        elif agent == "SENSES":
            print("Role: Surveillance & Signal Detection")
            if queues:
                print(f"Opportunities: {queues.get('opportunities', {}).get('size', 0)}")
        elif agent == "BRAIN":
            print("Role: Intelligence & Verification")
            if queues:
                print(f"Executions: {queues.get('executions', {}).get('size', 0)}")
        elif agent == "HAND":
            print("Role: Precision Strike & Budget")


def main():
    parser = argparse.ArgumentParser(
        description="Check status of Sentient Alpha agents"
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Show quick summary only",
    )
    parser.add_argument(
        "--agent",
        choices=["SOUL", "SENSES", "BRAIN", "HAND"],
        help="Show status for specific agent",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )
    parser.add_argument(
        "--queues",
        action="store_true",
        help="Include queue sizes",
    )

    args = parser.parse_args()

    console = get_console()

    if args.json:
        show_full_status(console, json_output=True)
    elif args.agent:
        show_agent_status(console, args.agent)
    elif args.quick:
        show_quick_status(console)
    else:
        show_full_status(console)


if __name__ == "__main__":
    main()
