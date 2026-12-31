import * as React from 'react';
import { cn } from '@/lib/utils';
import { AgentStatus } from '@shared/types';

interface StatusBadgeProps {
  status: AgentStatus;
  size?: 'sm' | 'md' | 'lg';
  animate?: boolean;
}

/**
 * Status styles mapping for different agent states
 */
const STATUS_STYLES: Record<AgentStatus, { base: string; animate: string }> = {
  IDLE: {
    base: 'bg-gray-500/20 text-gray-400 border border-gray-500/30',
    animate: '',
  },
  WORKING: {
    base: 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30',
    animate: 'animate-pulse',
  },
  WARNING: {
    base: 'bg-amber-500/20 text-amber-400 border border-amber-500/30',
    animate: 'animate-bounce',
  },
  CRITICAL: {
    base: 'bg-red-500/20 text-red-400 border border-red-500/30',
    animate: 'animate-ping',
  },
  SUCCESS: {
    base: 'bg-blue-500/20 text-blue-400 border border-blue-500/30',
    animate: 'shadow-[0_0_5px_#3b82f6]',
  },
};

const SIZE_STYLES = {
  sm: 'w-2 h-2 text-[8px]',
  md: 'w-3 h-3 text-[10px]',
  lg: 'w-4 h-4 text-[12px]',
};

/**
 * Reusable status badge component
 * Shows agent status with consistent styling across the app
 */
export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  size = 'md',
  animate = true,
}) => {
  const styles = STATUS_STYLES[status] || STATUS_STYLES.IDLE;
  const sizeClass = SIZE_STYLES[size];

  return (
    <span
      className={cn(
        'rounded-full flex items-center justify-center font-mono font-bold uppercase tracking-wider',
        styles.base,
        sizeClass,
        animate && styles.animate
      )}
    >
      <span className="sr-only">{status}</span>
    </span>
  );
};

StatusBadge.displayName = 'StatusBadge';
