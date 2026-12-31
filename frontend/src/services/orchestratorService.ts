/**
 * Orchestrator Service - Handles all orchestrator-related API calls
 * Manages trading cycles, autopilot, and kill switch operations
 */

import { apiClient } from './apiClient';

const ENGINE_URL = '/api';

export interface AutopilotStatus {
  autopilot_enabled: boolean;
  is_locked_down: boolean;
  cycle_count: number;
  is_processing: boolean;
}

export interface TriggerResponse {
  success: boolean;
  cycleId?: string;
  error?: string;
}

export interface PnLHistoryResponse {
  history: Array<{
    timestamp: string;
    balance: number;
    pnl: number;
  }>;
  current_balance: number;
  start_principal: number;
}

/**
 * Trigger a manual trading cycle
 */
export const triggerCycle = async (isPaperTrading: boolean): Promise<TriggerResponse> => {
  return apiClient.post<TriggerResponse>(
    `${ENGINE_URL}/trigger`,
    { isPaperTrading },
    { timeout: 30000 } // Longer timeout for cycle trigger
  );
};

/**
 * Cancel the current running cycle
 */
export const cancelCycle = async (): Promise<void> => {
  await apiClient.post(`${ENGINE_URL}/cancel`, {}, { timeout: 10000 });
};

/**
 * Get current autopilot status
 */
export const getAutopilotStatus = async (): Promise<AutopilotStatus> => {
  return apiClient.get<AutopilotStatus>(`${ENGINE_URL}/autopilot/status`, {
    timeout: 10000,
    retries: 2,
  });
};

/**
 * Start autopilot mode
 */
export const startAutopilot = async (isPaperTrading: boolean): Promise<void> => {
  await apiClient.post(`${ENGINE_URL}/autopilot/start`, { isPaperTrading }, { timeout: 15000 });
};

/**
 * Stop autopilot mode
 */
export const stopAutopilot = async (): Promise<void> => {
  await apiClient.post(`${ENGINE_URL}/autopilot/stop`, {}, { timeout: 10000, retries: 1 });
};

/**
 * Activate the emergency kill switch
 */
export const activateKillSwitch = async (): Promise<void> => {
  await apiClient.post(`${ENGINE_URL}/kill-switch`, {}, { timeout: 10000, retries: 1 });
};

/**
 * Deactivate the kill switch
 */
export const deactivateKillSwitch = async (): Promise<void> => {
  await apiClient.post(`${ENGINE_URL}/kill-switch/deactivate`, {}, { timeout: 10000 });
};

/**
 * Get PnL history
 */
export const getPnLHistory = async (): Promise<PnLHistoryResponse> => {
  return apiClient.get<PnLHistoryResponse>(`${ENGINE_URL}/pnl`, {
    timeout: 10000,
    retries: 2,
  });
};

/**
 * Get system health status
 */
export const getHealth = async (): Promise<{
  status: string;
  agents: Record<string, string>;
  timestamp: string;
}> => {
  return apiClient.get(`${ENGINE_URL}/health`, { timeout: 10000 });
};

export default {
  triggerCycle,
  cancelCycle,
  getAutopilotStatus,
  startAutopilot,
  stopAutopilot,
  activateKillSwitch,
  deactivateKillSwitch,
  getPnLHistory,
  getHealth,
};
