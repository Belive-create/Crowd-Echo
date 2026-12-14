"""CrowdEcho Configuration & Zone Registry
"""
import os
from typing import Dict, Any, List

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(BACKEND_DIR)
DATA_DIR = os.environ.get("CROWDECHO_DATA_DIR", os.path.join(BASE_DIR, "data"))
UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")

# Event & Zone Configurations
DEFAULT_ZONES: List[Dict[str, Any]] = [
    {
        "zone_id": "zone_a",
        "name": "Main Stage",
        "capacity": 250,
        "camera_id": "CAM-01",
        "color": "#ef4444",
        "neighbors": ["zone_b", "zone_c", "zone_d", "zone_e"],
        "polygon": [[40, 40], [250, 40], [250, 220], [40, 220]]
    },
    {
        "zone_id": "zone_b",
        "name": "Food Court",
        "capacity": 200,
        "camera_id": "CAM-02",
        "color": "#f59e0b",
        "neighbors": ["zone_a", "zone_d"],
        "polygon": [[300, 40], [660, 40], [660, 180], [300, 180]]
    },
    {
        "zone_id": "zone_c",
        "name": "Registration",
        "capacity": 120,
        "camera_id": "CAM-03",
        "color": "#10b981",
        "neighbors": ["zone_a", "zone_d"],
        "polygon": [[40, 260], [250, 260], [250, 400], [40, 400]]
    },
    {
        "zone_id": "zone_d",
        "name": "Exhibition",
        "capacity": 180,
        "camera_id": "CAM-04",
        "color": "#10b981",
        "neighbors": ["zone_a", "zone_b", "zone_e"],
        "polygon": [[300, 220], [540, 220], [540, 400], [300, 400]]
    },
    {
        "zone_id": "zone_e",
        "name": "Exit Gate",
        "capacity": 100,
        "camera_id": "CAM-05",
        "color": "#10b981",
        "neighbors": ["zone_a", "zone_d"],
        "polygon": [[570, 220], [660, 220], [660, 400], [570, 400]]
    }
]

# Prediction Parameters
PREDICTION_CONFIG = {
    "alpha": 0.95,       # Inflow calibration weight
    "beta": 0.90,        # Outflow calibration weight
    "gamma": 0.85,       # Cross-zone transition propagation weight
    "ema_alpha": 0.30,   # Exponential smoothing factor
    "horizons": [1, 3, 5]
}

# Risk Thresholds
RISK_THRESHOLDS = {
    "warning_ratio": 0.70,   # 70% of capacity
    "critical_ratio": 0.90   # 90% of capacity
}

# System settings
SYSTEM_CONFIG = {
    "fps_target": 24.0,
    "websocket_interval_sec": 1.0,
    "db_path": os.environ.get("CROWDECHO_DB_PATH", os.path.join(DATA_DIR, "crowdecho.db"))
}
