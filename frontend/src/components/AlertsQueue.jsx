import React from 'react';
import { ShieldAlert, CheckCircle, Clock, ArrowRight } from 'lucide-react';

export default function AlertsQueue({ alerts = [], onAcknowledge }) {
  const activeAlerts = alerts.filter(a => !a.acknowledged);
  const acknowledgedAlerts = alerts.filter(a => a.acknowledged);

  return (
    <div className="bg-panel border border-borderPri rounded flex flex-col h-full overflow-hidden select-none">
      {/* Header */}
      <div className="h-8 bg-inset border-b border-borderPri px-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-3.5 h-3.5 text-consoleGold" />
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
            Tactical Recommendations & Security Alerts
          </span>
        </div>
        <div className="font-mono text-[10px]">
          <span className="text-red-400 font-bold">{activeAlerts.length} ACTION REQUIRED</span>
        </div>
      </div>

      {/* Alert Feed */}
      <div className="flex-1 p-2.5 overflow-y-auto space-y-2">
        {activeAlerts.length === 0 && acknowledgedAlerts.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center p-4 text-slate-500 font-mono text-xs">
            <CheckCircle className="w-8 h-8 text-emerald-500/50 mb-2" />
            <div className="text-slate-300 font-bold uppercase">All Pathways Nominal</div>
            <div className="text-[11px] mt-0.5">No bottleneck interventions currently required.</div>
          </div>
        )}

        {/* Active Unacknowledged Alerts */}
        {activeAlerts.map((alert) => {
          const isCritical = alert.severity === 'CRITICAL';

          return (
            <div
              key={alert.id}
              className={`p-2.5 rounded border transition-all ${
                isCritical
                  ? 'bg-red-950/25 border-red-500/60 critical-pulse'
                  : 'bg-amber-950/20 border-amber-500/50'
              }`}
            >
              {/* Alert Header */}
              <div className="flex items-center justify-between font-mono text-[11px]">
                <div className="flex items-center gap-2">
                  <span
                    className={`px-1.5 py-0.2 rounded text-[9px] font-bold uppercase tracking-wider ${
                      isCritical
                        ? 'bg-red-500 text-black font-extrabold'
                        : 'bg-amber-500 text-black font-extrabold'
                    }`}
                  >
                    {alert.severity}
                  </span>
                  <span className="font-bold text-white uppercase tracking-tight">
                    {alert.zone_name}
                  </span>
                </div>
                <div className="flex items-center gap-1 text-[10px] text-slate-400">
                  <Clock className="w-3 h-3 text-consoleAmber" />
                  <span className="text-consoleAmber font-bold">
                    T - {alert.time_to_event_min} MIN
                  </span>
                </div>
              </div>

              {/* Headline */}
              <div className="mt-1 text-xs font-semibold text-slate-100 font-sans">
                {alert.headline}
              </div>

              {/* Action Directive */}
              <div className="mt-1 text-[11px] text-slate-300 font-sans leading-relaxed bg-black/30 p-1.5 rounded border border-borderSub flex items-start gap-1.5">
                <ArrowRight className="w-3.5 h-3.5 text-consoleAmber flex-shrink-0 mt-0.5" />
                <span>{alert.action}</span>
              </div>

              {/* Footer with Acknowledge Button */}
              <div className="mt-2 flex items-center justify-between font-mono text-[10px]">
                <span className="text-slate-500">ID: {alert.id}</span>
                <button
                  onClick={() => onAcknowledge(alert.id)}
                  className="px-2 py-0.5 bg-inset hover:bg-active border border-borderPri hover:border-consoleAmber text-slate-200 hover:text-white rounded transition-colors uppercase font-bold"
                >
                  ✓ Acknowledge & Dispatch
                </button>
              </div>
            </div>
          );
        })}

        {/* Acknowledged Alerts Section */}
        {acknowledgedAlerts.map((alert) => (
          <div
            key={alert.id}
            className="p-2 rounded border border-borderSub bg-inset/40 opacity-60 font-mono text-xs"
          >
            <div className="flex items-center justify-between text-[10px] text-slate-400">
              <span className="line-through">{alert.headline}</span>
              <span className="text-emerald-500 font-semibold">✓ ACKNOWLEDGED</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
