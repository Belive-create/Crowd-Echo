import React from 'react';
import { Users, AlertOctagon, TrendingUp, Compass } from 'lucide-react';

export default function MetricsOverview({ liveState }) {
  const summary = liveState?.summary || {
    total_count: 0,
    total_capacity: 850,
    overall_density_pct: 0,
    critical_zones_count: 0,
    warning_zones_count: 0
  };

  const zones = liveState?.zones || [];
  
  // Find highest risk zone
  let peakZone = zones.find(z => z.risk === 'CRITICAL') || 
                 zones.find(z => z.risk === 'WARNING') || 
                 zones[0] || { name: 'None', current_count: 0, capacity: 100, risk: 'NORMAL' };

  // Calculate net inflow across venue
  const totalInflow = zones.reduce((acc, z) => acc + (z.inflow_per_min || 0), 0);
  const totalOutflow = zones.reduce((acc, z) => acc + (z.outflow_per_min || 0), 0);
  const netInflow = Math.round((totalInflow - totalOutflow) * 10) / 10;

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-2.5 px-3 py-2 bg-canvas flex-shrink-0">
      {/* Metric 1: Total Venue Occupancy */}
      <div className="bg-panel border border-borderPri p-2.5 rounded flex items-center justify-between">
        <div>
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
            <Users className="w-3 h-3 text-consoleAmber" />
            <span>Total Attendees in Venue</span>
          </div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-xl font-bold font-mono text-white tabular-nums">
              {summary.total_count}
            </span>
            <span className="text-xs font-mono text-slate-500 tabular-nums">
              / {summary.total_capacity} ({summary.overall_density_pct}%)
            </span>
          </div>
        </div>
        <div className="w-10 h-10 rounded-full border-2 border-borderPri flex items-center justify-center font-mono text-[11px] font-bold text-consoleGold">
          {Math.round(summary.overall_density_pct)}%
        </div>
      </div>

      {/* Metric 2: Peak Risk Zone */}
      <div className={`bg-panel border p-2.5 rounded flex items-center justify-between ${
        peakZone.risk === 'CRITICAL' ? 'border-red-500/60 bg-red-950/20' : 
        peakZone.risk === 'WARNING' ? 'border-amber-500/50 bg-amber-950/20' : 'border-borderPri'
      }`}>
        <div>
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
            <Compass className="w-3 h-3 text-consoleGold" />
            <span>Peak Congestion Zone</span>
          </div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-sm font-bold text-white uppercase tracking-tight">
              {peakZone.name}
            </span>
            <span className={`text-[10px] font-mono font-bold px-1.5 py-0.2 rounded uppercase ${
              peakZone.risk === 'CRITICAL' ? 'bg-red-500/20 text-red-400 border border-red-500/50' :
              peakZone.risk === 'WARNING' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/50' :
              'bg-emerald-500/20 text-emerald-400 border border-emerald-500/50'
            }`}>
              {peakZone.risk}
            </span>
          </div>
        </div>
        <div className="text-right font-mono">
          <div className="text-xs text-white tabular-nums font-semibold">
            {peakZone.current_count} / {peakZone.capacity}
          </div>
          <div className="text-[10px] text-slate-400">
            {Math.round((peakZone.current_count / (peakZone.capacity || 1)) * 100)}% load
          </div>
        </div>
      </div>

      {/* Metric 3: Inflow Velocity */}
      <div className="bg-panel border border-borderPri p-2.5 rounded flex items-center justify-between">
        <div>
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
            <TrendingUp className="w-3 h-3 text-consoleAmber" />
            <span>Net Inflow Velocity</span>
          </div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className={`text-xl font-bold font-mono tabular-nums ${netInflow > 0 ? 'text-amber-400' : 'text-emerald-400'}`}>
              {netInflow > 0 ? `+${netInflow}` : netInflow}
            </span>
            <span className="text-xs font-mono text-slate-500">
              people / min
            </span>
          </div>
        </div>
        <div className="text-right font-mono text-[10px] text-slate-500">
          <div>In: {Math.round(totalInflow)}/m</div>
          <div>Out: {Math.round(totalOutflow)}/m</div>
        </div>
      </div>

      {/* Metric 4: Critical Security Alerts */}
      <div className={`bg-panel border p-2.5 rounded flex items-center justify-between ${
        summary.critical_zones_count > 0 ? 'border-red-500/80 critical-pulse bg-red-950/30' : 'border-borderPri'
      }`}>
        <div>
          <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
            <AlertOctagon className={`w-3 h-3 ${summary.critical_zones_count > 0 ? 'text-red-400' : 'text-emerald-400'}`} />
            <span>Critical Directives</span>
          </div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className={`text-xl font-bold font-mono tabular-nums ${
              summary.critical_zones_count > 0 ? 'text-red-400' : 'text-emerald-400'
            }`}>
              {summary.critical_zones_count} ACTIVE
            </span>
            <span className="text-xs font-mono text-slate-500">
              ({summary.warning_zones_count} warnings)
            </span>
          </div>
        </div>
        <div className="text-[10px] font-mono text-slate-400 uppercase">
          {summary.critical_zones_count > 0 ? 'ACTION REQUIRED' : 'NORMAL CALM'}
        </div>
      </div>
    </div>
  );
}
