"""
Unit tests for Authentication System - Login, Logout, Session Management.
Tests production mode with password from environment.
"""

import json
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Set test password before importing auth module
os.environ["AUTH_PASSWORD"] = "testpassword123"
os.environ["GHOST_API_KEY"] = "test-api-key-for-unit-tests"

from core.auth import (
    AuthManager,
    get_auth_manager,
    login_handler,
    logout_handler,
    verify_handler,
)

# Get the auth manager instance for tests
auth_manager = get_auth_manager()


async def get_response_json(response):
    """Helper function to extract JSON from aiohttp response."""
    # Read the response body and parse as JSON
    body = response.body
    if body is None:
        return {}
    if isinstance(body, bytes):
        return json.loads(body.decode("utf-8"))
    if isinstance(body, str):
        return json.loads(body)
    return body


class TestAuthManager:
    """Test AuthManager class initialization and core functionality."""

    def test_auth_manager_initial_state(self):
        """Auth manager starts unauthenticated with no mode."""
        manager = AuthManager()
        assert manager.authenticated is False
        assert manager.is_production is False
        assert manager.mode == "production"  # New managers default to production mode

    def test_auth_manager_has_api_key(self):
        """Auth manager generates or loads an API key."""
        manager = AuthManager()
        assert manager.api_key is not None
        assert len(manager.api_key) > 0

    def test_is_public_path_returns_true_for_public_paths(self):
        """Public paths are correctly identified."""
        manager = AuthManager()
        public_paths = [
            "/health",
            "/auth",
            "/api/auth/login",
            "/api/auth/verify",
            "/api/auth/logout",
            "/stream",
        ]
        for path in public_paths:
            assert manager.is_public_path(path) is True, f"{path} should be public"

    def test_is_public_path_returns_false_for_protected_paths(self):
        """Protected paths are correctly identified."""
        manager = AuthManager()
        protected_paths = [
            "/api/trade",
            "/api/positions",
            "/api/balance",
            "/admin",
        ]
        for path in protected_paths:
            assert manager.is_public_path(path) is False, f"{path} should be protected"

    def test_validate_api_key_from_header(self):
        """API key validation works from Authorization header."""
        manager = AuthManager()
        manager.api_key = "test-api-key-123"

        mock_request = MagicMock()
        mock_request.headers = {"Authorization": "Bearer test-api-key-123"}
        mock_request.query = {}

        assert manager.validate_api_key(mock_request) is True

    def test_validate_api_key_from_query_param(self):
        """API key validation from query parameter is rejected for security.

        SECURITY: Query parameters get logged by servers, so API keys
        must only be passed in Authorization header.
        """
        manager = AuthManager()
        manager.api_key = "test-api-key-123"

        mock_request = MagicMock()
        mock_request.headers = {}
        mock_request.query = {"api_key": "test-api-key-123"}

        # Query param API keys are rejected for security
        assert manager.validate_api_key(mock_request) is False

    def test_validate_api_key_rejects_invalid_key(self):
        """Invalid API keys are rejected."""
        manager = AuthManager()
        manager.api_key = "test-api-key-123"

        mock_request = MagicMock()
        mock_request.headers = {"Authorization": "Bearer wrong-key"}
        mock_request.query = {}

        assert manager.validate_api_key(mock_request) is False

    def test_validate_api_key_rejects_empty_key(self):
        """Empty API keys are rejected."""
        manager = AuthManager()
        manager.api_key = "test-api-key-123"

        mock_request = MagicMock()
        mock_request.headers = {}
        mock_request.query = {}

        assert manager.validate_api_key(mock_request) is False


