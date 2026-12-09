import streamlit as st

def render_purple_theme():
    st.markdown("""
    <div style="position:fixed;top:-120px;left:-120px;width:440px;height:440px;border-radius:50%;background:radial-gradient(circle,rgba(168,85,247,0.38) 0%,rgba(109,40,217,0.14) 48%,transparent 72%);filter:blur(24px);pointer-events:none;z-index:0;"></div>
    <div style="position:fixed;bottom:-130px;right:-120px;width:460px;height:460px;border-radius:50%;background:radial-gradient(circle,rgba(139,92,246,0.34) 0%,rgba(79,70,229,0.14) 50%,transparent 74%);filter:blur(26px);pointer-events:none;z-index:0;"></div>
    <style>
    /* NATIVE THEME - NO HEIGHT/OVERFLOW LOCKS */
    .stApp, [data-testid="stAppViewContainer"], .main { background: radial-gradient(circle at 50% 15%, #1d1033 0%, #0e081a 55%, #07050d 100%) !important; color: #f5efff !important; }
    .block-container { position: relative; z-index: 1; background: transparent !important; }
    [data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu { display: none !important; }
    .cmd-box-card { background: linear-gradient(160deg, rgba(38, 21, 68, 0.88) 0%, rgba(16, 10, 31, 0.92) 100%); border: 1.5px solid rgba(192, 132, 252, 0.45); border-radius: 14px; padding: 40px 30px; margin-bottom: 20px; min-height: 220px; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; box-shadow: 0 10px 28px rgba(0, 0, 0, 0.5); transition: transform 0.3s ease; }
    .cmd-box-card:hover { transform: translateY(-5px); border-color: #d8b4fe; }
    .cmd-box-title { font-size: 1.5rem; font-weight: 700; color: #ffffff; margin-bottom: 15px; letter-spacing: 1px; }
    .cmd-box-desc { color: #c4b5fd; font-size: 1rem; margin: 0; }
    .stButton > button { background: linear-gradient(135deg, #2e1854 0%, #1b0e33 100%) !important; color: #f5efff !important; border: 1px solid rgba(192, 132, 252, 0.55) !important; border-radius: 10px !important; padding: 12px 24px !important; font-weight: 600 !important; width: 100%; margin-top: 20px; }
    .stButton > button:hover { background: linear-gradient(135deg, #9333ea 0%, #6d28d9 100%) !important; }
    </style>
    """, unsafe_allow_html=True)

def render_intro():
    st.markdown("""
    <style>
    /* NATIVE INTRO - USES MIN-HEIGHT INSTEAD OF LOCKING OVERFLOW */
    .intro-wrapper { 
        display: flex; flex-direction: column; align-items: center; justify-content: center; 
        min-height: 100vh; text-align: center; margin: 0; padding: 0;
    }
    .intro-title { font-size: 4rem; font-weight: 800; color: #ffffff; letter-spacing: 0.5rem; text-transform: uppercase; margin-bottom: 1rem; text-shadow: 0 0 20px rgba(168, 85, 247, 0.5); }
    .intro-subtitle { font-size: 1rem; color: #a1a1aa; letter-spacing: 0.3rem; margin-bottom: 4rem; }
    </style>
    <div class="intro-wrapper">
        <div class="intro-title">TRAFFIC COMMAND</div>
        <div class="intro-subtitle">AUTONOMOUS MULTI-AGENT ENFORCEMENT</div>
    </div>
    """, unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1, 1])
    with c2:
        if st.button("ENTER SYSTEM", key="intro_btn", use_container_width=True):
            st.session_state["phase"] = "main"
            st.session_state["fading"] = True
            st.rerun()

def render_big_box_hub():
    st.markdown('<h1 style="text-align:center; font-size:2.5rem; letter-spacing:3px; margin-bottom:40px; color:#fff; margin-top: 50px;">COMMAND CENTER</h1>', unsafe_allow_html=True)
    cols = st.columns(3)
    sections = [("monitor", "📹 LIVE MONITOR", "Stream CCTV footage, detect violations & plates."), ("complaint", "📄 COMPLAINT FILING", "Submit manual violation reports."), ("owners", "📁 OWNERS DATABASE", "Browse registered vehicle owners.")]
    for i, (key, title, desc) in enumerate(sections):
        with cols[i]:
            st.markdown(f'<div class="cmd-box-card"><h3 class="cmd-box-title">{title}</h3><p class="cmd-box-desc">{desc}</p></div>', unsafe_allow_html=True)
            if st.button(f"OPEN {title}", key=f"hub_{key}", use_container_width=True):
                st.session_state["active_section"] = key
                st.rerun()
    cols2 = st.columns(2)
    sections2 = [("stats", "📊 ANALYTICS", "Inspect violation counts and export CSV."), ("agents", "🤖 AGENTS", "Review multi-agent pipeline roles.")]
    for i, (key, title, desc) in enumerate(sections2):
        with cols2[i]:
            st.markdown(f'<div class="cmd-box-card"><h3 class="cmd-box-title">{title}</h3><p class="cmd-box-desc">{desc}</p></div>', unsafe_allow_html=True)
            if st.button(f"OPEN {title}", key=f"hub_{key}", use_container_width=True):
                st.session_state["active_section"] = key
                st.rerun()

def render_switcher(current):
    st.markdown("---")
    nav_cols = st.columns(6)
    nav_items = [("hub", "🏠 Hub"), ("monitor", "📹 Monitor"), ("complaint", "📄 Complaint"), ("owners", "📁 Owners"), ("stats", "📊 Stats"), ("agents", "🤖 Agents")]
    for i, (key, label) in enumerate(nav_items):
        with nav_cols[i]:
            if st.button(label, key=f"nav_{key}", use_container_width=True, type="primary" if key == current else "secondary"):
                st.session_state["active_section"] = key
                st.rerun()
