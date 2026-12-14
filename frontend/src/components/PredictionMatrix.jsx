import React from 'react';
import { Table, TrendingUp, TrendingDown, Minus } from 'lucide-react';

export default function PredictionMatrix({
  zones = [],
  activeHorizon = 'NOW',
  selectedZoneId,
  setSelectedZoneId
}) {
  return (
    <div className="bg-panel border border-borderPri rounded flex flex-col h-full overflow-hidden select-none">
      {/* Panel Header */}
      <div className="h-8 bg-inset border-b border-borderPri px-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-2">
          <Table className="w-3.5 h-3.5 text-consoleGold" />
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
            Congestion Forecasting Matrix (t + 1m / 3m / 5m)
          </span>
        </div>
        <div className="font-mono text-[10px] text-slate-400">
          <span>α = 0.95 | β = 0.90 | γ = 0.85</span>
        </div>
      </div>

      {/* Table Container */}
      <div className="flex-1 overflow-auto">
        <table className="w-full text-left font-mono text-xs border-collapse">
          <thead>
            <tr className="bg-inset text-[10px] text-slate-400 uppercase border-b border-borderPri tracking-wider sticky top-0">
              <th className="py-2 px-3 font-semibold">Zone</th>
              <th className="py-2 px-2.5 font-semibold text-right">Live</th>
              <th className="py-2 px-2 font-semibold text-right">Cap</th>
              <th className={`py-2 px-2.5 font-semibold text-right ${activeHorizon === '1' ? 'text-consoleAmber' : ''}`}>+1m</th>
              <th className={`py-2 px-2.5 font-semibold text-right ${activeHorizon === '3' ? 'text-consoleAmber' : ''}`}>+3m</th>
              <th className={`py-2 px-2.5 font-semibold text-right ${activeHorizon === '5' ? 'text-consoleAmber' : ''}`}>+5m</th>
              <th className="py-2 px-3 font-semibold text-right">Net Flow</th>
              <th className="py-2 px-3 font-semibold text-center">Status</th>
            </tr>
          </thead>
          <tbody>
            {zones.map((zone) => {
              const isSelected = selectedZoneId === zone.zone_id;
              const netFlow = Math.round((zone.inflow_per_min - zone.outflow_per_min) * 10) / 10;
              const pred1 = zone.predictions?.['1'] ?? zone.current_count;
              const pred3 = zone.predictions?.['3'] ?? zone.current_count;
              const pred5 = zone.predictions?.['5'] ?? zone.current_count;

              // Risk styling
              let rowBg = 'hover:bg-inset/50';
              if (zone.risk === 'CRITICAL') {
                rowBg = 'bg-red-950/20 hover:bg-red-950/30 border-l-2 border-red-500';
              } else if (zone.risk === 'WARNING') {
                rowBg = 'bg-amber-950/15 hover:bg-amber-950/25 border-l-2 border-amber-500';
              }

              return (
                <tr
                  key={zone.zone_id}
                  onClick={() => setSelectedZoneId(zone.zone_id)}
                  className={`border-b border-borderSub cursor-pointer transition-colors ${rowBg} ${
                    isSelected ? 'bg-active' : ''
                  }`}
                >
                  {/* Zone Name */}
                  <td className="py-2 px-3 font-sans font-bold text-white text-xs">
                    {zone.name}
                  </td>

                  {/* Live Count */}
                  <td className="py-2 px-2.5 text-right tabular-nums text-slate-200 font-semibold">
                    {zone.current_count}
                  </td>

                  {/* Capacity */}
                  <td className="py-2 px-2 text-right tabular-nums text-slate-400">
                    {zone.capacity}
                  </td>

                  {/* +1 Min Forecast */}
                  <td className={`py-2 px-2.5 text-right tabular-nums ${
                    pred1 > zone.capacity ? 'text-red-400 font-bold' : 
                    pred1 > zone.capacity * 0.85 ? 'text-amber-400' : 'text-slate-300'
                  }`}>
                    {pred1}
                  </td>

                  {/* +3 Min Forecast */}
                  <td className={`py-2 px-2.5 text-right tabular-nums ${
                    pred3 > zone.capacity ? 'text-red-400 font-bold' : 
                    pred3 > zone.capacity * 0.85 ? 'text-amber-400' : 'text-slate-300'
                  }`}>
                    {pred3}
                  </td>

                  {/* +5 Min Forecast */}
                  <td className={`py-2 px-2.5 text-right tabular-nums ${
                    pred5 > zone.capacity ? 'text-red-400 font-bold' : 
                    pred5 > zone.capacity * 0.85 ? 'text-amber-400' : 'text-slate-300'
                  }`}>
                    {pred5}
                  </td>

                  {/* Net Flow */}
                  <td className="py-2 px-3 text-right tabular-nums">
                    <span className={`inline-flex items-center gap-1 ${
                      netFlow > 1 ? 'text-amber-400' : 
                      netFlow < -1 ? 'text-emerald-400' : 'text-slate-400'
                    }`}>
                      {netFlow > 1 && <TrendingUp className="w-3 h-3" />}
                      {netFlow < -1 && <TrendingDown className="w-3 h-3" />}
                      {Math.abs(netFlow) <= 1 && <Minus className="w-3 h-3" />}
                      <span>{netFlow > 0 ? `+${netFlow}` : netFlow}/m</span>
                    </span>
                  </td>

                  {/* Risk Badge */}
                  <td className="py-2 px-3 text-center">
                    <span className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                      zone.risk === 'CRITICAL' ? 'bg-red-500/20 text-red-400 border border-red-500/50 animate-pulse' :
                      zone.risk === 'WARNING' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/50' :
                      'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                    }`}>
                      {zone.risk}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
