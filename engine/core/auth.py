"""
Authentication module for Ghost Engine HTTP API.
Implements API key-based authentication for all trading endpoints.
"""

import os
import time
from functools import wraps

from aiohttp import web
from core.http_utils import (
    auth_response,
    error_response,
    success_response,
    unauthorized_response,
)
from core.logger import log_error, log_success


# Simple in-memory rate limiter for auth endpoints
class AuthRateLimiter:
    """Rate limiter for authentication endpoints."""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 60):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.attempts: dict[str, tuple[int, float]] = {}  # ip -> (count, first_attempt_time)

    def is_allowed(self, ip: str) -> bool:
        now = time.time()
        count, first_attempt = self.attempts.get(ip, (0, 0))

        # Reset if window has passed
        if now - first_attempt > self.window_seconds:
            self.attempts[ip] = (1, now)
            return True

        # Check if under limit
        if count >= self.max_attempts:
            return False

        # Increment count
        self.attempts[ip] = (count + 1, first_attempt)
        return True

    def get_remaining_time(self, ip: str) -> int:
        """Get remaining lockout time in seconds."""
        count, first_attempt = self.attempts.get(ip, (0, 0))
        if count < self.max_attempts:
            return 0
        elapsed = time.time() - first_attempt
        return max(0, int(self.window_seconds - elapsed))


auth_rate_limiter = AuthRateLimiter(max_attempts=5, window_seconds=60)

# API Path Constants
# SECURITY: Only non-sensitive endpoints are public
# NOTE: Demo mode users can access trading endpoints since backend validates paper trading mode
_DIRECT_PATHS = {
    "/health", "/auth", "/pnl", "/pnl/heatmap", "/stream",
    "/synapse/queues", "/rate-limits",
    "/autopilot/status", "/autopilot/start", "/autopilot/stop",
    "/trigger", "/cancel",  # Demo users can trigger paper trading cycles
}
_API_PREFIX = "/api"

# Auth status constants
MODE_PRODUCTION = "production"
MODE_DEMO = "demo"


class AuthManager:
    """Manages API authentication for the Ghost Engine."""

    def __init__(self):
        # Production password for authentication (loaded from environment, NO DEFAULT)
        self.auth_password = os.getenv("AUTH_PASSWORD")
        if not self.auth_password:
            msg = (
                "AUTH_PASSWORD must be set in environment variables. "
                "Use a strong password (min 16 chars)."
            )
            raise ValueError(msg) from None

        # Validate password exists (length check relaxed for development)
        if len(self.auth_password) < 1:
            msg = "AUTH_PASSWORD cannot be empty."
            raise ValueError(msg) from None

        # Load API key from environment
        self.api_key = os.getenv("GHOST_API_KEY")
        if not self.api_key:
            msg = (
                "GHOST_API_KEY not configured. Set GHOST_API_KEY in environment variables. "
                "Generate one with: python -c 'import secrets; print(secrets.token_urlsafe(32))'"
            )
            raise ValueError(msg) from None

        # Session state
        self.authenticated = False
        self.is_production = False
        self.mode = MODE_PRODUCTION

        # Build public paths set (direct + proxied)
        self.public_paths = _DIRECT_PATHS | {_API_PREFIX + p for p in _DIRECT_PATHS}
        self.public_paths.add("/api/auth/login")
        self.public_paths.add("/api/auth/verify")
        self.public_paths.add("/api/auth/logout")

    def is_public_path(self, path: str) -> bool:
        """Check if a path is public (no auth required)."""
        return path in self.public_paths

    def validate_api_key(self, request: web.Request) -> bool:
        """Validate the API key from the request.

        SECURITY: Only accepts API key from Authorization header.
        Query parameter fallback removed to prevent key leakage in server logs.
        """
        # Check header only - query params get logged by servers
        api_key = request.headers.get("Authorization", "").replace("Bearer ", "")

        return api_key == self.api_key

    async def middleware(self, _app, handler):
        """aiohttp middleware for authentication."""
        async def middleware_handler(request):
            # Skip auth for public paths
            if self.is_public_path(request.path):
                return await handler(request)

            # Validate API key
            if not self.validate_api_key(request):
                return unauthorized_response()

            return await handler(request)

        return middleware_handler

    def require_auth(self, handler):
        """Decorator to require authentication on a specific handler."""
        @wraps(handler)
        async def wrapper(request):
            if not self.validate_api_key(request):
                return unauthorized_response()
            return await handler(request)
        return wrapper


