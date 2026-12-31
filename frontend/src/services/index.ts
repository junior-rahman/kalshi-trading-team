/**
 * Services Index
 * Central export for all API services
 */

export { apiClient, createCancellableRequest } from './apiClient';
export { login, verifyAuth, logout, getProfile, type AuthResponse } from './authService';

export {
  triggerCycle,
  cancelCycle,
  getAutopilotStatus,
  startAutopilot,
  stopAutopilot,
  activateKillSwitch,
  deactivateKillSwitch,
  getPnLHistory,
  getHealth,
  type AutopilotStatus,
  type TriggerResponse,
  type PnLHistoryResponse,
} from './orchestratorService';
