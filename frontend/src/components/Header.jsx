import React from 'react';
import { BarChart2, Upload } from 'lucide-react';

export default function Header({
  liveState,
  isConnected,
  onSetMode,
  onSetScenario,
  scenarios = [],
  onOpenAnalytics,
  onOpenVideoTest
}) {
  const isSim = liveState?.is_simulation ?? true;
  const activeScenario = liveState?.scenario_name ?? 'CONCERT_RUSH';
  const summary = liveState?.summary || { total_count: 612, total_capacity: 850, overall_density_pct: 72 };

  return (
    <header className="h-14 bg-panel border-b border-borderPri px-6 flex items-center justify-between flex-shrink-0 select-none">
      {/* Brand & Event Title */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <svg className="w-5 h-5 text-consoleAmber" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <path d="M12 2v20M17 5v14M7 9v6M22 8v8M2 11v2" />
          </svg>
          <span className="font-bold tracking-wider uppercase text-base text-white font-sans">
            CrowdEcho
          </span>
        </div>
        <span className="text-xs font-mono text-slate-400 border-l border-borderPri pl-3">
          Campus Fest: Technova '26
        </span>
      </div>

      {/* Center: Venue Headcount Overview */}
      <div className="hidden md:flex items-center gap-2 font-mono text-xs">
        <span className="text-slate-400 uppercase">Venue Total:</span>
        <span className="text-white font-bold text-sm tabular-nums">
          {summary.total_count} / {summary.total_capacity}
        </span>
        <span className="text-consoleAmber font-semibold">
          ({Math.round(summary.overall_density_pct)}% capacity)
        </span>
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-3">
        {/* Scenario Selector */}
        {isSim && scenarios.length > 0 && (
          <select
            value={activeScenario}
            onChange={(e) => onSetScenario(e.target.value)}
            className="bg-inset border border-borderPri text-xs font-mono text-consoleGold rounded-lg px-2.5 py-1.5 outline-none focus:border-consoleAmber"
          >
            {scenarios.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        )}

        {/* Upload & Test Video Shortcut */}
        <button
          onClick={onOpenVideoTest}
          className="px-2.5 py-1.5 bg-inset hover:bg-active border border-borderPri hover:border-consoleAmber rounded-lg text-slate-200 transition-colors flex items-center gap-1.5 text-xs font-mono"
          title="Upload camera recording & test prototype model accuracy"
        >
          <Upload className="w-3.5 h-3.5 text-consoleAmber" />
          <span className="hidden sm:inline">Test Video</span>
        </button>

        {/* Analytics Shortcut */}
        <button
          onClick={onOpenAnalytics}
          className="p-1.5 bg-inset hover:bg-active border border-borderPri hover:border-consoleAmber rounded-lg text-slate-300 transition-colors flex items-center gap-1.5 text-xs font-mono"
          title="Open Historical Forensics & Analytics"
        >
          <BarChart2 className="w-4 h-4 text-consoleAmber" />
          <span className="hidden sm:inline">Analytics</span>
        </button>

        {/* Live vs Simulation Switcher */}
        <div className="flex items-center bg-inset border border-borderPri p-1 rounded-lg font-mono text-xs">
          <button
            onClick={() => onSetMode('LIVE')}
            className={`px-3 py-1 rounded-md font-semibold transition-all ${
              !isSim
                ? 'bg-emerald-600 text-white font-bold shadow-sm'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            ● Live
          </button>
          <button
            onClick={() => onSetMode('SIMULATION')}
            className={`px-3 py-1 rounded-md font-semibold transition-all ${
              isSim
                ? 'bg-consoleAmber text-black font-bold shadow-sm'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            Simulation
          </button>
        </div>
      </div>
    </header>
  );
}
