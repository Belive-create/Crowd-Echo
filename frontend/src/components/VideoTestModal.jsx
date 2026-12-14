import React, { useState, useEffect, useRef } from 'react';
import {
  X, Upload, Play, CheckCircle2, Activity, Target, Cpu, Eye, Film, AlertTriangle, Radio
} from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts';

const ZONES_LIST = [
  { id: 'ALL', label: 'All 5 Zones (Multi-Zone Polygons)' },
  { id: 'zone_a', label: 'Zone A — Main Stage (Single Camera)' },
  { id: 'zone_b', label: 'Zone B — Food Court (Single Camera)' },
  { id: 'zone_c', label: 'Zone C — Registration (Single Camera)' },
  { id: 'zone_d', label: 'Zone D — Exhibition (Single Camera)' },
  { id: 'zone_e', label: 'Zone E — Exit Gate (Single Camera)' }
];

export default function VideoTestModal({
  isOpen,
  onClose,
  initialZoneId = 'ALL',
  onVideoActivated
}) {
  const [videos, setVideos] = useState([]);
  const [selectedVideo, setSelectedVideo] = useState('sample_pedestrians.mp4');
  const [focusZone, setFocusZone] = useState(initialZoneId || 'ALL');
  const [groundTruth, setGroundTruth] = useState('');
  const [sampleStride, setSampleStride] = useState(5);

  const [uploading, setUploading] = useState(false);
  const [runningTest, setRunningTest] = useState(false);
  const [activatingLive, setActivatingLive] = useState(false);
  const [streamUrl, setStreamUrl] = useState('');
  const [connectingStream, setConnectingStream] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [statusMsg, setStatusMsg] = useState('');

  const [report, setReport] = useState(null);
  const [history, setHistory] = useState([]);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (initialZoneId) {
      setFocusZone(initialZoneId);
    }
  }, [initialZoneId]);

  const fetchVideosAndHistory = async () => {
    try {
      const [vRes, bRes] = await Promise.all([
        fetch('/api/videos'),
        fetch('/api/videos/benchmarks')
      ]);
      if (vRes.ok) {
        const vData = await vRes.json();
        setVideos(vData.videos || []);
        if (vData.active_video) {
          setSelectedVideo(vData.active_video);
        }
      }
      if (bRes.ok) {
        const bData = await bRes.json();
        const runs = bData.benchmarks || [];
        setHistory(runs);
        if (!report && runs.length > 0) {
          setReport(runs[0]);
        }
      }
    } catch (e) {
      console.warn('Failed to fetch video list:', e);
    }
  };

  useEffect(() => {
    if (isOpen) {
      setErrorMsg('');
      setStatusMsg('');
      fetchVideosAndHistory();
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleFileUpload = async (file) => {
    if (!file) return;
    setErrorMsg('');
    setStatusMsg('');
    setUploading(true);

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('focus_zone_id', focusZone);
      formData.append('activate_live', 'false');

      const res = await fetch('/api/videos/upload', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Upload failed');
      }

      setSelectedVideo(data.video_name);
      setStatusMsg(
        `Uploaded "${data.video_name}" (${data.width}x${data.height}, ${data.duration_sec}s @ ${data.fps} FPS). Ready to stream or test.`
      );
      await fetchVideosAndHistory();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleRunBenchmark = async () => {
    if (!selectedVideo) return;
    setErrorMsg('');
    setStatusMsg('');
    setRunningTest(true);

    try {
      const gtVal = groundTruth.trim() !== '' ? parseInt(groundTruth, 10) : null;
      const res = await fetch('/api/videos/benchmark', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          video_name: selectedVideo,
          focus_zone_id: focusZone === 'ALL' ? null : focusZone,
          ground_truth_count: Number.isNaN(gtVal) ? null : gtVal,
          sample_stride: sampleStride
        })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Accuracy benchmark failed');
      }
      setReport(data);
      setStatusMsg(`Benchmark complete for "${data.video_name}" (${data.frames_analyzed} frames evaluated).`);
      await fetchVideosAndHistory();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setRunningTest(false);
    }
  };

  const handleStreamLive = async () => {
    if (!selectedVideo) return;
    setErrorMsg('');
    setActivatingLive(true);

    try {
      const res = await fetch('/api/videos/select', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          video_name: selectedVideo,
          focus_zone_id: focusZone === 'ALL' ? null : focusZone,
          activate_live: true
        })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Failed to activate live video stream');
      }
      if (onVideoActivated) {
        onVideoActivated(focusZone === 'ALL' ? 'zone_a' : focusZone, data.active_video);
      }
      onClose();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setActivatingLive(false);
    }
  };

  const handleConnectLiveCamera = async (overrideUrl = null) => {
    const targetUrl = (overrideUrl !== null ? overrideUrl : streamUrl).trim();
    if (!targetUrl) {
      setErrorMsg('Enter an RTSP/HTTP CCTV URL or 0 for laptop webcam.');
      return;
    }
    setErrorMsg('');
    setStatusMsg('');
    setConnectingStream(true);

    try {
      const res = await fetch('/api/videos/stream_source', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          source_url: targetUrl,
          focus_zone_id: focusZone === 'ALL' ? 'zone_a' : focusZone,
          activate_live: true
        })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Could not connect to live camera stream');
      }
      if (onVideoActivated) {
        onVideoActivated(focusZone === 'ALL' ? 'zone_a' : focusZone, data.active_video);
      }
      onClose();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setConnectingStream(false);
    }
  };

  const chartData = (report?.timeline || []).map((pt) => ({
    time: `${pt.time_sec}s`,
    detected: pt.detected_count,
    predicted: pt.predicted_next,
    actualFuture: pt.actual_future
  }));

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 select-none">
      <div className="bg-panel border border-borderPri w-full max-w-5xl rounded-lg shadow-2xl flex flex-col overflow-hidden max-h-[92vh]">
        {/* Header */}
        <div className="h-11 bg-inset border-b border-borderPri px-4 flex items-center justify-between flex-shrink-0">
          <div className="flex items-center gap-2.5">
            <Film className="w-4 h-4 text-consoleAmber" />
            <span className="font-bold text-xs uppercase tracking-wider text-white">
              Prototype Video Upload & Model Accuracy Lab (YOLOv8n + ByteTrack)
            </span>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white p-1 rounded hover:bg-active transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {/* Top Controls: Upload + Configuration */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            {/* Upload Dropzone */}
            <div className="lg:col-span-5 bg-inset border border-dashed border-borderPri hover:border-consoleAmber rounded-lg p-4 flex flex-col items-center justify-center text-center transition-colors">
              <input
                ref={fileInputRef}
                type="file"
                accept=".mp4,.avi,.mov,.mkv,.webm"
                className="hidden"
                onChange={(e) => handleFileUpload(e.target.files?.[0])}
              />
              <Upload className="w-7 h-7 text-consoleAmber mb-2" />
              <div className="text-xs font-bold text-white uppercase">
                Upload Camera Recording
              </div>
              <div className="text-[11px] font-mono text-slate-400 mt-1">
                MP4, AVI, MOV, MKV, WEBM • Saved locally on D:
              </div>
              <button
                onClick={() => fileInputRef.current?.click()}
                disabled={uploading}
                className="mt-3 px-4 py-1.5 bg-consoleAmber hover:bg-amber-500 text-black font-mono font-bold text-xs rounded transition-colors disabled:opacity-50"
              >
                {uploading ? 'UPLOADING...' : 'SELECT VIDEO FILE'}
              </button>
            </div>

            {/* Selection & Accuracy Test Parameters */}
            <div className="lg:col-span-7 bg-inset border border-borderPri rounded-lg p-4 space-y-3 font-mono text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[10px] text-slate-400 uppercase mb-1">
                    Active Recording
                  </label>
                  <select
                    value={selectedVideo}
                    onChange={(e) => setSelectedVideo(e.target.value)}
                    className="w-full bg-canvas border border-borderPri rounded px-2.5 py-1.5 text-consoleGold outline-none focus:border-consoleAmber"
                  >
                    {videos.map((v) => (
                      <option key={v.name} value={v.name}>
                        {v.name} ({v.duration_sec || 0}s, {v.size_mb} MB)
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[10px] text-slate-400 uppercase mb-1">
                    Zone Mapping Mode
                  </label>
                  <select
                    value={focusZone}
                    onChange={(e) => setFocusZone(e.target.value)}
                    className="w-full bg-canvas border border-borderPri rounded px-2.5 py-1.5 text-white outline-none focus:border-consoleAmber"
                  >
                    {ZONES_LIST.map((z) => (
                      <option key={z.id} value={z.id}>
                        {z.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[10px] text-slate-400 uppercase mb-1">
                    Ground-Truth Avg Headcount (Optional)
                  </label>
                  <input
                    type="number"
                    min="1"
                    placeholder="e.g. 22 (for counting accuracy %)"
                    value={groundTruth}
                    onChange={(e) => setGroundTruth(e.target.value)}
                    className="w-full bg-canvas border border-borderPri rounded px-2.5 py-1.5 text-white placeholder-slate-600 outline-none focus:border-consoleAmber tabular-nums"
                  />
                </div>

                <div>
                  <label className="block text-[10px] text-slate-400 uppercase mb-1">
                    CPU Frame-Skip Stride
                  </label>
                  <select
                    value={sampleStride}
                    onChange={(e) => setSampleStride(Number(e.target.value))}
                    className="w-full bg-canvas border border-borderPri rounded px-2.5 py-1.5 text-white outline-none focus:border-consoleAmber"
                  >
                    <option value={2}>Every 2 frames (High Precision)</option>
                    <option value={5}>Every 5 frames (Balanced CPU)</option>
                    <option value={10}>Every 10 frames (Fast Benchmark)</option>
                  </select>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <button
                  onClick={handleRunBenchmark}
                  disabled={runningTest || !selectedVideo}
                  className="px-4 py-1.5 bg-consoleAmber hover:bg-amber-500 text-black font-bold rounded flex items-center gap-1.5 transition-colors disabled:opacity-50"
                >
                  <Target className="w-3.5 h-3.5" />
                  <span>{runningTest ? 'RUNNING ACCURACY EVAL...' : 'RUN ACCURACY TEST'}</span>
                </button>

                <button
                  onClick={handleStreamLive}
                  disabled={activatingLive || !selectedVideo}
                  className="px-4 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white font-bold rounded flex items-center gap-1.5 transition-colors disabled:opacity-50"
                >
                  <Play className="w-3.5 h-3.5" />
                  <span>{activatingLive ? 'LOADING STREAM...' : 'STREAM LIVE ON CONSOLE'}</span>
                </button>
              </div>
            </div>
          </div>

          {/* Live CCTV / RTSP / Webcam Connector */}
          <div className="bg-inset border border-borderPri rounded-lg p-3 font-mono text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <div className="flex items-center gap-2 text-white font-bold uppercase text-[11px]">
                <Radio className="w-3.5 h-3.5 text-emerald-400" />
                <span>Connect Live Home CCTV / RTSP / Webcam (Localhost LAN)</span>
              </div>
              <button
                type="button"
                onClick={() => handleConnectLiveCamera('0')}
                disabled={connectingStream}
                className="px-2.5 py-1 bg-canvas hover:bg-active border border-borderPri hover:border-consoleAmber rounded text-[10px] text-consoleGold transition-colors disabled:opacity-50"
              >
                Use Laptop Webcam (0)
              </button>
            </div>

            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                value={streamUrl}
                onChange={(e) => setStreamUrl(e.target.value)}
                placeholder="rtsp://admin:password@192.168.1.108:554/cam/realmonitor?channel=1&subtype=1"
                className="flex-1 bg-canvas border border-borderPri rounded px-2.5 py-1.5 text-white placeholder-slate-600 outline-none focus:border-consoleAmber text-[11px]"
              />
              <button
                type="button"
                onClick={() => handleConnectLiveCamera()}
                disabled={connectingStream}
                className="px-4 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white font-bold rounded flex items-center justify-center gap-1.5 transition-colors disabled:opacity-50 whitespace-nowrap"
              >
                <Radio className="w-3.5 h-3.5" />
                <span>{connectingStream ? 'CONNECTING...' : 'CONNECT LIVE CCTV'}</span>
              </button>
            </div>
            <div className="text-[10px] text-slate-400 mt-1.5">
              CP Plus DVR/NVR: <span className="text-slate-300">rtsp://user:pass@DVR_IP:554/cam/realmonitor?channel=1&amp;subtype=1</span> (use <span className="text-consoleGold">subtype=1</span> for fast CPU detection)
            </div>
          </div>

          {/* Status / Error Feedback */}
          {errorMsg && (
            <div className="bg-red-950/40 border border-red-500/60 px-3 py-2 rounded font-mono text-xs text-red-300 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-red-400 flex-shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}
          {statusMsg && (
            <div className="bg-emerald-950/30 border border-emerald-500/40 px-3 py-2 rounded font-mono text-xs text-emerald-300 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
              <span>{statusMsg}</span>
            </div>
          )}

          {/* Benchmark Report Section */}
          {report && (
            <div className="space-y-4">
              {/* 4 KPI Metrics */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 font-mono">
                <div className="bg-inset border border-borderPri p-3 rounded">
                  <div className="text-[10px] text-slate-400 uppercase flex items-center gap-1">
                    <Target className="w-3 h-3 text-consoleAmber" />
                    <span>
                      {report.counting_accuracy_pct !== null && report.counting_accuracy_pct !== undefined
                        ? 'Counting Accuracy'
                        : 'Avg / Peak Detected'}
                    </span>
                  </div>
                  <div className="text-xl font-bold text-white mt-1 tabular-nums">
                    {report.counting_accuracy_pct !== null && report.counting_accuracy_pct !== undefined
                      ? `${report.counting_accuracy_pct}%`
                      : `${report.avg_detected} / ${report.max_detected}`}
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5">
                    {report.ground_truth_count
                      ? `GT: ${report.ground_truth_count} | Avg: ${report.avg_detected}`
                      : `Unique ByteTrack IDs: ${report.unique_tracks}`}
                  </div>
                </div>

                <div className="bg-inset border border-borderPri p-3 rounded">
                  <div className="text-[10px] text-slate-400 uppercase flex items-center gap-1">
                    <Activity className="w-3 h-3 text-emerald-400" />
                    <span>Forecast Accuracy</span>
                  </div>
                  <div className="text-xl font-bold text-emerald-400 mt-1 tabular-nums">
                    {report.forecast_accuracy_pct}%
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5">
                    MAE: {report.forecast_mae} | RMSE: {report.forecast_rmse}
                  </div>
                </div>

                <div className="bg-inset border border-borderPri p-3 rounded">
                  <div className="text-[10px] text-slate-400 uppercase flex items-center gap-1">
                    <Eye className="w-3 h-3 text-consoleGold" />
                    <span>Mean YOLO Confidence</span>
                  </div>
                  <div className="text-xl font-bold text-white mt-1 tabular-nums">
                    {report.avg_confidence_pct}%
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5">
                    Range: {report.min_detected}–{report.max_detected} people
                  </div>
                </div>

                <div className="bg-inset border border-borderPri p-3 rounded">
                  <div className="text-[10px] text-slate-400 uppercase flex items-center gap-1">
                    <Cpu className="w-3 h-3 text-consoleAmber" />
                    <span>CPU Throughput</span>
                  </div>
                  <div className="text-xl font-bold text-consoleGold mt-1 tabular-nums">
                    {report.avg_fps} FPS
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5">
                    {report.frames_analyzed} samples ({report.video_duration_sec}s clip)
                  </div>
                </div>
              </div>

              {/* Chart + Annotated Preview Frame */}
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
                <div className="lg:col-span-7 bg-inset border border-borderPri rounded p-3">
                  <div className="text-[11px] font-mono text-slate-300 uppercase font-bold mb-2">
                    Detected vs Predicted Occupancy Timeline ({report.video_name})
                  </div>
                  <div className="h-56 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={chartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1f2430" />
                        <XAxis dataKey="time" stroke="#6b7280" style={{ fontSize: '10px', fontFamily: 'monospace' }} />
                        <YAxis stroke="#6b7280" style={{ fontSize: '10px', fontFamily: 'monospace' }} />
                        <Tooltip contentStyle={{ backgroundColor: '#13161c', borderColor: '#2b3140', fontSize: '11px' }} />
                        <Legend wrapperStyle={{ fontSize: '10px', fontFamily: 'monospace' }} />
                        <Line type="monotone" dataKey="detected" name="Detected Count" stroke="#10b981" strokeWidth={2} dot={false} />
                        <Line type="monotone" dataKey="predicted" name="Predicted Next" stroke="#e2b342" strokeDasharray="4 3" strokeWidth={2} dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="lg:col-span-5 bg-inset border border-borderPri rounded p-3 flex flex-col">
                  <div className="text-[11px] font-mono text-slate-300 uppercase font-bold mb-2">
                    Peak Detection Frame (YOLOv8n Boxes)
                  </div>
                  <div className="flex-1 bg-black rounded border border-borderSub flex items-center justify-center overflow-hidden min-h-[180px]">
                    {report.preview_image ? (
                      <img
                        src={`/api/videos/preview/${encodeURIComponent(report.preview_image)}`}
                        alt="Annotated Peak Frame"
                        className="w-full h-full object-contain"
                      />
                    ) : (
                      <span className="text-xs font-mono text-slate-500">No preview frame</span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Previous Benchmark Runs Table */}
          {history.length > 0 && (
            <div className="bg-inset border border-borderPri rounded overflow-hidden">
              <div className="px-3 py-2 border-b border-borderPri text-[10px] font-mono font-bold uppercase text-slate-400">
                Saved Benchmark Runs (SQLite)
              </div>
              <div className="overflow-x-auto max-h-40">
                <table className="w-full text-left font-mono text-[11px]">
                  <thead className="bg-canvas text-slate-400 uppercase text-[10px]">
                    <tr>
                      <th className="py-1.5 px-3">Video</th>
                      <th className="py-1.5 px-2">Zone</th>
                      <th className="py-1.5 px-2 text-right">Avg / Max</th>
                      <th className="py-1.5 px-2 text-right">Conf %</th>
                      <th className="py-1.5 px-2 text-right">Counting Acc</th>
                      <th className="py-1.5 px-2 text-right">Forecast Acc</th>
                      <th className="py-1.5 px-3 text-right">FPS</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((run, idx) => (
                      <tr
                        key={run.id || idx}
                        onClick={() => setReport(run)}
                        className="border-t border-borderSub hover:bg-active cursor-pointer transition-colors"
                      >
                        <td className="py-1.5 px-3 text-white font-semibold">{run.video_name}</td>
                        <td className="py-1.5 px-2 text-slate-400">{run.focus_zone_id || 'ALL'}</td>
                        <td className="py-1.5 px-2 text-right tabular-nums">{run.avg_detected} / {run.max_detected}</td>
                        <td className="py-1.5 px-2 text-right tabular-nums">{run.avg_confidence_pct}%</td>
                        <td className="py-1.5 px-2 text-right tabular-nums text-consoleGold">
                          {run.counting_accuracy_pct !== null && run.counting_accuracy_pct !== undefined
                            ? `${run.counting_accuracy_pct}%`
                            : '—'}
                        </td>
                        <td className="py-1.5 px-2 text-right tabular-nums text-emerald-400">{run.forecast_accuracy_pct}%</td>
                        <td className="py-1.5 px-3 text-right tabular-nums">{run.avg_fps}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="h-10 bg-inset border-t border-borderPri px-4 flex items-center justify-between font-mono text-[10px] text-slate-400 flex-shrink-0">
          <span>PRETRAINED WEIGHTS: yolov8n.pt (CPU) | STORAGE: d:\Crowd echo\data\uploads</span>
          <button
            onClick={onClose}
            className="px-3 py-1 bg-active hover:bg-consoleAmber hover:text-black rounded text-slate-200 transition-colors uppercase font-bold"
          >
            Close Lab
          </button>
        </div>
      </div>
    </div>
  );
}
