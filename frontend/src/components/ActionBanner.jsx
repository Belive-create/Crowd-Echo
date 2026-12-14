import React from 'react';
import { AlertCircle, ArrowRight, Check, Video } from 'lucide-react';

export default function ActionBanner({
  alert,
  onAcknowledge,
  onOpenZoneCamera
}) {
  if (!alert) return null;

  const isCritical = alert.severity === 'CRITICAL';

  return (
    <div className={`p-4 rounded-lg border transition-all shadow-lg flex flex-col md:flex-row items-start md:items-center justify-between gap-4 select-none ${
      isCritical
        ? 'bg-red-950/40 border-red-500/60 shadow-red-950/20'
        : 'bg-amber-950/30 border-amber-500/50 shadow-amber-950/20'
    }`}>
      {/* Alert Headline & Action Directive */}
      <div className="flex items-start gap-3 flex-1">
        <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5 ${
          isCritical ? 'bg-red-500/20 text-red-400' : 'bg-amber-500/20 text-amber-400'
        }`}>
          <AlertCircle className="w-5 h-5" />
        </div>

        <div>
          <div className="flex items-center gap-2">
            <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
              isCritical ? 'bg-red-500 text-black' : 'bg-amber-500 text-black'
            }`}>
              {alert.severity} ACTION REQUIRED
            </span>
            <span className="text-xs font-mono text-slate-400">
              T - {alert.time_to_event_min} MINS
            </span>
          </div>

          <div className="text-sm font-bold text-white mt-1">
            {alert.headline}
          </div>

          <div className="text-xs text-slate-300 mt-1 flex items-center gap-1.5 leading-relaxed">
            <ArrowRight className="w-3.5 h-3.5 text-consoleAmber flex-shrink-0" />
            <span>{alert.action}</span>
          </div>
        </div>
      </div>

      {/* Buttons */}
      <div className="flex items-center gap-2 flex-shrink-0 self-end md:self-center font-mono text-xs">
        <button
          onClick={() => onOpenZoneCamera(alert.zone_id)}
          className="px-3 py-1.5 bg-inset hover:bg-active border border-borderPri hover:border-consoleAmber rounded text-slate-200 transition-colors flex items-center gap-1.5"
        >
          <Video className="w-3.5 h-3.5 text-consoleAmber" />
          <span>View Feed</span>
        </button>

        <button
          onClick={() => onAcknowledge(alert.id)}
          className={`px-4 py-1.5 rounded font-bold transition-all flex items-center gap-1.5 ${
            isCritical
              ? 'bg-red-500 hover:bg-red-600 text-black'
              : 'bg-amber-500 hover:bg-amber-600 text-black'
          }`}
        >
          <Check className="w-4 h-4 stroke-[3]" />
          <span>Mark as Handled</span>
        </button>
      </div>
    </div>
  );
}
