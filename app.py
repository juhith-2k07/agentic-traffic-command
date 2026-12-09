def _log_agent_event(s,m):
    pass

def _log_agent_event(source, message):
    print('[AGENT LOG]', source, message)

def _render_purple_orbs_and_hub_styles() -> None:
    st.markdown(
        '''
        <div style="position:fixed;top:-120px;left:-120px;width:440px;height:440px;border-radius:50%;background:radial-gradient(circle,rgba(168,85,247,0.38) 0%,rgba(109,40,217,0.14) 48%,transparent 72%);filter:blur(24px);pointer-events:none;z-index:0;"></div>
        <div style="position:fixed;bottom:-130px;right:-120px;width:460px;height:460px;border-radius:50%;background:radial-gradient(circle,rgba(139,92,246,0.34) 0%,rgba(79,70,229,0.14) 50%,transparent 74%);filter:blur(26px);pointer-events:none;z-index:0;"></div>
        <style id="purple-orb-boxes-v3">
        .stApp, [data-testid="stAppViewContainer"], .stApp > div, .main {
            background: radial-gradient(circle at 50% 15%, #1d1033 0%, #0e081a 55%, #07050d 100%) !important;
            color: #f5efff !important;
        }
        .block-container {
            position: relative;
            z-index: 1;
            background: transparent !important;
        }
        [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu {
            display: none !important;
        }
        [data-testid="stMetric"] {
            background: rgba(26, 15, 48, 0.82) !important;
            border: 1px solid rgba(192, 132, 252, 0.35) !important;
            border-radius: 12px !important;
            padding: 14px 16px !important;
        }
        .stButton > button, .stButton button, .stDownloadButton > button {
            background: linear-gradient(135deg, #2e1854 0%, #1b0e33 100%) !important;
            color: #f5efff !important;
            border: 1px solid rgba(192, 132, 252, 0.55) !important;
            border-radius: 10px !important;
            padding: 10px 16px !important;
            font-weight: 600 !important;
        }
        .stButton > button:hover, .stButton button:hover, .stDownloadButton > button:hover {
            background: linear-gradient(135deg, #9333ea 0%, #6d28d9 100%) !important;
            color: #ffffff !important;
            border-color: #d8b4fe !important;
        }
        .cmd-box-card {
            background: linear-gradient(160deg, rgba(38, 21, 68, 0.88) 0%, rgba(16, 10, 31, 0.92) 100%);
            border: 1.5px solid rgba(192, 132, 252, 0.45);
            border-radius: 14px;
            padding: 18px 20px;
            margin-bottom: 10px;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.5), inset 0 0 18px rgba(168, 85, 247, 0.12);
        }
        .cmd-box-title {
            font-size: 1.1rem;
            font-weight: 700;
            color: #ffffff;
            margin-bottom: 6px;
        }
        .cmd-box-sub {
            font-size: 0.88rem;
            color: #d8b4fe;
            line-height: 1.45;
        }
        </style>
        ''',
        unsafe_allow_html=True,
    )



def _sentinel_get_all_violations():
    records = []
    for path_str in ["data/latest_run_violations.json", "data/violations_ledger.json", "data/violations.json", "data/ledger.json"]:
        p = Path(path_str)
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, list) and data:
                    records.extend(data)
                elif isinstance(data, dict):
                    for key in ("violations", "records", "events", "entries"):
                        if isinstance(data.get(key), list) and data[key]:
                            records.extend(data[key])
                            break
            except Exception:
                pass
    try:
        from config import LEDGER_PATH
        lp = Path(LEDGER_PATH)
        if lp.exists() and lp.suffix.lower() == ".csv":
            with lp.open("r", encoding="utf-8", newline="") as f:
                records.extend(list(csv.DictReader(f)))
    except Exception:
        pass

    seen = set()
    unique = []
    for r in records:
        if not isinstance(r, dict):
            continue
        sig = (
            str(r.get("timestamp", "")),
            str(r.get("plate_number", r.get("plate", ""))),
            str(r.get("violations", r.get("violation_type", ""))),
            str(r.get("snapshot_path", "")),
        )
        if sig not in seen:
            seen.add(sig)
            unique.append(r)
    return unique


def _sentinel_send_warning(plate: str, violations_val, vehicle_type: str = "Vehicle") -> dict:
    owners = {}
    owners_file = Path("data/demo_owners.json")
    if owners_file.exists():
        try:
            owners = json.loads(owners_file.read_text(encoding="utf-8"))
        except Exception:
            owners = {}
    clean = (plate or "").strip().upper()
    info = owners.get(clean, {}) if isinstance(owners, dict) else {}
    owner_name = info.get("owner_name") or info.get("name") or "Unregistered Owner"
    phone = info.get("phone") or info.get("mobile") or info.get("phone_number") or "+91-98000-00000"
    kyc = "Verified ([Aadhaar Redacted])" if info else "Unlinked ([Aadhaar Redacted])"
    v_text = ", ".join(violations_val) if isinstance(violations_val, (list, tuple)) else str(violations_val or "Traffic Violation")
    sms_msg = f"WARNING NOTICE: {clean or 'UNKNOWN NUMBER PLATE'} ({vehicle_type}) detected for {v_text}."

    log_file = Path("data/sms_dispatches.json")
    logs = []
    if log_file.exists():
        try:
            logs = json.loads(log_file.read_text(encoding="utf-8"))
        except Exception:
            logs = []
    out = {
        "plate": clean or "UNKNOWN NUMBER PLATE",
        "owner_name": owner_name,
        "phone": phone,
        "kyc_status": kyc,
        "violations": v_text,
        "status": "SIMULATED_SMS_SENT",
        "message": sms_msg,
    }
    logs.append(out)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    log_file.write_text(json.dumps(logs, indent=2), encoding="utf-8")
    return out

