"""CrowdEcho FastAPI Application & WebSocket Server
Serves live crowd telemetry, REST APIs, WebSockets, MJPEG video streaming,
video recording uploads, and prototype accuracy benchmarking.
"""
import asyncio
import json
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

import cv2
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import DEFAULT_ZONES, DATA_DIR, UPLOADS_DIR
from cv_pipeline import CVPipeline, run_accuracy_benchmark
from generate_sample_video import create_pedestrian_sample_video
from database import (
    get_benchmark_results,
    get_historical_series,
    init_db,
    log_telemetry_snapshot,
    save_benchmark_result,
)
from models import (
    Alert,
    CrowdEchoLiveState,
    ModeType,
    RiskLevel,
    ScenarioType,
    SystemSummary,
    TransitionFlow,
    ZoneState,
)
from prediction import PredictionEngine
from recommendations import RecommendationEngine
from simulator import CrowdSimulator

init_db()

SAMPLE_VIDEO_PATH = os.path.join(DATA_DIR, "sample_pedestrians.mp4")
ALLOWED_VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}

os.makedirs(UPLOADS_DIR, exist_ok=True)
if not os.path.exists(SAMPLE_VIDEO_PATH):
    try:
        create_pedestrian_sample_video(SAMPLE_VIDEO_PATH)
    except Exception as _sample_err:
        print(f"[Startup Warning] Could not auto-generate sample video: {_sample_err}")

simulator = CrowdSimulator()
prediction_engine = PredictionEngine()
cv_pipeline: Optional[CVPipeline] = None

connected_websockets: Set[WebSocket] = set()
background_broadcast_task = None
is_live_mode = False


class ModeRequest(BaseModel):
    mode: ModeType


class ScenarioRequest(BaseModel):
    scenario: ScenarioType


class CapacityRequest(BaseModel):
    capacity: int


class SelectVideoRequest(BaseModel):
    video_name: str
    focus_zone_id: Optional[str] = None
    activate_live: bool = True


class BenchmarkRequest(BaseModel):
    video_name: str
    focus_zone_id: Optional[str] = None
    ground_truth_count: Optional[int] = None
    sample_stride: int = 5


class StreamSourceRequest(BaseModel):
    source_url: str  # e.g. "rtsp://admin:pass@192.168.1.108:554/cam/realmonitor?channel=1&subtype=1" or "0"
    focus_zone_id: Optional[str] = "zone_a"
    activate_live: bool = True


def get_cv_pipeline() -> CVPipeline:
    global cv_pipeline
    if cv_pipeline is None:
        cv_pipeline = CVPipeline()
    return cv_pipeline


def _resolve_video_path(video_name: str) -> str:
    safe = os.path.basename(video_name)
    if safe == "sample_pedestrians.mp4" and os.path.exists(SAMPLE_VIDEO_PATH):
        return SAMPLE_VIDEO_PATH
    candidate = os.path.join(UPLOADS_DIR, safe)
    if os.path.exists(candidate):
        return candidate
    raise HTTPException(status_code=404, detail=f"Video not found: {safe}")


def _probe_video_metadata(path: str) -> Dict[str, Any]:
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        return {"valid": False}
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    cap.release()
    duration = round(frames / fps, 1) if fps > 0 and frames > 0 else 0.0
    return {
        "valid": True,
        "fps": round(fps, 1),
        "frames": frames,
        "width": width,
        "height": height,
        "duration_sec": duration,
    }


