/**
 * Auth Service - Handles all authentication-related API calls
 * Separates API logic from state management
 */

import { apiClient } from './apiClient';
import { AuthMode } from '../components/Login';

const ENGINE_URL = '/api';

export interface AuthResponse {
  isAuthenticated: boolean;
  mode?: AuthMode;
  error?: string;
  user?: {
    id: string;
    email: string;
    name: string;
  };
}

/**
 * Login with the specified mode and optional password
 * All validation is performed server-side for security
 */
export const login = async (mode: AuthMode, password?: string): Promise<AuthResponse> => {
  const response = await apiClient.post<AuthResponse>(
    `${ENGINE_URL}/auth/login`,
    {
      mode,
      password: password || '',
    },
    { timeout: 30000 } // 30s timeout for auth
  );

  if (!response.isAuthenticated) {
    throw new Error(response.error || 'Authentication failed');
  }

  return response;
};

/**
 * Verify current authentication status with the server
 */
export const verifyAuth = async (): Promise<AuthResponse> => {
  return apiClient.get<AuthResponse>(`${ENGINE_URL}/auth/verify`, {
    timeout: 15000,
    retries: 2, // Fewer retries for auth verification
  });
};

/**
 * Logout the current user
 */
export const logout = async (): Promise<void> => {
  try {
    await apiClient.post(`${ENGINE_URL}/auth/logout`, {}, { timeout: 10000, retries: 1 });
  } catch (e) {
    // Silent fail - we'll clear local state regardless
    console.warn('[AuthService] Logout API call failed:', e);
  }
};

/**
 * Get user profile (if available)
 */
export const getProfile = async (): Promise<AuthResponse['user']> => {
  const response = await apiClient.get<AuthResponse>(`${ENGINE_URL}/auth/profile`, {
    timeout: 10000,
  });
  return response.user;
};

export default {
  login,
  verifyAuth,
  logout,
  getProfile,
};
