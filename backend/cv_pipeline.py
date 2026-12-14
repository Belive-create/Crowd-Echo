"""CrowdEcho Computer Vision Pipeline
- Pretrained YOLOv8n person detector (ONNX Runtime primary for <250MB cloud RAM, Ultralytics PyTorch fallback)
- ByteTrack / Two-Stage IoU+Velocity persistent tracking IDs
- Frame-skipping & CPU optimizations
- Polygon zone assignment via ray-casting (cv2.pointPolygonTest) or single-zone focus mode
- Rolling 60s inflow/outflow rates & trajectory vector calculation
- Prototype accuracy benchmark runner (detection + counting + forecast accuracy)
"""
import cv2
import json
import time
import os
import threading
import math
import numpy as np
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Dict, List, Tuple, Any, Optional

from config import BACKEND_DIR, DATA_DIR, UPLOADS_DIR
from prediction import PredictionEngine

try:
    from onnx_detector import OnnxYoloTracker
    _HAS_ONNX = True
except Exception:
    OnnxYoloTracker = None
    _HAS_ONNX = False

DEFAULT_CONFIG_PATH = os.path.join(BACKEND_DIR, "zones_config.json")
DEFAULT_SAMPLE_VIDEO = os.path.join(DATA_DIR, "sample_pedestrians.mp4")
DEFAULT_WEIGHTS_PATH = os.path.join(BACKEND_DIR, "yolov8n.pt")
DEFAULT_ONNX_PATH = os.path.join(BACKEND_DIR, "yolov8n.onnx")


def _create_detector(weights_path: str = DEFAULT_WEIGHTS_PATH, onnx_path: str = DEFAULT_ONNX_PATH):
    """Creates lightweight ONNX tracker if available (Render Free Tier safe), else Ultralytics YOLO."""
    if _HAS_ONNX and onnx_path and os.path.exists(onnx_path):
        return ("onnx", OnnxYoloTracker(onnx_path, conf_thresh=0.35))
    try:
        from ultralytics import YOLO
        w = weights_path if (weights_path and os.path.exists(weights_path)) else "yolov8n.pt"
        return ("ultralytics", YOLO(w))
    except Exception as e:
        raise RuntimeError(f"No YOLO backend available: {e}")