def generate_live_cv_state() -> CrowdEchoLiveState:
    """Processes real CV detection frame and computes prediction state + alerts."""
    pipeline = get_cv_pipeline()
    cv_res = pipeline.get_cached_or_next_state()
    counts = cv_res["counts"]
    inflows = cv_res["inflows"]
    outflows = cv_res["outflows"]

    zones_state: List[ZoneState] = []
    alerts: List[Alert] = []
    total_count = 0
    total_cap = 0
    crit_count = 0
    warn_count = 0

    transitions = [
        TransitionFlow(
            from_zone=t["from_zone"],
            to_zone=t["to_zone"],
            flow_rate_per_min=float(t["count"] * 4),
            active_tracks=t["count"],
        )
        for t in cv_res["transitions"]
    ]

    now_str = datetime.now(timezone.utc).isoformat()

    for z in DEFAULT_ZONES:
        zid = z["zone_id"]
        cap = simulator.zone_data.get(zid, {}).get("capacity", z["capacity"])
        cnt = counts.get(zid, 0)
        total_count += cnt
        total_cap += cap

        incoming_rate = sum(t.flow_rate_per_min for t in transitions if t.to_zone == zid)
        inflow_pm = float(inflows.get(zid, 0.0))
        outflow_pm = float(outflows.get(zid, 0.0))

        preds, pred_risks = prediction_engine.forecast_zone(
            current_count=cnt,
            capacity=cap,
            inflow_per_min=inflow_pm,
            outflow_per_min=outflow_pm,
            incoming_transitions_rate=incoming_rate,
        )

        overall_risk = prediction_engine.classify_current_risk(cnt, cap, pred_risks["3"])
        if overall_risk == RiskLevel.CRITICAL:
            crit_count += 1
        elif overall_risk == RiskLevel.WARNING:
            warn_count += 1

        rec = RecommendationEngine.evaluate(
            zone_id=zid,
            zone_name=z["name"],
            current_count=cnt,
            capacity=cap,
            inflow_per_min=inflow_pm,
            outflow_per_min=outflow_pm,
            predictions=preds,
            predicted_risk=pred_risks,
        )

        if overall_risk == RiskLevel.CRITICAL and rec:
            aid = f"ALT-{zid.upper()}-CRIT"
            alerts.append(
                Alert(
                    id=aid,
                    timestamp=now_str,
                    zone_id=zid,
                    zone_name=z["name"],
                    severity=RiskLevel.CRITICAL,
                    headline=f"{z['name']}: {preds['3']}/{cap} ({int(preds['3']/max(1, cap)*100)}%) expected in 3 min",
                    action=f"{rec.title}. {rec.reason}",
                    time_to_event_min=rec.time_to_congestion_min,
                    acknowledged=(aid in simulator.acknowledged_alerts),
                )
            )
        elif overall_risk == RiskLevel.WARNING and rec:
            aid = f"ALT-{zid.upper()}-WARN"
            alerts.append(
                Alert(
                    id=aid,
                    timestamp=now_str,
                    zone_id=zid,
                    zone_name=z["name"],
                    severity=RiskLevel.WARNING,
                    headline=f"{z['name']}: Approaching capacity ({cnt}/{cap})",
                    action=rec.reason,
                    time_to_event_min=rec.time_to_congestion_min,
                    acknowledged=(aid in simulator.acknowledged_alerts),
                )
            )

        zones_state.append(
            ZoneState(
                zone_id=zid,
                name=z["name"],
                current_count=cnt,
                capacity=cap,
                density=round(cnt / (cap or 1), 3),
                risk=overall_risk,
                risk_score=min(1.0, round(cnt / (cap or 1), 2)),
                inflow_per_min=inflow_pm,
                outflow_per_min=outflow_pm,
                predictions=preds,
                predicted_risk=pred_risks,
                recommended_action=rec,
            )
        )

    summary = SystemSummary(
        total_count=total_count,
        total_capacity=total_cap,
        overall_density_pct=round((total_count / (total_cap or 1)) * 100, 1),
        active_cameras=len(DEFAULT_ZONES),
        zones_monitored=len(DEFAULT_ZONES),
        critical_zones_count=crit_count,
        warning_zones_count=warn_count,
    )

    active_src = pipeline.source_label()
    return CrowdEchoLiveState(
        timestamp=now_str,
        is_simulation=False,
        scenario_name=f"LIVE_CV:{active_src}",
        summary=summary,
        zones=zones_state,
        transitions=transitions,
        active_alerts=alerts,
    )


