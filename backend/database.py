r"""CrowdEcho SQLite History & Forensics Persistence
Maintains historical telemetry and alerts for post-event analytics and Recharts timelines.
Database stored in data/crowdecho.db (or CROWDECHO_DB_PATH).
"""
import sqlite3
import os
import json
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

from config import SYSTEM_CONFIG

DB_PATH = SYSTEM_CONFIG["db_path"]


def get_db_connection() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes tables for telemetry and alerts history"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS telemetry_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        zone_id TEXT NOT NULL,
        current_count INTEGER NOT NULL,
        capacity INTEGER NOT NULL,
        density REAL NOT NULL,
        inflow REAL NOT NULL,
        outflow REAL NOT NULL,
        pred_1 INTEGER NOT NULL,
        pred_3 INTEGER NOT NULL,
        pred_5 INTEGER NOT NULL,
        risk TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alerts_history (
        id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        zone_id TEXT NOT NULL,
        zone_name TEXT NOT NULL,
        severity TEXT NOT NULL,
        headline TEXT NOT NULL,
        action TEXT NOT NULL,
        time_to_event_min INTEGER NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS video_benchmarks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        video_name TEXT NOT NULL,
        focus_zone_id TEXT,
        ground_truth_count INTEGER,
        frames_analyzed INTEGER NOT NULL,
        video_duration_sec REAL NOT NULL,
        avg_detected REAL NOT NULL,
        max_detected INTEGER NOT NULL,
        min_detected INTEGER NOT NULL,
        unique_tracks INTEGER NOT NULL,
        avg_confidence_pct REAL NOT NULL,
        avg_fps REAL NOT NULL,
        counting_accuracy_pct REAL,
        forecast_mae REAL,
        forecast_rmse REAL,
        forecast_accuracy_pct REAL,
        preview_image TEXT,
        timeline_json TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()


def log_telemetry_snapshot(live_state_dict: Dict[str, Any]):
    """Saves zone states into telemetry_history table"""
    conn = get_db_connection()
    cursor = conn.cursor()
    ts = live_state_dict.get("timestamp", datetime.now(timezone.utc).isoformat())

    for z in live_state_dict.get("zones", []):
        preds = z.get("predictions", {})
        cursor.execute("""
        INSERT INTO telemetry_history 
        (timestamp, zone_id, current_count, capacity, density, inflow, outflow, pred_1, pred_3, pred_5, risk)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ts,
            z["zone_id"],
            z["current_count"],
            z["capacity"],
            z["density"],
            z["inflow_per_min"],
            z["outflow_per_min"],
            preds.get("1", z["current_count"]),
            preds.get("3", z["current_count"]),
            preds.get("5", z["current_count"]),
            z["risk"]
        ))

    # Log alerts if any
    for a in live_state_dict.get("active_alerts", []):
        cursor.execute("""
        INSERT OR IGNORE INTO alerts_history
        (id, timestamp, zone_id, zone_name, severity, headline, action, time_to_event_min)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            a["id"],
            a["timestamp"],
            a["zone_id"],
            a["zone_name"],
            a["severity"],
            a["headline"],
            a["action"],
            a["time_to_event_min"]
        ))

    conn.commit()
    conn.close()


def get_historical_series(limit: int = 30) -> List[Dict[str, Any]]:
    """Returns aggregated time series for Recharts frontend analytics"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT 
        strftime('%H:%M:%S', timestamp) as time_label,
        timestamp,
        zone_id,
        current_count,
        pred_3,
        capacity
    FROM telemetry_history
    ORDER BY id DESC
    LIMIT ?
    """, (limit * 5,))

    rows = cursor.fetchall()
    conn.close()

    # Group by timestamp
    grouped = {}
    for r in reversed(rows):
        ts = r["time_label"]
        if ts not in grouped:
            grouped[ts] = {"time": ts}
        zid = r["zone_id"]
        grouped[ts][f"{zid}_count"] = r["current_count"]
        grouped[ts][f"{zid}_pred3"] = r["pred_3"]
        grouped[ts][f"{zid}_capacity"] = r["capacity"]

    return list(grouped.values())


def save_benchmark_result(result: Dict[str, Any]) -> int:
    """Persists a video accuracy benchmark run into SQLite"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO video_benchmarks (
        timestamp, video_name, focus_zone_id, ground_truth_count,
        frames_analyzed, video_duration_sec, avg_detected, max_detected,
        min_detected, unique_tracks, avg_confidence_pct, avg_fps,
        counting_accuracy_pct, forecast_mae, forecast_rmse, forecast_accuracy_pct,
        preview_image, timeline_json
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        result.get("timestamp", datetime.now(timezone.utc).isoformat()),
        result["video_name"],
        result.get("focus_zone_id"),
        result.get("ground_truth_count"),
        result["frames_analyzed"],
        result["video_duration_sec"],
        result["avg_detected"],
        result["max_detected"],
        result["min_detected"],
        result["unique_tracks"],
        result["avg_confidence_pct"],
        result["avg_fps"],
        result.get("counting_accuracy_pct"),
        result.get("forecast_mae"),
        result.get("forecast_rmse"),
        result.get("forecast_accuracy_pct"),
        result.get("preview_image"),
        json.dumps(result.get("timeline", []))
    ))
    row_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return row_id


def get_benchmark_results(limit: int = 10) -> List[Dict[str, Any]]:
    """Fetches recent video accuracy benchmark runs"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT * FROM video_benchmarks
    ORDER BY id DESC
    LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        item = dict(r)
        try:
            item["timeline"] = json.loads(item.pop("timeline_json", "[]"))
        except Exception:
            item["timeline"] = []
        results.append(item)
    return results


init_db()
