import re
from typing import Dict, Optional
import numpy as np
from config import MIN_OCR_CONFIDENCE


class PlateOCRAgent:
    """Specialist agent that extracts and validates vehicle license plate text."""

    def __init__(self, reader=None):
        # Optional EasyOCR reader passed in so model weights load once
        self.reader = reader

    def _clean_plate_text(self, raw_text: str) -> str:
        cleaned = re.sub(r"[^A-Z0-9]", "", raw_text.upper())
        return cleaned if len(cleaned) >= 4 else ""

    def recognize(self, plate_crop: Optional[np.ndarray], hint_plate: Optional[str] = None) -> Dict:
        # Allow simulated/hint plate in demo mode when plate_crop is None
        if hint_plate:
            cleaned = self._clean_plate_text(hint_plate)
            if cleaned:
                return {
                    "plate_number": cleaned,
                    "confidence": 0.96,
                    "plate_recognized": True,
                    "requires_manual_red_box": False,
                }

        if plate_crop is None or getattr(plate_crop, "size", 0) == 0:
            return {
                "plate_number": None,
                "confidence": 0.0,
                "plate_recognized": False,
                "requires_manual_red_box": True,
            }

        if self.reader is not None:
            results = self.reader.readtext(plate_crop)
            best_text = ""
            best_conf = 0.0
            for _, text, conf in results:
                candidate = self._clean_plate_text(text)
                if candidate and conf > best_conf:
                    best_text = candidate
                    best_conf = float(conf)

            if best_text and best_conf >= MIN_OCR_CONFIDENCE:
                return {
                    "plate_number": best_text,
                    "confidence": round(best_conf, 2),
                    "plate_recognized": True,
                    "requires_manual_red_box": False,
                }

        return {
            "plate_number": None,
            "confidence": 0.0,
            "plate_recognized": False,
            "requires_manual_red_box": True,
        }