async def broadcast_loop():
    """Broadcast state to all connected WebSockets once every second."""
    while True:
        try:
            if is_live_mode:
                state = await asyncio.to_thread(generate_live_cv_state)
            else:
                state = simulator.step()

            state_dict = state.model_dump(by_alias=True)
            state_json = json.dumps(state_dict)

            try:
                log_telemetry_snapshot(state_dict)
            except Exception:
                pass

            disconnected = set()
            for ws in connected_websockets:
                try:
                    await ws.send_text(state_json)
                except Exception:
                    disconnected.add(ws)

            for ws in disconnected:
                connected_websockets.remove(ws)

        except Exception as e:
            print(f"[Broadcast Error] {e}")

        await asyncio.sleep(1.0)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global background_broadcast_task
    background_broadcast_task = asyncio.create_task(broadcast_loop())
    yield
    if background_broadcast_task:
        background_broadcast_task.cancel()


app = FastAPI(
    title="CrowdEcho Real-Time Operations API",
    version="1.1.0",
    description="Event crowd congestion prediction, CV prototype testing & dispatch API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health_check():
    active_video = None
    focus_zone = None
    fps = 24.0
    if cv_pipeline is not None:
        active_video = cv_pipeline.source_label()
        focus_zone = cv_pipeline.focus_zone_id
        fps = cv_pipeline.latest_fps or 24.0
    return {
        "status": "healthy",
        "service": "CrowdEcho Engine",
        "mode": "LIVE" if is_live_mode else "SIMULATION",
        "active_scenario": "LIVE_CV_FEED" if is_live_mode else simulator.scenario.value,
        "active_video": active_video or "sample_pedestrians.mp4",
        "focus_zone_id": focus_zone,
        "connected_clients": len(connected_websockets),
        "target_fps": fps,
    }


@app.get("/api/state", response_model=CrowdEchoLiveState)
async def get_live_state():
    if is_live_mode:
        return await asyncio.to_thread(generate_live_cv_state)
    return simulator.step()


@app.post("/api/mode")
async def set_mode(payload: ModeRequest):
    global is_live_mode
    is_live_mode = (payload.mode == ModeType.LIVE)
    simulator.is_simulation = not is_live_mode
    return {
        "status": "success",
        "mode": "LIVE" if is_live_mode else "SIMULATION",
    }


@app.get("/api/scenarios")
async def get_scenarios():
    return [
        {
            "id": ScenarioType.CONCERT_RUSH.value,
            "name": "Evening Concert Surge",
            "description": "Massive crowd migration from Food Court to Main Stage. Causes critical capacity breach (+3m forecast).",
            "expected_bottleneck": "Main Stage",
        },
        {
            "id": ScenarioType.FOOD_SURGE.value,
            "name": "Dinner Break Surge",
            "description": "Exhibition and Main Stage attendees rush to Food Court. Queue bottleneck requires auxiliary counters.",
            "expected_bottleneck": "Food Court",
        },
        {
            "id": ScenarioType.EGRESS_STAMPEDE.value,
            "name": "Event Finale Egress",
            "description": "Festival conclusion; rapid outflow across all zones heading toward Exit Gate bottleneck.",
            "expected_bottleneck": "Exit Gate",
        },
        {
            "id": ScenarioType.NORMAL_FLOW.value,
            "name": "Steady Afternoon Flow",
            "description": "Normal distributed visitor circulation across all campus zones within safe capacity limits.",
            "expected_bottleneck": "None (All Normal)",
        },
    ]


@app.post("/api/scenarios/select")
async def select_scenario(payload: ScenarioRequest):
    success = simulator.set_scenario(payload.scenario.value)
    if not success:
        raise HTTPException(status_code=400, detail="Invalid scenario specified")
    return {
        "status": "success",
        "active_scenario": simulator.scenario.value,
    }


@app.post("/api/alerts/{alert_id}/ack")
async def acknowledge_alert(alert_id: str):
    simulator.acknowledge_alert(alert_id)
    return {
        "status": "success",
        "alert_id": alert_id,
        "acknowledged": True,
    }


@app.get("/api/zones")
async def list_zones():
    return DEFAULT_ZONES


@app.get("/api/history")
async def get_history_telemetry():
    """Returns historical time-series data for analytics charts."""
    return {
        "series": get_historical_series(limit=30),
    }


@app.post("/api/zones/{zone_id}/capacity")
async def update_zone_capacity(zone_id: str, payload: CapacityRequest):
    if zone_id not in simulator.zone_data:
        raise HTTPException(status_code=404, detail="Zone not found")
    simulator.zone_data[zone_id]["capacity"] = max(10, payload.capacity)
    return {
        "status": "success",
        "zone_id": zone_id,
        "new_capacity": simulator.zone_data[zone_id]["capacity"],
    }


@app.get("/api/videos")
async def list_videos():
    """Lists available camera recordings (built-in sample + uploaded videos)."""
    videos: List[Dict[str, Any]] = []
    active_name = os.path.basename(str(cv_pipeline.video_source)) if cv_pipeline else "sample_pedestrians.mp4"
    active_focus = cv_pipeline.focus_zone_id if cv_pipeline else None

    if os.path.exists(SAMPLE_VIDEO_PATH):
        meta = _probe_video_metadata(SAMPLE_VIDEO_PATH)
        videos.append({
            "name": "sample_pedestrians.mp4",
            "is_builtin": True,
            "size_mb": round(os.path.getsize(SAMPLE_VIDEO_PATH) / (1024 * 1024), 2),
            "active": (active_name == "sample_pedestrians.mp4"),
            "focus_zone_id": active_focus if active_name == "sample_pedestrians.mp4" else None,
            **meta,
        })

    if os.path.exists(UPLOADS_DIR):
        for fname in sorted(os.listdir(UPLOADS_DIR), reverse=True):
            ext = os.path.splitext(fname)[1].lower()
            if ext not in ALLOWED_VIDEO_EXTS:
                continue
            fpath = os.path.join(UPLOADS_DIR, fname)
            if not os.path.isfile(fpath):
                continue
            meta = _probe_video_metadata(fpath)
            videos.append({
                "name": fname,
                "is_builtin": False,
                "size_mb": round(os.path.getsize(fpath) / (1024 * 1024), 2),
                "active": (active_name == fname),
                "focus_zone_id": active_focus if active_name == fname else None,
                **meta,
            })

    return {
        "active_video": active_name,
        "focus_zone_id": active_focus,
        "videos": videos,
    }


@app.post("/api/videos/upload")
async def upload_camera_recording(
    file: UploadFile = File(...),
    focus_zone_id: Optional[str] = Form(None),
    activate_live: bool = Form(True),
):
    """Uploads a camera recording MP4/AVI/MOV/MKV/WEBM into d:/Crowd echo/data/uploads."""
    global is_live_mode
    orig_name = os.path.basename(file.filename or "recording.mp4")
    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in ALLOWED_VIDEO_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported video format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_VIDEO_EXTS))}",
        )

    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.splitext(orig_name)[0]).strip("._") or "recording"
    safe_name = f"{int(time.time())}_{stem}{ext}"
    dest_path = os.path.join(UPLOADS_DIR, safe_name)

    max_bytes = 100 * 1024 * 1024  # 100 MB cap for cloud/prototype uploads
    written = 0
    try:
        with open(dest_path, "wb") as out_f:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    raise HTTPException(status_code=413, detail="Video exceeds 100 MB upload limit.")
                out_f.write(chunk)
    except HTTPException:
        if os.path.exists(dest_path):
            os.remove(dest_path)
        raise
    except Exception as e:
        if os.path.exists(dest_path):
            os.remove(dest_path)
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded video: {e}")

    meta = _probe_video_metadata(dest_path)
    if not meta.get("valid"):
        os.remove(dest_path)
        raise HTTPException(status_code=400, detail="Uploaded file could not be decoded as a valid video.")

    clean_focus = focus_zone_id if focus_zone_id and focus_zone_id != "ALL" else None
    if activate_live:
        pipeline = get_cv_pipeline()
        await asyncio.to_thread(pipeline.set_video_source, dest_path, clean_focus)
        is_live_mode = True
        simulator.is_simulation = False

    return {
        "status": "success",
        "video_name": safe_name,
        "focus_zone_id": clean_focus,
        "activated_live": activate_live,
        "size_mb": round(os.path.getsize(dest_path) / (1024 * 1024), 2),
        **meta,
    }


