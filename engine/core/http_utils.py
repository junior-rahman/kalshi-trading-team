"""
Simplified HTTP utilities for Ghost Engine.
Provides standardized response formatting and retry logic.
"""
import asyncio

from aiohttp import web
from core.logger import get_logger

logger = get_logger("HTTP_UTILS")


# ==============================================================================
# STUB IMPLEMENTATIONS (for backward compatibility after streamlining)
# ==============================================================================

class SimpleRateLimiter:
    """Simplified rate limiter - tracks requests but no complex token bucket."""

    def __init__(self):
        self.requests = 0
        self.last_reset = (
            asyncio.get_event_loop().time()
            if asyncio.get_event_loop().is_running()
            else 0
        )

    def get_status(self) -> dict:
        """Return rate limiter status."""
        return {
            "active": True,
            "requests_tracked": self.requests,
            "note": "Simplified rate limiting after streamlining"
        }

    def record_request(self):
        """Record a request."""
        self.requests += 1


class SimpleCircuitBreaker:
    """Simplified circuit breaker - always closed (pass-through)."""

    def __init__(self):
        self.failures = 0
        self.state = "CLOSED"  # Always closed in simplified version

    def get_status(self) -> dict:
        """Return circuit breaker status."""
        return {
            "state": self.state,
            "failures": self.failures,
            "active": False,
            "note": "Simplified circuit breaker after streamlining"
        }

    def record_success(self):
        """Record a successful request."""
        self.failures = 0

    def record_failure(self):
        """Record a failed request."""
        self.failures += 1


# Global instances for backward compatibility
rate_limiter = SimpleRateLimiter()
kalshi_circuit_breaker = SimpleCircuitBreaker()

# ==============================================================================
# RESPONSE BUILDERS
# ==============================================================================

def json_response(data: dict, status: int = 200) -> web.Response:
    """Create a standardized JSON response."""
    return web.json_response(data, status=status)


def error_response(error: str, message: str, status: int = 500) -> web.Response:
    """Create a standardized error response."""
    return web.json_response(
        {"error": error, "message": message},
        status=status
    )


def unauthorized_response(message: str = "Valid API key required") -> web.Response:
    """Create a standardized unauthorized response."""
    return web.json_response(
        {"error": "Unauthorized", "message": message},
        status=401
    )


def success_response(message: str, **kwargs) -> web.Response:
    """Create a standardized success response."""
    return web.json_response({
        "success": True,
        "message": message,
        **kwargs
    })


def auth_response(
    *,
    is_authenticated: bool,
    mode: str,
    is_production: bool,
    message: str = "",
    user: dict = None
) -> web.Response:
    """Create a standardized authentication response."""
    response = {
        "isAuthenticated": is_authenticated,
        "mode": mode,
        "is_production": is_production,
        "message": message
    }
    if user:
        response["user"] = user
    return web.json_response(response)


# ==============================================================================
# RETRY WITH EXPONENTIAL BACKOFF
# ==============================================================================

async def retry_with_backoff(  # noqa: PLR0913
    func,
    *args,
    max_retries: int = 5,
    initial_delay: float = 2.0,
    max_delay: float = 60.0,
    backoff_multiplier: float = 2.0,
    retryable_exceptions: tuple = (Exception,),
    **kwargs
):
    """
    Retry a function with exponential backoff.

    Args:
        func: Async function to retry
        *args: Arguments to pass to function
        max_retries: Maximum number of retry attempts
        initial_delay: Initial delay between retries (seconds)
        max_delay: Maximum delay between retries (seconds)
        backoff_multiplier: Multiply delay by this each retry
        retryable_exceptions: Tuple of exceptions to retry on
        **kwargs: Keyword arguments to pass to function

    Returns:
        Result of func(*args, **kwargs)

    Raises:
        Exception: Last exception if all retries exhausted
    """
    delay = initial_delay
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            return await func(*args, **kwargs)
        except retryable_exceptions as e:
            last_exception = e

            if attempt >= max_retries:
                raise last_exception from None

            # Simple retry log
            logger.warning(
                "Retry %d/%d failed: %s. Retrying in %.1fs...",
                attempt + 1,
                max_retries + 1,
                e,
                delay
            )

            await asyncio.sleep(delay)
            delay = min(delay * backoff_multiplier, max_delay)

    raise last_exception