import json as _s_json, csv as _s_csv



def _sentinel_load_ledger_rows():

    try:

        from config import LEDGER_PATH

        p = Path(LEDGER_PATH)

    except Exception:

        p = Path("data/violations_ledger.json")

    if not p.exists():

        for cand in [Path("data/violations_ledger.json"), Path("data/violations.json"), Path("data/ledger.json"), Path("data/violations_ledger.csv")]:

            if cand.exists():

                p = cand

                break

    if not p.exists():

        return []

    try:

        if p.suffix.lower() == ".csv":

            with p.open("r", encoding="utf-8", newline="") as f:

                return list(_s_csv.DictReader(f))

        raw = _s_json.loads(p.read_text(encoding="utf-8"))

        if isinstance(raw, list):

            return raw

        if isinstance(raw, dict):

            return raw.get("violations") or raw.get("records") or raw.get("events") or []

    except Exception:

        return []

    return []



def _sentinel_dispatch_sms(plate: str, violations_list, vehicle_type: str = "Vehicle") -> dict:

    owners_path = Path("data/demo_owners.json")

    owners = {}

    if owners_path.exists():

        try:

            owners = _s_json.loads(owners_path.read_text(encoding="utf-8"))

        except Exception:

            owners = {}

    clean_plate = (plate or "").strip().upper()

    rec = owners.get(clean_plate, {}) if isinstance(owners, dict) else {}

    owner = rec.get("owner_name") or rec.get("name") or "Motorist (Unregistered)"

    phone = rec.get("phone") or rec.get("mobile") or rec.get("phone_number") or "+91-98000-00000"

    kyc = "Verified ([Aadhaar Redacted])" if rec else "Pending Vahan Match ([Aadhaar Redacted])"

    v_txt = ", ".join(violations_list) if isinstance(violations_list, (list, tuple)) else str(violations_list)

    msg_text = f"e-Challan Warning: {clean_plate or 'UNKNOWN'} ({vehicle_type}) flagged for {v_txt}."

    log_path = Path("data/sms_dispatches.json")

    logs = []

    if log_path.exists():

        try:

            logs = _s_json.loads(log_path.read_text(encoding="utf-8"))

        except Exception:

            logs = []

    entry = {

        "plate": clean_plate or "UNKNOWN",

        "owner": owner,

        "phone": phone,

        "kyc_status": kyc,

        "violations": v_txt,

        "sms_status": "SIMULATED_SMS_SENT",

        "message": msg_text,

    }

    logs.append(entry)

    log_path.parent.mkdir(parents=True, exist_ok=True)

    log_path.write_text(_s_json.dumps(logs, indent=2), encoding="utf-8")

    return entry



from datetime import datetime

import json

import os

from pathlib import Path

import pandas as pd

import streamlit as st

import streamlit.components.v1 as components



from agents.ledger_owner_agent import LedgerOwnerAgent

from agents.notice_email_agent import NoticeEmailAgent

import config as cfg

from config import DEMO_OWNERS_PATH, LEDGER_PATH, SPEED_LIMIT_KMH, UPLOADS_DIR

from vision.video_processor import TrafficVideoProcessor



st.set_page_config(

    page_title="DESTRIER // Agentic Traffic Command",

    page_icon="🚦",

    layout="wide",

    initial_sidebar_state="expanded",

)



st.markdown(

    """

    <style>

        @keyframes fadeSlideIn {

            0% {

                opacity: 0;

                transform: translateX(-16px);

            }

            100% {

                opacity: 1;

                transform: translateX(0);

            }

        }



        .stApp {

            background: radial-gradient(circle at 50% 0%, #1c1c21 0%, #09090b 68%);

            color: #f4f4f5;

        }



        section[data-testid="stSidebar"] {

            background: rgba(15, 15, 18, 0.52) !important;

            backdrop-filter: blur(20px) saturate(140%) !important;

            -webkit-backdrop-filter: blur(20px) saturate(140%) !important;

            border-right: 1px solid rgba(255, 255, 255, 0.12) !important;

            box-shadow: 8px 0 32px rgba(0, 0, 0, 0.45) !important;

            transition: opacity 0.35s ease, transform 0.35s ease !important;

        }



        section[data-testid="stSidebar"] .fade-slide-target {

            animation: fadeSlideIn 0.48s cubic-bezier(0.22, 1, 0.36, 1) both;

        }



        .editorial-hero {

            text-align: center;

            padding: 1.4rem 1rem 1.1rem 1rem;

            border-bottom: 1px solid rgba(255, 255, 255, 0.08);

            margin-bottom: 1.2rem;

            animation: fadeSlideIn 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;

        }

        .editorial-kicker {

            font-size: 0.72rem;

            letter-spacing: 0.28em;

            text-transform: uppercase;

            color: #a1a1aa;

            margin-bottom: 0.45rem;

        }

        .editorial-title {

            font-size: 2.35rem;

            font-weight: 500;

            letter-spacing: 0.14em;

            text-transform: uppercase;

            color: #ffffff;

            margin: 0;

        }

        .editorial-sub {

            font-size: 0.8rem;

            letter-spacing: 0.18em;

            text-transform: uppercase;

            color: #71717a;

            margin-top: 0.55rem;

        }

        .glass-card {

            background: rgba(24, 24, 27, 0.55);

            backdrop-filter: blur(14px);

            -webkit-backdrop-filter: blur(14px);

            border: 1px solid rgba(255, 255, 255, 0.11);

            border-radius: 16px;

            padding: 1.15rem 1.3rem;

            margin-bottom: 1rem;

            animation: fadeSlideIn 0.38s cubic-bezier(0.22, 1, 0.36, 1) both;

        }

        div.stButton > button {

            border-radius: 999px !important;

            border: 1px solid rgba(255, 255, 255, 0.16) !important;

            background: rgba(24, 24, 27, 0.65) !important;

            backdrop-filter: blur(10px) !important;

            color: #f4f4f5 !important;

            letter-spacing: 0.09em;

            text-transform: uppercase;

            font-size: 0.72rem !important;

            padding: 0.55rem 0.85rem !important;

            white-space: nowrap !important;

            transition: all 0.22s ease !important;

        }

        div.stButton > button:hover {

            border-color: rgba(255, 255, 255, 0.55) !important;

            background: rgba(39, 39, 42, 0.9) !important;

            transform: translateY(-1px);

        }

    </style>

    """,

    unsafe_allow_html=True,

)



