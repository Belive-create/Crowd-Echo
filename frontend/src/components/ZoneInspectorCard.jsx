import React from 'react';
import { Compass, Users, TrendingUp, Video } from 'lucide-react';

export default function ZoneInspectorCard({
  zone,
  activeHorizon = 'NOW',
  onSwitchToCamera
}) {
  if (!zone) return null;

  const count = activeHorizon === 'NOW' ? zone.current_count : (zone.predictions?.[activeHorizon] ?? zone.current_count);
  const capacity = zone.capacity || 1;
  const loadPct = Math.round((count / capacity) * 100);
  const netFlow = Math.round((zone.inflow_per_min - zone.outflow_per_min) * 10) / 10;

  return (
    <div className="bg-panel border border-borderPri rounded flex flex-col h-full overflow-hidden select-none">
      {/* Header */}
      <div className="h-7 bg-inset border-b border-borderPri px-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-1.5 font-mono text-[10px] text-slate-300">
          <Compass className="w-3 h-3 text-consoleGold" />
          <span className="font-bold uppercase tracking-wider">ZONE INSPECTOR</span>
        </div>
        <button
          onClick={() => onSwitchToCamera(zone.zone_id)}
          className="flex items-center gap-1 text-[9px] font-mono text-consoleAmber hover:underline"
        >
          <Video className="w-2.5 h-2.5" />
          <span>VIEW CAMERA</span>
        </button>
      </div>

      {/* Body */}
      <div className="p-2.5 flex-1 flex flex-col justify-between font-mono text-xs">
        <div>
          <div className="flex items-center justify-between">
            <span className="font-bold text-sm text-white font-sans uppercase">
              {zone.name}
            </span>
            <span className={`px-1.5 py-0.2 rounded text-[10px] font-bold uppercase ${
              zone.risk === 'CRITICAL' ? 'bg-red-500/20 text-red-400 border border-red-500/50' :
              zone.risk === 'WARNING' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/50' :
              'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
            }`}>
              {zone.risk}
            </span>
          </div>

          {/* Occupancy bar */}
          <div className="mt-2">
            <div className="flex justify-between text-[10px] text-slate-400 mb-0.5">
              <span>{activeHorizon === 'NOW' ? 'Occupancy' : `Forecast (+${activeHorizon}m)`}</span>
              <span className="text-white font-bold tabular-nums">{count} / {capacity} ({loadPct}%)</span>
            </div>
            <div className="w-full h-1.5 bg-inset rounded overflow-hidden">
              <div
                className={`h-full transition-all duration-300 ${
                  loadPct >= 90 ? 'bg-red-500' : loadPct >= 70 ? 'bg-amber-500' : 'bg-emerald-500'
                }`}
                style={{ width: `${Math.min(100, loadPct)}%` }}
              />
            </div>
          </div>

          {/* Forecast Pills */}
          <div className="grid grid-cols-3 gap-1 mt-2 text-center text-[10px]">
            <div className="bg-inset p-1 rounded border border-borderSub">
              <div className="text-slate-500">+1 MIN</div>
              <div className="font-bold text-white tabular-nums">{zone.predictions?.['1']}</div>
            </div>
            <div className={`p-1 rounded border ${
              zone.predictions?.['3'] >= capacity ? 'bg-red-950/30 border-red-500/60 text-red-400' : 'bg-inset border-borderSub text-white'
            }`}>
              <div className="text-slate-500">+3 MIN</div>
              <div className="font-bold tabular-nums">{zone.predictions?.['3']}</div>
            </div>
            <div className="bg-inset p-1 rounded border border-borderSub">
              <div className="text-slate-500">+5 MIN</div>
              <div className="font-bold text-white tabular-nums">{zone.predictions?.['5']}</div>
            </div>
          </div>
        </div>

        {/* Footer Metrics */}
        <div className="pt-2 border-t border-borderSub flex items-center justify-between text-[10px] text-slate-400">
          <div>In: {zone.inflow_per_min}/m | Out: {zone.outflow_per_min}/m</div>
          <div className={netFlow > 0 ? 'text-amber-400 font-bold' : 'text-emerald-400 font-bold'}>
            Net: {netFlow > 0 ? `+${netFlow}` : netFlow}/m
          </div>
        </div>
      </div>
    </div>
  );
}
