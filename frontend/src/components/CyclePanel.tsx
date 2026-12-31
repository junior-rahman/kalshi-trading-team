import * as React from 'react';
import { Card } from './ui/card';
import { useStore } from '../store/useStore';

interface CyclePanelProps {
  className?: string;
}

/**
 * MiniSparkline - Simple SVG sparkline for PnL
 */
const MiniSparkline: React.FC<{ data: number[] }> = ({ data }) => {
  if (data.length < 2) return null;

  const max = Math.max(...data, 0);
  const min = Math.min(...data, 0);
  const range = max - min || 1;
  const width = 100;
  const height = 30;

  const points = data
    .map((val, i) => {
      const x = (i / (data.length - 1)) * width;
      const y = height - ((val - min) / range) * height;
      return `${x},${y}`;
    })
    .join(' ');

  const isPositive = data[data.length - 1] >= 0;
  const strokeColor = isPositive ? '#10b981' : '#ef4444';

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-8">
      <polyline
        fill="none"
        stroke={strokeColor}
        strokeWidth="1.5"
        points={points}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Dot at end */}
      <circle
        cx={width}
        cy={height - ((data[data.length - 1] - min) / range) * height}
        r="2"
        fill={strokeColor}
      />
    </svg>
  );
};

/**
 * ProgressBar - Visual bar for metrics
 */
const ProgressBar: React.FC<{ value: number; max?: number; color?: string }> = ({
  value,
  max = 100,
  color = 'bg-emerald-500',
}) => {
  const percentage = Math.min(Math.max((value / max) * 100, 0), 100);

  return (
    <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
      <div
        className={`h-full ${color} transition-all duration-300`}
        style={{ width: `${percentage}%` }}
      />
    </div>
  );
};

/**
 * CyclePanel - Right side status panel
 * Replaces PnLChart, PnLHeatmap, and VaultGauge
 */
export const CyclePanel: React.FC<CyclePanelProps> = ({ className }) => {
  const { cycleCount, vault, simulation, timelineEvents } = useStore();

  // Calculate PnL history for sparkline (last 10 cycles)
  const pnlHistory = React.useMemo(() => {
    const history: number[] = [];
    let runningTotal = 0;

    // Get vault events
    const vaultEvents = timelineEvents.filter((e) => e.type === 'VAULT').slice(-10);

    vaultEvents.forEach((event) => {
      const data = event.data as any;
      if (data.currentProfit !== undefined) {
        runningTotal = data.currentProfit;
        history.push(runningTotal);
      }
    });

    return history.length > 1 ? history : [0, 0];
  }, [timelineEvents]);

  // Get recent log entries for status display
  const recentLogs = timelineEvents
    .filter((e) => e.type === 'LOG')
    .slice(-3)
    .map((e) => e.data as any);

  const balance = vault?.total || 0;
  const profit = vault?.currentProfit || 0;
  const confidence = simulation?.winRate || 0;
  const variance = simulation?.variance || 0;

  return (
    <Card
      className={`flex flex-col h-full overflow-hidden glass-panel border border-white/10 ${className}`}
    >
      {/* Header */}
      <div className="shrink-0 px-4 py-3 border-b border-white/5">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider">
            Cycle #{cycleCount}
          </h3>
          <div className="flex items-center gap-1.5">
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            <span className="text-[10px] font-mono text-emerald-400">ACTIVE</span>
          </div>
        </div>
      </div>

      {/* Balance Section */}
      <div className="px-4 py-3 border-b border-white/5">
        <div className="text-[10px] text-gray-500 font-mono uppercase mb-1">Balance</div>
        <div className="text-2xl font-bold font-tech text-white">${balance.toFixed(2)}</div>
        <div className={`text-sm font-mono ${profit >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
          {profit >= 0 ? '+' : ''}${profit.toFixed(2)}
        </div>
      </div>

      {/* Metrics */}
      <div className="px-4 py-3 space-y-3 border-b border-white/5">
        {/* Confidence */}
        <div>
          <div className="flex justify-between text-[10px] font-mono text-gray-400 mb-1">
            <span>Confidence</span>
            <span>{(confidence * 100).toFixed(0)}%</span>
          </div>
          <ProgressBar
            value={confidence * 100}
            max={100}
            color={
              confidence > 0.85
                ? 'bg-emerald-500'
                : confidence > 0.7
                  ? 'bg-amber-500'
                  : 'bg-red-500'
            }
          />
        </div>

        {/* Variance */}
        <div>
          <div className="flex justify-between text-[10px] font-mono text-gray-400 mb-1">
            <span>Variance</span>
            <span>{(variance * 100).toFixed(1)}%</span>
          </div>
          <ProgressBar
            value={variance * 100}
            max={25}
            color={variance < 0.25 ? 'bg-emerald-500' : 'bg-red-500'}
          />
        </div>
      </div>

      {/* Sparkline */}
      <div className="px-4 py-3 border-b border-white/5">
        <div className="text-[10px] text-gray-500 font-mono uppercase mb-2">PnL History</div>
        <MiniSparkline data={pnlHistory} />
      </div>

      {/* Recent Status */}
      <div className="flex-1 overflow-hidden px-4 py-3">
        <div className="text-[10px] text-gray-500 font-mono uppercase mb-2">Status</div>
        <div className="space-y-1">
          {recentLogs.map((log, i) => (
            <div key={i} className="text-[10px] text-gray-400 truncate">
              <span className="text-gray-600">&gt;</span> {log.message}
            </div>
          ))}
          {recentLogs.length === 0 && (
            <div className="text-[10px] text-gray-600 italic">No recent activity</div>
          )}
        </div>
      </div>
    </Card>
  );
};

export default CyclePanel;
