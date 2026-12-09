import json
from datetime import datetime
from typing import Dict, List, Optional
from config import DEMO_OWNERS_PATH, LEDGER_PATH


class LedgerOwnerAgent:
    """Specialist agent for demo owner lookup and violation ledger recording."""

    def __init__(self, owners_path=DEMO_OWNERS_PATH, ledger_path=LEDGER_PATH):
        self.owners_path = owners_path
        self.ledger_path = ledger_path

    def load_owners(self) -> Dict:
        if not self.owners_path.exists():
            return {}
        with open(self.owners_path, "r", encoding="utf-8-sig") as f:
            return json.load(f)

    def lookup_owner(self, plate_number: Optional[str]) -> Dict:
        if not plate_number:
            return {
                "owner_name": "Manual Review Required",
                "vehicle_model": "Unidentified",
                "email": None,
                "found_in_demo_db": False,
            }

        owners = self.load_owners()
        record = owners.get(plate_number.upper())
        if record:
            return {
                "owner_name": record.get("owner_name", "Demo Driver"),
                "vehicle_model": record.get("vehicle_model", "Standard Vehicle"),
                "email": record.get("email"),
                "found_in_demo_db": True,
            }

        return {
            "owner_name": f"Demo Owner ({plate_number})",
            "vehicle_model": "Registered Demo Vehicle",
            "email": f"{plate_number.lower()}.demo@example.com",
            "found_in_demo_db": False,
        }

    def load_ledger(self) -> List[Dict]:
        if not self.ledger_path.exists():
            return []
        try:
            with open(self.ledger_path, "r", encoding="utf-8-sig") as f:
                content = f.read().strip()
                return json.loads(content) if content else []
        except json.JSONDecodeError:
            return []

    def record_violation(self, entry: Dict) -> Dict:
        ledger = self.load_ledger()
        record = {
            "violation_id": f"VIO-{len(ledger) + 1:04d}",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **entry,
        }
        ledger.append(record)
        with open(self.ledger_path, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=2)
        return record