@app.post("/api/videos/select")
async def select_video_source(payload: SelectVideoRequest):
    """Switches CVPipeline to a selected recording and optionally enters LIVE mode."""
    global is_live_mode
    path = _resolve_video_path(payload.video_name)
    clean_focus = payload.focus_zone_id if payload.focus_zone_id and payload.focus_zone_id != "ALL" else None

    pipeline = get_cv_pipeline()
    await asyncio.to_thread(pipeline.set_video_source, path, clean_focus)

    if payload.activate_live:
        is_live_mode = True
        simulator.is_simulation = False

    return {
        "status": "success",
        "active_video": os.path.basename(path),
        "focus_zone_id": clean_focus,
        "mode": "LIVE" if is_live_mode else "SIMULATION",
    }


def _probe_live_stream(source: Any) -> Dict[str, Any]:
    if isinstance(source, str) and source.lower().startswith("rtsp://"):
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
        cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
    else:
        cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        cap.release()
        return {"valid": False, "error": "Could not open camera stream. Check IP, port 554, username, and password."}
    ret, frame = cap.read()
    width = int(frame.shape[1]) if ret and frame is not None else 0
    height = int(frame.shape[0]) if ret and frame is not None else 0
    cap.release()
    if not ret or frame is None:
        return {"valid": False, "error": "Connected to camera, but no video frame arrived. Try subtype=1 (sub-stream)."}
    return {"valid": True, "width": width, "height": height}


