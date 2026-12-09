from typing import Dict, Optional
import numpy as np

from agents.ledger_owner_agent import LedgerOwnerAgent
from agents.notice_email_agent import NoticeEmailAgent
from agents.plate_ocr_agent import PlateOCRAgent
from agents.vehicle_violation_agent import VehicleViolationAgent


class TrafficAgentOrchestrator:
    """Central orchestrator coordinating specialist agents for traffic violation workflows."""

    def __init__(self, ocr_reader=None):
        self.violation_agent = VehicleViolationAgent()
        self.ocr_agent = PlateOCRAgent(reader=ocr_reader)
        self.ledger_agent = LedgerOwnerAgent()
        self.email_agent = NoticeEmailAgent()

    def process_detection(
        self,
        detection: Dict,
        plate_crop: Optional[np.ndarray] = None,
        hint_plate: Optional[str] = None,
        snapshot_path: Optional[str] = None,
    ) -> Dict:
        # 1. Specialist check for traffic violations
        violation_eval = self.violation_agent.evaluate(detection)

        # 2. Specialist OCR check for license plate
        ocr_result = self.ocr_agent.recognize(plate_crop=plate_crop, hint_plate=hint_plate)
        plate_number = ocr_result["plate_number"]
        requires_red_box = ocr_result["requires_manual_red_box"]

        # 3. If no violation occurred, return lightweight status without logging a violation
        if not violation_eval["has_violation"]:
            return {
                "has_violation": False,
                "track_id": detection.get("track_id"),
                "vehicle_type": violation_eval["vehicle_type"],
                "speed_kmh": violation_eval["speed_kmh"],
                "violations": [],
                "plate_number": plate_number,
                "ocr_confidence": ocr_result["confidence"],
                "requires_red_box": requires_red_box,
                "owner_info": None,
                "ledger_record": None,
                "notice_result": None,
            }

        # 4. Violation detected -> lookup demo owner & record in Violation Ledger
        owner_info = self.ledger_agent.lookup_owner(plate_number)
        ledger_record = self.ledger_agent.record_violation(
            {
                "track_id": detection.get("track_id"),
                "vehicle_type": violation_eval["vehicle_type"],
                "speed_kmh": violation_eval["speed_kmh"],
                "violations": violation_eval["violations"],
                "plate_number": plate_number,
                "ocr_confidence": ocr_result["confidence"],
                "requires_manual_red_box": requires_red_box,
                "owner_name": owner_info["owner_name"],
                "email": owner_info["email"],
                "snapshot_path": snapshot_path,
                "notice_status": "Pending",
            }
        )

        # 5. Compose warning notice & dispatch (or simulate) demo email
        notice_result = self.email_agent.send_warning(ledger_record)
        ledger_record["notice_status"] = notice_result["status"]

        return {
            "has_violation": True,
            "track_id": detection.get("track_id"),
            "vehicle_type": violation_eval["vehicle_type"],
            "speed_kmh": violation_eval["speed_kmh"],
            "violations": violation_eval["violations"],
            "plate_number": plate_number,
            "ocr_confidence": ocr_result["confidence"],
            "requires_red_box": requires_red_box,
            "owner_info": owner_info,
            "ledger_record": ledger_record,
            "notice_result": notice_result,
        }
