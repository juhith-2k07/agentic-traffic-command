from typing import Dict, List, Optional
import config as cfg


class VehicleViolationAgent:
    """Specialist agent that evaluates vehicle & rider traffic violations."""

    def __init__(self, speed_limit_kmh: Optional[float] = None):
        self.speed_limit_kmh = speed_limit_kmh

    def evaluate(self, detection: Dict, speed_limit_kmh: Optional[float] = None) -> Dict:
        violations: List[str] = []
        active_limit = float(
            speed_limit_kmh
            if speed_limit_kmh is not None
            else (self.speed_limit_kmh if self.speed_limit_kmh is not None else cfg.SPEED_LIMIT_KMH)
        )

        vehicle_type = detection.get("vehicle_type", "Vehicle")
        speed_kmh = float(detection.get("speed_kmh", 0.0))
        no_helmet = bool(detection.get("no_helmet", False))
        lane_change_no_indicator = bool(detection.get("lane_change_no_indicator", False))

        if no_helmet and vehicle_type.lower() in {"motorcycle", "motorbike", "scooter", "two-wheeler", "bike"}:
            violations.append("Riding Without Helmet")

        if lane_change_no_indicator:
            violations.append("Lane Change Without Indicator")

        if speed_kmh > active_limit:
            violations.append(f"Speeding ({speed_kmh:.1f} km/h > {active_limit:.0f} km/h)")

        return {
            "track_id": detection.get("track_id"),
            "vehicle_type": vehicle_type,
            "speed_kmh": round(speed_kmh, 1),
            "violations": violations,
            "has_violation": len(violations) > 0,
        }