components.html(

    """

    <script>

    (function() {

        const parentDoc = window.parent.document;

        function replaySidebarFadeSlide() {

            const sidebar = parentDoc.querySelector('section[data-testid="stSidebar"]');

            if (!sidebar) return;

            const inner = sidebar.querySelector('div:first-child');

            if (!inner) return;

            inner.classList.remove('fade-slide-target');

            void inner.offsetWidth;

            inner.classList.add('fade-slide-target');

        }

        replaySidebarFadeSlide();

        const sidebar = parentDoc.querySelector('section[data-testid="stSidebar"]');

        if (sidebar && !sidebar.dataset.fadeObserverAttached) {

            sidebar.dataset.fadeObserverAttached = "true";

            const obs = new MutationObserver((mutations) => {

                for (const m of mutations) {

                    if (m.attributeName === "aria-expanded" && sidebar.getAttribute("aria-expanded") === "true") {

                        replaySidebarFadeSlide();

                    }

                }

            });

            obs.observe(sidebar, { attributes: true });

        }

    })();

    </script>

    """,

    height=0,

)



if "active_section" not in st.session_state:

    st.session_state["active_section"] = "hub"



ledger_agent = LedgerOwnerAgent()

# --- SENTINEL_SIDE_BY_SIDE_SYNC ---
def _sync_violation_record(record: dict):
    if "sentinel_ledger_rows" not in st.session_state:
        st.session_state["sentinel_ledger_rows"] = []
    if isinstance(record, dict) and record:
        st.session_state["sentinel_ledger_rows"].append(dict(record))

def _get_all_violations(ledger_agent_obj):
    rows = []
    try:
        loaded = ledger_agent_obj.load_ledger() if ledger_agent_obj else []
        if isinstance(loaded, list):
            rows.extend(loaded)
    except Exception:
        pass
    sess = st.session_state.get("sentinel_ledger_rows", [])
    if isinstance(sess, list) and len(sess) > len(rows):
        rows = list(sess)
    elif isinstance(sess, list):
        existing_keys = {
            (str(r.get("timestamp", "")), str(r.get("plate_number", r.get("plate", ""))), str(r.get("violations", r.get("violation_type", ""))))
            for r in rows if isinstance(r, dict)
        }
        for r in sess:
            if isinstance(r, dict):
                k = (str(r.get("timestamp", "")), str(r.get("plate_number", r.get("plate", ""))), str(r.get("violations", r.get("violation_type", ""))))
                if k not in existing_keys:
                    rows.append(r)
                    existing_keys.add(k)
    return rows


notice_agent = NoticeEmailAgent()
st.markdown(
    '<div class="editorial-hero">'
    '<div class="editorial-kicker">Autonomous Multi-Agent Enforcement</div>'
    '<h1 class="editorial-title">Traffic Command</h1>'
    '<div class="editorial-sub">Precision Vision • Violation-Only Framing • Real-Time Ledger</div>'
    '</div>',
    unsafe_allow_html=True,
)

st.sidebar.header("⚙️ Command Controls")

speed_limit_input = st.sidebar.number_input(

    "Speed Limit (km/h)",

    min_value=20.0,

    max_value=200.0,

    value=float(SPEED_LIMIT_KMH),

    step=5.0,

)

frame_step = st.sidebar.slider("Frame Sampling Step", min_value=1, max_value=30, value=10)

max_frames = st.sidebar.slider("Max Sampled Frames", min_value=10, max_value=300, value=60, step=10)

live_pace = st.sidebar.slider("Live Stream Pace (sec/frame)", min_value=0.0, max_value=0.5, value=0.05, step=0.05)

demo_scenario_mode = st.sidebar.checkbox("Demo Violation & Plate Scenarios", value=True)

use_easyocr = st.sidebar.checkbox("Live EasyOCR Plate Reader", value=False)

live_smtp_mode = st.sidebar.checkbox("Live SMTP Email Dispatch", value=False)



if live_smtp_mode:

    smtp_ready = bool(os.getenv("SMTP_EMAIL") and os.getenv("SMTP_APP_PASSWORD"))

    if smtp_ready:

        st.sidebar.success(f"SMTP Ready: {os.getenv('SMTP_EMAIL')}")

    else:

        st.sidebar.warning("Set SMTP_EMAIL & SMTP_APP_PASSWORD in terminal before running.")



if st.sidebar.button("🗑️ Reset Ledger"):

    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)

    LEDGER_PATH.write_text("[]", encoding="utf-8")

    st.session_state.pop("last_run", None)

    st.rerun()



ledger_records = ledger_agent.load_ledger()