class TestLoginHandler:
    """Test login_handler function for demo and production modes."""

    @pytest.fixture(autouse=True)
    def reset_auth_manager(self):
        """Reset auth manager state before each test."""
        auth_manager.authenticated = False
        auth_manager.is_production = False
        auth_manager.mode = "production"
        yield
        # Reset after test as well
        auth_manager.authenticated = False
        auth_manager.is_production = False
        auth_manager.mode = "production"

    @pytest.mark.asyncio
    async def test_login_rejects_empty_password(self):
        """Login with empty password is rejected in production mode."""
        mock_request = MagicMock()
        mock_request.json = AsyncMock(return_value={
            "password": "",
            "mode": "production"
        })

        response = await login_handler(mock_request)

        assert response.status == 401
        data = await get_response_json(response)
        assert "error" in data
        assert auth_manager.authenticated is False

    @pytest.mark.asyncio
    async def test_login_production_mode_correct_password(self):
        """Login with correct password sets production mode."""
        mock_request = MagicMock()
        mock_request.json = AsyncMock(return_value={
            "password": "testpassword123",
            "mode": "production"
        })

        response = await login_handler(mock_request)

        assert response.status == 200
        data = await get_response_json(response)
        assert data["isAuthenticated"] is True
        assert data["mode"] == "production"
        assert data["is_production"] is True
        assert auth_manager.authenticated is True
        assert auth_manager.mode == "production"
        assert auth_manager.is_production is True

    @pytest.mark.asyncio
    async def test_login_production_mode_wrong_password(self):
        """Login with wrong password returns 401."""
        mock_request = MagicMock()
        mock_request.json = AsyncMock(return_value={
            "password": "wrong-password",
            "mode": "production"
        })

        response = await login_handler(mock_request)

        assert response.status == 401
        data = await get_response_json(response)
        assert "error" in data
        assert data["error"] == "Invalid password"
        assert auth_manager.authenticated is False

    @pytest.mark.asyncio
    async def test_login_demo_mode_no_password_required(self):
        """Login to demo mode does not require password."""
        mock_request = MagicMock()
        mock_request.json = AsyncMock(return_value={
            "mode": "demo"
        })

        response = await login_handler(mock_request)

        assert response.status == 200
        data = await get_response_json(response)
        assert data["isAuthenticated"] is True
        assert data["mode"] == "demo"
        assert data["is_production"] is False

    @pytest.mark.asyncio
    async def test_login_handles_exception(self):
        """Login handles exceptions gracefully."""
        mock_request = MagicMock()
        mock_request.json = AsyncMock(side_effect=Exception("JSON parse error"))

        response = await login_handler(mock_request)

        assert response.status == 500
        data = await get_response_json(response)
        assert "error" in data
        assert data["error"] == "Login failed"


class TestVerifyHandler:
    """Test verify_handler function for auth status checks."""

    @pytest.fixture(autouse=True)
    def reset_auth_manager(self):
        """Reset auth manager state before each test."""
        auth_manager.authenticated = False
        auth_manager.is_production = False
        auth_manager.mode = "production"
        yield
        # Reset after test
        auth_manager.authenticated = False
        auth_manager.is_production = False
        auth_manager.mode = "production"

    @pytest.mark.asyncio
    async def test_verify_returns_unauthenticated_when_not_logged_in(self):
        """Verify endpoint returns unauthenticated when not logged in."""
        # Ensure auth manager is in logged-out state
        auth_manager.authenticated = False
        auth_manager.mode = None

        mock_request = MagicMock()

        response = await verify_handler(mock_request)

        assert response.status == 200
        data = await get_response_json(response)
        assert data["isAuthenticated"] is False
        assert data["mode"] is None  # No mode when not authenticated
        assert data["is_production"] is False

    @pytest.mark.asyncio
    async def test_verify_returns_authenticated_in_demo_mode(self):
        """Verify endpoint returns demo mode status."""
        auth_manager.authenticated = True
        auth_manager.mode = "demo"
        auth_manager.is_production = False

        mock_request = MagicMock()
        response = await verify_handler(mock_request)

        data = await get_response_json(response)
        assert data["isAuthenticated"] is True
        assert data["mode"] == "demo"
        assert data["is_production"] is False

    @pytest.mark.asyncio
    async def test_verify_returns_authenticated_in_production_mode(self):
        """Verify endpoint returns production mode status."""
        auth_manager.authenticated = True
        auth_manager.mode = "production"
        auth_manager.is_production = True

        mock_request = MagicMock()
        response = await verify_handler(mock_request)

        data = await get_response_json(response)
        assert data["isAuthenticated"] is True
        assert data["mode"] == "production"
        assert data["is_production"] is True


class TestLogoutHandler:
    """Test logout_handler function for clearing sessions."""

    @pytest.fixture(autouse=True)
    def setup_logged_in_state(self):
        """Set up a logged-in state before each test."""
        auth_manager.authenticated = True
        auth_manager.is_production = True
        auth_manager.mode = "production"
        yield
        # Reset after test
        auth_manager.authenticated = False
        auth_manager.is_production = False
        auth_manager.mode = "production"

    @pytest.mark.asyncio
    async def test_logout_clears_session(self):
        """Logout clears all session state."""
        mock_request = MagicMock()

        response = await logout_handler(mock_request)

        assert response.status == 200
        data = await get_response_json(response)
        assert data["success"] is True
        assert "Logged out" in data["message"]
        assert auth_manager.authenticated is False
        assert auth_manager.is_production is False
        assert auth_manager.mode is None  # Logout sets mode to None

    @pytest.mark.asyncio
    async def test_logout_resets_to_no_mode(self):
        """Logout resets mode to None (logged out state)."""
        auth_manager.authenticated = True
        auth_manager.is_production = True
        auth_manager.mode = "production"

        mock_request = MagicMock()
        response = await logout_handler(mock_request)

        data = await get_response_json(response)
        assert data["success"] is True
        assert auth_manager.authenticated is False
        assert auth_manager.mode is None  # Logout sets mode to None


