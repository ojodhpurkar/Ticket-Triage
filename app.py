import streamlit as st
import google.generativeai as genai
import json
import pandas as pd
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Ticket Triage AI",
    page_icon="🧊",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Hyper-professional Google/Stripe-tier aesthetic CSS
st.markdown("""
<style>
    div.stApp {
        background-color: #F9FAFB;
        color: #111827;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";
    }
    header { visibility: hidden; }
    h1 {
        font-weight: 800;
        color: #111827;
        letter-spacing: -0.03em;
        margin-bottom: 0.2rem !important;
        text-align: center;
        font-size: 2.25rem;
    }
    .subtitle {
        text-align: center;
        color: #6B7280;
        font-size: 1rem;
        margin-bottom: 30px;
        font-weight: 400;
    }
    .stTextArea textarea, .stTextInput input, .stSelectbox div[data-baseweb="select"] {
        background-color: #FFFFFF;
        color: #111827 !important;
        border: 1px solid #D1D5DB;
        border-radius: 8px;
        box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        font-size: 14px;
        padding: 12px;
        transition: border-color 0.15s ease-in-out, box-shadow 0.15s ease-in-out;
    }
    .stTextArea textarea:focus, .stTextInput input:focus {
        border-color: #2563EB;
        box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
    }
    /* Minimalist Primary Button */
    .stButton>button {
        background-color: #111827 !important;
        color: #FFFFFF !important;
        border: 1px solid transparent !important;
        border-radius: 6px;
        font-weight: 500 !important;
        padding: 0.6rem 1.5rem;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        display: flex;
        justify-content: center;
    }
    .stButton>button p {
        color: #FFFFFF !important;
        font-size: 14px;
        margin: 0;
    }
    .stButton>button:hover {
        background-color: #374151 !important;
    }
    /* Clean Metric Cards */
    .metric-container {
        display: flex;
        flex-direction: column;
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
    }
    .priority-critical { border-left: 4px solid #EF4444; }
    .priority-high { border-left: 4px solid #F59E0B; }
    .priority-medium { border-left: 4px solid #3B82F6; }
    .priority-low { border-left: 4px solid #10B981; }
    
    .metric-label {
        font-size: 0.75rem;
        color: #6B7280;
        text-transform: uppercase;
        font-weight: 600;
        margin-bottom: 4px;
        letter-spacing: 0.05em;
    }
    .metric-value {
        font-size: 1.125rem;
        font-weight: 600;
        color: #111827;
    }
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 32px;
        background-color: transparent;
        border-bottom: 1px solid #E5E7EB;
        margin-bottom: 24px;
        justify-content: center;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        border-radius: 0;
        color: #6B7280;
        font-weight: 500;
        font-size: 14px;
        padding-top: 12px;
        padding-bottom: 12px;
    }
    .stTabs [aria-selected="true"] {
        border-bottom: 2px solid #2563EB;
        color: #2563EB;
    }
    .demo-info {
        background-color: #EFF6FF;
        border: 1px solid #BFDBFE;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 24px;
        font-size: 0.9rem;
        color: #1E3A8A;
    }
</style>
""", unsafe_allow_html=True)

# Application State Initialization
if "history" not in st.session_state:
    st.session_state.history = []
if "dynamic_model" not in st.session_state:
    st.session_state.dynamic_model = None

# Get API key from Environment
api_key = os.environ.get("GEMINI_API_KEY")

