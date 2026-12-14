"""Unit tests for CrowdEcho simulation and prediction formulas
"""
import pytest
from simulator import CrowdSimulator
from models import RiskLevel, ScenarioType


def test_simulator_initialization():
    sim = CrowdSimulator()
    assert sim.scenario == ScenarioType.CONCERT_RUSH
    assert len(sim.zone_data) == 5
    assert "zone_a" in sim.zone_data


def test_simulation_step_schema_conformance():
    sim = CrowdSimulator()
    state = sim.step()
    
    # Check top-level properties
    assert state.is_simulation is True
    assert state.scenario_name == "CONCERT_RUSH"
    assert state.summary.total_count > 0
    assert state.summary.total_capacity > 0
    assert len(state.zones) == 5
    assert len(state.transitions) > 0

    # Verify predictions format
    zone_a = next(z for z in state.zones if z.zone_id == "zone_a")
    assert "1" in zone_a.predictions
    assert "3" in zone_a.predictions
    assert "5" in zone_a.predictions
    assert zone_a.predictions["1"] >= 0
    assert zone_a.predictions["3"] >= 0
    assert zone_a.predictions["5"] >= 0


def test_concert_rush_critical_prediction():
    sim = CrowdSimulator()
    sim.set_scenario("CONCERT_RUSH")
    state = sim.step()
    
    zone_a = next(z for z in state.zones if z.zone_id == "zone_a")
    # In Concert rush, Main Stage should be in Warning or Critical, with +3m prediction high
    assert zone_a.predictions["3"] >= zone_a.current_count
    assert zone_a.risk in [RiskLevel.WARNING, RiskLevel.CRITICAL]
    assert zone_a.recommended_action is not None
    assert zone_a.recommended_action.time_to_congestion_min == 3


def test_normal_flow_scenario():
    sim = CrowdSimulator()
    sim.set_scenario("NORMAL_FLOW")
    state = sim.step()
    
    for z in state.zones:
        # In normal flow, all zones should be normal risk
        assert z.risk == RiskLevel.NORMAL
        assert z.density < 0.70


def test_synthetic_camera_detections():
    sim = CrowdSimulator()
    cam_meta = sim.generate_synthetic_cam_detections("zone_a")
    assert cam_meta["camera_id"] == "CAM-01"
    assert len(cam_meta["detections"]) > 0
    first_det = cam_meta["detections"][0]
    assert "track_id" in first_det
    assert len(first_det["bbox"]) == 4
    assert len(first_det["velocity"]) == 2
