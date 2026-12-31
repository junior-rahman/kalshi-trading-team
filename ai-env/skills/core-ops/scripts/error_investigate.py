#!/usr/bin/env python3
"""
Error investigation script for Sentient Alpha trading engine.
Investigates errors by code, domain, severity, or agent.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional


# Error code definitions (mirroring engine/core/error_codes.py)
ERROR_CODES = {
    # Network Errors
    "NETWORK_TIMEOUT": ("API request timeout", "Check network connection", "NETWORK", 4),
    "NETWORK_RATE_LIMIT": ("API rate limit exceeded", "Wait before retrying", "NETWORK", 3),
    "NETWORK_CONNECTION_FAILED": ("Failed to connect to API", "Verify API credentials", "NETWORK", 4),
    "NETWORK_SERVER_ERROR": ("API server error", "Try again later", "NETWORK", 3),
    # Trading Errors
    "TRADE_INSUFFICIENT_FUNDS": ("Insufficient vault balance", "Wait for order settlements", "TRADING", 4),
    "TRADE_KILL_SWITCH": ("Kill switch activated", "Manual intervention required", "TRADING", 5),
    "TRADE_INVALID_TICKER": ("Invalid market ticker", "Verify ticker symbol", "TRADING", 3),
    "TRADE_ORDER_FAILED": ("Order placement failed", "Check order parameters", "TRADING", 4),
    "TRADE_HARD_FLOOR": ("Balance below hard floor", "Emergency lockdown active", "TRADING", 5),
    # Intelligence Errors
    "INTELLIGENCE_AI_UNAVAILABLE": ("AI service unavailable", "Check API key configuration", "INTELLIGENCE", 4),
    "INTELLIGENCE_DEBATE_FAILED": ("AI debate failed", "System will veto trade", "INTELLIGENCE", 3),
    "INTELLIGENCE_PARSE_ERROR": ("Failed to parse AI response", "Response format invalid", "INTELLIGENCE", 3),
    "INTELLIGENCE_TIMEOUT": ("AI request timeout", "Service may be overloaded", "INTELLIGENCE", 3),
    # Data Errors
    "DATA_QUEUE_EMPTY": ("No data in queue", "Waiting for new opportunities", "DATA", 2),
    "DATA_VALIDATION_FAILED": ("Data validation failed", "Check data format", "DATA", 3),
    "DATA_PUSH_FAILED": ("Failed to queue data", "Queue may be full", "DATA", 3),
    # Auth Errors
    "AUTH_INVALID_KEY": ("Invalid API credentials", "Check .env configuration", "AUTH", 5),
    "AUTH_MISSING_KEY": ("API key not configured", "Set GEMINI_API_KEY in .env", "AUTH", 4),
    # Config Errors
    "CONFIG_MISSING_ENV": ("Environment variable missing", "Check .env file", "CONFIG", 4),
    "CONFIG_INVALID_VALUE": ("Invalid configuration value", "Check config file", "CONFIG", 3),
    # System Errors
    "SYSTEM_INIT_FAILED": ("System initialization failed", "Check agent dependencies", "SYSTEM", 5),
    "SYSTEM_EVENT_BUS_FAILED": ("Event bus error", "Check agent subscriptions", "SYSTEM", 4),
}

SEVERITY_NAMES = {5: "CRITICAL", 4: "HIGH", 3: "MEDIUM", 2: "LOW", 1: "INFO"}

COLORS = {
    "CRITICAL": "\033[91m",  # Red
    "HIGH": "\033[93m",      # Yellow
    "MEDIUM": "\033[38;5;208m",  # Orange
    "LOW": "\033[94m",       # Blue
    "INFO": "\033[90m",      # Gray
    "RESET": "\033[0m",
    "BOLD": "\033[1m",
}


def colorize(text: str, severity: str) -> str:
    """Add color to text based on severity."""
    color = COLORS.get(severity, COLORS["RESET"])
    return f"{color}{text}{COLORS['RESET']}"


def investigate_error_code(code: str) -> None:
    """Investigate a specific error code."""
    code = code.upper()

    if code not in ERROR_CODES:
        print(f"Unknown error code: {code}")
        print("\nKnown error codes:")
        for known_code in sorted(ERROR_CODES.keys()):
            print(f"  - {known_code}")
        return

    message, hint, domain, severity = ERROR_CODES[code]
    severity_name = SEVERITY_NAMES.get(severity, "UNKNOWN")

    print(f"\n{COLORS['BOLD']}Error Investigation Report{COLORS['RESET']}")
    print("=" * 50)
    print(f"Code:      {colorize(code, severity_name)}")
    print(f"Severity:  {colorize(severity_name, severity_name)}")
    print(f"Domain:    {domain}")
    print(f"Message:   {message}")
    print(f"Hint:      {hint}")
    print("=" * 50)

    # Provide additional context based on domain
    print(f"\n{COLORS['BOLD']}Investigation Steps:{COLORS['RESET']}")

    if domain == "NETWORK":
        print("1. Check network connectivity: ping google.com")
        print("2. Verify API status page")
        print("3. Check API credentials in .env")
        print("4. Review rate limit headers in responses")
    elif domain == "TRADING":
        print("1. Check vault balance in dashboard")
        print("2. Review kill switch status")
        print("3. Verify ticker symbol validity")
        print("4. Check order parameters (size, price)")
    elif domain == "INTELLIGENCE":
        print("1. Verify GEMINI_API_KEY in .env")
        print("2. Check AI service status")
        print("3. Review prompt formatting")
        print("4. Check response parsing logic")
    elif domain == "DATA":
        print("1. Check queue sizes in Synapse")
        print("2. Verify data format/schema")
        print("3. Check database connectivity")
        print("4. Review validation rules")
    elif domain == "AUTH":
        print("1. Verify API keys in .env")
        print("2. Check key expiration dates")
        print("3. Review authentication flow")
        print("4. Check credential file permissions")
    elif domain == "CONFIG":
        print("1. Check .env file exists and is readable")
        print("2. Verify all required variables are set")
        print("3. Review config.py for valid values")
        print("4. Check environment variable types")
    elif domain == "SYSTEM":
        print("1. Check agent dependencies are running")
        print("2. Review event bus subscriptions")
        print("3. Check system resources (CPU, memory)")
        print("4. Review initialization logs")


def show_recent_errors(
    severity_filter: Optional[str] = None,
    domain_filter: Optional[str] = None,
    agent_filter: Optional[str] = None,
) -> None:
    """Show recent errors with optional filtering."""
    print(f"\n{COLORS['BOLD']}Recent Errors{COLORS['RESET']}")
    print("=" * 70)

    # Filter error codes
    filtered = ERROR_CODES.items()

    if severity_filter:
        severity_filter = severity_filter.upper()
        filtered = [
            (code, data) for code, data in filtered
            if SEVERITY_NAMES.get(data[3], "") == severity_filter
        ]

    if domain_filter:
        domain_filter = domain_filter.upper()
        filtered = [
            (code, data) for code, data in filtered
            if data[2] == domain_filter
        ]

    if not filtered:
        print("No errors found matching the criteria.")
        return

    # Sort by severity (highest first)
    filtered = sorted(filtered, key=lambda x: x[1][3], reverse=True)

    # Print header
    print(f"{'Code':<30} {'Severity':<10} {'Domain':<15} {'Message'}")
    print("-" * 70)

    # Print errors
    for code, data in filtered:
        message, hint, domain, severity = data
        severity_name = SEVERITY_NAMES.get(severity, "UNKNOWN")
        print(
            f"{code:<30} "
            f"{colorize(severity_name, severity_name):<10} "
            f"{domain:<15} "
            f"{message[:30]}..."
        )

    print("=" * 70)
    print(f"\nTotal errors: {len(filtered)}")

    if agent_filter:
        print(f"\nNote: Agent filter '{agent_filter}' requires runtime error logs.")
        print("Use the dashboard or check logs/sentient_alpha.log for agent-specific errors.")


def main():
    parser = argparse.ArgumentParser(
        description="Investigate errors in the Sentient Alpha trading engine"
    )
    parser.add_argument(
        "error_code",
        nargs="?",
        help="Error code to investigate (e.g., NETWORK_TIMEOUT, TRADE_KILL_SWITCH)",
    )
    parser.add_argument(
        "--recent",
        action="store_true",
        help="Show recent errors",
    )
    parser.add_argument(
        "--severity",
        choices=["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"],
        help="Filter by severity level",
    )
    parser.add_argument(
        "--domain",
        choices=["NETWORK", "TRADING", "INTELLIGENCE", "DATA", "AUTH", "CONFIG", "SYSTEM"],
        help="Filter by error domain",
    )
    parser.add_argument(
        "--agent",
        choices=["SOUL", "SENSES", "BRAIN", "HAND"],
        help="Filter by agent (requires runtime logs)",
    )

    args = parser.parse_args()

    if args.error_code:
        investigate_error_code(args.error_code)
    elif args.recent or args.severity or args.domain or args.agent:
        show_recent_errors(args.severity, args.domain, args.agent)
    else:
        # Default: show recent errors
        show_recent_errors()


if __name__ == "__main__":
    main()