class CVPipeline:
    def __init__(
        self,
        config_path: str = DEFAULT_CONFIG_PATH,
        video_source: Any = DEFAULT_SAMPLE_VIDEO,
        weights_path: str = DEFAULT_WEIGHTS_PATH,
        onnx_path: str = DEFAULT_ONNX_PATH,
        frame_skip: Optional[int] = None,
        focus_zone_id: Optional[str] = None,
    ):
        self.config_path = config_path
        self.video_source = video_source
        self.weights_path = weights_path
        self.onnx_path = onnx_path
        default_skip = 4 if os.environ.get("RENDER") else 2
        self.frame_skip = max(1, frame_skip if frame_skip is not None else default_skip)
        self.focus_zone_id = focus_zone_id
        self.frame_count = 0
        self._lock = threading.Lock()

        with open(config_path, "r") as f:
            self.zones_cfg = json.load(f)

        self.zones = self.zones_cfg.get("zones", [])
        self.zone_polygons = {}
        for z in self.zones:
            pts = np.array(z["polygon"], np.int32)
            self.zone_polygons[z["zone_id"]] = pts

        self.backend_type, self.model = _create_detector(weights_path, onnx_path)
        print(f"[CVPipeline] Loaded YOLOv8n ({self.backend_type}) on CPU")

        self._reset_tracking_state()
        self.latest_frame = None
        self.latest_detections: List[Dict[str, Any]] = []
        self.latest_fps: float = 0.0
        self.latest_avg_conf: float = 0.0
        self.cap = None
        self.video_fps: float = 25.0
        self.total_frames: int = 0
        self.current_frame_idx: int = 0
        self._last_process_ts: float = 0.0
        self._init_capture()

    def _reset_tracking_state(self):
        self.frame_count = 0
        self.track_history = defaultdict(lambda: deque(maxlen=15))
        self.track_zone_history = defaultdict(lambda: deque(maxlen=5))
        self.track_last_seen: Dict[int, float] = {}
        self.track_last_zone: Dict[int, str] = {}
        self.unique_track_ids = set()
        self.zone_counts = {z["zone_id"]: 0 for z in self.zones}
        self.inflow_events: Dict[str, deque] = {z["zone_id"]: deque() for z in self.zones}
        self.outflow_events: Dict[str, deque] = {z["zone_id"]: deque() for z in self.zones}
        self.transition_events: Dict[Tuple[str, str], deque] = defaultdict(deque)
        self.latest_detections = []

    def _is_live_stream(self) -> bool:
        if isinstance(self.video_source, int):
            return True
        if isinstance(self.video_source, str):
            low = self.video_source.lower()
            return low.startswith(("rtsp://", "http://", "https://"))
        return False

    def source_label(self) -> str:
        """Returns a safe display label without exposing RTSP credentials."""
        if isinstance(self.video_source, int):
            return f"WEBCAM-{self.video_source}"
        s = str(self.video_source)
        if s.lower().startswith(("rtsp://", "http://", "https://")):
            if "@" in s:
                scheme, rest = s.split("://", 1)
                host_part = rest.split("@", 1)[1]
                return f"{scheme}://***@{host_part[:36]}"
            return s[:42]
        return os.path.basename(s)

    def _init_capture(self):
        if self.cap:
            self.cap.release()
        if isinstance(self.video_source, str) and self.video_source.lower().startswith("rtsp://"):
            os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
            self.cap = cv2.VideoCapture(self.video_source, cv2.CAP_FFMPEG)
        else:
            self.cap = cv2.VideoCapture(self.video_source)

        if self.cap.isOpened():
            try:
                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            except Exception:
                pass
            fps = self.cap.get(cv2.CAP_PROP_FPS)
            self.video_fps = fps if fps and fps > 1 else 25.0
            self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        else:
            print(f"[CVPipeline Warning] Could not open video source: {self.source_label()}. Falling back to blank generator.")
            self.video_fps = 25.0
            self.total_frames = 0

    def set_video_source(
        self,
        video_source: Any,
        focus_zone_id: Optional[str] = None,
        frame_skip: Optional[int] = None,
    ):
        """Switches active video source (file path or webcam index) safely."""
        with self._lock:
            self.video_source = video_source
            self.focus_zone_id = focus_zone_id if focus_zone_id else None
            if frame_skip is not None:
                self.frame_skip = max(1, frame_skip)
            self._reset_tracking_state()
            self.latest_frame = None
            self.current_frame_idx = 0
            if self.backend_type == "onnx":
                self.model.reset_tracker()
            else:
                self.backend_type, self.model = _create_detector(self.weights_path, self.onnx_path)
            self._init_capture()

    def _run_track_on_frame(self, resized_bgr: np.ndarray) -> List[Tuple[np.ndarray, int, float]]:
        """Unified tracking call returning list of (xyxy, track_id, conf)."""
        if self.backend_type == "onnx":
            return self.model.track(resized_bgr)

        results = self.model.track(
            resized_bgr,
            persist=True,
            classes=[0],
            tracker="bytetrack.yaml",
            verbose=False,
            conf=0.35,
            device="cpu",
        )
        out: List[Tuple[np.ndarray, int, float]] = []
        if results and results[0].boxes and results[0].boxes.id is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            track_ids = results[0].boxes.id.int().cpu().numpy()
            confs = results[0].boxes.conf.cpu().numpy()
            for box, tid, conf in zip(boxes, track_ids, confs):
                out.append((box, int(tid), float(conf)))
        return out

    def _prune_window(self, dq: deque, now_ts: float, window_sec: float = 60.0):
        while dq and (now_ts - dq[0]) > window_sec:
            dq.popleft()

    def _get_rates_per_min(self, now_ts: float) -> Tuple[Dict[str, float], Dict[str, float], List[Dict[str, Any]]]:
        inflows_pm: Dict[str, float] = {}
        outflows_pm: Dict[str, float] = {}
        for z in self.zones:
            zid = z["zone_id"]
            self._prune_window(self.inflow_events[zid], now_ts)
            self._prune_window(self.outflow_events[zid], now_ts)
            inflows_pm[zid] = round(float(len(self.inflow_events[zid])), 1)
            outflows_pm[zid] = round(float(len(self.outflow_events[zid])), 1)

        transitions_list = []
        for (fz, tz), dq in list(self.transition_events.items()):
            self._prune_window(dq, now_ts)
            if len(dq) > 0:
                transitions_list.append({
                    "from_zone": fz,
                    "to_zone": tz,
                    "count": len(dq),
                })
        return inflows_pm, outflows_pm, transitions_list

    def get_cached_or_next_state(self, max_age_sec: float = 0.45) -> Dict[str, Any]:
        """Returns latest state if freshly processed by MJPEG stream, else steps one frame."""
        if (time.time() - self._last_process_ts) < max_age_sec and self.latest_frame is not None:
            now_ts = time.time()
            with self._lock:
                inflows, outflows, transitions = self._get_rates_per_min(now_ts)
                return {
                    "fps": self.latest_fps,
                    "avg_confidence": self.latest_avg_conf,
                    "unique_tracks": len(self.unique_track_ids),
                    "counts": dict(self.zone_counts),
                    "inflows": inflows,
                    "outflows": outflows,
                    "transitions": transitions,
                    "detections": list(self.latest_detections),
                    "frame_idx": self.current_frame_idx,
                    "total_frames": self.total_frames,
                }
        return self.process_next_frame()

    def process_next_frame(self) -> Dict[str, Any]:
        """Reads frame, runs detection/tracking, updates zone statistics (thread-safe)."""
        with self._lock:
            if self.cap is None or not self.cap.isOpened():
                self._init_capture()

            ret, frame = self.cap.read()
            if not ret:
                if self._is_live_stream():
                    self._init_capture()
                    ret, frame = self.cap.read() if self.cap else (False, None)
                else:
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = self.cap.read()
                if not ret or frame is None:
                    frame = np.zeros((480, 640, 3), dtype=np.uint8)

            self.frame_count += 1
            self.current_frame_idx = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES) or self.frame_count)
            t_start = time.time()
            now_ts = t_start

            should_detect = (self.frame_count % self.frame_skip == 0) or (self.frame_count == 1)

            if should_detect:
                current_zone_counts = {z["zone_id"]: 0 for z in self.zones}
                detections_meta = []
                confs_list = []

                resized = cv2.resize(frame, (640, 480))
                tracked = self._run_track_on_frame(resized)

                active_ids_this_frame = set()
                for box, track_id, conf in tracked:
                    active_ids_this_frame.add(track_id)
                    self.unique_track_ids.add(track_id)

                    x1, y1, x2, y2 = box
                    cx = int((x1 + x2) / 2)
                    cy = int(y2)

                    self.track_history[track_id].append((cx, cy))

                    vx, vy = 0.0, 0.0
                    if len(self.track_history[track_id]) >= 2:
                        hist = list(self.track_history[track_id])
                        vx = round((hist[-1][0] - hist[0][0]) / len(hist), 1)
                        vy = round((hist[-1][1] - hist[0][1]) / len(hist), 1)

                    assigned_zone = None
                    if self.focus_zone_id and self.focus_zone_id in current_zone_counts:
                        assigned_zone = self.focus_zone_id
                        current_zone_counts[assigned_zone] += 1
                    else:
                        for zid, poly in self.zone_polygons.items():
                            if cv2.pointPolygonTest(poly, (float(cx), float(cy)), False) >= 0:
                                assigned_zone = zid
                                current_zone_counts[zid] += 1
                                break

                    if assigned_zone:
                        if track_id not in self.track_last_seen:
                            self.inflow_events[assigned_zone].append(now_ts)
                        prev_zones = self.track_zone_history[track_id]
                        if prev_zones and prev_zones[-1] != assigned_zone:
                            from_z = prev_zones[-1]
                            self.transition_events[(from_z, assigned_zone)].append(now_ts)
                            self.outflow_events[from_z].append(now_ts)
                            self.inflow_events[assigned_zone].append(now_ts)
                        self.track_zone_history[track_id].append(assigned_zone)
                        self.track_last_zone[track_id] = assigned_zone

                    self.track_last_seen[track_id] = now_ts
                    c_val = round(float(conf), 2)
                    confs_list.append(c_val)

                    detections_meta.append({
                        "track_id": f"ID-{track_id}",
                        "bbox": [int(x1), int(y1), int(x2 - x1), int(y2 - y1)],
                        "confidence": c_val,
                        "velocity": [vx, vy],
                        "zone_id": assigned_zone,
                    })

                stale_ids = [
                    tid for tid, last_t in self.track_last_seen.items()
                    if tid not in active_ids_this_frame and (now_ts - last_t) > 2.5
                ]
                for tid in stale_ids:
                    last_z = self.track_last_zone.pop(tid, None)
                    if last_z and last_z in self.outflow_events:
                        self.outflow_events[last_z].append(now_ts)
                    self.track_last_seen.pop(tid, None)

                self.zone_counts = current_zone_counts
                self.latest_detections = detections_meta
                self.latest_avg_conf = round(float(np.mean(confs_list)) * 100, 1) if confs_list else 0.0

            annotated = cv2.resize(frame, (640, 480))

            if self.focus_zone_id:
                z = next((item for item in self.zones if item["zone_id"] == self.focus_zone_id), None)
                if z:
                    cnt = self.zone_counts.get(self.focus_zone_id, 0)
                    cap = z["capacity"]
                    ratio = cnt / (cap or 1)
                    color = (0, 0, 230) if ratio >= 0.90 else (0, 160, 240) if ratio >= 0.70 else (40, 180, 80)
                    cv2.rectangle(annotated, (8, 36), (632, 472), color, 2)
                    cv2.putText(
                        annotated,
                        f"FOCUS: {z['name']} [{cnt}/{cap}]",
                        (18, 58),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        color,
                        2,
                    )
            else:
                for z in self.zones:
                    zid = z["zone_id"]
                    pts = self.zone_polygons[zid]
                    count = self.zone_counts.get(zid, 0)
                    cap = z["capacity"]
                    ratio = count / (cap or 1)
                    color = (0, 0, 230) if ratio >= 0.90 else (0, 160, 240) if ratio >= 0.70 else (40, 180, 80)
                    cv2.polylines(annotated, [pts], True, color, 2)
                    cv2.putText(
                        annotated,
                        f"{z['name']} [{count}/{cap}]",
                        (pts[0][0] + 10, pts[0][1] + 25),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        color,
                        2,
                    )

            for det in self.latest_detections:
                x, y, w, h = det["bbox"]
                tid = det["track_id"]
                vx, vy = det["velocity"]

                cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 255, 120), 1)
                cv2.putText(
                    annotated,
                    f"{tid} {int(det['confidence']*100)}%",
                    (x, max(15, y - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.38,
                    (0, 255, 120),
                    1,
                )
                if abs(vx) > 0.5 or abs(vy) > 0.5:
                    cv2.arrowedLine(
                        annotated,
                        (x + w // 2, y + h // 2),
                        (int(x + w // 2 + vx * 6), int(y + h // 2 + vy * 6)),
                        (0, 200, 255),
                        2,
                        tipLength=0.3,
                    )

            t_elapsed = time.time() - t_start
            self.latest_fps = round(1.0 / max(0.001, t_elapsed), 1)
            self._last_process_ts = time.time()

            src_name = self.source_label()
            cv2.putText(
                annotated,
                f"CrowdEcho CV | {src_name} | {self.latest_fps} FPS | Tracks: {len(self.latest_detections)} | Conf: {self.latest_avg_conf}%",
                (12, 22),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (230, 230, 230),
                1,
            )

            self.latest_frame = annotated
            inflows, outflows, transitions = self._get_rates_per_min(now_ts)

            return {
                "fps": self.latest_fps,
                "avg_confidence": self.latest_avg_conf,
                "unique_tracks": len(self.unique_track_ids),
                "counts": dict(self.zone_counts),
                "inflows": inflows,
                "outflows": outflows,
                "transitions": transitions,
                "detections": list(self.latest_detections),
                "frame_idx": self.current_frame_idx,
                "total_frames": self.total_frames,
            }

    def get_jpeg_frame(self) -> bytes:
        """Returns the latest annotated frame encoded as JPEG for MJPEG stream."""
        if self.latest_frame is None:
            self.process_next_frame()
        with self._lock:
            if self.latest_frame is None:
                return b""
            ret, jpeg = cv2.imencode(".jpg", self.latest_frame)
            return jpeg.tobytes() if ret else b""


def run_accuracy_benchmark(
    video_path: str,
    config_path: str = DEFAULT_CONFIG_PATH,
    weights_path: str = DEFAULT_WEIGHTS_PATH,
    onnx_path: str = DEFAULT_ONNX_PATH,
    focus_zone_id: Optional[str] = None,
    ground_truth_count: Optional[int] = None,
    sample_stride: int = 5,
    max_samples: Optional[int] = None,
    preview_output_dir: str = UPLOADS_DIR,
) -> Dict[str, Any]:
    """
    Runs a dedicated prototype evaluation pass over an uploaded camera recording.
    Evaluates:
      1. Detection confidence, unique track IDs, FPS on CPU
      2. Counting accuracy against optional ground-truth headcount
      3. Short-term prediction accuracy (comparing P(t + dt) vs actual count observed dt later in clip)
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    with open(config_path, "r") as f:
        zones_cfg = json.load(f)
    zones = zones_cfg.get("zones", [])
    zone_polygons = {z["zone_id"]: np.array(z["polygon"], np.int32) for z in zones}

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"OpenCV cannot decode video file: {video_path}")

    video_fps = cap.get(cv2.CAP_PROP_FPS)
    if not video_fps or video_fps <= 1:
        video_fps = 25.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration_sec = round(total_frames / video_fps, 2) if total_frames > 0 else 0.0

    effective_max = max_samples if max_samples is not None else (50 if os.environ.get("RENDER") else 90)
    if total_frames > 0 and (total_frames / sample_stride) > effective_max:
        sample_stride = max(1, total_frames // effective_max)

    backend_type, detector = _create_detector(weights_path, onnx_path)
    pred_engine = PredictionEngine()

    timeline: List[Dict[str, Any]] = []
    unique_tracks = set()
    all_confs: List[float] = []
    fps_samples: List[float] = []
    track_last_seen_sec: Dict[int, float] = {}
    inflow_timestamps: deque = deque()
    outflow_timestamps: deque = deque()
    best_preview_frame = None
    best_preview_count = -1

    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % sample_stride != 0:
            frame_idx += 1
            continue

        t0 = time.time()
        video_sec = round(frame_idx / video_fps, 2)
        resized = cv2.resize(frame, (640, 480))

        tracked: List[Tuple[np.ndarray, int, float]] = []
        if backend_type == "onnx":
            tracked = detector.track(resized)
        else:
            results = detector.track(
                resized,
                persist=True,
                classes=[0],
                tracker="bytetrack.yaml",
                verbose=False,
                conf=0.35,
                device="cpu",
            )
            if results and results[0].boxes:
                boxes = results[0].boxes.xyxy.cpu().numpy()
                confs = results[0].boxes.conf.cpu().numpy()
                ids = (
                    results[0].boxes.id.int().cpu().numpy()
                    if results[0].boxes.id is not None
                    else np.arange(len(boxes))
                )
                for b, t_id, cf in zip(boxes, ids, confs):
                    tracked.append((b, int(t_id), float(cf)))

        zone_counts = {z["zone_id"]: 0 for z in zones}
        total_detected = 0
        frame_confs = []
        active_ids = set()
        annotated = resized.copy()

        for box, tid, c_val in tracked:
            total_detected += 1
            active_ids.add(tid)
            unique_tracks.add(tid)
            frame_confs.append(c_val)
            all_confs.append(c_val)

            if tid not in track_last_seen_sec:
                inflow_timestamps.append(video_sec)
            track_last_seen_sec[tid] = video_sec

            x1, y1, x2, y2 = box
            cx, cy = int((x1 + x2) / 2), int(y2)

            if focus_zone_id and focus_zone_id in zone_counts:
                zone_counts[focus_zone_id] += 1
            else:
                for zid, poly in zone_polygons.items():
                    if cv2.pointPolygonTest(poly, (float(cx), float(cy)), False) >= 0:
                        zone_counts[zid] += 1
                        break

            cv2.rectangle(annotated, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 120), 2)
            cv2.putText(
                annotated,
                f"ID-{tid} {int(c_val*100)}%",
                (int(x1), max(14, int(y1) - 4)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (0, 255, 120),
                1,
            )

        exited = [tid for tid, last_s in track_last_seen_sec.items() if tid not in active_ids and (video_sec - last_s) > 1.5]
        for tid in exited:
            outflow_timestamps.append(video_sec)
            track_last_seen_sec.pop(tid, None)

        win_sec = 15.0
        while inflow_timestamps and (video_sec - inflow_timestamps[0]) > win_sec:
            inflow_timestamps.popleft()
        while outflow_timestamps and (video_sec - outflow_timestamps[0]) > win_sec:
            outflow_timestamps.popleft()

        scale = 60.0 / min(win_sec, max(1.0, video_sec if video_sec > 0 else 1.0))
        inflow_pm = round(len(inflow_timestamps) * scale, 2)
        outflow_pm = round(len(outflow_timestamps) * scale, 2)

        elapsed = max(0.001, time.time() - t0)
        fps_samples.append(1.0 / elapsed)

        if total_detected > best_preview_count:
            best_preview_count = total_detected
            best_preview_frame = annotated

        timeline.append({
            "time_sec": video_sec,
            "frame_idx": frame_idx,
            "detected_count": total_detected,
            "avg_confidence_pct": round(float(np.mean(frame_confs)) * 100, 1) if frame_confs else 0.0,
            "inflow_per_min": inflow_pm,
            "outflow_per_min": outflow_pm,
            "zone_counts": zone_counts,
        })

        frame_idx += 1

    cap.release()

    if not timeline:
        raise ValueError("No frames could be decoded from the uploaded video.")

    lookahead_sec = max(2.0, min(5.0, (duration_sec or 10.0) * 0.2))
    abs_errors: List[float] = []
    sq_errors: List[float] = []
    actual_for_forecast: List[int] = []

    for i, pt in enumerate(timeline):
        t_now = pt["time_sec"]
        future_pt = None
        for j in range(i + 1, len(timeline)):
            if timeline[j]["time_sec"] >= t_now + lookahead_sec:
                future_pt = timeline[j]
                break

        dt_min = (future_pt["time_sec"] - t_now) / 60.0 if future_pt else (lookahead_sec / 60.0)
        delta = dt_min * (pred_engine.alpha * pt["inflow_per_min"] - pred_engine.beta * pt["outflow_per_min"])
        pred_val = max(0, int(round(pt["detected_count"] + delta)))
        pt["predicted_next"] = pred_val

        if future_pt is not None:
            actual_val = future_pt["detected_count"]
            pt["actual_future"] = actual_val
            err = abs(pred_val - actual_val)
            abs_errors.append(err)
            sq_errors.append(err ** 2)
            actual_for_forecast.append(actual_val)
        else:
            pt["actual_future"] = None

    counts_arr = [p["detected_count"] for p in timeline]
    avg_detected = round(float(np.mean(counts_arr)), 2)
    max_detected = int(np.max(counts_arr))
    min_detected = int(np.min(counts_arr))
    avg_conf_pct = round(float(np.mean(all_confs)) * 100, 1) if all_confs else 0.0
    avg_fps = round(float(np.mean(fps_samples)), 1) if fps_samples else 0.0

    forecast_mae = round(float(np.mean(abs_errors)), 2) if abs_errors else 0.0
    forecast_rmse = round(float(math.sqrt(np.mean(sq_errors))), 2) if sq_errors else 0.0
    mean_actual = float(np.mean(actual_for_forecast)) if actual_for_forecast else max(1.0, avg_detected)
    forecast_accuracy_pct = round(max(0.0, min(100.0, 100.0 * (1.0 - (forecast_mae / max(1.0, mean_actual))))), 1)

    counting_accuracy_pct = None
    if ground_truth_count is not None and ground_truth_count > 0:
        err_ratio = abs(avg_detected - ground_truth_count) / float(ground_truth_count)
        counting_accuracy_pct = round(max(0.0, min(100.0, (1.0 - err_ratio) * 100.0)), 1)

    os.makedirs(preview_output_dir, exist_ok=True)
    preview_filename = f"preview_{int(time.time())}_{os.path.splitext(os.path.basename(video_path))[0]}.jpg"
    preview_path = os.path.join(preview_output_dir, preview_filename)
    if best_preview_frame is not None:
        cv2.putText(
            best_preview_frame,
            f"Peak Detection: {best_preview_count} people | Avg Conf: {avg_conf_pct}%",
            (12, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 215, 255),
            2,
        )
        cv2.imwrite(preview_path, best_preview_frame)
    else:
        preview_filename = None

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "video_name": os.path.basename(video_path),
        "focus_zone_id": focus_zone_id,
        "ground_truth_count": ground_truth_count,
        "frames_analyzed": len(timeline),
        "video_duration_sec": duration_sec,
        "lookahead_sec": round(lookahead_sec, 1),
        "avg_detected": avg_detected,
        "max_detected": max_detected,
        "min_detected": min_detected,
        "unique_tracks": len(unique_tracks),
        "avg_confidence_pct": avg_conf_pct,
        "avg_fps": avg_fps,
        "counting_accuracy_pct": counting_accuracy_pct,
        "forecast_mae": forecast_mae,
        "forecast_rmse": forecast_rmse,
        "forecast_accuracy_pct": forecast_accuracy_pct,
        "preview_image": preview_filename,
        "timeline": timeline,
    }
