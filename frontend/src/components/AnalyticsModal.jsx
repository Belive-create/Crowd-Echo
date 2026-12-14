import React, { useState, useEffect } from 'react';
import {
  AreaChart, Area, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts';
import { X, BarChart3 } from 'lucide-react';

export default function AnalyticsModal({ isOpen, onClose, liveState }) {
  const [activeTab, setActiveTab] = useState('occupancy');
  const [series, setSeries] = useState([]);
  const [benchmarks, setBenchmarks] = useState([]);

  useEffect(() => {
    if (!isOpen) return;
    fetch('/api/history')
      .then((r) => r.json())
      .then((d) => setSeries(d.series || []))
      .catch(() => {});

    fetch('/api/videos/benchmarks')
      .then((r) => r.json())
      .then((d) => setBenchmarks(d.benchmarks || []))
      .catch(() => {});
  }, [isOpen]);

  if (!isOpen) return null;

  const historyData = series.length > 0
    ? series.map((pt) => ({
        time: pt.time,
        main_stage: pt.zone_a_count ?? 0,
        food_court: pt.zone_b_count ?? 0,
        exhibition: pt.zone_d_count ?? 0,
        exit_gate: pt.zone_e_count ?? 0,
        capacity_main: pt.zone_a_capacity ?? 250
      }))
    : (liveState?.zones || []).length > 0
    ? [{
        time: 'Now',
        main_stage: liveState.zones.find((z) => z.zone_id === 'zone_a')?.current_count ?? 0,
        food_court: liveState.zones.find((z) => z.zone_id === 'zone_b')?.current_count ?? 0,
        exhibition: liveState.zones.find((z) => z.zone_id === 'zone_d')?.current_count ?? 0,
        exit_gate: liveState.zones.find((z) => z.zone_id === 'zone_e')?.current_count ?? 0,
        capacity_main: liveState.zones.find((z) => z.zone_id === 'zone_a')?.capacity ?? 250
      }]
    : [];

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-panel border border-borderPri w-full max-w-4xl rounded shadow-2xl flex flex-col overflow-hidden max-h-[90vh]">
        {/* Modal Header */}
        <div className="h-10 bg-inset border-b border-borderPri px-4 flex items-center justify-between flex-shrink-0">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-consoleGold" />
            <span className="font-bold text-xs uppercase tracking-wider text-white">
              Event Analytics & Predictive Flow Forensics
            </span>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white p-1 rounded hover:bg-active"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Tab Controls */}
        <div className="bg-inset border-b border-borderPri px-4 py-2 flex items-center gap-2 font-mono text-xs">
          <button
            onClick={() => setActiveTab('occupancy')}
            className={`px-3 py-1 rounded transition-colors ${
              activeTab === 'occupancy'
                ? 'bg-consoleAmber text-black font-bold'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            OCCUPANCY HISTORY (SQLITE)
          </button>
          <button
            onClick={() => setActiveTab('accuracy')}
            className={`px-3 py-1 rounded transition-colors ${
              activeTab === 'accuracy'
                ? 'bg-consoleAmber text-black font-bold'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            VIDEO MODEL ACCURACY RUNS ({benchmarks.length})
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-4 flex-1 overflow-y-auto">
          {activeTab === 'occupancy' && (
            <div>
              <div className="text-xs text-slate-400 font-mono mb-3">
                Live SQLite telemetry history ({historyData.length} recent snapshots). Dashed red line indicates Main Stage capacity threshold.
              </div>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={historyData}>
                    <defs>
                      <linearGradient id="colorMain" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#ef4444" stopOpacity={0.4}/>
                        <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
                      </linearGradient>
                      <linearGradient id="colorFood" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.4}/>
                        <stop offset="95%" stopColor="#f59e0b" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1f2430" />
                    <XAxis dataKey="time" stroke="#6b7280" style={{ fontSize: '11px', fontFamily: 'monospace' }} />
                    <YAxis stroke="#6b7280" style={{ fontSize: '11px', fontFamily: 'monospace' }} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#13161c', borderColor: '#2b3140', fontSize: '12px' }}
                    />
                    <Legend wrapperStyle={{ fontSize: '11px', fontFamily: 'monospace' }} />
                    <Line type="monotone" dataKey="capacity_main" name="Main Stage Cap" stroke="#ef4444" strokeDasharray="5 5" strokeWidth={2} dot={false} />
                    <Area type="monotone" dataKey="main_stage" name="Main Stage" stroke="#ef4444" fillOpacity={1} fill="url(#colorMain)" />
                    <Area type="monotone" dataKey="food_court" name="Food Court" stroke="#f59e0b" fillOpacity={1} fill="url(#colorFood)" />
                    <Line type="monotone" dataKey="exhibition" name="Exhibition" stroke="#10b981" strokeWidth={1.5} dot={false} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {activeTab === 'accuracy' && (
            <div>
              <div className="text-xs text-slate-400 font-mono mb-3">
                Recorded prototype accuracy evaluations from uploaded camera recordings (YOLOv8n + ByteTrack + Prediction Engine).
              </div>
              {benchmarks.length === 0 ? (
                <div className="bg-inset border border-borderPri rounded p-6 text-center font-mono text-xs text-slate-400">
                  No video accuracy tests recorded yet. Open <span className="text-consoleAmber font-bold">Test Video</span> in the top bar to upload a recording and evaluate model accuracy.
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left font-mono text-xs border border-borderPri">
                    <thead className="bg-inset text-slate-400 uppercase text-[10px]">
                      <tr>
                        <th className="p-2 border-b border-borderPri">Recording</th>
                        <th className="p-2 border-b border-borderPri">Zone</th>
                        <th className="p-2 border-b border-borderPri text-right">Avg / Max</th>
                        <th className="p-2 border-b border-borderPri text-right">YOLO Conf</th>
                        <th className="p-2 border-b border-borderPri text-right">Counting Acc</th>
                        <th className="p-2 border-b border-borderPri text-right">Forecast Acc</th>
                        <th className="p-2 border-b border-borderPri text-right">FPS</th>
                      </tr>
                    </thead>
                    <tbody>
                      {benchmarks.map((row) => (
                        <tr key={row.id} className="border-b border-borderSub hover:bg-inset/50">
                          <td className="p-2 font-bold text-white">{row.video_name}</td>
                          <td className="p-2 text-slate-400">{row.focus_zone_id || 'ALL'}</td>
                          <td className="p-2 text-right tabular-nums text-slate-300">{row.avg_detected} / {row.max_detected}</td>
                          <td className="p-2 text-right tabular-nums text-slate-200">{row.avg_confidence_pct}%</td>
                          <td className="p-2 text-right tabular-nums text-consoleGold">
                            {row.counting_accuracy_pct !== null && row.counting_accuracy_pct !== undefined
                              ? `${row.counting_accuracy_pct}%`
                              : '—'}
                          </td>
                          <td className="p-2 text-right tabular-nums text-emerald-400 font-bold">{row.forecast_accuracy_pct}%</td>
                          <td className="p-2 text-right tabular-nums text-slate-300">{row.avg_fps}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="h-10 bg-inset border-t border-borderPri px-4 flex items-center justify-between font-mono text-[11px] text-slate-400">
          <span>DATA PERSISTED: SQLite d:\Crowd echo\data\crowdecho.db</span>
          <button
            onClick={onClose}
            className="px-3 py-1 bg-active hover:bg-consoleAmber hover:text-black rounded text-slate-200 transition-colors uppercase font-bold"
          >
            Close Forensics
          </button>
        </div>
      </div>
    </div>
  );
}
