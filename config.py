from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
OUTPUTS_DIR = BASE_DIR / "outputs"

DEMO_OWNERS_PATH = DATA_DIR / "demo_owners.json"
LEDGER_PATH = DATA_DIR / "violation_ledger.json"

# Traffic violation thresholds
SPEED_LIMIT_KMH = 60.0
MIN_OCR_CONFIDENCE = 0.45

# Bounding box colors in BGR format (OpenCV uses B, G, R)
RED_BOX_BGR = (0, 0, 255)       # Mandatory RED box when number plate is not recognized
VIOLATION_BOX_BGR = (0, 140, 255)
NORMAL_BOX_BGR = (0, 200, 0)

# Safe demo email settings (simulated log by default; set SEND_REAL_EMAILS = True with SMTP creds if desired)
SEND_REAL_EMAILS = False
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_SENDER = "traffic-demo@example.com"
SMTP_APP_PASSWORD = ""