m1, m2, m3, m4 = st.columns(4)

c1 = m1.empty()

c2 = m2.empty()

c3 = m3.empty()

c4 = m4.empty()

c1.metric("Violations Logged", len(ledger_records))

c2.metric("Unknown Plates (Red)", sum(1 for r in ledger_records if r.get("requires_manual_red_box")))

c3.metric("Notices Prepared", sum(1 for r in ledger_records if r.get("email")))

c4.metric("Speed Threshold", f"{speed_limit_input:.0f} km/h")



st.markdown("<br>", unsafe_allow_html=True)



sections = [
    ("monitor", "📹 Live Monitor", "Stream CCTV footage, detect violations & plates, and dispatch notices."),
    ("complaint", "📝 Complaint Filing", "Submit manual violation reports, register owners, or issue direct notices."),
    ("owners", "🗂️ Owners", "Browse registered vehicle owners, contact info, and vehicle records."),
    ("stats", "📊 Analytics", "Inspect violation counts, severity/risk telemetry, and export CSV reports."),
    ("agents", "🤖 Agents", "Review multi-agent pipeline roles and live agent decision traces."),
]

cur_sec = st.session_state.get("active_section", "hub")

if cur_sec != "hub":
    bar_cols = st.columns([1.3, 1.2, 1.2, 1.1, 1.1, 1.1])
    if bar_cols[0].button("⬅️ All Boxes", key="nav_all_boxes", width="stretch"):
        st.session_state["active_section"] = "hub"
        st.rerun()
    for idx, (s_key, s_label, _) in enumerate(sections, start=1):
        btn_lbl = f"✦ {s_label}" if cur_sec == s_key else s_label
        if bar_cols[idx].button(btn_lbl, key=f"nav_jump_{s_key}", width="stretch"):
            st.session_state["active_section"] = s_key
            st.rerun()
    st.markdown("---")
else:
    st.markdown("#### Command Sections")
    st.caption("Select a box to open that workspace. All session detections, challans, and agent traces stay preserved.")
    g1 = st.columns(3)
    for i in range(3):
        s_key, s_label, s_desc = sections[i]
        with g1[i]:
            st.markdown(
                f'<div class="cmd-box-card"><div class="cmd-box-title">{s_label}</div><div class="cmd-box-sub">{s_desc}</div></div>',
                unsafe_allow_html=True,
            )
            if st.button(f"Open {s_label}", key=f"box_open_{s_key}", width="stretch"):
                st.session_state["active_section"] = s_key
                st.rerun()
    g2 = st.columns(2)
    for j, i in enumerate([3, 4]):
        s_key, s_label, s_desc = sections[i]
        with g2[j]:
            st.markdown(
                f'<div class="cmd-box-card"><div class="cmd-box-title">{s_label}</div><div class="cmd-box-sub">{s_desc}</div></div>',
                unsafe_allow_html=True,
            )
            if st.button(f"Open {s_label}", key=f"box_open_{s_key}", width="stretch"):
                st.session_state["active_section"] = s_key
                st.rerun()


section = st.session_state["active_section"]



