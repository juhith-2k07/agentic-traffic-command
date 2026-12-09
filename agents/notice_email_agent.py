from email.message import EmailMessage
import os
import smtplib
from typing import Dict


class NoticeEmailAgent:
    """Specialist agent that prepares and dispatches traffic violation warning notices."""

    def __init__(self, live_smtp: bool = False):
        self.live_smtp = live_smtp

    def send_warning(self, record: Dict, live_smtp: bool = None) -> Dict:
        use_live = self.live_smtp if live_smtp is None else bool(live_smtp)

        recipient_email = (record.get("email") or "").strip()
        owner_name = record.get("owner_name") or "Vehicle Owner"
        plate = record.get("plate_number") or "UNREADABLE"
        violation_id = record.get("violation_id") or "N/A"
        timestamp = record.get("timestamp") or "N/A"
        vehicle_type = record.get("vehicle_type") or "Vehicle"
        violations = record.get("violations") or ["Traffic Rule Violation"]
        violations_text = "\n".join(f"  - {v}" for v in violations)

        subject = f"[Traffic Enforcement Notice] Violation {violation_id} — Plate {plate}"
        body = (
            f"Dear {owner_name},\n\n"
            f"An automated traffic violation has been recorded by the Agentic AI Traffic Enforcement System.\n\n"
            f"Violation ID : {violation_id}\n"
            f"Timestamp    : {timestamp}\n"
            f"Number Plate : {plate}\n"
            f"Vehicle Type : {vehicle_type}\n"
            f"Violations   :\n{violations_text}\n\n"
            f"Please adhere to traffic regulations to avoid further enforcement penalties.\n\n"
            f"Regards,\n"
            f"Autonomous Traffic Command Center"
        )

        if not recipient_email:
            return {
                "status": "SKIPPED_NO_EMAIL",
                "recipient": "N/A",
                "subject": subject,
                "body": body,
            }

        if not use_live:
            return {
                "status": "SIMULATED_SENT",
                "recipient": recipient_email,
                "subject": subject,
                "body": body,
            }

        smtp_user = os.getenv("SMTP_EMAIL", "").strip()
        smtp_pass = os.getenv("SMTP_APP_PASSWORD", "").strip()
        smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
        smtp_port = int(os.getenv("SMTP_PORT", "587"))

        if not smtp_user or not smtp_pass:
            return {
                "status": "SIMULATED_FALLBACK (Set SMTP_EMAIL & SMTP_APP_PASSWORD)",
                "recipient": recipient_email,
                "subject": subject,
                "body": body,
            }

        try:
            msg = EmailMessage()
            msg["From"] = smtp_user
            msg["To"] = recipient_email
            msg["Subject"] = subject
            msg.set_content(body)

            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)

            return {
                "status": "LIVE_EMAIL_SENT",
                "recipient": recipient_email,
                "subject": subject,
                "body": body,
            }
        except Exception as exc:
            return {
                "status": f"SMTP_ERROR: {exc}",
                "recipient": recipient_email,
                "subject": subject,
                "body": body,
            }
