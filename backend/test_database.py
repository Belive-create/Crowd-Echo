"""Unit tests for SQLite History and Analytics persistence
"""
import pytest
import os
from database import init_db, log_telemetry_snapshot, get_historical_series, DB_PATH

def test_database_init():
    init_db()
    assert os.path.exists(DB_PATH)


def test_log_and_fetch_history():
    init_db()
    mock_state = {
        "timestamp": "2026-11-17T03:30:00Z",
        "zones": [
            {
                "zone_id": "zone_a",
                "current_count": 218,
                "capacity": 250,
                "density": 0.87,
                "inflow_per_min": 24.5,
                "outflow_per_min": 6.2,
                "predictions": {"1": 236, "3": 268, "5": 298},
                "risk": "WARNING"
            }
        ],
        "active_alerts": []
    }

    log_telemetry_snapshot(mock_state)
    series = get_historical_series(limit=10)
    assert isinstance(series, list)