@app.post("/api/videos/stream_source")
async def connect_live_stream_source(payload: StreamSourceRequest):
    """Connects CVPipeline to a live RTSP/HTTP CCTV stream (e.g. CP Plus) or local webcam index (0)."""
    global is_live_mode
    raw = (payload.source_url or "").strip()
    if not raw:
        raise HTTPException(status_code=400, detail="Camera stream URL or webcam index is required.")

    if raw.isdigit():
        parsed_source: Any = int(raw)
    elif raw.lower().startswith(("rtsp://", "http://", "https://")):
        parsed_source = raw
    else:
        raise HTTPException(
            status_code=400,
            detail="Unsupported camera source. Use rtsp://..., http://..., or webcam index 0.",
        )

    probe = await asyncio.to_thread(_probe_live_stream, parsed_source)
    if not probe.get("valid"):
        raise HTTPException(status_code=400, detail=probe.get("error", "Camera stream unreachable."))

    clean_focus = payload.focus_zone_id if payload.focus_zone_id and payload.focus_zone_id != "ALL" else None
    pipeline = get_cv_pipeline()
    await asyncio.to_thread(pipeline.set_video_source, parsed_source, clean_focus)

    if payload.activate_live:
        is_live_mode = True
        simulator.is_simulation = False

    return {
        "status": "success",
        "active_video": pipeline.source_label(),
        "focus_zone_id": clean_focus,
        "width": probe.get("width", 0),
        "height": probe.get("height", 0),
        "mode": "LIVE" if is_live_mode else "SIMULATION",
    }