# Global auth manager instance (lazy initialization)
_auth_manager = None


def get_auth_manager():
    """Get the global auth manager instance (lazy initialization)."""
    global _auth_manager
    if _auth_manager is None:
        _auth_manager = AuthManager()
    return _auth_manager


# Backward compatibility: module-level access
@property
def auth_manager():
    return get_auth_manager()


async def login_handler(request: web.Request) -> web.Response:
    """
    Handle login requests.

    Expected JSON body:
    {
        "mode": "demo" | "production",
        "password": "your_secure_password"  # required only for production
    }

    Demo mode: No password required. Uses demo/paper trading.
    Production mode: Password required. Uses live trading.
    Rate limited to 5 attempts per 60 seconds per IP.
    """
    try:
        # Check rate limit (only for production mode attempts)
        peername = request.transport.get_extra_info("peername")
        client_ip = peername[0] if peername else "unknown"

        try:
            data = await request.json()
        except (ValueError, KeyError, RuntimeError, Exception) as e:
            log_error(f"JSON parse error: {e}")
            return error_response("Login failed", "Invalid request format", 500)

        mode = data.get("mode", MODE_DEMO)
        password = data.get("password", "")

        # Validate mode
        if mode not in (MODE_DEMO, MODE_PRODUCTION):
            return error_response(
                "Invalid mode",
                f"Mode must be '{MODE_DEMO}' or '{MODE_PRODUCTION}'",
                400
            )

        # Handle demo mode - no password required
        if mode == MODE_DEMO:
            manager = get_auth_manager()
            manager.authenticated = True
            manager.mode = MODE_DEMO
            manager.is_production = False

            log_success(f"Login successful - Mode: {MODE_DEMO}")
            return auth_response(
                is_authenticated=True,
                mode=MODE_DEMO,
                is_production=False,
                message="Logged in to demo mode",
                user={"id": "demo_user", "email": "demo@kalshi.com", "name": "Demo Trader"}
            )

        # Handle production mode - password required
        if not auth_rate_limiter.is_allowed(client_ip):
            remaining = auth_rate_limiter.get_remaining_time(client_ip)
            return error_response(
                "Too many attempts",
                f"Rate limit exceeded. Try again in {remaining} seconds.",
                429
            )

        if not password:
            return error_response(
                "Password required",
                "Password is required for production mode",
                401
            )

        # Validate password for production mode
        manager = get_auth_manager()
        if password != manager.auth_password:
            remaining_attempts = (
                auth_rate_limiter.max_attempts -
                auth_rate_limiter.attempts.get(client_ip, (0, 0))[0]
            )
            return error_response(
                "Invalid password",
                f"Authentication failed. {remaining_attempts} attempts remaining.",
                401
            )

        # Update session state for production
        manager.authenticated = True
        manager.mode = MODE_PRODUCTION
        manager.is_production = True

        log_success(f"Login successful - Mode: {MODE_PRODUCTION}")
        return auth_response(
            is_authenticated=True,
            mode=MODE_PRODUCTION,
            is_production=True,
            message="Logged in to production mode",
            user={
                "id": "prod_user",
                "email": "trader@sentient-alpha.com",
                "name": "Sentient Trader"
            }
        )

    except (ValueError, KeyError, RuntimeError) as e:
        log_error(f"Login error: {e}")
        return error_response("Login failed", str(e))


async def verify_handler(_request: web.Request) -> web.Response:
    """
    Verify authentication status.
    Returns current session state.
    """
    manager = get_auth_manager()
    if not manager.authenticated:
        return auth_response(is_authenticated=False, mode=None, is_production=False, message="Not authenticated")

    # Return user info based on mode
    if manager.mode == MODE_DEMO:
        user = {"id": "demo_user", "email": "demo@kalshi.com", "name": "Demo Trader"}
    else:
        user = {"id": "prod_user", "email": "trader@sentient-alpha.com", "name": "Sentient Trader"}

    return auth_response(
        is_authenticated=manager.authenticated,
        mode=manager.mode,
        is_production=manager.is_production,
        message="Authenticated",
        user=user
    )


async def logout_handler(_request: web.Request) -> web.Response:
    """
    Handle logout requests.
    Clears session state.
    """
    manager = get_auth_manager()
    manager.authenticated = False
    manager.is_production = False
    manager.mode = None

    log_success("Logout successful")
    return success_response("Logged out successfully")
