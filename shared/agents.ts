/**
 * Shared Agent Configuration
 * Single source of truth for agent definitions across the application
 */

export interface CoreAgent {
  id: number;
  name: string;
  role: string;
  color: string;
}

/**
 * Core 4 Mega-Agents
 * Centralized agent data used across:
 * - AgentRower component
 * - Store initialization
 * - Workflow visualization
 * - Agent testing interface
 */
export const CORE_AGENTS: readonly CoreAgent[] = [
  {
    id: 1,
    name: 'SOUL',
    role: 'Executive Director',
    color: '#f59e0b',
  },
  {
    id: 2,
    name: 'SENSES',
    role: 'Surveillance',
    color: '#06b6d4',
  },
  {
    id: 3,
    name: 'BRAIN',
    role: 'Intelligence',
    color: '#a855f7',
  },
  {
    id: 4,
    name: 'HAND',
    role: 'Execution',
    color: '#10b981',
  },
] as const;

/**
 * Helper functions for agent lookups
 */
export const getAgent = (id: number): CoreAgent | undefined =>
  CORE_AGENTS.find((agent) => agent.id === id);

export const getAgentColor = (id: number): string => getAgent(id)?.color || '#gray-500';

export const getAgentName = (id: number): string => getAgent(id)?.name || 'UNKNOWN';

export const getAgentRole = (id: number): string => getAgent(id)?.role || 'Unknown';

/**
 * Agent flow type mapping for workflow visualization
 */
export const FLOW_TYPE_MAP: Readonly<
  Record<number, 'authorization' | 'opportunity' | 'decision' | 'execution'>
> = {
  1: 'authorization',
  2: 'opportunity',
  3: 'decision',
  4: 'execution',
} as const;
