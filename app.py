"""
DDR Report Generator — LangGraph Version
Streamlit Web Application
"""

import streamlit as st
import sys, os, json, tempfile, importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for p in [str(ROOT), str(ROOT / "utils")]:
    if p not in sys.path:
        sys.path.insert(0, p)

def _load_module(name, filepath):
    spec = importlib.util.spec_from_file_location(name, filepath)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

_pipeline          = _load_module("pipeline", ROOT / "pipeline.py")
build_graph        = _pipeline.build_graph
make_initial_state = _pipeline.make_initial_state

st.set_page_config(
    page_title="DDR Report Generator",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }

/* ── Dark page background */
.stApp { background: #0D1117; }
.main .block-container { padding-top: 1.5rem; }

/* ── All default Streamlit text → light */
.stApp, .stApp p, .stApp li, .stApp label,
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li { color: #CDD5E0 !important; }

/* ── Hero */
.hero {
    background: #111827;
    border: 1px solid #1E2D40;
    border-radius: 16px;
    padding: 48px 40px 44px;
    margin-bottom: 28px;
    position: relative;
    overflow: hidden;
}
.hero::before {
    content: '';
    position: absolute;
    top: -80px; right: -80px;
    width: 340px; height: 340px;
    background: radial-gradient(circle, rgba(26,125,140,0.2) 0%, transparent 65%);
    border-radius: 50%;
}
.hero-badge {
    display: inline-flex; align-items: center; gap: 6px;
    background: rgba(26,125,140,0.15);
    border: 1px solid rgba(26,125,140,0.4);
    color: #3DBFA8;
    font-size: 11px; font-weight: 600; letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 4px 12px; border-radius: 20px;
    margin-bottom: 20px;
}
.hero h1 {
    color: #F0F4F8;
    font-size: 2.5rem; font-weight: 600;
    line-height: 1.15; margin: 0 0 14px;
    position: relative; z-index: 1;
}
.hero h1 span { color: #3DBFA8; }
.hero p {
    color: #8FA3C0;
    font-size: 0.97rem; line-height: 1.65;
    max-width: 600px; margin: 0;
    position: relative; z-index: 1;
}

/* ── Pipeline steps */
.steps-row { display:flex; gap:0; margin-top:36px; position:relative; z-index:1; }
.step { flex:1; border-top:2px solid #1E2D40; padding:12px 0 0; }
.step.active { border-top-color: #1A7D8C; }
.step-num {
    font-family:'DM Mono',monospace; font-size:10px; font-weight:500;
    color:#3DBFA8; margin-bottom:4px; letter-spacing:0.05em;
}
.step-label { font-size:11px; font-weight:500; color:#4A6080; }
.step.active .step-label { color:#8FA3C0; }

/* ── Info cards */
.info-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin-bottom:28px; }
.info-card {
    background: #111827;
    border: 1px solid #1E2D40;
    border-radius: 12px; padding: 22px 18px;
}
.info-card-icon { font-size:22px; margin-bottom:10px; }
.info-card h3 { font-size:13px; font-weight:600; color:#E2EAF4; margin:0 0 7px; }
.info-card p  { font-size:12px; color:#6B7E96; line-height:1.6; margin:0; }

/* ── Section headings */
.section-heading {
    font-size:0.88rem; font-weight:600; letter-spacing:0.06em;
    text-transform:uppercase; color:#4A8FA8;
    border-bottom:1px solid #1E2D40;
    padding-bottom:8px; margin:28px 0 14px;
}

/* ── Severity cards — dark variants */
.sev-critical { background:#1E0F0F; border-left:3px solid #C0392B; padding:10px 14px; border-radius:6px; margin:6px 0; color:#E8B4B0; }
.sev-high     { background:#1E1408; border-left:3px solid #C87941; padding:10px 14px; border-radius:6px; margin:6px 0; color:#E8C89A; }
.sev-medium   { background:#1A1A08; border-left:3px solid #A89020; padding:10px 14px; border-radius:6px; margin:6px 0; color:#DECA80; }
.sev-low      { background:#0A1E12; border-left:3px solid #27A060; padding:10px 14px; border-radius:6px; margin:6px 0; color:#80D4A8; }
.sev-critical strong, .sev-high strong, .sev-medium strong, .sev-low strong { color:#F0F4F8; }

/* ── Thermal box */
.thermal-box {
    background:#0C1E24; border-left:3px solid #1A7D8C;
    padding:10px 14px; border-radius:6px;
    margin-top:10px; font-size:0.87rem; color:#7EC8C8;
}

/* ── Conflict box */
.conflict-box {
    background:#1E0F0F; border-left:3px solid #C0392B;
    padding:10px 14px; border-radius:6px; margin:6px 0;
    font-size:0.87rem; color:#E8B4B0;
}
.conflict-box strong { color:#F0F4F8; }

/* ── Metric strip */
.metric-strip { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin-bottom:24px; }
.metric-card {
    background:#111827; border:1px solid #1E2D40;
    border-radius:10px; padding:14px 16px;
}
.metric-label {
    font-size:10px; font-weight:600; letter-spacing:0.07em;
    text-transform:uppercase; color:#4A6080; margin-bottom:5px;
}
.metric-value { font-size:14px; font-weight:600; color:#D0DCE8; }

/* ── Node log */
.node-log {
    font-family:'DM Mono',monospace; font-size:0.76rem;
    background:#060D16; color:#3DBFA8;
    padding:16px; border-radius:8px; border:1px solid #1E2D40;
    max-height:220px; overflow-y:auto; line-height:1.75;
}

/* ── Sidebar — dark */
section[data-testid="stSidebar"] {
    background: #111827 !important;
    border-right: 1px solid #1E2D40;
}
section[data-testid="stSidebar"] * { color: #8FA3C0; }
section[data-testid="stSidebar"] input {
    background: #0D1117 !important;
    border-color: #1E2D40 !important;
    color: #CDD5E0 !important;
}
.sidebar-logo { font-size:20px; font-weight:600; color:#E2EAF4; margin-bottom:3px; }
.sidebar-tagline { font-size:11px; color:#4A6080; margin-bottom:20px; }
.sidebar-section {
    font-size:10px; font-weight:700; letter-spacing:0.1em;
    text-transform:uppercase; color:#2A4060;
    margin:20px 0 8px; border-top:1px solid #1E2D40; padding-top:16px;
}
.pipeline-node {
    display:flex; align-items:flex-start; gap:10px;
    padding:7px 0; border-bottom:1px solid #161E2A; font-size:12px;
}
.node-dot { width:5px; height:5px; border-radius:50%; background:#1A7D8C; flex-shrink:0; margin-top:5px; }
.node-name { font-family:'DM Mono',monospace; font-size:11px; color:#8FA3C0; display:block; }
.node-desc { color:#3A5070; font-size:10px; }

/* ── Streamlit widget overrides for dark mode */
.stTextInput input { background:#0D1117 !important; color:#CDD5E0 !important; border-color:#1E2D40 !important; }
.stTextInput label { color:#8FA3C0 !important; }
.stFileUploader { background:#0D1117 !important; border-color:#1E2D40 !important; }
.stCheckbox label { color:#8FA3C0 !important; }
.stCheckbox span  { color:#8FA3C0 !important; }
.stExpander { background:#111827 !important; border-color:#1E2D40 !important; }
.stExpander summary { color:#CDD5E0 !important; }

/* ── Buttons */
.stDownloadButton button {
    background:#1A2E48 !important; color:#A8C8E0 !important;
    border:1px solid #1E3D58 !important; border-radius:8px !important;
    font-weight:500 !important;
}
.stDownloadButton button:hover { background:#1E3A58 !important; color:#D0E8F4 !important; }
.stButton > button[kind="primary"] {
    background:#1A7D8C !important; color:white !important;
    border:none !important; border-radius:8px !important;
    font-weight:600 !important; height:44px !important;
}
.stButton > button[kind="primary"]:hover { background:#15919F !important; }

/* ── Info/warning/success boxes */
.stAlert { background:#111827 !important; border-color:#1E2D40 !important; color:#CDD5E0 !important; }

/* ── Section list rows (landing page) */
.section-row {
    display:flex; align-items:flex-start; gap:12px;
    padding:10px 0; border-bottom:1px solid #161E2A;
}
.section-num {
    min-width:26px; height:26px; border-radius:6px;
    background:#0C1E24; border:1px solid #1A3A44;
    display:flex; align-items:center; justify-content:center;
    font-size:11px; font-weight:700; color:#3DBFA8; flex-shrink:0;
}
.section-title { font-size:13px; font-weight:600; color:#D0DCE8; }
.section-desc  { font-size:11px; color:#4A6080; margin-top:1px; }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="sidebar-logo">🏗️ DDR Generator</div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-tagline">AI-powered diagnostic reports</div>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section">API Configuration</div>', unsafe_allow_html=True)
    api_key = st.text_input(
        "Groq API Key",
        type="password",
        placeholder="gsk_...",
        help="Free key at console.groq.com — powers LLaMA 3.3 70B",
        label_visibility="collapsed",
    )
    if not api_key:
        st.caption("🔑 No key? Demo mode uses sample data")

    st.markdown('<div class="sidebar-section">Documents</div>', unsafe_allow_html=True)
    inspection_file = st.file_uploader("Inspection Report", type=["pdf","txt"],
                                        label_visibility="collapsed")
    st.caption("Inspection Report (PDF or TXT)")
    thermal_file = st.file_uploader("Thermal Report", type=["pdf","txt"],
                                     label_visibility="collapsed")
    st.caption("Thermal Report (PDF or TXT)")

    use_sample = st.checkbox("Use built-in sample data", value=not (inspection_file or thermal_file))

    st.markdown('<div class="sidebar-section">Pipeline Nodes</div>', unsafe_allow_html=True)
    nodes_info = [
        ("extract_documents",  "Parse PDF/TXT → text"),
        ("validate_inputs",    "Check completeness"),
        ("cross_reference",    "Detect conflicts"),
        ("generate_ddr",       "AI → DDR JSON"),
        ("quality_check",      "Validate 7 sections"),
        ("export_reports",     "PDF + DOCX + JSON"),
    ]
    for name, desc in nodes_info:
        st.markdown(f"""
        <div class="pipeline-node">
            <div class="node-dot"></div>
            <div>
                <div class="node-name">{name}</div>
                <div class="node-desc">{desc}</div>
            </div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    generate_btn = st.button("▶  Run Pipeline", type="primary", use_container_width=True)


# ── Hero ───────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <div class="hero-badge">⚡ LangGraph · Groq LLaMA 3.3 · 6-Node Pipeline</div>
    <h1>Detailed Diagnostic<br><span>Report Generator</span></h1>
    <p>Upload inspection and thermal imaging documents. The AI pipeline extracts, cross-references, and synthesises findings into a structured client-ready DDR — exported as PDF, DOCX, and JSON.</p>
    <div class="steps-row">
        <div class="step active"><div class="step-num">01</div><div class="step-label">Extract</div></div>
        <div class="step active"><div class="step-num">02</div><div class="step-label">Validate</div></div>
        <div class="step active"><div class="step-num">03</div><div class="step-label">Cross-reference</div></div>
        <div class="step active"><div class="step-num">04</div><div class="step-label">Generate DDR</div></div>
        <div class="step active"><div class="step-num">05</div><div class="step-label">Quality check</div></div>
        <div class="step active"><div class="step-num">06</div><div class="step-label">Export</div></div>
    </div>
</div>
""", unsafe_allow_html=True)


# ── Pipeline runner ─────────────────────────────────────────────────────────────
def run_with_progress(inspection_path, thermal_path, api_key_val):
    progress = st.progress(0, text="Initialising pipeline…")
    log_box  = st.empty()

    graph         = build_graph()
    initial_state = make_initial_state(inspection_path, thermal_path, api_key_val or None)
    config        = {"configurable": {"thread_id": "streamlit-run"}}

    node_steps = {
        "extract_documents": (16,  "📄 Extracting document text…"),
        "validate_inputs":   (32,  "✅ Validating inputs…"),
        "cross_reference":   (50,  "🔍 Cross-referencing documents…"),
        "generate_ddr":      (70,  "🤖 Generating DDR with AI…"),
        "quality_check":     (86,  "🔎 Running quality check…"),
        "export_reports":    (96,  "📥 Exporting reports…"),
        "handle_error":      (100, "❌ Error encountered"),
    }

    all_logs    = []
    final_state = None

    for step_output in graph.stream(initial_state, config=config):
        node_name   = list(step_output.keys())[0]
        state       = step_output[node_name]
        final_state = state

        pct, msg = node_steps.get(node_name, (50, f"Running {node_name}…"))
        progress.progress(pct, text=msg)

        all_logs = state.get("node_log", [])
        log_box.markdown(
            '<div class="node-log">' + "<br>".join(all_logs[-20:]) + "</div>",
            unsafe_allow_html=True,
        )

    progress.progress(100, text="✅ Complete")
    return final_state, all_logs


# ── DDR renderer ───────────────────────────────────────────────────────────────
def render_ddr(ddr, conflicts, missing_areas, all_logs):
    prop = ddr.get("property_info", {})

    # Metric strip
    st.markdown(f"""
    <div class="metric-strip">
        <div class="metric-card">
            <div class="metric-label">Property</div>
            <div class="metric-value">{prop.get('name','—')[:30]}</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Inspection Date</div>
            <div class="metric-value">{prop.get('inspection_date','—')}</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Report ID</div>
            <div class="metric-value">{prop.get('report_id','—')}</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Inspector</div>
            <div class="metric-value">{prop.get('inspector','—')}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Conflicts banner
    if conflicts:
        st.markdown('<div class="section-heading">⚠️ Conflicts Detected</div>', unsafe_allow_html=True)
        for c in conflicts:
            st.markdown(f"""
            <div class="conflict-box">
                <strong>{c.get('area','?')}</strong><br>
                Inspection: {c.get('inspection_says','')}<br>
                Thermal: {c.get('thermal_says','')}
            </div>""", unsafe_allow_html=True)

    # Section 1
    st.markdown('<div class="section-heading">1 · Property Issue Summary</div>', unsafe_allow_html=True)
    st.info(ddr.get("property_issue_summary", "Not Available"))

    # Section 2
    st.markdown('<div class="section-heading">2 · Area-wise Observations</div>', unsafe_allow_html=True)
    for area in ddr.get("area_observations", []):
        with st.expander(f"📍 {area.get('area','Unknown')}", expanded=False):
            for obs in area.get("observations", []):
                st.markdown(f"- {obs}")
            if area.get("thermal_findings"):
                st.markdown(
                    f'<div class="thermal-box">🌡️ <strong>Thermal:</strong> {area["thermal_findings"]}</div>',
                    unsafe_allow_html=True)
            if area.get("image_refs"):
                st.caption("Image refs: " + ", ".join(area["image_refs"]))

    # Section 3
    st.markdown('<div class="section-heading">3 · Probable Root Causes</div>', unsafe_allow_html=True)
    for c in ddr.get("probable_root_causes", []):
        st.markdown(f"**{c.get('issue','')}**")
        st.markdown(f"> {c.get('root_cause','')}")

    # Section 4
    st.markdown('<div class="section-heading">4 · Severity Assessment</div>', unsafe_allow_html=True)
    sev_map = {
        "Critical": ("sev-critical", "🔴"),
        "High":     ("sev-high",     "🟠"),
        "Medium":   ("sev-medium",   "🟡"),
        "Low":      ("sev-low",      "🟢"),
    }
    for item in ddr.get("severity_assessment", []):
        sev      = item.get("severity", "Low")
        cls, ico = sev_map.get(sev, ("sev-low", "🟢"))
        st.markdown(
            f'<div class="{cls}"><strong>{ico} {item.get("area","")} — {sev}</strong>'
            f'<br><span style="font-size:0.88rem">{item.get("reasoning","")}</span></div>',
            unsafe_allow_html=True)

    # Section 5
    st.markdown('<div class="section-heading">5 · Recommended Actions</div>', unsafe_allow_html=True)
    prio_colours = {"Immediate": "#D94F3D", "Short-term": "#E07B39", "Long-term": "#2F80CB"}
    prio_icons   = {"Immediate": "🚨", "Short-term": "⚠️", "Long-term": "📋"}
    for a in ddr.get("recommended_actions", []):
        prio  = a.get("priority", "Long-term")
        col   = prio_colours.get(prio, "#2F80CB")
        icon  = prio_icons.get(prio, "📋")
        st.markdown(
            f'<span style="color:{col};font-weight:600">{icon} {prio}</span> · '
            f'<strong>{a.get("area","")}</strong><br>'
            f'<span style="font-size:0.9rem">{a.get("action","")}</span><br><br>',
            unsafe_allow_html=True)

    # Section 6
    st.markdown('<div class="section-heading">6 · Additional Notes</div>', unsafe_allow_html=True)
    for n in ddr.get("additional_notes", []):
        st.markdown(f"- {n}")

    # Section 7
    st.markdown('<div class="section-heading">7 · Missing or Unclear Information</div>', unsafe_allow_html=True)
    for m in ddr.get("missing_or_unclear", []):
        st.warning(f"⚠️ {m}")
    if missing_areas:
        st.info(f"Areas only in one document: {', '.join(missing_areas)}")

    # Execution log
    with st.expander("🖥️ Pipeline Execution Log", expanded=False):
        st.markdown(
            '<div class="node-log">' + "<br>".join(all_logs) + "</div>",
            unsafe_allow_html=True)


# ── Landing page ───────────────────────────────────────────────────────────────
def show_landing():
    st.markdown("""
    <div class="info-grid">
        <div class="info-card">
            <div class="info-card-icon">📄</div>
            <h3>Upload any format</h3>
            <p>Accepts PDF and TXT inspection reports and thermal imaging documents. Extracts text and embedded images automatically.</p>
        </div>
        <div class="info-card">
            <div class="info-card-icon">🤖</div>
            <h3>AI-powered analysis</h3>
            <p>LLaMA 3.3 70B via Groq cross-references both documents, detects conflicts, and generates a structured 7-section DDR.</p>
        </div>
        <div class="info-card">
            <div class="info-card-icon">📥</div>
            <h3>Three output formats</h3>
            <p>Download the final report as a formatted PDF, editable DOCX, or structured JSON for integration with other systems.</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("#### DDR Output Sections")
    cols = st.columns(2)
    sections = [
        ("1", "Property Issue Summary",       "High-level overview of all findings"),
        ("2", "Area-wise Observations",        "Per-area visual + thermal findings with images"),
        ("3", "Probable Root Causes",          "Root cause analysis per issue"),
        ("4", "Severity Assessment",           "Critical / High / Medium / Low with reasoning"),
        ("5", "Recommended Actions",           "Immediate, short-term, and long-term actions"),
        ("6", "Additional Notes",              "Inspector and technician notes"),
        ("7", "Missing or Unclear Info",       "Gaps flagged as Not Available"),
    ]
    for i, (num, title, desc) in enumerate(sections):
        with cols[i % 2]:
            st.markdown(f"""
            <div class="section-row">
                <div class="section-num">{num}</div>
                <div>
                    <div class="section-title">{title}</div>
                    <div class="section-desc">{desc}</div>
                </div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        '<p style="font-size:13px;color:#4A6080;text-align:center;margin-top:20px;">'
        'Enter your Groq API key and click <strong style="color:#8FA3C0">▶ Run Pipeline</strong> in the sidebar to begin. '
        'No key? Enable <em>Use built-in sample data</em> for a full demo.</p>',
        unsafe_allow_html=True)


# ── Main ───────────────────────────────────────────────────────────────────────
if generate_btn or st.session_state.get("pipeline_run"):

    tmpdir          = tempfile.mkdtemp()
    inspection_path = None
    thermal_path    = None

    if not use_sample:
        if inspection_file:
            inspection_path = os.path.join(tmpdir, inspection_file.name)
            with open(inspection_path, "wb") as f:
                f.write(inspection_file.getbuffer())
        if thermal_file:
            thermal_path = os.path.join(tmpdir, thermal_file.name)
            with open(thermal_path, "wb") as f:
                f.write(thermal_file.getbuffer())
    else:
        st.info("ℹ️ Running in demo mode with built-in sample data")

    try:
        final_state, all_logs = run_with_progress(inspection_path, thermal_path, api_key)
        st.session_state["pipeline_run"]  = True
        st.session_state["final_state"]   = final_state
        st.session_state["all_logs"]      = all_logs
    except Exception as e:
        st.error(f"Pipeline error: {e}")
        st.exception(e)
        st.stop()

    final_state = st.session_state.get("final_state")
    all_logs    = st.session_state.get("all_logs", [])

    if final_state and final_state.get("error"):
        st.error(f"❌ Pipeline failed: {final_state['error']}")
    elif final_state and final_state.get("ddr"):
        st.success("✅ DDR Generated Successfully!")
        render_ddr(
            final_state["ddr"],
            final_state.get("conflicts", []),
            final_state.get("missing_areas", []),
            all_logs,
        )

        # Downloads
        st.markdown('<div class="section-heading">📥 Download Report</div>', unsafe_allow_html=True)
        col_pdf, col_docx, col_json = st.columns(3)

        with col_pdf:
            pdf = final_state.get("output_pdf")
            if pdf and os.path.exists(pdf):
                with open(pdf, "rb") as f:
                    st.download_button("📄 Download PDF", f.read(),
                        file_name=os.path.basename(pdf),
                        mime="application/pdf",
                        use_container_width=True)
            else:
                st.warning("PDF not generated")

        with col_docx:
            docx = final_state.get("output_docx")
            if docx and os.path.exists(docx):
                with open(docx, "rb") as f:
                    st.download_button("📝 Download DOCX", f.read(),
                        file_name=os.path.basename(docx),
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        use_container_width=True)
            else:
                st.warning("DOCX not generated")

        with col_json:
            ddr = final_state.get("ddr", {})
            st.download_button("📊 Download JSON",
                json.dumps(ddr, indent=2),
                file_name="DDR_Report.json",
                mime="application/json",
                use_container_width=True)

else:
    show_landing()