if api_key:
    genai.configure(api_key=api_key)
    # Dynamically find an available model to avoid 404 errors with specific versions
    if st.session_state.dynamic_model is None:
        try:
            available_models = [m.name.replace('models/', '') for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
            for m in available_models:
                if '1.5-flash' in m:
                    st.session_state.dynamic_model = m
                    break
            if not st.session_state.dynamic_model and available_models:
                st.session_state.dynamic_model = available_models[0]
        except Exception:
            pass
            
if not st.session_state.dynamic_model:
    st.session_state.dynamic_model = "gemini-1.5-flash-latest" # Final safe fallback

# Header
st.title("Service Triage Operations")
st.markdown("<div class='subtitle'>Automated classification and routing for field operations powered by precise NLP extraction.</div>", unsafe_allow_html=True)

# Demo Information Expander
st.markdown("""
<div class="demo-info">
    <strong>ℹ️ Promptathon Demo (Use Case 3): AI-Powered Service Ticket Triage</strong><br>
    Simulating a backend routing system that converts unstructured field technician logs into actionable JSON parameters (Priority, Assigned Team, Ext. Resolution) to cut down manual dispatch queues.
</div>
""", unsafe_allow_html=True)

# Main Interface Tabs
tab_new, tab_history = st.tabs(["Dispatch Analytics", f"Session History ({len(st.session_state.history)})"])

with tab_new:
    st.markdown("##### 1. Input Unstructured Report")
    
    sample_tickets = {
        "Sample 1 (High - Refrigerant)": "Chiller on roof of Building C is making intermittent grinding noise since yesterday morning. Cooling is still working but noise is getting worse. Maintenance team checked oil levels last week and they were fine. This is the main chiller for the server room.",
        "Sample 2 (Critical - Electrical)": "Entire 4th floor air handling unit just lost power. No breakers tripped on the main panel. Getting complaints from the surgical ward that temperature is rising rapidly.",
        "Sample 3 (Medium - Sensor)": "Thermostat in Room 204 reading 85 degrees but the room feels freezing. Likely a bad temperature probe or calibration issue.",
        "Sample 4 (Low - Routine)": "Filter replacement needed on the lobby split units. It's been 6 months since the last change according to the logbook."
    }
    
    selected_sample = st.selectbox("Demo Scenarios (Optional)", ["-- Custom Entry --"] + list(sample_tickets.keys()))
    
    default_text = "" if selected_sample == "-- Custom Entry --" else sample_tickets[selected_sample]
    
    ticket_text = st.text_area("Ticket Description", value=default_text, height=120, label_visibility="collapsed", placeholder="Paste ticket details or field notes here...")
    
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 2. Execute Neural Triage")
    
    if st.button("Analyze & Dispatch", use_container_width=True):
        if not api_key:
            st.error("API Key not found or invalid. Please check the .env file.")
        elif not ticket_text.strip():
            st.warning("Please provide a ticket description to analyze.")
        else:
            with st.spinner("Processing semantics..."):
                try:
                    model = genai.GenerativeModel(st.session_state.dynamic_model)
                    prompt = f"""
                    You are an expert HVAC service triage assistant. Classify the following service ticket.
                    Return the output STRICTLY as a JSON object. Do not include any other text.
                    The JSON object must have these exact keys:
                    - "fault_category" (string)
                    - "priority" (string, choose from: 'Critical', 'High', 'Medium', 'Low')
                    - "assigned_team" (string)
                    - "estimated_resolution_time" (string)
                    - "escalation_required" (boolean)
                    - "reason" (string, brief 1-sentence explanation)
        
                    Ticket Text:
                    {ticket_text}
                    """
                    response = model.generate_content(prompt)
                    
                    out_text = response.text.strip()
                    if out_text.startswith("```json"): out_text = out_text[7:]
                    elif out_text.startswith("```"): out_text = out_text[3:]
                    if out_text.endswith("```"): out_text = out_text[:-3]
                        
                    data = json.loads(out_text.strip())
                    
                    record = {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "ticket_text": ticket_text,
                        "result": data
                    }
                    st.session_state.history.insert(0, record)
                    
                    st.markdown("<br><p style='color: #059669; font-weight: 500;'>✓ System curated successfully using model: {}</p>".format(st.session_state.dynamic_model), unsafe_allow_html=True)
                    
                    # Display result beautifully
                    prio = data.get("priority", "Medium").title()
                    prio_class = f"priority-{prio.lower()}"
                    
                    st.markdown(f"""
                    <div class="metric-container {prio_class}">
                        <div class="metric-label">Assigned Priority</div>
                        <div class="metric-value">{prio}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown(f"""
                        <div class="metric-container">
                            <div class="metric-label">Fault Category</div>
                            <div class="metric-value">{data.get('fault_category', 'N/A').title()}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with c2:
                        st.markdown(f"""
                        <div class="metric-container">
                            <div class="metric-label">Assigned Team</div>
                            <div class="metric-value">{data.get('assigned_team', 'N/A')}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    st.markdown(f"**Resolution Time:** {data.get('estimated_resolution_time', 'N/A')}")
                    st.markdown(f"**Escalation:** {'Yes' if data.get('escalation_required', False) else 'No'}")
                    st.caption(f"**Reasoning:** {data.get('reason', 'N/A')}")
                    
                except Exception as e:
                    st.error(f"Execution Error: {e}")
                    st.info(f"Attempted to use model: {st.session_state.dynamic_model}. Check if your API key has quota or access to this model.")

with tab_history:
    st.markdown("##### Session Logs")
    if not st.session_state.history:
        st.info("No triage history yet. Analyze a ticket to see it here.")
    else:
        # Convert history to DataFrame for analytics and export
        flat_history = []
        for item in st.session_state.history:
            flat_item = {
                "Timestamp": item["timestamp"],
                "Original Ticket": item["ticket_text"],
                "Priority": item["result"].get("priority", "N/A"),
                "Fault Category": item["result"].get("fault_category", "N/A"),
                "Assigned Team": item["result"].get("assigned_team", "N/A"),
                "Est. Resolution": item["result"].get("estimated_resolution_time", "N/A"),
                "Escalated": "Yes" if item["result"].get("escalation_required", False) else "No",
                "AI Reasoning": item["result"].get("reason", "N/A")
            }
            flat_history.append(flat_item)
            
        df = pd.DataFrame(flat_history)
        
        # Download Button Row
        dl_col1, dl_col2 = st.columns([1, 1])
        with dl_col1:
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="Download CSV Report",
                data=csv,
                file_name="ticket_triage_history.csv",
                mime="text/csv",
                help="Export the current session's triage history to a CSV file"
            )
        with dl_col2:
            st.metric("Total Tickets Processed", len(df))
            
        # Display past tickets in expanders
        st.markdown("<br>", unsafe_allow_html=True)
        for idx, item in enumerate(st.session_state.history):
            res = item["result"]
            prio = res.get("priority", "Medium")
            with st.expander(f"🕒 {item['timestamp']}  |  {prio} Priority  |  {res.get('assigned_team', 'Unknown')}"):
                st.markdown("**Original Report:**")
                st.caption(item["ticket_text"])
                st.markdown("---")
                st.markdown("**Automated Dispatch Output:**")
                st.json(res)