if section == "monitor":
    if "all_detected_violations" not in st.session_state:
        st.session_state["all_detected_violations"] = []
    if "dispatched_violation_keys" not in st.session_state:
        st.session_state["dispatched_violation_keys"] = {}

    def _record_live_violation(v_obj: dict, frame_num: int = 0):
        plate_val = v_obj.get("plate_number") or "UNKNOWN NUMBER PLATE"
        v_list = v_obj.get("violations") if isinstance(v_obj.get("violations"), list) else [str(v_obj.get("violations") or "Violation")]
        entry = {
            "violation_id": v_obj.get("violation_id") or f"VIO-{frame_num}-{len(st.session_state['all_detected_violations']) + 1}",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "frame": frame_num,
            "plate_number": plate_val,
            "owner_name": v_obj.get("owner_name") or "Unknown Owner",
            "email": v_obj.get("email") or "",
            "vehicle_type": v_obj.get("vehicle_type") or "Vehicle",
            "violations": v_list,
            "snapshot_path": v_obj.get("snapshot_path") or "",
            "requires_red_box": bool(v_obj.get("requires_red_box", v_obj.get("requires_manual_red_box", plate_val == "UNKNOWN NUMBER PLATE"))),
        }
        st.session_state["all_detected_violations"].append(entry)

    def _render_violation_ledger_panel(key_prefix: str, interactive_buttons: bool = True):
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("### 📋 Live Violation Ledger (Every Detection)")
        rows = st.session_state.get("all_detected_violations", [])
        if not rows:
            try:
                disk_rows = ledger_agent.load_ledger()
                if isinstance(disk_rows, list) and disk_rows:
                    rows = disk_rows
            except Exception:
                rows = []

        run_nonce = st.session_state.get("monitor_run_nonce", 0)

        if not rows:
            st.info("No violations detected yet. Start Live Monitoring to stream every violation here.")
        else:
            st.caption(f"Total violations stored: {len(rows)}")
            for idx_v, item in enumerate(rows):
                pl_txt = item.get("plate_number") or "UNKNOWN NUMBER PLATE"
                vt_txt = item.get("vehicle_type") or "Vehicle"
                raw_viols = item.get("violations")
                vl_txt = ", ".join(raw_viols) if isinstance(raw_viols, list) else str(raw_viols or "Violation")
                ts_txt = item.get("timestamp") or ""
                v_key = f"{item.get('violation_id', idx_v)}_{idx_v}"
                sent_info = st.session_state["dispatched_violation_keys"].get(v_key)

                r_left, r_right = st.columns([3.4, 1.3])
                with r_left:
                    dot_icon = "🔴" if item.get("requires_red_box") else "🟠"
                    st.markdown(f"{dot_icon} **#{idx_v + 1} • {pl_txt}** ({vt_txt}) — **{vl_txt}**")
                    if ts_txt:
                        st.caption(f"Logged: {ts_txt}")
                    if sent_info:
                        st.caption(f"✅ Dispatched ({sent_info})")
                with r_right:
                    plate_upper_check = pl_txt.strip().upper()
                    is_unknown_plate = (not plate_upper_check) or ("UNKNOWN" in plate_upper_check) or ("UNREADABLE" in plate_upper_check)
                    if interactive_buttons and is_unknown_plate:
                        ov_key = f"override_plate_{key_prefix}_{run_nonce}_{idx_v}"
                        ov_btn_key = f"override_btn_{key_prefix}_{run_nonce}_{idx_v}"
                        entered_plate = st.text_input(
                            "Manual Plate Override",
                            value="",
                            placeholder="e.g. KA01AB1234",
                            key=ov_key,
                            label_visibility="collapsed",
                        )
                        if st.button("Set Plate", key=ov_btn_key, width="stretch"):
                            clean_plate = entered_plate.strip().upper()
                            if clean_plate:
                                matched_owner = None
                                matched_email = None
                                for cand_key in ("owners_registry", "owner_records", "registered_owners", "vehicle_owners"):
                                    reg = st.session_state.get(cand_key)
                                    if isinstance(reg, dict) and clean_plate in reg and isinstance(reg[clean_plate], dict):
                                        matched_owner = reg[clean_plate].get("owner_name") or reg[clean_plate].get("name")
                                        matched_email = reg[clean_plate].get("email")
                                        break
                                    if isinstance(reg, list):
                                        for row in reg:
                                            if isinstance(row, dict) and str(row.get("plate_number") or row.get("plate") or "").strip().upper() == clean_plate:
                                                matched_owner = row.get("owner_name") or row.get("name")
                                                matched_email = row.get("email")
                                                break
                                if not matched_owner and hasattr(ledger_agent, "lookup_owner"):
                                    try:
                                        info = ledger_agent.lookup_owner(clean_plate)
                                        if isinstance(info, dict):
                                            matched_owner = info.get("owner_name") or info.get("name")
                                            matched_email = info.get("email")
                                    except Exception:
                                        pass
                                cur_list = st.session_state.get("all_detected_violations")
                                if isinstance(cur_list, list) and idx_v < len(cur_list) and isinstance(cur_list[idx_v], dict):
                                    cur_list[idx_v]["plate_number"] = clean_plate
                                    cur_list[idx_v]["requires_red_box"] = False
                                    if matched_owner:
                                        cur_list[idx_v]["owner_name"] = matched_owner
                                    if matched_email:
                                        cur_list[idx_v]["email"] = matched_email
                                _log_agent_event("OCRAgent -> LedgerAgent", f"Operator assigned plate {clean_plate} (owner matched: {bool(matched_owner)})")
                                st.rerun()

                    if interactive_buttons:
                        btn_key = f"ledger_btn_{key_prefix}_{run_nonce}_{idx_v}"
                        if st.button("Dispatch", key=btn_key, width="stretch"):
                            payload = {
                                "violation_id": item.get("violation_id") or f"VIO-{idx_v + 1}",
                                "timestamp": ts_txt or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "plate_number": pl_txt,
                                "owner_name": item.get("owner_name") or "Vehicle Owner",
                                "email": item.get("email") or "dispatch@local.test",
                                "vehicle_type": vt_txt,
                                "violations": raw_viols if isinstance(raw_viols, list) else [vl_txt],
                                "requires_red_box": bool(item.get("requires_red_box")),
                            }
                            res = notice_agent.send_warning(payload, live_smtp=live_smtp_mode)
                            status_label = res.get("status", "DISPATCHED") if isinstance(res, dict) else "DISPATCHED"
                            st.session_state["dispatched_violation_keys"][v_key] = status_label
                            challans = st.session_state.setdefault("issued_challans", [])
                            if isinstance(challans, list):
                                v_types = item.get("violations") or ([item.get("violation")] if item.get("violation") else ["Traffic Infraction"])
                                v_label = ", ".join(str(x) for x in v_types if x)
                                fine_amt = 1500 if any("speed" in str(x).lower() or "lane" in str(x).lower() for x in v_types) else 1000
                                challans.insert(0, {
                                    "challan_id": f"CHL-{len(challans) + 101}",
                                    "plate_number": pl_txt,
                                    "vehicle_type": item.get("vehicle_type") or "Vehicle",
                                    "violation": v_label,
                                    "fine_inr": fine_amt,
                                    "status": status_label,
                                    "timestamp": item.get("timestamp") or "",
                                })
                                _log_agent_event("NoticeAgent -> ChallanAgent", f"Issued CHL-{len(challans) + 100} for {pl_txt} ({v_label}) | Status: {status_label}")
                            if isinstance(st.session_state.get("all_detected_violations"), list) and idx_v < len(st.session_state["all_detected_violations"]):
                                st.session_state["all_detected_violations"].pop(idx_v)
                            st.rerun()
                    else:
                        st.caption("Streaming...")
        st.markdown("</div>", unsafe_allow_html=True)

    col_monitor_side, col_ledger_side = st.columns([1.35, 1.0])

    with col_monitor_side:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("### CCTV Footage Input")
        uploaded_video = st.file_uploader("Upload CCTV traffic footage (MP4, AVI, MOV, MKV)", type=["mp4", "avi", "mov", "mkv"])

        if uploaded_video is not None:
            UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            saved_video_path = UPLOADS_DIR / uploaded_video.name
            saved_video_path.write_bytes(uploaded_video.getbuffer())
            run_clicked = st.button("▶️ Start Live Monitoring", type="primary")
        else:
            saved_video_path = None
            run_clicked = False
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("### 🖥️ Primary Monitoring Viewport")
        live_monitor_slot = st.empty()
        live_status_slot = st.empty()

        st.markdown("### ⚡ SENTINEL // Live Infraction Telemetry")
        live_feed_slot = st.empty()

    with col_ledger_side:
        ledger_side_slot = st.empty()
        with ledger_side_slot.container():
            _render_violation_ledger_panel("idle", interactive_buttons=True)

    if run_clicked and saved_video_path is not None:
        st.session_state["all_detected_violations"] = []
        st.session_state["monitor_run_nonce"] = st.session_state.get("monitor_run_nonce", 0) + 1
        cfg.SPEED_LIMIT_KMH = float(speed_limit_input)
        processor = TrafficVideoProcessor(use_easyocr=use_easyocr)
        processor.orchestrator.violation_agent.speed_limit_kmh = float(speed_limit_input)
        live_alerts = []

        def on_live_frame(rgb_frame, current_num, total_num, frame_viols):
            live_monitor_slot.image(
                rgb_frame,
                caption=f"LIVE FEED • Frame {current_num}/{total_num} • Limit: {speed_limit_input:.0f} km/h • Red = Unknown Plate | Amber = Known Plate",
                width="stretch",
            )
            live_status_slot.info(f"Scanning stream — Frame {current_num} of {total_num}")

            for v in frame_viols:
                _record_live_violation(v, frame_num=current_num)
                plate_txt = v["plate_number"] if v["plate_number"] else "UNKNOWN NUMBER PLATE"
                v_list = ", ".join(v["violations"])
                dot = "🔴" if v.get("requires_red_box", v.get("requires_manual_red_box", False)) else "🟠"
                live_alerts.append(f"{dot} **{plate_txt}** ({v['vehicle_type']}) — **{v_list}**")

            updated_all = st.session_state.get("all_detected_violations", [])
            c1.metric("Violations Logged", len(updated_all))
            c2.metric("Unknown Plates (Red)", sum(1 for r in updated_all if r.get("requires_red_box")))
            c3.metric("Notices Prepared", len(st.session_state.get("dispatched_violation_keys", {})))
            c4.metric("Speed Threshold", f"{speed_limit_input:.0f} km/h")

            if live_alerts:
                live_feed_slot.markdown((chr(10) + chr(10)).join(live_alerts[-6:][::-1]))
            else:
                live_feed_slot.caption("Active scan — no new violations in this frame.")

            with ledger_side_slot.container():
                _render_violation_ledger_panel("live", interactive_buttons=False)
            return True

        result = processor.process_video(
            video_path=str(saved_video_path),
            frame_step=frame_step,
            max_frames=max_frames,
            demo_scenario_mode=demo_scenario_mode,
            on_frame=on_live_frame,
            frame_delay=float(live_pace),
        )
        st.session_state["last_run"] = result
        with ledger_side_slot.container():
            _render_violation_ledger_panel("done", interactive_buttons=True)
        live_status_slot.success(f"Completed: {result['frames_processed']} frames scanned • {len(st.session_state.get('all_detected_violations', []))} violations stored.")
    else:
        last_run = st.session_state.get("last_run")
        if last_run and last_run.get("preview_frames"):
            frames = last_run["preview_frames"]
            idx_pick = st.slider("Inspect Captured Frame", min_value=1, max_value=len(frames), value=1)
            live_monitor_slot.image(
                frames[idx_pick - 1],
                caption=f"Captured Frame {idx_pick}/{len(frames)} (Violation-only boxes)",
                width="stretch",
            )
        else:
            live_monitor_slot.info("Upload a video above and click **Start Live Monitoring** to open the live feed.")

