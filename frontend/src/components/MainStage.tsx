import * as React from 'react';
import { TimelineEvent, LogEntry, SimulationState, ErrorEvent } from '@shared/types';
import { useStore } from '../store/useStore';
import { Card } from './ui/card';
import { getAgentName } from '@shared/agents';

interface MainStageProps {
  className?: string;
}

/**
 * LogEntryCard - Display a single log entry
 */
const LogEntryCard: React.FC<{ event: TimelineEvent }> = ({ event }) => {
  const log = event.data as LogEntry;
  const agentName = getAgentName(log.agentId);

  const levelColors = {
    INFO: 'text-blue-300',
    WARN: 'text-amber-300',
    ERROR: 'text-red-300',
    SUCCESS: 'text-emerald-300',
  };

  return (
    <div className="flex items-start gap-3 p-2 rounded hover:bg-white/5 transition-colors">
      <span className="text-[10px] text-gray-500 font-mono w-12 shrink-0 pt-1">
        {new Date(log.timestamp).toLocaleTimeString('en-US', {
          hour12: false,
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
        })}
      </span>
      <span className="text-[10px] font-mono text-emerald-500/70 w-12 shrink-0 pt-1">
        {agentName}
      </span>
      <span className={levelColors[log.level] || 'text-gray-400'}>{log.message}</span>
    </div>
  );
};

/**
 * MarketSignalCard - Display a market signal event
 */
const MarketSignalCard: React.FC<{ event: TimelineEvent }> = ({ event }) => {
  const data = event.data as any;

  return (
    <div className="bg-blue-900/20 border border-blue-500/30 rounded-lg p-3 my-2">
      <div className="flex items-center gap-2 mb-1">
        <span className="text-blue-400 text-xs">📊</span>
        <span className="text-[10px] font-mono text-blue-400 uppercase tracking-wider">
          Market Signal
        </span>
      </div>
      <div className="text-sm text-white font-medium">
        {data.market || data.ticker || 'Unknown Market'}
      </div>
      {data.signal && <div className="text-xs text-gray-400 mt-1">{data.signal}</div>}
    </div>
  );
};

/**
 * SimulationCard - Display simulation results
 */
const SimulationCard: React.FC<{ event: TimelineEvent }> = ({ event }) => {
  const sim = event.data as SimulationState;

  return (
    <div
      className={`border rounded-lg p-3 my-2 ${sim.veto ? 'bg-red-900/20 border-red-500/30' : 'bg-emerald-900/20 border-emerald-500/30'}`}
    >
      <div className="flex items-center justify-between mb-2">
        <span className="text-[10px] font-mono text-gray-400 uppercase tracking-wider">
          Sim: {sim.ticker}
        </span>
        <span
          className={`px-2 py-0.5 rounded text-[9px] font-bold ${sim.veto ? 'bg-red-500/20 text-red-400' : 'bg-emerald-500/20 text-emerald-400'}`}
        >
          {sim.veto ? 'VETO' : 'APPROVED'}
        </span>
      </div>
      <div className="grid grid-cols-3 gap-2">
        <div className="bg-black/20 rounded p-1.5 text-center">
          <div className="text-[8px] text-gray-500 uppercase">Win Rate</div>
          <div className="text-sm font-bold text-white">
            {((sim.winRate || 0) * 100).toFixed(0)}%
          </div>
        </div>
        <div className="bg-black/20 rounded p-1.5 text-center">
          <div className="text-[8px] text-gray-500 uppercase">EV</div>
          <div className="text-sm font-bold text-blue-300">{(sim.evScore || 0).toFixed(2)}</div>
        </div>
        <div className="bg-black/20 rounded p-1.5 text-center">
          <div className="text-[8px] text-gray-500 uppercase">Var</div>
          <div className="text-sm font-bold text-purple-300">{(sim.variance || 0).toFixed(2)}</div>
        </div>
      </div>
    </div>
  );
};

/**
 * ErrorCard - Display error events
 */
