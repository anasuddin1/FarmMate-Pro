"""
FarmMate - Premium Streamlit Dashboard

This is an upgraded, feature-rich interface for the FarmMate Multi-Agent System.
Features:
1. Quick-Fill Demo Presets (Tomato Blight, Powdery Mildew, Root Rot).
2. Live Weather Widget showing metric cards for temperature, wind, and sky condition.
3. Interactive sidebar Knowledge Hub loading skills/farming_knowledge.md.
4. Session Consultation History Log.
5. Markdown report export download button.
6. Enhanced CSS styling with earthy tones, card shadows, and smooth layouts.
"""

import os
import asyncio
import streamlit as st
from dotenv import load_dotenv

# Load configurations
load_dotenv()

# Set premium page layout
st.set_page_config(
    page_title="FarmMate Pro - Smart Agronomy Dashboard",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Earthy Premium Theme Styles
st.markdown("""
<style>
    /* Styling headers and title */
    .app-title {
        color: #1b5e20;
        font-family: 'Outfit', 'Inter', sans-serif;
        font-weight: 800;
        margin-bottom: 0.1rem;
    }
    .app-subtitle {
        color: #556b2f;
        font-family: 'Inter', sans-serif;
        margin-bottom: 1.5rem;
        font-size: 1.1rem;
    }
    
    /* Styled container cards */
    .metric-card {
        background: linear-gradient(135deg, #f1f7fc 0%, #e3f2fd 100%);
        border: 1px solid #bbdefb;
        padding: 1.2rem;
        border-radius: 12px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.02);
    }
    .metric-card, .metric-card * {
        color: #0d47a1 !important;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: bold;
        color: #0288d1 !important;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #546e7a !important;
        margin-top: 0.3rem;
    }
    
    .synthesis-card {
        background-color: #fcf9f2;
        border-left: 6px solid #f57c00;
        padding: 1.8rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        box-shadow: 0 6px 12px rgba(0,0,0,0.04);
        border-top: 1px solid #ffe0b2;
        border-right: 1px solid #ffe0b2;
        border-bottom: 1px solid #ffe0b2;
    }
    .synthesis-card, .synthesis-card * {
        color: #4e342e !important;
    }
    
    .result-card {
        background-color: #f4f9f4;
        border-left: 6px solid #2e7d32;
        padding: 1.8rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        box-shadow: 0 6px 12px rgba(0,0,0,0.04);
        border-top: 1px solid #c8e6c9;
        border-right: 1px solid #c8e6c9;
        border-bottom: 1px solid #c8e6c9;
    }
    .result-card, .result-card * {
        color: #1b5e20 !important;
    }
    
    /* Styling Quick-Fill Pills */
    .preset-btn {
        margin-right: 5px;
        margin-bottom: 5px;
    }
</style>
""", unsafe_allow_html=True)

# Check API Key Availability or fallback to Demo/Mock Mode
api_key = os.getenv("GEMINI_API_KEY")
is_mock = False
if not api_key or api_key.strip() == "" or api_key == "your_gemini_api_key_here":
    is_mock = True
    os.environ["GEMINI_API_KEY"] = "mock"
    st.sidebar.info("ℹ️ **Offline Demo Mode Active**: No `GEMINI_API_KEY` was found in `.env`. Pre-coded rules will simulate diagnosis, but the Weather MCP server is **fully live**!")

# Import agents
try:
    from agents import DiagnosisAgent, WeatherAgent, Orchestrator
except ImportError as e:
    st.error(f"⚠️ Error: Failed to import agents. Ensure dependencies in requirements.txt are installed. Info: {e}")
    st.stop()

# Helper: Parse weather text report into key-value pairs
def parse_weather_report(report_str: str) -> dict:
    info = {"Location": "Unknown", "Temperature": "N/A", "Wind Speed": "N/A", "Condition": "Unknown"}
    for line in report_str.split("\n"):
        if line.startswith("Location:"):
            info["Location"] = line.replace("Location:", "").strip()
        elif line.startswith("Temperature:"):
            info["Temperature"] = line.replace("Temperature:", "").strip()
        elif line.startswith("Wind Speed:"):
            info["Wind Speed"] = line.replace("Wind Speed:", "").strip()
        elif line.startswith("Condition:"):
            info["Condition"] = line.replace("Condition:", "").strip()
    return info

# Initialize session states for pre-fills and history
if "crop_issue_val" not in st.session_state:
    st.session_state.crop_issue_val = ""
if "city_val" not in st.session_state:
    st.session_state.city_val = ""
if "history" not in st.session_state:
    st.session_state.history = []

# ==========================================
# SIDEBAR: REFERENCE DATABASE & HISTORY LOG
# ==========================================
with st.sidebar:
    st.markdown("## 🌿 Reference Knowledge Hub")
    st.markdown("These are the disease profiles stored inside `farming_knowledge.md` that the agent references:")
    
    # Load and display knowledge file in expandable widgets
    kb_path = "skills/farming_knowledge.md"
    if os.path.exists(kb_path):
        try:
            with open(kb_path, "r", encoding="utf-8") as f:
                kb_content = f.read()
            # Split into disease blocks
            diseases = kb_content.split("## ")
            for d in diseases[1:]:
                lines = d.strip().split("\n")
                title = lines[0].replace("(Fungal)", "").replace("(Fungal/Water Management)", "").strip()
                desc = "\n".join(lines[1:])
                with st.expander(f"📖 {title}"):
                    st.markdown(desc)
        except Exception as e:
            st.write("Could not load knowledge reference.")
    else:
        st.write("Farming knowledge file not found.")

    st.markdown("---")
    st.markdown("### 📋 Consultation History")
    if st.session_state.history:
        for idx, item in enumerate(st.session_state.history):
            if st.sidebar.button(f"🔍 Run #{idx+1}: {item['city']} ({item['crop'][:15]}...)", key=f"hist_{idx}"):
                st.session_state.crop_issue_val = item["crop"]
                st.session_state.city_val = item["city"]
                st.rerun()
    else:
        st.sidebar.caption("No consultations run yet.")

# ==========================================
# MAIN DASHBOARD CONTENT
# ==========================================
st.markdown("<h1 class='app-title'>🌱 FarmMate Pro</h1>", unsafe_allow_html=True)
st.markdown("<p class='app-subtitle'>Smart Agromony Multi-Agent Copilot — Powered by MCP & Gemini</p>", unsafe_allow_html=True)

# Dashboard Columns: Left (Inputs) and Right (Results)
col_left, col_right = st.columns([2, 3])

with col_left:
    st.markdown("### 📋 Consultation Form")
    
    # Preset triggers
    st.markdown("**Quick-Fill Demo Presets:**")
    col_p1, col_p2, col_p3 = st.columns(3)
    if col_p1.button("🍅 Tomato Blight"):
        st.session_state.crop_issue_val = "My tomato leaves have dark brown spots with a fuzzy white mold underneath. The soil is quite wet."
        st.session_state.city_val = "London"
        st.rerun()
    if col_p2.button("🥒 Powdery Mildew"):
        st.session_state.crop_issue_val = "There are white powdery spots covering the leaves of my squash plant. The days are dry."
        st.session_state.city_val = "Cairo"
        st.rerun()
    if col_p3.button("🚰 Root Rot"):
        st.session_state.crop_issue_val = "My pea plants are wilting and turning yellow, but the soil is soggy. I might have watered too much."
        st.session_state.city_val = "Seattle"
        st.rerun()

    # Form inputs
    with st.form("input_form"):
        crop_desc = st.text_area(
            "Describe symptoms & crop details",
            value=st.session_state.crop_issue_val,
            placeholder="Describe leaf spots, color changes, pests, soil wetness, etc.",
            height=150
        )
        
        city_name = st.text_input(
            "Target location / City",
            value=st.session_state.city_val,
            placeholder="e.g. Nairobi, Seattle, London"
        )
        
        submit = st.form_submit_button("Ask FarmMate Copilot 🚀")

with col_right:
    st.markdown("### 📊 Agent Response Dashboard")
    
    if submit:
        if not crop_desc.strip():
            st.error("Please provide details of the crop symptoms.")
        elif not city_name.strip():
            st.error("Please enter a city to check the local weather context.")
        else:
            with st.spinner("Orchestrator coordinating Diagnosis and Weather agents... 🤖🌾"):
                try:
                    # 1. Instantiate agents
                    diag_agent = DiagnosisAgent(knowledge_path="skills/farming_knowledge.md")
                    weather_agent = WeatherAgent(mcp_server_script="weather_mcp.py")
                    orchestrator = Orchestrator(diag_agent, weather_agent)
                    
                    # 2. Run Orchestrator workflow (Async gather)
                    results = asyncio.run(orchestrator.get_unified_advice(crop_desc, city_name))
                    
                    # 3. Add to history
                    st.session_state.history.append({
                        "crop": crop_desc,
                        "city": city_name,
                        "results": results
                    })
                    
                    # Parse weather report
                    w_info = parse_weather_report(results["weather"])
                    
                    # 4. Display live weather widget metrics
                    st.markdown(f"#### 🌦️ Live Weather Context: **{w_info['Location']}**")
                    w_col1, w_col2, w_col3 = st.columns(3)
                    with w_col1:
                        st.markdown(f"""
                        <div class='metric-card'>
                            <div class='metric-value'>{w_info['Temperature']}</div>
                            <div class='metric-label'>Temperature</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with w_col2:
                        st.markdown(f"""
                        <div class='metric-card'>
                            <div class='metric-value'>{w_info['Wind Speed']}</div>
                            <div class='metric-label'>Wind Speed</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with w_col3:
                        st.markdown(f"""
                        <div class='metric-card'>
                            <div class='metric-value'>{w_info['Condition']}</div>
                            <div class='metric-label'>Sky Condition</div>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    st.markdown("---")
                    
                    # 5. Display tabs for results
                    tab_synth, tab_diag, tab_raw_weather = st.tabs([
                        "🌾 Unified Action Recommendation", 
                        "🔍 Pathology Diagnosis", 
                        "🌦️ Raw Weather Protocol Output"
                    ])
                    
                    with tab_synth:
                        st.markdown(f"<div class='synthesis-card'>{results['synthesis']}</div>", unsafe_allow_html=True)
                        
                        # Generate markdown report text
                        report_md = f"""# FarmMate Report
## Location: {w_info['Location']}
- Temperature: {w_info['Temperature']}
- Wind Speed: {w_info['Wind Speed']}
- Condition: {w_info['Condition']}

## Pathology Diagnosis
{results['diagnosis']}

## Action Advice
{results['synthesis']}
"""
                        st.download_button(
                            label="📥 Download PDF/Markdown Report",
                            data=report_md,
                            file_name=f"farmmate_report_{city_name.lower().replace(' ', '_')}.md",
                            mime="text/markdown"
                        )
                        
                    with tab_diag:
                        st.markdown(f"<div class='result-card'>{results['diagnosis']}</div>", unsafe_allow_html=True)
                        
                    with tab_raw_weather:
                        st.text_area("MCP Server response message", results["weather"], height=150)
                        
                except Exception as e:
                    st.error(f"Failed to complete consultation. Info: {str(e)}")
                    st.info("Check that the Weather MCP server is running correctly.")
    else:
        st.info("👈 Fill out the consultation form or select a demo preset on the left to activate the agent network.")