elif section == "complaint":
    st.markdown("### 📝 Complaint Filing & Manual Notice Dispatch")
    col_add_person, col_direct_mail = st.columns(2)

    with col_add_person:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("### Register New Person & Vehicle")
        with st.form("register_person_form", clear_on_submit=True):
            new_owner_name = st.text_input("Person / Owner Name", placeholder="e.g., Vikram Rao")
            new_plate_no = st.text_input("Number Plate", placeholder="e.g., KA09MN4321")
            new_vehicle_name = st.text_input("Vehicle Name / Model", placeholder="e.g., Honda City")
            new_owner_email = st.text_input("Email Address", placeholder="e.g., your.email@gmail.com")
            link_matching_ledger = st.checkbox("Update matching plate entries in Ledger", value=True)
            save_person_btn = st.form_submit_button("💾 Save Person to Registry")

        if save_person_btn:
            clean_plate = new_plate_no.strip().upper()
            clean_name = new_owner_name.strip()
            clean_vehicle = new_vehicle_name.strip() or "Registered Vehicle"
            clean_email = new_owner_email.strip()

            if not clean_name or not clean_plate or not clean_email:
                st.error("Please fill in Name, Number Plate, and Email.")
            else:
                DEMO_OWNERS_PATH.parent.mkdir(parents=True, exist_ok=True)
                owners_db = {}
                if DEMO_OWNERS_PATH.exists():
                    owners_db = json.loads(DEMO_OWNERS_PATH.read_text(encoding="utf-8-sig"))

                owners_db[clean_plate] = {
                    "owner_name": clean_name,
                    "vehicle_type": clean_vehicle,
                    "vehicle_model": clean_vehicle,
                    "email": clean_email,
                }
                DEMO_OWNERS_PATH.write_text(json.dumps(owners_db, indent=2), encoding="utf-8")

                if link_matching_ledger and LEDGER_PATH.exists():
                    ledger_rows = json.loads(LEDGER_PATH.read_text(encoding="utf-8-sig"))
                    updated_count = 0
                    for row in ledger_rows:
                        if (row.get("plate_number") or "").upper() == clean_plate:
                            row["owner_name"] = clean_name
                            row["vehicle_model"] = clean_vehicle
                            row["email"] = clean_email
                            updated_count += 1
                    LEDGER_PATH.write_text(json.dumps(ledger_rows, indent=2), encoding="utf-8")
                    st.success(f"Saved {clean_name} ({clean_plate}) to registry and updated {updated_count} ledger row(s).")
                else:
                    st.success(f"Saved {clean_name} ({clean_plate}) to registry.")
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with col_direct_mail:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("### Direct Warning Notice Dispatch")
        with st.form("direct_notice_form"):
            mail_name = st.text_input("Recipient Name", placeholder="e.g., Vikram Rao")
            mail_plate = st.text_input("Number Plate", placeholder="e.g., KA09MN4321")
            mail_email = st.text_input("Recipient Email", placeholder="e.g., your.email@gmail.com")
            mail_violation = st.selectbox(
                "Violation Type",
                [
                    "Speeding Above Threshold",
                    "Riding Without Helmet",
                    "Lane Change Without Indicator",
                    "Manual Plate Review Flagged",
                ],
            )
            send_direct_btn = st.form_submit_button("✉️ Dispatch Warning Notice")

        if send_direct_btn:
            clean_m_name = mail_name.strip()
            clean_m_plate = mail_plate.strip().upper() or "UNREADABLE"
            clean_m_email = mail_email.strip()

            if not clean_m_name or not clean_m_email:
                st.error("Please enter both Recipient Name and Email.")
            else:
                direct_record = {
                    "violation_id": f"MANUAL-{datetime.now().strftime('%H%M%S')}",
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "plate_number": clean_m_plate,
                    "owner_name": clean_m_name,
                    "email": clean_m_email,
                    "vehicle_type": "Vehicle",
                    "violations": [mail_violation],
                    "requires_red_box": clean_m_plate == "UNREADABLE",
                }
                dispatch = notice_agent.send_warning(direct_record, live_smtp=live_smtp_mode)
                st.session_state["last_direct_dispatch"] = dispatch
                if dispatch.get("status") == "LIVE_EMAIL_SENT":
                    st.success(f"Real email delivered to {clean_m_email}!")
                else:
                    st.info(f"Notice prepared ({dispatch.get('status', 'LOGGED')}) for {clean_m_name} <{clean_m_email}>.")
        st.markdown("</div>", unsafe_allow_html=True)

