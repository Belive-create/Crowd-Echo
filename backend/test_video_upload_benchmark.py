"""Unit & Integration tests for Video Recording Upload, Focus-Zone CV, and Accuracy Benchmark"""
import os
from fastapi.testclient import TestClient

from config import DATA_DIR, UPLOADS_DIR
from cv_pipeline import CVPipeline, run_accuracy_benchmark
from database import get_benchmark_results, init_db
from main import app


def test_focus_zone_cv_pipeline():
    pipeline = CVPipeline(focus_zone_id="zone_a")
    assert pipeline.backend_type == "onnx"
    res = pipeline.process_next_frame()
    assert "counts" in res
    assert "avg_confidence" in res
    # In focus_zone_id="zone_a", non-focused zones must remain 0
    for zid in ["zone_b", "zone_c", "zone_d", "zone_e"]:
        assert res["counts"][zid] == 0


def test_run_accuracy_benchmark_on_sample_video():
    init_db()
    sample_path = os.path.join(DATA_DIR, "sample_pedestrians.mp4")
    assert os.path.exists(sample_path)

    report = run_accuracy_benchmark(
        video_path=sample_path,
        focus_zone_id="zone_a",
        ground_truth_count=20,
        sample_stride=15,
        max_samples=25,
    )
    assert report["video_name"] == "sample_pedestrians.mp4"
    assert report["frames_analyzed"] > 0
    assert report["avg_fps"] > 0
    assert report["counting_accuracy_pct"] is not None
    assert 0.0 <= report["counting_accuracy_pct"] <= 100.0
    assert report["forecast_accuracy_pct"] is not None
    assert 0.0 <= report["forecast_accuracy_pct"] <= 100.0
    assert len(report["timeline"]) == report["frames_analyzed"]


def test_upload_select_and_benchmark_endpoints():
    sample_path = os.path.join(DATA_DIR, "sample_pedestrians.mp4")
    client = TestClient(app)

    # 1. List videos
    resp = client.get("/api/videos")
    assert resp.status_code == 200
    data = resp.json()
    assert any(v["name"] == "sample_pedestrians.mp4" for v in data["videos"])

    # 2. Upload video
    with open(sample_path, "rb") as f:
        up_resp = client.post(
            "/api/videos/upload",
            files={"file": ("test_cam_clip.mp4", f, "video/mp4")},
            data={"focus_zone_id": "zone_a", "activate_live": "false"},
        )
    assert up_resp.status_code == 200
    up_data = up_resp.json()
    assert up_data["status"] == "success"
    uploaded_name = up_data["video_name"]
    assert up_data["frames"] > 0

    # 3. Run benchmark on uploaded video
    bm_resp = client.post(
        "/api/videos/benchmark",
        json={
            "video_name": uploaded_name,
            "focus_zone_id": "zone_a",
            "ground_truth_count": 18,
            "sample_stride": 20,
        },
    )
    assert bm_resp.status_code == 200
    bm_data = bm_resp.json()
    assert bm_data["video_name"] == uploaded_name
    assert bm_data["counting_accuracy_pct"] is not None
    assert bm_data["forecast_accuracy_pct"] is not None

    # 4. Verify saved in SQLite benchmarks list
    list_bm = client.get("/api/videos/benchmarks")
    assert list_bm.status_code == 200
    assert any(b["video_name"] == uploaded_name for b in list_bm.json()["benchmarks"])

    # Cleanup uploaded test file and preview if created
    uploaded_file = os.path.join(UPLOADS_DIR, uploaded_name)
    if os.path.exists(uploaded_file):
        os.remove(uploaded_file)
    if bm_data.get("preview_image"):
        prev_file = os.path.join(UPLOADS_DIR, bm_data["preview_image"])
        if os.path.exists(prev_file):
            os.remove(prev_file)


def test_rtsp_credential_masking_and_validation():
    pipeline = CVPipeline()
    pipeline.video_source = "rtsp://admin:SuperSecret123@192.168.1.108:554/cam/realmonitor?channel=1&subtype=1"
    label = pipeline.source_label()
    assert "SuperSecret123" not in label
    assert "rtsp://***@192.168.1.108" in label

    client = TestClient(app)
    bad = client.post("/api/videos/stream_source", json={"source_url": "ftp://invalid"})
    assert bad.status_code == 400
