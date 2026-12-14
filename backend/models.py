"""CrowdEcho Data Models & Schema Definitions
Strictly conforming to docs/schema.json
"""
from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict


class RiskLevel(str, Enum):
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class ActionType(str, Enum):
    REDIRECT = "REDIRECT"
    DEPLOY = "DEPLOY"
    RESTRICT = "RESTRICT"
    MONITOR = "MONITOR"


class ModeType(str, Enum):
    LIVE = "LIVE"
    SIMULATION = "SIMULATION"


class ScenarioType(str, Enum):
    CONCERT_RUSH = "CONCERT_RUSH"
    FOOD_SURGE = "FOOD_SURGE"
    EGRESS_STAMPEDE = "EGRESS_STAMPEDE"
    NORMAL_FLOW = "NORMAL_FLOW"


class RecommendedAction(BaseModel):
    action_id: str
    title: str
    action_type: ActionType
    reason: str
    target_zone: Optional[str] = None
    time_to_congestion_min: int


class ZonePredictions(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    min_1: int = Field(alias="1")
    min_3: int = Field(alias="3")
    min_5: int = Field(alias="5")


class ZonePredictedRisk(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    min_1: RiskLevel = Field(alias="1")
    min_3: RiskLevel = Field(alias="3")
    min_5: RiskLevel = Field(alias="5")


class ZoneState(BaseModel):
    zone_id: str
    name: str
    current_count: int
    capacity: int
    density: float
    risk: RiskLevel
    risk_score: float
    inflow_per_min: float
    outflow_per_min: float
    predictions: Dict[str, int]
    predicted_risk: Dict[str, RiskLevel]
    recommended_action: Optional[RecommendedAction] = None


class TransitionFlow(BaseModel):
    from_zone: str
    to_zone: str
    flow_rate_per_min: float
    active_tracks: int


class Alert(BaseModel):
    id: str
    timestamp: str
    zone_id: str
    zone_name: str
    severity: RiskLevel
    headline: str
    action: str
    time_to_event_min: int
    acknowledged: bool = False


class SystemSummary(BaseModel):
    total_count: int
    total_capacity: int
    overall_density_pct: float
    active_cameras: int
    zones_monitored: int
    critical_zones_count: int
    warning_zones_count: int


class CrowdEchoLiveState(BaseModel):
    timestamp: str
    is_simulation: bool
    scenario_name: str
    summary: SystemSummary
    zones: List[ZoneState]
    transitions: List[TransitionFlow]
    active_alerts: List[Alert]