elif section == "owners":

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)

    st.markdown("### Demo Vehicle Owner Registry")

    if DEMO_OWNERS_PATH.exists():

        owners_data = json.loads(DEMO_OWNERS_PATH.read_text(encoding="utf-8-sig"))

        rows = [{"Plate": k, **v} for k, v in owners_data.items()]

        st.dataframe(pd.DataFrame(rows), width="stretch")

    else:

        st.warning("data/demo_owners.json not found.")

    st.markdown("</div>", unsafe_allow_html=True)



elif section == "stats":

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)

    st.markdown("### Enforcement Analytics")

    stats_records = ledger_agent.load_ledger()

    if stats_records:

        df_s = pd.DataFrame(stats_records)

        exploded = df_s.explode("violations")

        c_left, c_right = st.columns(2)

        with c_left:

            st.caption("Violations by Category")

            if "violations" in exploded.columns and exploded["violations"].notna().any():

                st.bar_chart(exploded["violations"].value_counts())

        with c_right:

            st.caption("Plate Recognition Status")

            if "requires_manual_red_box" in df_s.columns:

                labels = df_s["requires_manual_red_box"].map({True: "Unknown Plate (Red)", False: "Recognized Plate"})

                st.bar_chart(labels.value_counts())

    else:

        st.info("Run live monitoring to generate analytics.")

    st.markdown("</div>", unsafe_allow_html=True)



elif section == "agents":

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)

    st.markdown("### Multi-Agent Orchestration")

    st.markdown(

        """

        - **TrafficAgentOrchestrator** — Routes detections across specialist agents per violating vehicle.

        - **VehicleViolationAgent** — Evaluates helmet usage, lane changes without indicators, and live speed thresholds.

        - **PlateOCRAgent** — Reads license plates or flags unknown plates for **RED** manual review.

        - **LedgerOwnerAgent** — Resolves owners from demo records and appends violations immediately to the ledger.

        - **NoticeEmailAgent** — Drafts warning notices and handles simulated or live SMTP email dispatch.

        """

    )

    st.markdown("</div>", unsafe_allow_html=True)







