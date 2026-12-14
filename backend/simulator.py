"""CrowdEcho Simulation Engine
Generates realistic scripted crowd dynamics, inter-zone flows, predictions, and alerts.
Guaranteed to emit the exact same JSON schema as the real CV pipeline.
"""
import time
import math
import random
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

from models import (
    CrowdEchoLiveState,
    SystemSummary,
    ZoneState,
    TransitionFlow,
    Alert,
    RecommendedAction,
    RiskLevel,
    ActionType,
    ScenarioType
)
from config import DEFAULT_ZONES, PREDICTION_CONFIG, RISK_THRESHOLDS


class CrowdSimulator:
    def __init__(self):
        self.scenario = ScenarioType.CONCERT_RUSH
        self.tick_count = 0
        self.is_simulation = True
        self.acknowledged_alerts = set()
        
        # Internal state store for zone occupancy and flows
        self.zone_data: Dict[str, Dict[str, Any]] = {}
        self._initialize_scenario(self.scenario)

    def set_scenario(self, scenario_name: str) -> bool:
        try:
            scenario = ScenarioType(scenario_name)
            self.scenario = scenario
            self.tick_count = 0
            self.acknowledged_alerts.clear()
            self._initialize_scenario(scenario)
            return True
        except ValueError:
            return False

    def _initialize_scenario(self, scenario: ScenarioType):
        """Seed initial occupancy and baseline flows for each scenario"""
        for zone in DEFAULT_ZONES:
            zid = zone["zone_id"]
            cap = zone["capacity"]
            
            if scenario == ScenarioType.CONCERT_RUSH:
                if zid == "zone_a":     # Main Stage
                    count = int(cap * 0.86)
                    inflow = 24.5
                    outflow = 6.2
                elif zid == "zone_b":   # Food Court
                    count = int(cap * 0.82)
                    inflow = 14.0
                    outflow = 22.0
                elif zid == "zone_c":   # Registration
                    count = int(cap * 0.35)
                    inflow = 5.0
                    outflow = 6.5
                elif zid == "zone_d":   # Exhibition
                    count = int(cap * 0.72)
                    inflow = 11.2
                    outflow = 9.8
                else:                   # Exit Gate
                    count = int(cap * 0.48)
                    inflow = 8.0
                    outflow = 12.0

            elif scenario == ScenarioType.FOOD_SURGE:
                if zid == "zone_b":     # Food Court
                    count = int(cap * 0.88)
                    inflow = 28.0
                    outflow = 10.0
                elif zid == "zone_a":   # Main Stage
                    count = int(cap * 0.55)
                    inflow = 8.0
                    outflow = 18.0
                elif zid == "zone_d":   # Exhibition
                    count = int(cap * 0.50)
                    inflow = 6.0
                    outflow = 14.0
                elif zid == "zone_c":
                    count = int(cap * 0.30)
                    inflow = 4.0
                    outflow = 5.0
                else:
                    count = int(cap * 0.40)
                    inflow = 7.0
                    outflow = 8.0

            elif scenario == ScenarioType.EGRESS_STAMPEDE:
                if zid == "zone_e":     # Exit Gate
                    count = int(cap * 0.92)
                    inflow = 34.0
                    outflow = 16.0
                elif zid == "zone_a":   # Main Stage emptying
                    count = int(cap * 0.60)
                    inflow = 4.0
                    outflow = 28.0
                elif zid == "zone_d":   # Exhibition emptying
                    count = int(cap * 0.45)
                    inflow = 3.0
                    outflow = 20.0
                elif zid == "zone_b":
                    count = int(cap * 0.40)
                    inflow = 4.0
                    outflow = 15.0
                else:
                    count = int(cap * 0.20)
                    inflow = 2.0
                    outflow = 10.0

            else:  # NORMAL_FLOW
                if zid == "zone_a":
                    count = int(cap * 0.52)
                elif zid == "zone_b":
                    count = int(cap * 0.45)
                elif zid == "zone_c":
                    count = int(cap * 0.28)
                elif zid == "zone_d":
                    count = int(cap * 0.42)
                else:
                    count = int(cap * 0.32)
                inflow = 8.0 + random.uniform(-1, 1)
                outflow = 7.8 + random.uniform(-1, 1)

            self.zone_data[zid] = {
                "count": count,
                "capacity": cap,
                "name": zone["name"],
                "inflow": inflow,
                "outflow": outflow,
                "smoothed_inflow": inflow,
                "smoothed_outflow": outflow
            }

    def step(self) -> CrowdEchoLiveState:
        """Advance simulation tick by 1 second and produce full state"""
        self.tick_count += 1
        t = self.tick_count

        # Small natural oscillations
        for zid, z in self.zone_data.items():
            noise = math.sin(t * 0.1 + hash(zid) % 10) * 0.8
            z["inflow"] = max(1.0, z["inflow"] + noise * 0.2)
            z["outflow"] = max(1.0, z["outflow"] - noise * 0.15)
            
            # Apply EMA smoothing (alpha = 0.3)
            ema = PREDICTION_CONFIG["ema_alpha"]
            z["smoothed_inflow"] = (1 - ema) * z["smoothed_inflow"] + ema * z["inflow"]
            z["smoothed_outflow"] = (1 - ema) * z["smoothed_outflow"] + ema * z["outflow"]

            # Slow occupancy drift based on net flow
            net_rate_per_sec = (z["smoothed_inflow"] - z["smoothed_outflow"]) / 60.0
            if random.random() < abs(net_rate_per_sec):
                step_change = 1 if net_rate_per_sec > 0 else -1
                z["count"] = max(5, min(int(z["capacity"] * 1.3), z["count"] + step_change))

        # Build inter-zone transitions graph
        transitions = self._compute_transitions()

        # Compute zone predictions, risk, and recommendations
        zones_state: List[ZoneState] = []
        critical_count = 0
        warning_count = 0
        total_count = 0
        total_cap = 0

        for zid, z in self.zone_data.items():
            cap = z["capacity"]
            curr = z["count"]
            density = round(curr / cap, 3)
            total_count += curr
            total_cap += cap

            # Cross-zone transition flow into this zone
            coupling_inflow = sum(
                tr.flow_rate_per_min for tr in transitions if tr.to_zone == zid
            ) * PREDICTION_CONFIG["gamma"]

            # Forecasting for h in [1, 3, 5]
            # Formula: P(t+h) = C(t) + h * (alpha * I - beta * O) + gamma * coupling
            alpha = PREDICTION_CONFIG["alpha"]
            beta = PREDICTION_CONFIG["beta"]
            
            predictions: Dict[str, int] = {}
            predicted_risk: Dict[str, RiskLevel] = {}

            for h in PREDICTION_CONFIG["horizons"]:
                delta = h * (alpha * z["smoothed_inflow"] - beta * z["smoothed_outflow"]) + (h * 0.3 * coupling_inflow)
                pred_val = max(0, int(round(curr + delta)))
                predictions[str(h)] = pred_val
                
                ratio = pred_val / cap
                if ratio >= RISK_THRESHOLDS["critical_ratio"]:
                    predicted_risk[str(h)] = RiskLevel.CRITICAL
                elif ratio >= RISK_THRESHOLDS["warning_ratio"]:
                    predicted_risk[str(h)] = RiskLevel.WARNING
                else:
                    predicted_risk[str(h)] = RiskLevel.NORMAL

            # Zone current risk
            curr_ratio = curr / cap
            if curr_ratio >= RISK_THRESHOLDS["critical_ratio"] or predicted_risk["3"] == RiskLevel.CRITICAL:
                zone_risk = RiskLevel.CRITICAL
                critical_count += 1
            elif curr_ratio >= RISK_THRESHOLDS["warning_ratio"] or predicted_risk["3"] == RiskLevel.WARNING:
                zone_risk = RiskLevel.WARNING
                warning_count += 1
            else:
                zone_risk = RiskLevel.NORMAL

            # Rule-based recommendations
            rec = self._generate_recommendation(zid, z, predictions, predicted_risk)

            zones_state.append(
                ZoneState(
                    zone_id=zid,
                    name=z["name"],
                    current_count=curr,
                    capacity=cap,
                    density=density,
                    risk=zone_risk,
                    risk_score=min(1.0, round(curr_ratio, 2)),
                    inflow_per_min=round(z["smoothed_inflow"], 1),
                    outflow_per_min=round(z["smoothed_outflow"], 1),
                    predictions=predictions,
                    predicted_risk=predicted_risk,
                    recommended_action=rec
                )
            )

        # Active Alerts Queue
        alerts = self._generate_active_alerts(zones_state)

        # Summary
        summary = SystemSummary(
            total_count=total_count,
            total_capacity=total_cap,
            overall_density_pct=round((total_count / total_cap) * 100, 1),
            active_cameras=len(DEFAULT_ZONES),
            zones_monitored=len(DEFAULT_ZONES),
            critical_zones_count=critical_count,
            warning_zones_count=warning_count
        )

        iso_now = datetime.now(timezone.utc).isoformat()
        return CrowdEchoLiveState(
            timestamp=iso_now,
            is_simulation=self.is_simulation,
            scenario_name=self.scenario.value,
            summary=summary,
            zones=zones_state,
            transitions=transitions,
            active_alerts=alerts
        )

    def _compute_transitions(self) -> List[TransitionFlow]:
        """Compute directed flow rates between zones based on active scenario"""
        t = self.tick_count
        wobble = math.sin(t * 0.15) * 1.5

        if self.scenario == ScenarioType.CONCERT_RUSH:
            return [
                TransitionFlow(from_zone="zone_b", to_zone="zone_a", flow_rate_per_min=round(18.5 + wobble, 1), active_tracks=15),
                TransitionFlow(from_zone="zone_d", to_zone="zone_a", flow_rate_per_min=round(7.2 + wobble * 0.5, 1), active_tracks=6),
                TransitionFlow(from_zone="zone_c", to_zone="zone_d", flow_rate_per_min=round(4.0, 1), active_tracks=3),
                TransitionFlow(from_zone="zone_a", to_zone="zone_e", flow_rate_per_min=round(5.8, 1), active_tracks=4)
            ]
        elif self.scenario == ScenarioType.FOOD_SURGE:
            return [
                TransitionFlow(from_zone="zone_a", to_zone="zone_b", flow_rate_per_min=round(16.0 + wobble, 1), active_tracks=12),
                TransitionFlow(from_zone="zone_d", to_zone="zone_b", flow_rate_per_min=round(12.0 + wobble * 0.6, 1), active_tracks=9),
                TransitionFlow(from_zone="zone_b", to_zone="zone_e", flow_rate_per_min=round(9.5, 1), active_tracks=7)
            ]
        elif self.scenario == ScenarioType.EGRESS_STAMPEDE:
            return [
                TransitionFlow(from_zone="zone_a", to_zone="zone_e", flow_rate_per_min=round(24.0 + wobble, 1), active_tracks=19),
                TransitionFlow(from_zone="zone_d", to_zone="zone_e", flow_rate_per_min=round(16.5 + wobble * 0.5, 1), active_tracks=13),
                TransitionFlow(from_zone="zone_b", to_zone="zone_e", flow_rate_per_min=round(11.0, 1), active_tracks=8)
            ]
        else: # NORMAL_FLOW
            return [
                TransitionFlow(from_zone="zone_c", to_zone="zone_d", flow_rate_per_min=4.2, active_tracks=3),
                TransitionFlow(from_zone="zone_d", to_zone="zone_a", flow_rate_per_min=5.0, active_tracks=4),
                TransitionFlow(from_zone="zone_a", to_zone="zone_b", flow_rate_per_min=6.1, active_tracks=5),
                TransitionFlow(from_zone="zone_b", to_zone="zone_e", flow_rate_per_min=4.8, active_tracks=4)
            ]

    def _generate_recommendation(
        self,
        zid: str,
        z: Dict[str, Any],
        pred: Dict[str, int],
        pred_risk: Dict[str, RiskLevel]
    ) -> Optional[RecommendedAction]:
        cap = z["capacity"]
        
        # Rule 1: Bottleneck at t+3 min
        if pred_risk["3"] == RiskLevel.CRITICAL:
            if zid == "zone_a":
                return RecommendedAction(
                    action_id=f"ACT-{zid.upper()}-01",
                    title="Redirect Entryway Corridor & Deploy Marshals",
                    action_type=ActionType.REDIRECT,
                    reason=f"Main Stage expected at {pred['3']}/{cap} ({int(pred['3']/cap*100)}%) in 3 min due to incoming surge from Food Court corridor.",
                    target_zone="zone_d",
                    time_to_congestion_min=3
                )
            elif zid == "zone_b":
                return RecommendedAction(
                    action_id=f"ACT-{zid.upper()}-01",
                    title="Open Auxiliary Food Counters",
                    action_type=ActionType.DEPLOY,
                    reason=f"Food Court queue expected at {pred['3']}/{cap} ({int(pred['3']/cap*100)}%) in 3 min.",
                    target_zone="zone_d",
                    time_to_congestion_min=3
                )
            elif zid == "zone_e":
                return RecommendedAction(
                    action_id=f"ACT-{zid.upper()}-01",
                    title="Open Emergency Overflow Egress Gates 3 & 4",
                    action_type=ActionType.RESTRICT,
                    reason=f"Exit Gate bottleneck: {pred['3']}/{cap} expected in 3 min. Free egress passage required.",
                    target_zone=None,
                    time_to_congestion_min=3
                )

        # Rule 2: Warning state
        elif pred_risk["3"] == RiskLevel.WARNING:
            return RecommendedAction(
                action_id=f"ACT-{zid.upper()}-02",
                title="Pre-position Stanchions & Monitor Corridor",
                action_type=ActionType.MONITOR,
                reason=f"{z['name']} approaching threshold ({pred['3']}/{cap} in 3 min). Maintain flow vigilance.",
                target_zone=None,
                time_to_congestion_min=3
            )
        return None

    def _generate_active_alerts(self, zones: List[ZoneState]) -> List[Alert]:
        alerts: List[Alert] = []
        now_str = datetime.now(timezone.utc).isoformat()

        for z in zones:
            if z.risk == RiskLevel.CRITICAL and z.recommended_action:
                aid = f"ALT-{z.zone_id.upper()}-CRIT"
                alerts.append(
                    Alert(
                        id=aid,
                        timestamp=now_str,
                        zone_id=z.zone_id,
                        zone_name=z.name,
                        severity=RiskLevel.CRITICAL,
                        headline=f"{z.name}: {z.predictions['3']}/{z.capacity} ({int(z.predictions['3']/z.capacity*100)}%) expected in 3 min",
                        action=f"{z.recommended_action.title}. {z.recommended_action.reason}",
                        time_to_event_min=z.recommended_action.time_to_congestion_min,
                        acknowledged=(aid in self.acknowledged_alerts)
                    )
                )
            elif z.risk == RiskLevel.WARNING and z.recommended_action:
                aid = f"ALT-{z.zone_id.upper()}-WARN"
                alerts.append(
                    Alert(
                        id=aid,
                        timestamp=now_str,
                        zone_id=z.zone_id,
                        zone_name=z.name,
                        severity=RiskLevel.WARNING,
                        headline=f"{z.name}: Approaching capacity ({z.current_count}/{z.capacity})",
                        action=z.recommended_action.reason,
                        time_to_event_min=z.recommended_action.time_to_congestion_min,
                        acknowledged=(aid in self.acknowledged_alerts)
                    )
                )
        return alerts

    def acknowledge_alert(self, alert_id: str):
        self.acknowledged_alerts.add(alert_id)

    def generate_synthetic_cam_detections(self, zone_id: str) -> Dict[str, Any]:
        """Generate realistic synthetic camera detection frame with bounding boxes and track vectors"""
        zone = next((z for z in DEFAULT_ZONES if z["zone_id"] == zone_id), DEFAULT_ZONES[0])
        zdata = self.zone_data.get(zone_id, {"count": 40})
        count = min(35, max(6, zdata["count"] // 6))

        detections = []
        random.seed(self.tick_count + hash(zone_id) % 1000)
        for i in range(count):
            tid = f"ID-{(hash(zone_id) * 31 + i * 17 + self.tick_count // 5) % 9000 + 1000}"
            # Centered pedestrian spread
            x = int(random.uniform(50, 580))
            y = int(random.uniform(80, 360))
            w = int(random.uniform(28, 48))
            h = int(w * 2.4)
            vx = round(random.uniform(-1.5, 2.5), 1)
            vy = round(random.uniform(-0.8, 1.2), 1)
            conf = round(random.uniform(0.78, 0.96), 2)
            detections.append({
                "track_id": tid,
                "bbox": [x, y, w, h],
                "confidence": conf,
                "velocity": [vx, vy]
            })

        return {
            "camera_id": zone["camera_id"],
            "zone_id": zone_id,
            "zone_name": zone["name"],
            "fps": round(23.8 + random.uniform(-0.4, 0.4), 1),
            "status": "SIMULATED_FEED" if self.is_simulation else "LIVE_CV_FEED",
            "active_tracks_count": len(detections),
            "detections": detections
        }
