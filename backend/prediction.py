"""CrowdEcho Prediction Engine
Implements:
- Moving Average & Exponential Smoothing (EMA)
- Inter-Zone Transition Graph Flow Propagation
- Short-term Congestion Forecasting: P(t+h) = C(t) + h * (alpha * I - beta * O) + gamma * sum(T_j->i)
- Dynamic linear trend regression
"""
import numpy as np
from typing import Dict, List, Tuple, Any
from config import PREDICTION_CONFIG, RISK_THRESHOLDS
from models import RiskLevel


class PredictionEngine:
    def __init__(self, config: Dict[str, Any] = PREDICTION_CONFIG, thresholds: Dict[str, float] = RISK_THRESHOLDS):
        self.alpha = config.get("alpha", 0.95)
        self.beta = config.get("beta", 0.90)
        self.gamma = config.get("gamma", 0.85)
        self.ema_alpha = config.get("ema_alpha", 0.30)
        self.horizons = config.get("horizons", [1, 3, 5])
        self.warning_threshold = thresholds.get("warning_ratio", 0.70)
        self.critical_threshold = thresholds.get("critical_ratio", 0.90)

    def smooth_flow(self, prev_smoothed: float, current_raw: float) -> float:
        """Applies Exponential Moving Average (EMA) smoothing to flow rates"""
        return (1.0 - self.ema_alpha) * prev_smoothed + self.ema_alpha * current_raw

    def calculate_linear_trend(self, history: List[int]) -> float:
        """Calculates linear slope (people/min) from recent occupancy history"""
        if len(history) < 2:
            return 0.0
        n = len(history)
        x = np.arange(n)
        y = np.array(history)
        slope, _ = np.polyfit(x, y, 1)
        return float(slope)

    def forecast_zone(
        self,
        current_count: int,
        capacity: int,
        inflow_per_min: float,
        outflow_per_min: float,
        incoming_transitions_rate: float,
        recent_history: List[int] = None
    ) -> Tuple[Dict[str, int], Dict[str, RiskLevel]]:
        """
        Computes forecasts P(t+h) for h in [1, 3, 5] minutes.
        Formula:
            P(t+h) = C(t) + h * (alpha * I(t) - beta * O(t)) + (h * 0.3 * gamma * incoming_transitions)
        """
        predictions: Dict[str, int] = {}
        predicted_risk: Dict[str, RiskLevel] = {}

        # Optional linear regression trend weighting
        trend = self.calculate_linear_trend(recent_history or [])

        for h in self.horizons:
            # Propagate directed transitions from neighboring zones
            transition_term = (h * 0.3 * self.gamma * incoming_transitions_rate)
            
            # Flow delta
            net_rate = (self.alpha * inflow_per_min - self.beta * outflow_per_min)
            delta = h * net_rate + transition_term + (0.2 * trend * h)

            # Prevent negative count
            forecast_val = max(0, int(round(current_count + delta)))
            predictions[str(h)] = forecast_val

            # Risk categorization
            density_ratio = forecast_val / (capacity or 1)
            if density_ratio >= self.critical_threshold:
                predicted_risk[str(h)] = RiskLevel.CRITICAL
            elif density_ratio >= self.warning_threshold:
                predicted_risk[str(h)] = RiskLevel.WARNING
            else:
                predicted_risk[str(h)] = RiskLevel.NORMAL

        return predictions, predicted_risk

    def classify_current_risk(self, current_count: int, capacity: int, predicted_risk_3m: RiskLevel) -> RiskLevel:
        """Determines zone overall risk considering both current load and +3m horizon"""
        ratio = current_count / (capacity or 1)
        if ratio >= self.critical_threshold or predicted_risk_3m == RiskLevel.CRITICAL:
            return RiskLevel.CRITICAL
        elif ratio >= self.warning_threshold or predicted_risk_3m == RiskLevel.WARNING:
            return RiskLevel.WARNING
        return RiskLevel.NORMAL