@app.post("/api/videos/benchmark")
async def run_video_accuracy_test(payload: BenchmarkRequest):
    """Runs YOLOv8n + ByteTrack accuracy evaluation on the specified uploaded/sample video."""
    path = _resolve_video_path(payload.video_name)
    clean_focus = payload.focus_zone_id if payload.focus_zone_id and payload.focus_zone_id != "ALL" else None

    try:
        report = await asyncio.to_thread(
            run_accuracy_benchmark,
            video_path=path,
            focus_zone_id=clean_focus,
            ground_truth_count=payload.ground_truth_count,
            sample_stride=max(1, payload.sample_stride),
        )
        run_id = save_benchmark_result(report)
        report["id"] = run_id
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Benchmark failed: {e}")


@app.get("/api/videos/benchmarks")
async def list_video_benchmarks():
    """Returns saved video accuracy benchmark reports from SQLite."""
    return {
        "benchmarks": get_benchmark_results(limit=15),
    }


@app.get("/api/videos/preview/{filename}")
async def get_benchmark_preview_image(filename: str):
    """Serves annotated YOLO detection preview frame generated by benchmark."""
    safe = os.path.basename(filename)
    path = os.path.join(UPLOADS_DIR, safe)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Preview image not found")
    return FileResponse(path, media_type="image/jpeg")


@app.get("/api/camera/{zone_id}")
async def get_camera_feed_metadata(zone_id: str):
    if is_live_mode:
        pipeline = get_cv_pipeline()
        zone_info = next((z for z in DEFAULT_ZONES if z["zone_id"] == zone_id), DEFAULT_ZONES[0])
        active_src = pipeline.source_label()
        return {
            "camera_id": zone_info["camera_id"],
            "zone_id": zone_id,
            "zone_name": f"{zone_info['name']} ({active_src})",
            "fps": pipeline.latest_fps or 24.0,
            "avg_confidence": pipeline.latest_avg_conf,
            "status": "LIVE_CV_FEED",
            "active_video": active_src,
            "focus_zone_id": pipeline.focus_zone_id,
            "active_tracks_count": len(pipeline.latest_detections),
            "detections": pipeline.latest_detections,
        }
    return simulator.generate_synthetic_cam_detections(zone_id)


def stream_generator():
    pipeline = get_cv_pipeline()
    delay = 0.14 if os.environ.get("RENDER") else 0.05
    while True:
        pipeline.process_next_frame()
        frame_bytes = pipeline.get_jpeg_frame()
        if frame_bytes:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
            )
        time.sleep(delay)


@app.get("/api/stream/{zone_id}")
async def mjpeg_video_stream(zone_id: str):
    """Streams live MJPEG feed with real-time bounding boxes, track IDs, and zone polygons."""
    return StreamingResponse(
        stream_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@app.websocket("/ws/live")
async def websocket_live_endpoint(websocket: WebSocket):
    global is_live_mode
    await websocket.accept()
    connected_websockets.add(websocket)
    try:
        initial_state = (
            await asyncio.to_thread(generate_live_cv_state) if is_live_mode else simulator.step()
        ).model_dump(by_alias=True)
        await websocket.send_text(json.dumps(initial_state))

        while True:
            raw_msg = await websocket.receive_text()
            try:
                cmd = json.loads(raw_msg)
                action = cmd.get("action")
                if action == "SET_MODE":
                    is_live_mode = (cmd.get("mode") == "LIVE")
                    simulator.is_simulation = not is_live_mode
                elif action == "SET_SCENARIO":
                    simulator.set_scenario(cmd.get("scenario", "CONCERT_RUSH"))
                elif action == "ACK_ALERT":
                    simulator.acknowledge_alert(cmd.get("alert_id", ""))
            except json.JSONDecodeError:
                pass

    except WebSocketDisconnect:
        connected_websockets.discard(websocket)
    except Exception:
        connected_websockets.discard(websocket)


# Serve built frontend directly from FastAPI so http://127.0.0.1:8000 works out of the box!
frontend_dist = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "dist")
if os.path.exists(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="static")