const ErrorCard: React.FC<{ event: TimelineEvent }> = ({ event }) => {
  const error = event.data as ErrorEvent;

  const severityColors = {
    CRITICAL: 'bg-red-900/30 border-red-500 text-red-400',
    HIGH: 'bg-orange-900/30 border-orange-500 text-orange-400',
    MEDIUM: 'bg-amber-900/30 border-amber-500 text-amber-400',
    LOW: 'bg-gray-800 border-gray-600 text-gray-400',
    INFO: 'bg-blue-900/20 border-blue-500 text-blue-400',
  };

  return (
    <div
      className={`border rounded-lg p-3 my-2 ${severityColors[error.severity] || severityColors.INFO}`}
    >
      <div className="flex items-center gap-2 mb-1">
        <span className="text-lg">⚠️</span>
        <span className="text-[10px] font-mono uppercase tracking-wider">{error.code}</span>
        <span
          className={`px-1.5 py-0.5 rounded text-[8px] font-bold ${error.severity === 'CRITICAL' ? 'bg-red-500 text-white' : 'bg-gray-700'}`}
        >
          {error.severity}
        </span>
      </div>
      <div className="text-sm font-mono">{error.message}</div>
      {error.hint && (
        <div className="mt-2 text-xs text-yellow-300/80 font-mono">💡 {error.hint}</div>
      )}
    </div>
  );
};

/**
 * MainStage - Central timeline event display
 * Replaces LogisticsCenter, SensesMetrics, and WorkflowTimeline
 */
export const MainStage: React.FC<MainStageProps> = ({ className }) => {
  const { timelineEvents, activeTransitions } = useStore();
  const scrollRef = React.useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom on new events
  React.useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [timelineEvents.length]);

  // Get latest 50 events
  const recentEvents = timelineEvents.slice(-50);

  return (
    <Card
      className={`flex flex-col h-full overflow-hidden glass-panel border border-white/10 ${className}`}
    >
      {/* Header */}
      <div className="shrink-0 px-4 py-3 border-b border-white/5 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-white uppercase tracking-wider">Live Feed</h3>
          <p className="text-[10px] text-gray-500 font-mono">
            {timelineEvents.length} events · Last 50 shown
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-[10px] font-mono text-emerald-400 uppercase">Live</span>
        </div>
      </div>

      {/* Event Feed */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-3 space-y-1">
        {recentEvents.length === 0 ? (
          <div className="h-full flex items-center justify-center text-gray-500 text-sm">
            Waiting for bot activity...
          </div>
        ) : (
          recentEvents.map((event) => {
            switch (event.type) {
              case 'LOG':
                return <LogEntryCard key={event.id} event={event} />;
              case 'MARKET':
                return <MarketSignalCard key={event.id} event={event} />;
              case 'SIMULATION':
                return <SimulationCard key={event.id} event={event} />;
              case 'ERROR':
                return <ErrorCard key={event.id} event={event} />;
              case 'VAULT':
                // Skip vault events - shown in CyclePanel
                return null;
              default:
                return null;
            }
          })
        )}
      </div>

      {/* Bottom: Workflow transitions */}
      {activeTransitions.length > 0 && (
        <div className="shrink-0 border-t border-white/5 px-4 py-2 bg-black/20">
          <div className="text-[10px] text-gray-500 font-mono uppercase mb-2">Workflow</div>
          <div className="flex items-center gap-1 overflow-x-auto">
            {activeTransitions.slice(-5).map((trans, i) => {
              const fromName = getAgentName(trans.fromAgent);
              const toName = getAgentName(trans.toAgent);
              return (
                <React.Fragment key={trans.id}>
                  {i > 0 && <span className="text-gray-600 mx-1">→</span>}
                  <span
                    className={`px-2 py-1 rounded text-[10px] font-mono ${
                      trans.active
                        ? 'bg-emerald-500/20 text-emerald-400'
                        : 'bg-gray-800 text-gray-500'
                    }`}
                  >
                    {fromName} → {toName}
                  </span>
                </React.Fragment>
              );
            })}
          </div>
        </div>
      )}
    </Card>
  );
};

export default MainStage;
