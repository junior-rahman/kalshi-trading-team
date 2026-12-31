import * as React from 'react';
import { cn } from '@/lib/utils';
import { AgentStatus, Agent } from '@shared/types';
import { getAgentColor, getAgentName, getAgentRole } from '@shared/agents';
import { StatusBadge } from './ui/StatusBadge';

interface AgentRowerProps {
  agent: Agent;
  status?: AgentStatus;
  size?: 'compact' | 'normal' | 'large';
  isActive?: boolean;
  showActions?: boolean;
  onActionClick?: () => void;
}

/**
 * AgentRower - Unified agent display component
 * Replaces AgentCard, AgentNode, and agent displays in SensesMetrics
 *
 * Size variants:
 * - compact: For workflow graph nodes (small, minimal)
 * - normal: For dashboard cards (default)
 * - large: For testing/agent detail view
 */
export const AgentRower: React.FC<AgentRowerProps> = ({
  agent,
  status = (agent.status as AgentStatus) || AgentStatus.IDLE,
  size = 'normal',
  isActive = false,
  showActions = false,
  onActionClick,
}) => {
  const color = getAgentColor(agent.id);
  const name = getAgentName(agent.id);
  const role = getAgentRole(agent.id);

  // Size-based styling
  const sizeStyles = {
    compact: {
      container: 'p-2 rounded border',
      name: 'text-[10px]',
      role: 'text-[8px]',
      description: 'hidden', // Hide description in compact
      lastAction: 'hidden',
    },
    normal: {
      container: 'p-4 rounded-sm border',
      name: 'text-sm',
      role: 'text-xs',
      description: 'text-xs min-h-[3em]',
      lastAction: 'text-[10px]',
    },
    large: {
      container: 'p-6 rounded-lg border',
      name: 'text-lg',
      role: 'text-sm',
      description: 'text-sm min-h-[4em]',
      lastAction: 'text-xs',
    },
  };

  const styles = sizeStyles[size];

  // Active state styling
  const activeStyles = isActive
    ? 'bg-opacity-100 scale-[1.03] z-10 shadow-lg'
    : 'bg-white/5 hover:bg-white/10';

  const borderStyles = isActive
    ? `border-[${color}] shadow-[0_0_20px_${color}]`
    : 'border-white/5 hover:border-white/10';

  return (
    <div
      className={cn(
        'relative backdrop-blur-sm transition-all duration-300 group',
        styles.container,
        activeStyles,
        borderStyles
      )}
      style={isActive ? { borderColor: color } : undefined}
    >
      {/* Active indicator glow */}
      {isActive && (
        <div
          className="absolute inset-0 rounded-[inherit] pointer-events-none"
          style={{
            boxShadow: `0 0 20px ${color}40`,
          }}
        />
      )}

      {/* Status indicator */}
      <div className="flex items-center gap-2 mb-1">
        <StatusBadge status={status} size="sm" />
        <div
          className={cn('font-bold font-tech uppercase tracking-wider', styles.name)}
          style={{ color }}
        >
          {name}
          {isActive && <span className="text-emerald-400 text-xs animate-pulse ml-1">▶</span>}
        </div>
      </div>

      {/* Role */}
      <div className={cn('font-mono text-gray-400 mb-1', styles.role)}>{role}</div>

      {/* Description - hidden in compact mode */}
      {size !== 'compact' && (
        <div className={cn('text-gray-300 leading-relaxed', styles.description)}>
          {agent.description}
        </div>
      )}

      {/* Model info - hidden in compact mode */}
      {size !== 'compact' && (
        <div className="border-t border-white/5 pt-2 mt-2">
          <div className="flex justify-between items-center text-[9px] font-mono uppercase tracking-wide opacity-60">
            <span>Model</span>
            <span>{agent.model}</span>
          </div>
          {/* Last action or action button */}
          <div className="mt-1.5">
            {showActions && onActionClick ? (
              <button
                onClick={onActionClick}
                className="w-full text-[10px] truncate font-mono flex items-center gap-2 hover:text-white/80 transition-colors"
              >
                <span className="text-gray-600">{'>'}</span>
                <span
                  className={cn(
                    isActive ? 'text-emerald-400 font-bold animate-pulse' : 'text-gray-400'
                  )}
                >
                  {isActive ? 'EXECUTING DIRECTIVE...' : agent.lastAction}
                </span>
              </button>
            ) : (
              <div className={cn('truncate font-mono flex items-center gap-2', styles.lastAction)}>
                <span className="text-gray-600">{'>'}</span>
                <span
                  className={cn(
                    isActive ? 'text-emerald-400 font-bold animate-pulse' : 'text-gray-400'
                  )}
                >
                  {isActive ? 'EXECUTING...' : agent.lastAction}
                </span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Hover effect for non-active cards */}
      {!isActive && (
        <div className="absolute inset-0 bg-white/0 group-hover:bg-white/[0.02] transition-colors duration-300 pointer-events-none rounded-[inherit]" />
      )}
    </div>
  );
};

export default AgentRower;
