"""Unit tests specifically verifying CrowdEcho mathematical formulas:
- EMA smoothing
- Forecast equation: P(t+h) = C(t) + h * (alpha * I - beta * O) + gamma * sum(T)
- Risk classification
- Tactical recommendation rules
"""
import pytest
from prediction import PredictionEngine
from recommendations import RecommendationEngine
from models import RiskLevel, ActionType


def test_ema_smoothing():
    engine = PredictionEngine()
    prev = 10.0
    curr = 20.0
    # ema_alpha = 0.30 -> (1 - 0.3)*10 + 0.3*20 = 7.0 + 6.0 = 13.0
    smoothed = engine.smooth_flow(prev, curr)
    assert abs(smoothed - 13.0) < 1e-4


def test_forecast_formula_math():
    engine = PredictionEngine()
    current_count = 200
    capacity = 250
    inflow = 20.0
    outflow = 10.0
    incoming_trans = 5.0

    # alpha=0.95, beta=0.90, gamma=0.85
    # for h=1:
    # net_rate = 0.95*20 - 0.90*10 = 19 - 9 = 10
    # trans_term = 1 * 0.3 * 0.85 * 5 = 1.275
    # total delta = 10 + 1.275 = 11.275 -> round(200 + 11.275) = 211
    preds, risks = engine.forecast_zone(
        current_count=current_count,
        capacity=capacity,
        inflow_per_min=inflow,
        outflow_per_min=outflow,
        incoming_transitions_rate=incoming_trans
    )

    assert preds["1"] == 211
    assert "3" in preds
    assert "5" in preds
    assert preds["5"] > preds["3"] > preds["1"] > current_count


def test_risk_classification_thresholds():
    engine = PredictionEngine()
    capacity = 200

    # Below 70% (139/200 = 0.695) -> NORMAL
    preds, risks = engine.forecast_zone(130, capacity, 5.0, 5.0, 0.0)
    assert risks["1"] == RiskLevel.NORMAL

    # 70% to 89% (160/200 = 0.80) -> WARNING
    preds, risks = engine.forecast_zone(160, capacity, 5.0, 5.0, 0.0)
    assert risks["1"] == RiskLevel.WARNING

    # >= 90% (185/200 = 0.925) -> CRITICAL
    preds, risks = engine.forecast_zone(185, capacity, 5.0, 5.0, 0.0)
    assert risks["1"] == RiskLevel.CRITICAL


def test_recommendation_rule_critical_redirect():
    preds = {"1": 240, "3": 268, "5": 295}
    pred_risk = {"1": RiskLevel.WARNING, "3": RiskLevel.CRITICAL, "5": RiskLevel.CRITICAL}
    
    rec = RecommendationEngine.evaluate(
        zone_id="zone_a",
        zone_name="Main Stage",
        current_count=220,
        capacity=250,
        inflow_per_min=24.0,
        outflow_per_min=6.0,
        predictions=preds,
        predicted_risk=pred_risk,
        highest_transition_source="Food Court"
    )

    assert rec is not None
    assert rec.action_type == ActionType.REDIRECT
    assert "Main Stage" in rec.reason
    assert rec.target_zone == "zone_d"
    assert rec.time_to_congestion_min == 3


def test_recommendation_rule_warning_monitor():
    preds = {"1": 150, "3": 155, "5": 160}
    pred_risk = {"1": RiskLevel.NORMAL, "3": RiskLevel.WARNING, "5": RiskLevel.WARNING}

    rec = RecommendationEngine.evaluate(
        zone_id="zone_b",
        zone_name="Food Court",
        current_count=145,
        capacity=200,
        inflow_per_min=10.0,
        outflow_per_min=8.0,
        predictions=preds,
        predicted_risk=pred_risk
    )

    assert rec is not None
    assert rec.action_type == ActionType.MONITOR
    assert rec.time_to_congestion_min == 3
