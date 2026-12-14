import React, { useState } from 'react';
import { X, Camera, Video, Upload } from 'lucide-react';

export default function CameraDrawer({
  isOpen,
  onClose,
  zone,
  camData,
  isSimulation = true,
  onOpenVideoTest
}) {
  const [streamMode, setStreamMode] = useState('auto'); // 'auto', 'mjpeg', 'hud'
  if (!isOpen || !zone) return null;

  const showMjpeg = (!isSimulation && streamMode === 'auto') || streamMode === 'mjpeg';
  const detections = camData?.detections || [];
  const fps = camData?.fps || 24.0;
  const loadPct = Math.round((zone.current_count / (zone.capacity || 1)) * 100);

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs transition-opacity animate-in fade-in duration-200">
      {/* Backdrop click to close */}
      <div className="absolute inset-0" onClick={onClose} />

      {/* Slide-over panel */}
      <div className="relative w-full max-w-lg bg-panel border-l border-borderPri h-full flex flex-col shadow-2xl z-10 animate-in slide-in-from-right duration-300">
        {/* Drawer Header */}
        <div className="h-12 bg-inset border-b border-borderPri px-4 flex items-center justify-between flex-shrink-0">
          <div className="flex items-center gap-2">
            <Camera className="w-4 h-4 text-consoleAmber" />
            <span className="font-bold text-sm text-white uppercase">
              {zone.name}
            </span>
            <span className="text-[10px] font-mono text-slate-400 bg-canvas px-1.5 py-0.5 rounded border border-borderPri">
              {zone.camera_id || 'CAM-01'}
            </span>
          </div>

          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white p-1 rounded hover:bg-active transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Camera Viewport */}
        <div className="relative aspect-video bg-black flex items-center justify-center overflow-hidden border-b border-borderPri">
          {showMjpeg ? (
            <img
              src={`/api/stream/${zone.zone_id}`}
              alt="Live Camera Feed"
              className="w-full h-full object-contain"
              onError={() => setStreamMode('hud')}
            />
          ) : (
            <div className="w-full h-full relative bg-[#090b0e] flex items-center justify-center">
              <svg viewBox="0 0 640 400" className="w-full h-full object-cover">
                <rect width="640" height="400" fill="#090b0e" />
                <line x1="100" y1="400" x2="240" y2="150" stroke="#1c212c" strokeWidth="1" />
                <line x1="540" y1="400" x2="400" y2="150" stroke="#1c212c" strokeWidth="1" />
                <rect x="180" y="60" width="280" height="90" fill="none" stroke="#2a3245" strokeWidth="1.5" strokeDasharray="3 3" />
                
                {detections.map((det, i) => {
                  const [x, y, w, h] = det.bbox;
                  return (
                    <g key={det.track_id || i}>
                      <rect x={x} y={y} width={w} height={h} fill="rgba(16, 185, 129, 0.15)" stroke="#10b981" strokeWidth="1.2" />
                      <text x={x + 2} y={y - 4} fill="#10b981" className="font-mono text-[8px] font-bold">
                        {det.track_id}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>
          )}

          {/* Feed Overlay Badge */}
          <div className="absolute top-2 left-2 bg-black/80 border border-borderPri px-2 py-0.5 rounded font-mono text-[10px] text-white flex items-center gap-1.5 backdrop-blur-sm">
            <span className="w-2 h-2 rounded-full bg-red-500 animate-ping"></span>
            <span>{fps} FPS (CPU)</span>
            <span className="text-slate-500">•</span>
            <span className="text-emerald-400">YOLOv8n Active</span>
          </div>

          <button
            onClick={() => setStreamMode(showMjpeg ? 'hud' : 'mjpeg')}
            className="absolute bottom-2 right-2 bg-black/80 hover:bg-active border border-borderPri px-2 py-1 rounded font-mono text-[9px] text-slate-300 flex items-center gap-1 backdrop-blur-sm"
          >
            <Video className="w-3 h-3 text-consoleAmber" />
            <span>{showMjpeg ? 'Switch to HUD' : 'Switch to Video'}</span>
          </button>
        </div>

        {/* Zone Statistics & Controls */}
        <div className="p-4 space-y-4 flex-1 overflow-y-auto font-mono text-xs">
          {/* Capacity Progress */}
          <div className="bg-inset border border-borderPri p-3 rounded">
            <div className="flex justify-between items-baseline mb-1">
              <span className="text-slate-400 text-[11px] uppercase">Live Capacity Load</span>
              <span className="text-white font-bold text-sm">
                {zone.current_count} / {zone.capacity} ({loadPct}%)
              </span>
            </div>
            <div className="w-full h-2 bg-canvas rounded-full overflow-hidden">
              <div
                className={`h-full transition-all duration-300 ${
                  loadPct >= 90 ? 'bg-red-500' : loadPct >= 70 ? 'bg-amber-500' : 'bg-emerald-500'
                }`}
                style={{ width: `${Math.min(100, loadPct)}%` }}
              />
            </div>
          </div>

          {/* Forecast Predictions */}
          <div>
            <div className="text-slate-400 text-[11px] uppercase tracking-wider mb-2">
              Short-Term Forecast
            </div>
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="bg-inset border border-borderPri p-2.5 rounded">
                <div className="text-slate-500 text-[10px]">+1 MIN</div>
                <div className="text-base font-bold text-white mt-0.5">{zone.predictions?.['1']}</div>
              </div>
              <div className={`p-2.5 rounded border ${
                zone.predictions?.['3'] >= zone.capacity ? 'bg-red-950/40 border-red-500 text-red-400' : 'bg-inset border-borderPri text-white'
              }`}>
                <div className="text-slate-500 text-[10px]">+3 MIN</div>
                <div className="text-base font-bold mt-0.5">{zone.predictions?.['3']}</div>
              </div>
              <div className="bg-inset border border-borderPri p-2.5 rounded">
                <div className="text-slate-500 text-[10px]">+5 MIN</div>
                <div className="text-base font-bold text-white mt-0.5">{zone.predictions?.['5']}</div>
              </div>
            </div>
          </div>

          {/* Velocity & Rates */}
          <div className="bg-inset border border-borderPri p-3 rounded flex items-center justify-between text-slate-300">
            <div>
              <span className="text-slate-500 text-[10px] block">INFLOW</span>
              <span className="text-white font-bold">+{zone.inflow_per_min}/min</span>
            </div>
            <div>
              <span className="text-slate-500 text-[10px] block">OUTFLOW</span>
              <span className="text-white font-bold">-{zone.outflow_per_min}/min</span>
            </div>
            <div>
              <span className="text-slate-500 text-[10px] block">NET FLOW</span>
              <span className={zone.inflow_per_min > zone.outflow_per_min ? 'text-amber-400 font-bold' : 'text-emerald-400 font-bold'}>
                {Math.round((zone.inflow_per_min - zone.outflow_per_min) * 10) / 10}/min
              </span>
            </div>
          </div>

          {/* Upload / Test Camera Recording for this Zone */}
          {onOpenVideoTest && (
            <button
              onClick={() => {
                onClose();
                onOpenVideoTest(zone.zone_id);
              }}
              className="w-full py-2 px-3 bg-inset hover:bg-active border border-borderPri hover:border-consoleAmber rounded text-consoleGold font-bold flex items-center justify-center gap-2 transition-colors"
            >
              <Upload className="w-3.5 h-3.5 text-consoleAmber" />
              <span>Upload Camera Recording & Test Accuracy</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
