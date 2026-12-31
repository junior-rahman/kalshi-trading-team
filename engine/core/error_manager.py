"""
Simplified Error Management System for Ghost Engine

Centralized error tracking and logging.
"""
import traceback
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from core.error_codes import ErrorDomain, ErrorSeverity
from core.logger import get_logger


@dataclass
class ErrorRecord:
    """A record of an error that occurred"""
    code: str
    message: str
    severity: ErrorSeverity
    domain: ErrorDomain
    agent_name: str
    timestamp: datetime = field(default_factory=datetime.now)
    context: dict = field(default_factory=dict)
    stack_trace: str | None = None
    retry_count: int = 0


class ErrorManager:
    """
    Simplified Centralized Error Management
    """

    def __init__(
        self,
        shutdown_callback: Callable[[str], Any] | None = None,
    ):
        """
        Initialize ErrorManager

        Args:
            shutdown_callback: Callback to invoke when engine needs to shutdown
        """
        self.shutdown_callback = shutdown_callback

        # Error tracking
        self._errors: list[ErrorRecord] = []
        self._error_counts: defaultdict[tuple[str, str], int] = defaultdict(int)
        self._is_shutting_down = False

        # Logger
        self._logger = get_logger("ERROR_MANAGER")

    async def register_error(  # noqa: PLR0913
        self,
        code: str,
        message: str,
        severity: ErrorSeverity,
        domain: ErrorDomain,
        agent_name: str,
        context: dict | None = None,
        exception: Exception | None = None,
        stack_trace: str | None = None,
    ) -> ErrorRecord:
        """
        Register an error with the central error manager
        """
        if self._is_shutting_down:
            return ErrorRecord(
                code=code,
                message=message,
                severity=severity,
                domain=domain,
                agent_name=agent_name,
            )

        # Generate stack trace from exception if not provided
        if exception and not stack_trace:
            stack_trace = "".join(traceback.format_exception(
                type(exception), exception, exception.__traceback__
            ))

        # Create error record
        error_record = ErrorRecord(
            code=code,
            message=message,
            severity=severity,
            domain=domain,
            agent_name=agent_name,
            context=context or {},
            stack_trace=stack_trace,
        )

        # Store error
        self._errors.append(error_record)
        self._error_counts[(agent_name, code)] += 1

        # Log error via proper logger
        log_message = f"[{severity.name}] [{agent_name}] {code}: {message}"
        if severity == ErrorSeverity.CRITICAL:
            self._logger.critical(log_message)
        elif severity == ErrorSeverity.HIGH:
            self._logger.error(log_message)
        elif severity == ErrorSeverity.MEDIUM:
            self._logger.warning(log_message)
        else:
            self._logger.info(log_message)

        # Log stack trace if critical or high
        if severity in (ErrorSeverity.CRITICAL, ErrorSeverity.HIGH) and stack_trace:
            self._logger.error("Stack trace:\n%s", stack_trace)

        # Handle critical errors
        if severity == ErrorSeverity.CRITICAL:
            await self.handle_critical(error_record)

        return error_record

    async def handle_critical(self, error: ErrorRecord) -> None:
        """Handle a critical error by shutting down engine"""
        self._is_shutting_down = True

        # Invoke shutdown callback if provided
        if self.shutdown_callback:
            try:
                await self.shutdown_callback(str(error.message))
            except (OSError, RuntimeError):
                self._logger.exception("Error during shutdown callback")

    async def shutdown_engine(self, reason: str) -> None:
        """Shutdown engine gracefully"""
        if self._is_shutting_down:
            return

        self._is_shutting_down = True
        self._logger.critical("[SHUTDOWN] %s", reason)

        # Invoke shutdown callback if provided
        if self.shutdown_callback:
            try:
                await self.shutdown_callback(reason)
            except (OSError, RuntimeError):
                self._logger.exception("Error during shutdown callback")

    def get_error_stats(self) -> dict[str, Any]:
        """Get error statistics"""
        by_severity = defaultdict(int)
        by_agent = defaultdict(int)
        by_code = defaultdict(int)

        for error in self._errors:
            by_severity[error.severity.name] += 1
            by_agent[error.agent_name] += 1
            by_code[error.code] += 1

        total_errors = len(self._errors)

        return {
            "total_errors": total_errors,
            "by_severity": dict(by_severity),
            "by_agent": dict(by_agent),
            "by_code": dict(by_code),
        }

    def get_recent_errors(
        self, limit: int = 10, severity: ErrorSeverity | None = None
    ) -> list[ErrorRecord]:
        """Get recent errors"""
        errors = self._errors.copy()

        # Filter by severity if specified
        if severity:
            errors = [e for e in errors if e.severity == severity]

        # Sort by timestamp (most recent first) and limit
        errors.sort(key=lambda e: e.timestamp, reverse=True)
        return errors[:limit]

    def clear_history(self) -> None:
        """Clear error history"""
        self._errors.clear()
        self._error_counts.clear()

    @property
    def is_shutting_down(self) -> bool:
        """Check if engine is shutting down"""
        return self._is_shutting_down


# Global error manager instance
_global_error_manager: ErrorManager | None = None


def get_error_manager() -> ErrorManager:
    """Get global error manager instance"""
    global _global_error_manager
    if _global_error_manager is None:
        _global_error_manager = ErrorManager()
    return _global_error_manager


def set_error_manager(error_manager: ErrorManager) -> None:
    """Set global error manager instance"""
    global _global_error_manager
    _global_error_manager = error_manager
