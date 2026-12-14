import React from 'react';
import { Clock, AlertTriangle, CheckCircle2, ChevronRight } from 'lucide-react';

export default function VenueMap({
  liveState,
  activeHorizon,
  setActiveHorizon,
  selectedZoneId,
  onSelectZone
}) {
  const zones = liveState?.zones || [];

  const getZoneDisplay = (zone) => {
    if (!zone) return { count: 0, cap: 100, risk: 'NORMAL', pct: 0 };
    if (activeHorizon === 'NOW') {
      const pct = Math.round((zone.current_count / (zone.capacity || 1)) * 100);
      return { count: zone.current_count, cap: zone.capacity, risk: zone.risk, pct };
    }
    const pred = zone.predictions?.[activeHorizon] ?? zone.current_count;
    const predRisk = zone.predicted_risk?.[activeHorizon] ?? 'NORMAL';
    const pct = Math.round((pred / (zone.capacity || 1)) * 100);
    return { count: pred, cap: zone.capacity, risk: predRisk, pct };
  };

  const bottleneck = zones.find(z => getZoneDisplay(z).risk === 'CRITICAL');

  return (
    <div className="bg-panel border border-borderPri rounded-xl flex flex-col h-full overflow-hidden shadow-lg select-none">
      {/* Top Map Bar */}
      <div className="h-10 bg-inset border-b border-borderPri px-4 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-2">
          <span className="font-bold text-xs uppercase tracking-wider text-slate-200">
            Venue Floor Plan & Crowd Movement
          </span>
          <span className="text-[10px] font-mono text-slate-500">
            (Click any zone to inspect camera)
          </span>
        </div>

        {/* Predictive Status Tag */}
        {bottleneck ? (
          <div className="flex items-center gap-1.5 text-red-400 font-bold text-xs animate-pulse font-mono">
            <AlertTriangle className="w-3.5 h-3.5" />
            <span>CRITICAL OVERFLOW: {bottleneck.name.toUpperCase()} (+{activeHorizon === 'NOW' ? '3m' : activeHorizon + 'm'})</span>
          </div>
        ) : (
          <div className="flex items-center gap-1.5 text-emerald-400 font-medium text-xs font-mono">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>All Pathways Safe</span>
          </div>
        )}
      </div>

      {/* SVG Floor Plan Canvas */}
      <div className="flex-1 relative bg-[#090b0e] flex items-center justify-center p-4 overflow-hidden">
        <svg
          viewBox="0 0 720 460"
          className="w-full h-full max-h-[520px]"
          preserveAspectRatio="xMidYMid meet"
        >
          <defs>
            <marker
              id="flow-arrow-gold"
              viewBox="0 0 10 10"
              refX="6"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#d97706" />
            </marker>
          </defs>

          {/* Zones */}
          {zones.map((zone) => {
            const data = getZoneDisplay(zone);
            const isSelected = selectedZoneId === zone.zone_id;

            // Geometry coordinates
            let x = 0, y = 0, w = 0, h = 0;
            if (zone.zone_id === 'zone_a') { x = 40; y = 40; w = 220; h = 170; }
            else if (zone.zone_id === 'zone_b') { x = 300; y = 40; w = 380; h = 150; }
            else if (zone.zone_id === 'zone_c') { x = 40; y = 250; w = 220; h = 170; }
            else if (zone.zone_id === 'zone_d') { x = 300; y = 230; w = 240; h = 190; }
            else if (zone.zone_id === 'zone_e') { x = 570; y = 230; w = 110; h = 190; }

            // Theme colors based on risk
            let fillColor = 'rgba(16, 185, 129, 0.10)';
            let borderColor = '#10b981';
            let barColor = '#10b981';
            let pulseClass = '';

            if (data.risk === 'CRITICAL') {
              fillColor = 'rgba(239, 68, 68, 0.25)';
              borderColor = '#ef4444';
              barColor = '#ef4444';
              pulseClass = 'animate-pulse';
            } else if (data.risk === 'WARNING') {
              fillColor = 'rgba(245, 158, 11, 0.18)';
              borderColor = '#f59e0b';
              barColor = '#f59e0b';
            }

            return (
              <g
                key={zone.zone_id}
                onClick={() => onSelectZone(zone.zone_id)}
                className="cursor-pointer group"
              >
                {/* Zone Box */}
                <rect
                  x={x}
                  y={y}
                  width={w}
                  height={h}
                  rx="8"
                  fill={fillColor}
                  stroke={isSelected ? '#e2b342' : borderColor}
                  strokeWidth={isSelected ? '2.5' : '1.5'}
                  strokeDasharray={isSelected ? '4 2' : 'none'}
                  className={`${pulseClass} transition-all duration-300 group-hover:stroke-consoleAmber`}
                />

                {/* Zone Header Title */}
                <text
                  x={x + 16}
                  y={y + 36}
                  className="font-bold fill-white text-[15px] font-sans uppercase tracking-tight"
                >
                  {zone.name}
                </text>

                {/* Live Count & Load Ratio */}
                <text
                  x={x + 16}
                  y={y + 64}
                  className="font-mono text-[13px] fill-slate-300 font-bold"
                >
                  {data.count} / {data.cap} <tspan fill={borderColor}>({data.pct}%)</tspan>
                </text>

                {/* Capacity Progress Bar */}
                <rect
                  x={x + 16}
                  y={y + 80}
                  width={w - 32}
                  height="6"
                  rx="3"
                  fill="#181c24"
                />
                <rect
                  x={x + 16}
                  y={y + 80}
                  width={Math.min(w - 32, ((w - 32) * Math.min(100, data.pct)) / 100)}
                  height="6"
                  rx="3"
                  fill={barColor}
                />

                {/* Risk Tag */}
                <text
                  x={x + 16}
                  y={y + 112}
                  className="font-mono text-[11px] font-semibold"
                  fill={borderColor}
                >
                  {data.risk === 'CRITICAL' ? '● CRITICAL SURGE' : 
                   data.risk === 'WARNING' ? '▲ ELEVATED LOAD' : '✓ NORMAL FLOW'}
                </text>

                {/* Click Hint */}
                <text
                  x={x + 16}
                  y={y + 134}
                  className="font-mono text-[10px] fill-slate-500 group-hover:fill-consoleAmber transition-colors"
                >
                  Click to inspect camera →
                </text>
              </g>
            );
          })}

          {/* Clean Animated Flow Vectors */}
          {/* Transition: Food Court (Zone B) -> Main Stage (Zone A) */}
          <path
            d="M 300,110 C 275,110 275,110 252,110"
            fill="none"
            stroke="#d97706"
            strokeWidth="3"
            className="flow-anim"
            markerEnd="url(#flow-arrow-gold)"
          />
          <text x="260" y="100" fill="#d97706" className="font-mono text-[10px] font-bold">
            +18/m
          </text>

          {/* Transition: Registration (Zone C) -> Exhibition (Zone D) */}
          <path
            d="M 260,335 C 280,335 280,335 292,335"
            fill="none"
            stroke="#d97706"
            strokeWidth="2"
            className="flow-anim"
            markerEnd="url(#flow-arrow-gold)"
          />

          {/* Transition: Exhibition (Zone D) -> Main Stage (Zone A) */}
          <path
            d="M 300,280 C 270,280 270,190 252,175"
            fill="none"
            stroke="#d97706"
            strokeWidth="2"
            className="flow-anim"
            markerEnd="url(#flow-arrow-gold)"
          />

          {/* Transition: Exhibition (Zone D) -> Exit Gate (Zone E) */}
          <path
            d="M 540,325 C 555,325 555,325 562,325"
            fill="none"
            stroke="#d97706"
            strokeWidth="2.5"
            className="flow-anim"
            markerEnd="url(#flow-arrow-gold)"
          />
        </svg>
      </div>

      {/* Prominent, Clean Time Scrubber Bar at Bottom */}
      <div className="h-14 bg-inset border-t border-borderPri px-6 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 text-slate-300 font-mono text-xs uppercase font-bold">
            <Clock className="w-4 h-4 text-consoleAmber" />
            <span>Forecast Horizon:</span>
          </div>

          <div className="flex items-center bg-canvas border border-borderPri rounded-lg p-1">
            {[
              { id: 'NOW', label: 'Now' },
              { id: '1', label: 'In 1 min' },
              { id: '3', label: 'In 3 mins' },
              { id: '5', label: 'In 5 mins' }
            ].map(item => (
              <button
                key={item.id}
                onClick={() => setActiveHorizon(item.id)}
                className={`px-4 py-1.5 rounded-md text-xs font-mono font-bold transition-all ${
                  activeHorizon === item.id
                    ? 'bg-consoleAmber text-black shadow-md'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>

        <div className="text-xs font-mono text-slate-400 hidden sm:block">
          Click any zone to inspect live camera & adjust capacity
        </div>
      </div>
    </div>
  );
}
