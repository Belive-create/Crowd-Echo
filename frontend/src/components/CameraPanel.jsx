import React, { useState } from 'react';
import { Camera, Radio, Eye, Video } from 'lucide-react';

export default function CameraPanel({
  camData,
  activeCamId,
  setActiveCamId,
  isSimulation = true
}) {
  const [streamMode, setStreamMode] = useState('auto'); // 'auto', 'mjpeg', 'hud'
  const detections = camData?.detections || [];
  const fps = camData?.fps || 24.0;
  const activeTracks = camData?.active_tracks_count || detections.length;

  const cameras = [
    { id: 'zone_a', cam: 'CAM-01', label: 'Main Stage' },
    { id: 'zone_b', cam: 'CAM-02', label: 'Food Court' },
    { id: 'zone_c', cam: 'CAM-03', label: 'Registration' },
    { id: 'zone_d', cam: 'CAM-04', label: 'Exhibition' },
    { id: 'zone_e', cam: 'CAM-05', label: 'Exit Gate' }
  ];

  const showMjpeg = (!isSimulation && streamMode === 'auto') || streamMode === 'mjpeg';

  return (
    <div className="bg-panel border border-borderPri rounded flex flex-col h-full overflow-hidden select-none">
      {/* Panel Header & Camera Switcher */}
      <div className="h-8 bg-inset border-b border-borderPri px-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-2">
          <Camera className="w-3.5 h-3.5 text-consoleGold" />
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
            Vision Feed — YOLOv8n + ByteTrack
          </span>
        </div>

        {/* View Toggle & Camera Selector Pills */}
        <div className="flex items-center gap-1.5 font-mono text-[10px]">
          <button
            onClick={() => setStreamMode(showMjpeg ? 'hud' : 'mjpeg')}
            title="Toggle between MJPEG Video Stream and Vector HUD"
            className="px-1.5 py-0.5 rounded bg-inset border border-borderPri hover:border-consoleAmber text-slate-300 text-[9px] flex items-center gap-1"
          >
            <Video className="w-3 h-3 text-consoleAmber" />
            <span>{showMjpeg ? 'FEED: MJPEG' : 'FEED: HUD'}</span>
          </button>

          <div className="flex items-center gap-0.5">
            {cameras.map((c) => (
              <button
                key={c.id}
                onClick={() => setActiveCamId(c.id)}
                className={`px-1.5 py-0.5 rounded transition-all ${
                  activeCamId === c.id
                    ? 'bg-consoleAmber text-black font-bold'
                    : 'bg-canvas text-slate-400 hover:text-white border border-borderPri'
                }`}
              >
                {c.cam}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Camera Viewport Canvas */}
      <div className="flex-1 bg-black relative flex items-center justify-center overflow-hidden">
        {showMjpeg ? (
          /* Live MJPEG Stream from Backend OpenCV Pipeline */
          <div className="w-full h-full relative flex items-center justify-center bg-black">
            <img
              src={`/api/stream/${activeCamId}`}
              alt="Live CV MJPEG Stream"
              className="w-full h-full object-contain"
              onError={() => setStreamMode('hud')}
            />
          </div>
        ) : (
          /* High-Contrast Vector HUD Canvas */
          <div className="w-full h-full relative bg-[#07080a] flex items-center justify-center">
            <svg viewBox="0 0 640 400" className="w-full h-full object-cover">
              <rect width="640" height="400" fill="#08090d" />
              
              {/* Floor perspective guide lines */}
              <line x1="100" y1="400" x2="240" y2="150" stroke="#161a24" strokeWidth="1" />
              <line x1="540" y1="400" x2="400" y2="150" stroke="#161a24" strokeWidth="1" />
              <line x1="20" y1="260" x2="620" y2="260" stroke="#121620" strokeWidth="1" strokeDasharray="4 4" />

              {/* Corridor Boundary */}
              <rect x="180" y="60" width="280" height="90" fill="none" stroke="#2a3245" strokeWidth="1.5" strokeDasharray="3 3" />
              <text x="190" y="80" fill="#586580" className="font-mono text-[10px]">ZONE BOUNDARY CORRIDOR</text>

              {/* Pedestrian Bounding Boxes & Tracking Vectors */}
              {detections.map((det, i) => {
                const [x, y, w, h] = det.bbox;
                const [vx, vy] = det.velocity || [0, 0];
                const isSurging = vx > 1.2 || vy > 0.8;

                return (
                  <g key={det.track_id || i}>
                    <rect
                      x={x}
                      y={y}
                      width={w}
                      height={h}
                      fill={isSurging ? 'rgba(245, 158, 11, 0.15)' : 'rgba(16, 185, 129, 0.12)'}
                      stroke={isSurging ? '#f59e0b' : '#10b981'}
                      strokeWidth="1.2"
                    />

                    {/* Corner brackets */}
                    <line x1={x} y1={y} x2={x + 6} y2={y} stroke="#fff" strokeWidth="1.5" />
                    <line x1={x} y1={y} x2={x} y2={y + 6} stroke="#fff" strokeWidth="1.5" />
                    <line x1={x + w} y1={y + h} x2={x + w - 6} y2={y + h} stroke="#fff" strokeWidth="1.5" />
                    <line x1={x + w} y1={y + h} x2={x + w} y2={y + h - 6} stroke="#fff" strokeWidth="1.5" />

                    {/* Track ID & Confidence Pill */}
                    <rect x={x} y={y - 14} width={w + 8} height={12} fill="#13161c" stroke="#2b3140" strokeWidth="0.8" />
                    <text x={x + 2} y={y - 5} fill={isSurging ? '#f59e0b' : '#10b981'} className="font-mono text-[8px] font-bold">
                      {det.track_id}
                    </text>

                    {/* Velocity Vector Arrow */}
                    <line
                      x1={x + w / 2}
                      y1={y + h / 2}
                      x2={x + w / 2 + vx * 12}
                      y2={y + h / 2 + vy * 12}
                      stroke={isSurging ? '#f59e0b' : '#10b981'}
                      strokeWidth="1.5"
                    />
                    <circle cx={x + w / 2 + vx * 12} cy={y + h / 2 + vy * 12} r="1.5" fill="#fff" />
                  </g>
                );
              })}
            </svg>
          </div>
        )}

        {/* Top-Left Telemetry HUD */}
        <div className="absolute top-2 left-2 bg-inset/90 border border-borderPri px-2 py-1 rounded font-mono text-[10px] flex items-center gap-2 backdrop-blur-sm z-10">
          <span className="w-2 h-2 rounded-full bg-red-500 animate-ping"></span>
          <span className="text-white font-bold">{camData?.camera_id || 'CAM-01'}</span>
          <span className="text-slate-400">|</span>
          <span className="text-consoleAmber">{camData?.zone_name || 'MAIN STAGE'}</span>
          <span className="text-slate-400">|</span>
          <span className="text-emerald-400 font-bold tabular-nums">{fps} FPS</span>
          <span className="text-slate-400">|</span>
          <span className="text-slate-300 tabular-nums">TRACKS: {activeTracks}</span>
        </div>

        {/* Bottom-Right Verification Badge */}
        <div className="absolute bottom-2 right-2 bg-inset/90 border border-borderPri px-2 py-0.5 rounded font-mono text-[9px] uppercase backdrop-blur-sm z-10">
          {isSimulation ? (
            <span className="text-amber-400 font-bold flex items-center gap-1">
              <span>SIMULATED PEDESTRIAN STREAM</span>
            </span>
          ) : (
            <span className="text-emerald-400 font-bold flex items-center gap-1">
              <span>● LIVE YOLOv8n VIDEO FEED</span>
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