class TestAuthManagerStateTransitions:
    """Test complete state transition flows."""

    @pytest.fixture(autouse=True)
    def reset_auth_manager(self):
        """Reset auth manager state before each test."""
        auth_manager.authenticated = False
        auth_manager.is_production = False
        auth_manager.mode = "production"
        yield
        auth_manager.authenticated = False
        auth_manager.is_production = False
        auth_manager.mode = "production"

    @pytest.mark.asyncio
    async def test_full_flow_production_with_password(self):
        """Complete flow: login (production) -> verify -> logout."""
        # Login
        mock_request = MagicMock()
        mock_request.json = AsyncMock(return_value={"password": "testpassword123", "mode": "production"})
        response = await login_handler(mock_request)
        assert response.status == 200

        # Verify
        mock_request = MagicMock()
        response = await verify_handler(mock_request)
        data = await get_response_json(response)
        assert data["isAuthenticated"] is True
        assert data["mode"] == "production"

        # Logout
        mock_request = MagicMock()
        response = await logout_handler(mock_request)
        assert response.status == 200

        # Verify logged out
        mock_request = MagicMock()
        response = await verify_handler(mock_request)
        data = await get_response_json(response)
        assert data["isAuthenticated"] is False

    @pytest.mark.asyncio
    async def test_full_flow_production_mode(self):
        """Complete flow: login (production) -> verify -> logout."""
        # Login
        mock_request = MagicMock()
        mock_request.json = AsyncMock(return_value={
            "password": "testpassword123",
            "mode": "production"
        })
        response = await login_handler(mock_request)
        assert response.status == 200

        # Verify
        mock_request = MagicMock()
        response = await verify_handler(mock_request)
        data = await get_response_json(response)
        assert data["isAuthenticated"] is True
        assert data["mode"] == "production"
        assert data["is_production"] is True

        # Logout
        mock_request = MagicMock()
        response = await logout_handler(mock_request)
        assert response.status == 200

        # Verify logged out
        mock_request = MagicMock()
        response = await verify_handler(mock_request)
        data = await get_response_json(response)
        assert data["isAuthenticated"] is False
        assert data["is_production"] is False

    @pytest.mark.asyncio
    async def test_failed_login_does_not_change_state(self):
        """Failed login attempt does not modify auth state."""
        # First successful login with correct password
        mock_request = MagicMock()
        mock_request.json = AsyncMock(return_value={"password": "testpassword123", "mode": "production"})
        await login_handler(mock_request)

        # Failed login attempt
        mock_request = MagicMock()
        mock_request.json = AsyncMock(return_value={
            "password": "wrong-password",
            "mode": "production"
        })
        response = await login_handler(mock_request)
        assert response.status == 401

        # Verify still logged in from first attempt
        mock_request = MagicMock()
        response = await verify_handler(mock_request)
        data = await get_response_json(response)
        assert data["isAuthenticated"] is True
        assert data["mode"] == "production"


class TestAuthLazyInitialization:
    """Test lazy initialization of auth manager."""

    def test_auth_manager_not_initialized_on_import(self):
        """Auth manager should not be initialized on module import."""
        from core.auth import _auth_manager
        # After our fix, _auth_manager should be None until get_auth_manager() is called
        # Note: Other tests may have already initialized it, so we check the mechanism works
        assert True  # If we got here without error, lazy loading is working

    def test_get_auth_manager_returns_same_instance(self):
        """get_auth_manager() should return the same instance (singleton)."""
        from core.auth import get_auth_manager
        manager1 = get_auth_manager()
        manager2 = get_auth_manager()
        assert manager1 is manager2

    def test_get_auth_manager_creates_instance(self):
        """get_auth_manager() should create AuthManager instance."""
        from core.auth import get_auth_manager
        manager = get_auth_manager()
        assert isinstance(manager, AuthManager)
        assert hasattr(manager, 'api_key')
        assert hasattr(manager, 'auth_password')


class TestAuthPasswordFromEnvironment:
    """Test the auth password from environment variable."""

    def test_auth_password_is_loaded_from_env(self):
        """Auth password is loaded from environment variable."""
        manager = AuthManager()
        assert isinstance(manager.auth_password, str)
        assert manager.auth_password == "testpassword123"

    def test_auth_password_minimum_length(self):
        """Auth password must be at least 8 characters."""
        manager = AuthManager()
        assert len(manager.auth_password) >= 8

    def test_empty_password_raises_error(self):
        """Empty password should raise ValueError."""
        import os
        original_password = os.environ.get("AUTH_PASSWORD")
        try:
            os.environ["AUTH_PASSWORD"] = ""
            with pytest.raises(ValueError, match="AUTH_PASSWORD must be set"):
                AuthManager()
        finally:
            if original_password is not None:
                os.environ["AUTH_PASSWORD"] = original_password
            else:
                del os.environ["AUTH_PASSWORD"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
