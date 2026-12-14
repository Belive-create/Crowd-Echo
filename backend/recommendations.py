"""CrowdEcho Rule-Based Tactical Recommendation Engine
Generates human-operator directives and volunteer/security dispatch orders.
"""
from typing import Optional, Dict, List
from models import RecommendedAction, ActionType, RiskLevel


class RecommendationEngine:
    @staticmethod
    def evaluate(
        zone_id: str,
        zone_name: str,
        current_count: int,
        capacity: int,
        inflow_per_min: float,
        outflow_per_min: float,
        predictions: Dict[str, int],
        predicted_risk: Dict[str, RiskLevel],
        highest_transition_source: Optional[str] = None
    ) -> Optional[RecommendedAction]:
        """
        Evaluates tactical rules:
        - Rule 1: Imminent Capacity Breach (+3 min predicted >= 100% capacity)
        - Rule 2: Rapid Inflow Imbalance (Inflow > 1.8 * Outflow and load > 75%)
        - Rule 3: Egress Obstruction (Exit Gate load > 85%)
        - Rule 4: Warning Level Pre-emptive Staging (t+3m WARNING)
        """
        pred_3 = predictions.get("3", current_count)
        load_pct = int(round((pred_3 / (capacity or 1)) * 100))
        
        # Rule 1: Imminent Bottleneck / Capacity Breach (+3 min)
        if predicted_risk.get("3") == RiskLevel.CRITICAL or pred_3 >= capacity:
            if zone_id == "zone_a":  # Main Stage
                return RecommendedAction(
                    action_id=f"ACT-{zone_id.upper()}-01",
                    title="Redirect Entryway Corridor & Deploy Marshals",
                    action_type=ActionType.REDIRECT,
                    reason=f"Main Stage expected at {pred_3}/{capacity} ({load_pct}%) in 3 min. Heavy influx from {highest_transition_source or 'Food Court'} corridor.",
                    target_zone="zone_d",
                    time_to_congestion_min=3
                )
            elif zone_id == "zone_b":  # Food Court
                return RecommendedAction(
                    action_id=f"ACT-{zone_id.upper()}-01",
                    title="Open Auxiliary Counters & Stagger Queue",
                    action_type=ActionType.DEPLOY,
                    reason=f"Food Court capacity breach ({pred_3}/{capacity}, {load_pct}%) in 3 min. Open auxiliary food counters at Exhibition lawns.",
                    target_zone="zone_d",
                    time_to_congestion_min=3
                )
            elif zone_id == "zone_e":  # Exit Gate
                return RecommendedAction(
                    action_id=f"ACT-{zone_id.upper()}-01",
                    title="Open Auxiliary Emergency Egress Gates 3 & 4",
                    action_type=ActionType.RESTRICT,
                    reason=f"Exit bottleneck: {pred_3}/{capacity} expected in 3 min. Free egress gates immediately to relieve pressure.",
                    target_zone=None,
                    time_to_congestion_min=3
                )
            else:
                return RecommendedAction(
                    action_id=f"ACT-{zone_id.upper()}-01",
                    title=f"Deploy 2 Volunteers to Hold Inflow at {zone_name}",
                    action_type=ActionType.DEPLOY,
                    reason=f"{zone_name} approaching {pred_3}/{capacity} ({load_pct}%) in 3 min. Disperse incoming crowds.",
                    target_zone=None,
                    time_to_congestion_min=3
                )

        # Rule 2: Sudden Inflow Surge
        if inflow_per_min > 1.8 * outflow_per_min and (current_count / capacity) >= 0.70:
            return RecommendedAction(
                action_id=f"ACT-{zone_id.upper()}-02",
                title=f"Pre-position 2 Marshals at {zone_name} Entryway",
                action_type=ActionType.DEPLOY,
                reason=f"High inflow velocity (+{round(inflow_per_min - outflow_per_min, 1)}/min) into {zone_name}. Pre-position marshals before queue backs up.",
                target_zone=None,
                time_to_congestion_min=3
            )

        # Rule 3: Warning State Vigilance
        if predicted_risk.get("3") == RiskLevel.WARNING or (current_count / capacity) >= 0.70:
            return RecommendedAction(
                action_id=f"ACT-{zone_id.upper()}-03",
                title=f"Monitor Corridor Flow into {zone_name}",
                action_type=ActionType.MONITOR,
                reason=f"{zone_name} at {current_count}/{capacity} (projected {pred_3} in 3 min). Maintain unobstructed pathway.",
                target_zone=None,
                time_to_congestion_min=3
            )

        return None