def _render_section_hub_or_switcher() -> str:
    st.session_state.setdefault("_active_hub_view", "HUB")
    active = st.session_state.get("_active_hub_view", "HUB")

    sections = [
        ("LIVE MONITOR", "🎥 Live Monitor", "Stream CCTV footage, detect violations & plates, and dispatch notices."),
        ("COMPLAINT FILING", "📄 Complaint Filing", "Submit manual traffic violation reports or review case filings."),
        ("OWNERS", "📁 Owners", "Inspect registered vehicle owners, contact details, and plate records."),
        ("ANALYTICS", "📊 Analytics", "View violation trends, fine totals, severity breakdown, and CSV export."),
        ("AGENTS", "🤖 Agents", "Inspect agent pipeline roles and live multi-agent decision traces."),
    ]

    if active != "HUB":
        nav_cols = st.columns([1.4, 1.3, 1.3, 1.2, 1.2, 1.2])
        if nav_cols[0].button("⬅️ All Section Boxes", key="hub_back_btn", width="stretch"):
            st.session_state["_active_hub_view"] = "HUB"
            st.rerun()
        for idx, (sec_id, sec_label, _) in enumerate(sections, start=1):
            label_txt = f"• {sec_label}" if active == sec_id else sec_label
            if nav_cols[idx].button(label_txt, key=f"top_switch_{sec_id}", width="stretch"):
                st.session_state["_active_hub_view"] = sec_id
                st.rerun()
        st.markdown("---")
        return active

    st.markdown("### Select a Command Section")
    st.caption("Each box opens a dedicated workspace while preserving all session violations, challans, and agent logs.")

    row1 = st.columns(3)
    for i in range(3):
        sec_id, sec_label, sec_desc = sections[i]
        with row1[i]:
            st.markdown(
                f'<div class="cmd-box-card"><div class="cmd-box-title">{sec_label}</div><div class="cmd-box-sub">{sec_desc}</div></div>',
                unsafe_allow_html=True,
            )
            if st.button(f"Open {sec_label}", key=f"open_box_{sec_id}", width="stretch"):
                st.session_state["_active_hub_view"] = sec_id
                st.rerun()

    row2 = st.columns(2)
    for j, i in enumerate([3, 4]):
        sec_id, sec_label, sec_desc = sections[i]
        with row2[j]:
            st.markdown(
                f'<div class="cmd-box-card"><div class="cmd-box-title">{sec_label}</div><div class="cmd-box-sub">{sec_desc}</div></div>',
                unsafe_allow_html=True,
            )
            if st.button(f"Open {sec_label}", key=f"open_box_{sec_id}", width="stretch"):
                st.session_state["_active_hub_view"] = sec_id
                st.rerun()

    return "HUB"


def _inject_luxury_obsidian_theme() -> None:
    st.markdown("""<style id="luxury-obsidian-bronze-theme">
:root {
  --bronze: #c89d66;
  --bronze-soft: rgba(200, 157, 102, 0.28);
  --obsidian: #0d0c0a;
  --obsidian-elev: #171411;
}
html, body, .stApp, [data-testid="stAppViewContainer"], .main, .block-container {
  background: radial-gradient(circle at 10% 5%, #2b1e14 0%, #12100e 42%, #090908 100%) !important;
  color: #f3ece2 !important;
}
[data-testid="stHeader"], [data-testid="stToolbar"] {
  background: rgba(12, 11, 9, 0.88) !important;
  border-bottom: 1px solid var(--bronze-soft) !important;
}
[data-testid="stMetricValue"] {
  color: #f6efe4 !important;
}
[data-testid="stMetricLabel"], label, .stCaption {
  color: #c7b090 !important;
}
.stButton > button, .stDownloadButton > button {
  background: linear-gradient(180deg, #211b15 0%, #14110e 100%) !important;
  color: #edd2a8 !important;
  border: 1px solid rgba(200, 157, 102, 0.5) !important;
  border-radius: 2px !important;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  background: #c89d66 !important;
  color: #0b0a08 !important;
  border-color: #c89d66 !important;
}
[data-testid="stFileUploaderDropzone"] {
  background: rgba(26, 21, 16, 0.82) !important;
  border: 1px dashed rgba(200, 157, 102, 0.5) !important;
  border-radius: 2px !important;
}
</style>""", unsafe_allow_html=True)

def _render_risk_and_recidivism_badge(v_item: dict, all_violations: list) -> None:
    plate = str(item.get("plate_number") or "").strip().upper()
    v_types = item.get("violations") or ([item.get("violation")] if item.get("violation") else [])
    v_joined = " ".join(str(x).lower() for x in v_types if x)
    severity = "HIGH" if ("speed" in v_joined or "lane" in v_joined) else "MEDIUM"
    is_unknown = (not plate) or ("UNKNOWN" in plate) or ("UNREADABLE" in plate)
    conf_label = "LOW / MANUAL REVIEW" if is_unknown else "HIGH / VERIFIED"

    prior_hits = 0
    if not is_unknown and isinstance(all_violations, list):
        for other in all_violations:
            if isinstance(other, dict):
                o_plate = str(other.get("plate_number") or "").strip().upper()
                if o_plate == plate:
                    prior_hits += 1
    repeat_txt = f" | PRIOR HITS: {max(0, prior_hits - 1)}" if not is_unknown else ""
    st.caption(f"SEVERITY: {severity}  •  CONFIDENCE: {conf_label}{repeat_txt}")



from ui_components import *

if "phase" not in st.session_state: st.session_state["phase"] = "intro"
if "active_section" not in st.session_state: st.session_state["active_section"] = "hub"
render_purple_theme()
if st.session_state["phase"] == "intro":
    render_intro()
    st.stop()
if st.session_state.get("fading"):
    st.markdown('<div style="position:fixed;top:0;left:0;width:100vw;height:100vh;background:#000;z-index:9998;animation:fadeOut 1.5s forwards;pointer-events:none;"></div><style>@keyframes fadeOut{to{opacity:0;visibility:hidden;}}</style>', unsafe_allow_html=True)
    st.session_state["fading"] = False
if st.session_state["active_section"] == "hub":
    render_big_box_hub()
    render_switcher("hub")
    st.stop()
force_scroll_fix()

