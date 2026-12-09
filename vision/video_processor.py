import math

from pathlib import Path

import re

import time

from typing import Callable, Dict, List, Optional, Tuple

import cv2

import numpy as np



from agents.orchestrator import TrafficAgentOrchestrator

from config import LEDGER_PATH, SPEED_LIMIT_KMH



try:

    from ultralytics import YOLO

except Exception:

    YOLO = None



try:

    import easyocr

except Exception:

    easyocr = None





class TrafficVideoProcessor:

    """Real YOLOv8 + OpenCV tracking + EasyOCR + two-wheeler helmet violation processor."""



    VEHICLE_CLASSES = {

        2: "Car",

        3: "Motorcycle",

        5: "Bus",

        7: "Truck",

    }

    PERSON_CLASS_ID = 0



    def __init__(self, use_easyocr: bool = True):

        self.orchestrator = TrafficAgentOrchestrator()

        self.use_easyocr = bool(use_easyocr)

        self.snapshots_dir = Path("data/snapshots")

        self.snapshots_dir.mkdir(parents=True, exist_ok=True)



        self._recent_violation_keys: Dict[str, float] = {}

        self._dedup_cooldown_sec: float = 4.0

        self._prev_tracks: List[Dict] = []

        self._next_track_num: int = 1



        self.yolo_model = None

        if YOLO is not None:

            weights_path = Path("yolov8n.pt")

            self.yolo_model = YOLO(str(weights_path) if weights_path.exists() else "yolov8n.pt")



        self.helmet_model = None

        helmet_weights = Path("helmet.pt")

        if YOLO is not None and helmet_weights.exists():

            try:

                self.helmet_model = YOLO(str(helmet_weights))

            except Exception:

                self.helmet_model = None



        self.ocr_reader = None

        if self.use_easyocr and easyocr is not None:

            self.ocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)



    @staticmethod

    def _boxes_overlap(box_a: Tuple[int, int, int, int], box_b: Tuple[int, int, int, int]) -> bool:

        ax1, ay1, ax2, ay2 = box_a

        bx1, by1, bx2, by2 = box_b

        inter_x1 = max(ax1, bx1)

        inter_y1 = max(ay1, by1)

        inter_x2 = min(ax2, bx2)

        inter_y2 = min(ay2, by2)

        if inter_x2 <= inter_x1 or inter_y2 <= inter_y1:

            return False

        inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)

        person_area = max(1, (ax2 - ax1) * (ay2 - ay1))

        return (inter_area / person_area) >= 0.18



    def _check_two_wheeler_helmet_violation(

        self,

        bgr_frame,

        moto_bbox: Tuple[int, int, int, int],

        person_boxes: List[Tuple[int, int, int, int]],

    ) -> bool:

        if self.helmet_model is None:

            return False



        riders = [p_box for p_box in person_boxes if self._boxes_overlap(p_box, moto_bbox)]

        if not riders:

            return False



        h, w = bgr_frame.shape[:2]

        for rx1, ry1, rx2, ry2 in riders:

            rh = max(1, ry2 - ry1)

            hx1 = max(0, rx1 - 6)

            hy1 = max(0, ry1 - 6)

            hx2 = min(w, rx2 + 6)

            hy2 = min(h, ry1 + max(18, int(rh * 0.35)))

            if hx2 <= hx1 or hy2 <= hy1:

                continue



            head_crop = bgr_frame[hy1:hy2, hx1:hx2]

            try:

                preds = self.helmet_model(head_crop, conf=0.35, verbose=False)

            except Exception:

                continue



            saw_helmet = False

            saw_no_helmet = False

            for pr in preds:

                if pr.boxes is None:

                    continue

                names = pr.names or {}

                for b in pr.boxes:

                    cls_id = int(b.cls[0].item())

                    label = str(names.get(cls_id, "")).lower().replace("-", "_").replace(" ", "_")

                    if "no_helmet" in label or "without_helmet" in label:

                        saw_no_helmet = True

                    elif "helmet" in label:

                        saw_helmet = True



            if saw_no_helmet and not saw_helmet:

                return True



        return False



    def _assign_track_and_speed(

        self,

        bbox: Tuple[int, int, int, int],

        dt_sec: float,

        frame_width: int,

        frame_height: int,

        used_track_ids: set,

    ) -> Tuple[str, float, bool]:

        x1, y1, x2, y2 = bbox

        cx = (x1 + x2) / 2.0

        cy = (y1 + y2) / 2.0

        box_h = max(16.0, float(y2 - y1))



        best_match = None

        best_dist = float("inf")

        max_match_px = max(65.0, frame_width * 0.11)



        for trk in self._prev_tracks:

            if trk["track_id"] in used_track_ids:

                continue

            dist = math.hypot(cx - trk["cx"], cy - trk["cy"])

            if dist < max_match_px and dist < best_dist:

                best_dist = dist

                best_match = trk



        if best_match is not None and dt_sec > 0:

            track_id = best_match["track_id"]

            used_track_ids.add(track_id)



            # Perspective adjustment: smaller boxes higher in the frame cover more real meters per pixel

            depth_ratio = np.clip(box_h / max(60.0, frame_height * 0.14), 0.45, 2.2)

            px_per_meter = 26.0 * float(depth_ratio)



            effective_px = 0.0 if best_dist < 4.0 else best_dist

            meters_moved = effective_px / px_per_meter

            raw_speed_kmh = (meters_moved / dt_sec) * 3.6

            prev_speed = float(best_match.get("speed_kmh", raw_speed_kmh))

            speed_kmh = round((0.55 * raw_speed_kmh) + (0.45 * prev_speed), 1)



            # Require stronger lateral displacement relative to forward motion to avoid false lane-shift triggers on curves

            dx = abs(cx - best_match["cx"])

            dy = max(1.0, abs(cy - best_match["cy"]))

            lateral_shift = dx > (dy * 2.2) and dx > 42.0

        else:

            while True:

                track_id = f"VEH-{self._next_track_num:03d}"

                self._next_track_num += 1

                if track_id not in used_track_ids:

                    used_track_ids.add(track_id)

                    break

            speed_kmh = 0.0

            lateral_shift = False



        return track_id, speed_kmh, lateral_shift



    def _read_plate_from_vehicle_crop(

        self, bgr_frame, bbox: Tuple[int, int, int, int]

    ) -> Tuple[Optional[str], float, bool]:

        x1, y1, x2, y2 = bbox

        vh = max(1, y2 - y1)

        vw = max(1, x2 - x1)



        py1 = y1 + int(vh * 0.45)

        py2 = y2

        px1 = x1 + int(vw * 0.10)

        px2 = x2 - int(vw * 0.10)



        h, w = bgr_frame.shape[:2]

        px1, py1 = max(0, px1), max(0, py1)

        px2, py2 = min(w, px2), min(h, py2)



        if px2 <= px1 or py2 <= py1 or self.ocr_reader is None:

            return None, 0.0, True



        crop = bgr_frame[py1:py2, px1:px2]

        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)

        gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)

        gray = cv2.bilateralFilter(gray, 9, 75, 75)



        try:

            results = self.ocr_reader.readtext(gray)

        except Exception:

            return None, 0.0, True



        best_text = None

        best_conf = 0.0

        for _, raw_txt, conf in results:

            cleaned = re.sub(r"[^A-Z0-9]", "", raw_txt.upper())

            if 6 <= len(cleaned) <= 11 and any(c.isalpha() for c in cleaned) and any(c.isdigit() for c in cleaned):

                if float(conf) > best_conf:

                    best_text = cleaned

                    best_conf = float(conf)



        if best_text and best_conf >= 0.30:

            return best_text, round(best_conf, 2), False

        return None, round(best_conf, 2), True



    def _is_duplicate_violation(self, key_id: str, violations: List[str]) -> bool:

        now = time.time()

        expired = [k for k, ts in self._recent_violation_keys.items() if (now - ts) > self._dedup_cooldown_sec]

        for k in expired:

            del self._recent_violation_keys[k]



        sig = f"{key_id}::{'|'.join(sorted(violations))}"

        if sig in self._recent_violation_keys:

            return True

        self._recent_violation_keys[sig] = now

        return False



    def _save_crop_snapshot(self, bgr_frame, bbox, frame_idx: int, slot_idx: int) -> Optional[str]:

        h, w = bgr_frame.shape[:2]

        x1, y1, x2, y2 = bbox

        cx1, cy1 = max(0, x1 - 12), max(0, y1 - 12)

        cx2, cy2 = min(w, x2 + 12), min(h, y2 + 12)

        if cx2 <= cx1 or cy2 <= cy1:

            return None

        out_path = self.snapshots_dir / f"viol_f{frame_idx}_v{slot_idx}_{int(time.time() * 1000)}.jpg"

        cv2.imwrite(str(out_path), bgr_frame[cy1:cy2, cx1:cx2])

        return str(out_path)





    def _force_write_ledger(self, event_payload: Dict) -> None:

        try:

            p = Path(LEDGER_PATH)

            p.parent.mkdir(parents=True, exist_ok=True)

            viol_str = ", ".join(event_payload.get("violations") or [])

            plate_val = event_payload.get("plate_number") or "UNKNOWN"

            row = {

                "timestamp": event_payload.get("timestamp", ""),

                "vehicle_type": event_payload.get("vehicle_type", "Vehicle"),

                "plate_number": plate_val,

                "plate_confidence": event_payload.get("plate_confidence", 0.0),

                "violations": viol_str,

                "violation_type": viol_str,

                "requires_red_box": bool(event_payload.get("requires_manual_red_box", True)),

                "requires_manual_red_box": bool(event_payload.get("requires_manual_red_box", True)),

                "snapshot_path": event_payload.get("snapshot_path") or "",

                "status": "Logged",

            }

            if p.suffix.lower() == ".csv":

                rows = []

                if p.exists():

                    with p.open("r", encoding="utf-8", newline="") as f:

                        rows = list(csv.DictReader(f))

                rows.append(row)

                fieldnames = list(dict.fromkeys([k for r in rows for k in r.keys()]))

                with p.open("w", encoding="utf-8", newline="") as f:

                    w = csv.DictWriter(f, fieldnames=fieldnames)

                    w.writeheader()

                    w.writerows(rows)

            else:

                data = []

                if p.exists():

                    try:

                        loaded = json.loads(p.read_text(encoding="utf-8"))

                        if isinstance(loaded, list):

                            data = loaded

                        elif isinstance(loaded, dict):

                            data = loaded.get("violations") or loaded.get("records") or loaded.get("events") or []

                    except Exception:

                        data = []

                data.append(row)

                p.write_text(json.dumps(data, indent=2), encoding="utf-8")

        except Exception:

            pass




    def _persist_violation_everywhere(self, event_payload: Dict, all_events: List[Dict]) -> None:
        try:
            viol_str = ", ".join(event_payload.get("violations") or [])
            plate_val = event_payload.get("plate_number") or "UNKNOWN NUMBER PLATE"
            entry = {
                "timestamp": event_payload.get("timestamp", ""),
                "vehicle_type": event_payload.get("vehicle_type", "Vehicle"),
                "plate_number": plate_val,
                "plate_confidence": event_payload.get("plate_confidence", 0.0),
                "violations": viol_str,
                "requires_red_box": bool(event_payload.get("requires_manual_red_box", True)),
                "snapshot_path": event_payload.get("snapshot_path") or "",
                "status": "Pending Notice",
            }
            latest_file = Path("data/latest_run_violations.json")
            latest_file.parent.mkdir(parents=True, exist_ok=True)
            current_latest = []
            if latest_file.exists():
                try:
                    loaded = json.loads(latest_file.read_text(encoding="utf-8"))
                    if isinstance(loaded, list):
                        current_latest = loaded
                except Exception:
                    current_latest = []
            current_latest.append(entry)
            latest_file.write_text(json.dumps(current_latest, indent=2), encoding="utf-8")

            lp = Path(LEDGER_PATH)
            lp.parent.mkdir(parents=True, exist_ok=True)
            if lp.suffix.lower() == ".csv":
                rows = []
                if lp.exists():
                    with lp.open("r", encoding="utf-8", newline="") as f:
                        rows = list(csv.DictReader(f))
                rows.append(entry)
                fields = list(dict.fromkeys([k for r in rows for k in r.keys()]))
                with lp.open("w", encoding="utf-8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=fields)
                    w.writeheader()
                    w.writerows(rows)
            else:
                items = []
                if lp.exists():
                    try:
                        d = json.loads(lp.read_text(encoding="utf-8"))
                        if isinstance(d, list):
                            items = d
                        elif isinstance(d, dict):
                            for k in ("violations", "records", "events", "entries"):
                                if isinstance(d.get(k), list):
                                    items = d[k]
                                    break
                    except Exception:
                        items = []
                items.append(entry)
                lp.write_text(json.dumps(items, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _route_event(self, event_payload: Dict) -> Dict:

        for method_name in ["handle_violation_event", "process_violation", "route_violation", "handle_event"]:

            if hasattr(self.orchestrator, method_name):

                return getattr(self.orchestrator, method_name)(event_payload)

        return event_payload



    def process_video(

        self,

        video_path: str,

        frame_step: int = 10,

        max_frames: int = 60,

        demo_scenario_mode: bool = False,

        on_frame: Optional[Callable] = None,

        frame_delay: float = 0.05,

    ) -> Dict:

        if self.yolo_model is None:

            raise RuntimeError("Ultralytics YOLOv8 is not loaded. Run: pip install ultralytics")



        cap = cv2.VideoCapture(video_path)

        if not cap.isOpened():

            raise RuntimeError(f"Unable to open video file: {video_path}")



        fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)

        if fps <= 1.0:

            fps = 25.0

        dt_sec = max(1, frame_step) / fps



        raw_total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)

        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)

        sampled_target = min(max_frames, max(1, (raw_total // max(1, frame_step)) if raw_total > 0 else max_frames))



        violation_agent = getattr(self.orchestrator, "violation_agent", None) or getattr(

            self.orchestrator, "vehicle_violation_agent", None

        )

        speed_limit = float(getattr(violation_agent, "speed_limit_kmh", SPEED_LIMIT_KMH))



        frame_idx = 0

        sampled_count = 0

        preview_frames = []

        all_events = []



        while sampled_count < max_frames:

            ok, bgr_frame = cap.read()

            if not ok:

                break



            if frame_idx % max(1, frame_step) != 0:

                frame_idx += 1

                continue



            sampled_count += 1

            annotated = bgr_frame.copy()

            frame_violations_summary = []

            current_tracks = []

            used_track_ids = set()



            results = self.yolo_model(bgr_frame, conf=0.35, verbose=False)

            detections = []

            person_boxes = []

            for r in results:

                if r.boxes is None:

                    continue

                for box in r.boxes:

                    cls_id = int(box.cls[0].item())

                    x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]

                    if cls_id == self.PERSON_CLASS_ID:

                        person_boxes.append((x1, y1, x2, y2))

                    elif cls_id in self.VEHICLE_CLASSES:

                        detections.append(

                            {

                                "vehicle_type": self.VEHICLE_CLASSES[cls_id],

                                "bbox": (x1, y1, x2, y2),

                                "det_conf": float(box.conf[0].item()),

                            }

                        )



            for slot_idx, det in enumerate(detections):

                bbox = det["bbox"]

                x1, y1, x2, y2 = bbox

                track_id, speed_kmh, lateral_shift = self._assign_track_and_speed(

                    bbox, dt_sec, width, height, used_track_ids

                )

                current_tracks.append(

                    {

                        "track_id": track_id,

                        "cx": (x1 + x2) / 2.0,

                        "cy": (y1 + y2) / 2.0,

                        "speed_kmh": speed_kmh,

                    }

                )



                violations = []

                if speed_kmh > speed_limit:

                    violations.append(f"Speeding ({speed_kmh:.0f} > {speed_limit:.0f} km/h)")

                if lateral_shift:

                    violations.append("Sudden Lane Shift")

                if det["vehicle_type"] == "Motorcycle" and self._check_two_wheeler_helmet_violation(

                    bgr_frame, bbox, person_boxes

                ):

                    violations.append("Riding Without Helmet")



                if not violations:

                    continue



                plate_num, plate_conf, requires_red = self._read_plate_from_vehicle_crop(bgr_frame, bbox)



                dedup_key = plate_num if plate_num else track_id

                if not self._is_duplicate_violation(dedup_key, violations):

                    snapshot_path = self._save_crop_snapshot(bgr_frame, bbox, sampled_count, slot_idx)

                    event_payload = {

                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),

                        "vehicle_type": det["vehicle_type"],

                        "plate_number": plate_num,

                        "plate_confidence": plate_conf,

                        "violations": violations,

                        "requires_manual_red_box": requires_red,

                        "snapshot_path": snapshot_path,

                    }

                    logged = self._route_event(event_payload)

                    self._force_write_ledger(logged if isinstance(logged, dict) else event_payload)

                    all_events.append(logged)
                    self._persist_violation_everywhere(logged if isinstance(logged, dict) else event_payload, all_events)



                    frame_violations_summary.append(

                        {

                            "plate_number": plate_num,

                            "vehicle_type": det["vehicle_type"],

                            "violations": violations,

                            "requires_red_box": requires_red,

                            "snapshot_path": snapshot_path,

                        }

                    )



                box_color = (0, 0, 235) if requires_red else (0, 175, 255)

                cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, 3)

                label_plate = plate_num if plate_num else f"UNKNOWN ({track_id})"

                label_txt = f"{label_plate} | {', '.join(violations)}"

                cv2.putText(

                    annotated,

                    label_txt,

                    (x1, max(24, y1 - 10)),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.55,

                    box_color,

                    2,

                )



            self._prev_tracks = current_tracks

            rgb_frame = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)

            preview_frames.append(rgb_frame)



            if on_frame is not None:

                should_continue = on_frame(rgb_frame, sampled_count, sampled_target, frame_violations_summary)

                if should_continue is False:

                    break



            if frame_delay > 0:

                time.sleep(frame_delay)



            frame_idx += 1



        cap.release()

        return {

            "frames_processed": sampled_count,

            "events": all_events,

            "preview_frames": preview_frames,

            "ledger_path": str(LEDGER_PATH),

        }

