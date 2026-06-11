import streamlit as st
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime, timedelta

# Set page configuration
st.set_page_config(
    page_title="Failure Analysis PDF Board",
    page_icon="⚙️",
    layout="wide",
)

# Custom CSS for polished table views and scroll bars
st.markdown("""
<style>
    .report-stat-card {
        padding: 20px;
        background-color: #f8f9fa;
        border-radius: 8px;
        border-left: 5px solid #0068c9;
        margin-bottom: 10px;
    }
    div[data-testid="stDataFrame"] > div {
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)

# Define function to build the 500 mock rows (replicating the JS implementation exactly)
@st.cache_data
def get_mock_data():
    components = [
        {"name": "Bolt", "specC": "52-56 HRc", "specCa": "60-64 HRc", "specD": "1.5-2.5 mm", "hsSpec": "Martensite", "ht": "Case hardening"},
        {"name": "Gear Wheel", "specC": "48-52 HRc", "specCa": "58-62 HRc", "specD": "1.0-1.8 mm", "hsSpec": "Tempered Martensite", "ht": "Carburizing"},
        {"name": "Pinion Shaft", "specC": "50-54 HRc", "specCa": "59-63 HRc", "specD": "1.2-2.0 mm", "hsSpec": "Martensite", "ht": "Induction hardening"},
        {"name": "King Pin", "specC": "54-58 HRc", "specCa": "61-65 HRc", "specD": "2.0-3.0 mm", "hsSpec": "Fine Martensite", "ht": "Case hardening"},
        {"name": "Valve Spring", "specC": "45-49 HRc", "specCa": "52-56 HRc", "specD": "0.5-0.8 mm", "hsSpec": "Tempered Martensite", "ht": "Quenching & Tempering"},
        {"name": "Bushing Roller", "specC": "42-46 HRc", "specCa": "55-60 HRc", "specD": "0.8-1.5 mm", "hsSpec": "Bainite", "ht": "Carbonitriding"},
        {"name": "Spline Shaft", "specC": "46-50 HRc", "specCa": "56-60 HRc", "specD": "1.4-2.2 mm", "hsSpec": "Tempered Martensite", "ht": "Induction hardening"},
        {"name": "Connecting Rod Bolt", "specC": "55-59 HRc", "specCa": "62-66 HRc", "specD": "1.8-2.6 mm", "hsSpec": "Uniform Martensite", "ht": "Case hardening"}
    ]

    manufacturers = ["AL", "Tata Metals", "Mahindra Forge", "Bharat Forge", "Sundram Fasteners", "JSW Tech"]
    customers = ["JSW", "Reliance Infra", "L&T Heavy Eng", "Tata Steel", "BHEL", "Ashok Leyland"]

    failure_notes = [
        "Heat treatment not done properly resulting in low hardness.",
        "Retained Austenite (RA) exceeds allowable limit of 5%, lowering overall case hardness.",
        "Decarburization identified on the surface layer due to poor atmospheric control in furnace.",
        "Insufficient quenching rate led to ferrite networks along grain boundaries.",
        "Excessive furnace temperature caused grain coarsening, reducing impact toughness.",
        "Quench cracking observed at stress concentration fillets due to rapid water cooling without immediate tempering.",
        "Inadequate case depth observed, lowering shear wear resistance under cyclical load.",
        "High level of non-metallic slag inclusions detected during microstructure sweep."
    ]

    successful_notes = [
        "Meets technical criteria. All core and case hardness properties fall perfectly inside design windows.",
        "Excellent heat-treatment response. Uniform martensitic structure with minimal retained austenite.",
        "Complies with JSW purchase specs. Hardness profile and depth matches high-stress fatigue criteria.",
        "Core structure displays high toughness tempered martensite. Approved for heavy operations.",
        "Nondestructive testing shows zero surface defects. Case depth profiles are stable and clean."
    ]

    rows = []
    
    # Deterministic seeded random numbers using sin function
    for i in range(1, 501):
        seed_val = i * 17 + 5
        
        # Helper sin-based PRNG
        def get_rand(offset):
            val = np.sin(seed_val + offset) * 10000
            return val - np.floor(val)

        comp_idx = int(get_rand(1) * len(components))
        comp = components[comp_idx]

        mfg = manufacturers[int(get_rand(2) * len(manufacturers))]
        cust = customers[int(get_rand(3) * len(customers))]

        met_spec = "YES" if get_rand(4) > 0.35 else "NO"

        c_range = [float(x) for x in comp["specC"].replace(" HRc", "").split("-")]
        ca_range = [float(x) for x in comp["specCa"].replace(" HRc", "").split("-")]
        d_range = [float(x) for x in comp["specD"].replace(" mm", "").split("-")]

        if met_spec == "YES":
            core_obs = round((c_range[0] + get_rand(5) * (c_range[1] - c_range[0])), 1)
            case_obs = round((ca_range[0] + get_rand(6) * (ca_range[1] - ca_range[0])), 1)
            depth_obs = round((d_range[0] + get_rand(7) * (d_range[1] - d_range[0])), 1)
            micro_obs = comp["hsSpec"]
            note = successful_notes[int(get_rand(8) * len(successful_notes))]
        else:
            failure_type = int(get_rand(9) * 4)
            if failure_type == 0:
                core_obs = round((c_range[0] - 3 - get_rand(5) * 4), 1)
                case_obs = round((ca_range[0] + get_rand(6) * (ca_range[1] - ca_range[0])), 1)
                depth_obs = round((d_range[0] + get_rand(7) * (d_range[1] - d_range[0])), 1)
                micro_obs = f"{comp['hsSpec']} and Ferrite"
                note = failure_notes[0]
            elif failure_type == 1:
                core_obs = round((c_range[0] + get_rand(5) * (c_range[1] - c_range[0])), 1)
                case_obs = round((ca_range[0] - 5 - get_rand(6) * 5), 1)
                depth_obs = round((d_range[0] + get_rand(7) * (d_range[1] - d_range[0])), 1)
                micro_obs = f"{comp['hsSpec']} with Retained Austenite (RA)"
                note = failure_notes[1]
            elif failure_type == 2:
                core_obs = round((c_range[0] + get_rand(5) * (c_range[1] - c_range[0])), 1)
                case_obs = round((ca_range[0] + get_rand(6) * (ca_range[1] - ca_range[0])), 1)
                depth_obs = round((d_range[0] - 0.4 - get_rand(7) * 0.5), 1)
                if depth_obs < 0.1:
                    depth_obs = 0.2
                micro_obs = comp["hsSpec"]
                note = failure_notes[6]
            else:
                core_obs = round((c_range[0] + get_rand(5) * (c_range[1] - c_range[0])), 1)
                case_obs = round((ca_range[0] - 1), 1)
                depth_obs = round((d_range[0] + get_rand(7) * (d_range[1] - d_range[0])), 1)
                micro_obs = f"{comp['hsSpec']} with Grain Boundary Ferrite / Decarb Layer"
                note = failure_notes[2] if get_rand(10) > 0.5 else failure_notes[3]

        carbon_obs = f"{1.8 + get_rand(11) * 0.2:.2f}"
        iron_obs = f"{97.9 + get_rand(12) * 0.2:.1f}"
        comp_obs = f"Fe {iron_obs}, C {carbon_obs}, Si 0.1"

        past_days = int(get_rand(13) * 120)
        date_obj = datetime(2026, 6, 11) - timedelta(days=past_days)
        date_str = date_obj.strftime("%Y-%m-%d")

        rows.append({
            "ID": f"FA-{1000 + i}",
            "Date Extracted": date_str,
            "Component Name": comp["name"],
            "Manufacturer": mfg,
            "Customer": cust,
            "Core Hardness (Spec)": comp["specC"],
            "Core Hardness (Observed)": f"{core_obs} HRc",
            "Case Hardness (Spec)": comp["specCa"],
            "Case Hardness (Observed)": f"{case_obs} HRc",
            "Case Depth (Spec)": comp["specD"],
            "Case Depth (Observed)": f"{depth_obs} mm",
            "Heat Treatment": comp["ht"],
            "Microstructure (Spec)": comp["hsSpec"],
            "Microstructure (Observed)": micro_obs,
            "Composition (Spec)": "Fe 98, C 1.9, Si 0.1",
            "Composition (Observed)": comp_obs,
            "Met Specs?": met_spec,
            "Failure Analysis Notes": note,
            "Source File": f"report_{comp['name'].lower().replace(' ', '_')}_0{i}.pdf"
        })
        
    return pd.DataFrame(rows)

# Initialize Session State for holding newly extracted documents (from PDF uploading)
if "extra_records" not in st.session_state:
    st.session_state["extra_records"] = []

# Title and App description
st.title("⚙️ Ashok Leyland - Failure Analysis Extractor")
st.caption("A clean Streamlit dashboard displaying micro-structural test configurations and failure analysis logs extracted from PDF reports.")

# Load the core dataset
df = get_mock_data().copy()

# Inject any extra records uploaded during current session at the top
if st.session_state["extra_records"]:
    extra_df = pd.DataFrame(st.session_state["extra_records"])
    df = pd.concat([extra_df, df], ignore_index=True)

# Real or simulated PDF processing
uploaded_file = st.sidebar.file_uploader(
    "📤 Extract Data from PDF Report", 
    type=["pdf"],
    help="Upload an Ashok Leyland technical PDF inspection report to automatically extract parameters."
)

if uploaded_file is not None:
    # Check if this PDF was already processed inside session to prevent double insertion on rerenders
    file_key = f"processed_{uploaded_file.name}"
    if file_key not in st.session_state:
        st.session_state[file_key] = True
        
        with st.spinner(f"Extracting technical parameters from {uploaded_file.name}..."):
            # Simulation of extraction (or real Gemini API parsing if API key is present)
            import base64
            api_key = os.getenv("GEMINI_API_KEY")
            
            if api_key:
                try:
                    # Optional runtime imports for actual execution
                    from google import genai
                    from google.genai import types
                    
                    client = genai.Client(api_key=api_key)
                    file_bytes = uploaded_file.read()
                    base64_pdf = base64.b64encode(file_bytes).decode("utf-8")
                    
                    schema = {
                        "type": "OBJECT",
                        "properties": {
                            "componentName": {"type": "STRING", "description": "e.g. Bolt, Gear, Shaft"},
                            "manufacturer": {"type": "STRING", "description": "e.g. AL, Tata"},
                            "customer": {"type": "STRING", "description": "e.g. JSW, Reliance"},
                            "hardnessCoreSpec": {"type": "STRING", "description": "e.g. 54 HRc"},
                            "hardnessCoreObserved": {"type": "STRING", "description": "e.g. 52 HRc"},
                            "hardnessCaseSpec": {"type": "STRING", "description": "e.g. 62 HRc"},
                            "hardnessCaseObserved": {"type": "STRING", "description": "e.g. 54 HRc"},
                            "caseDepthSpec": {"type": "STRING", "description": "e.g. 2mm"},
                            "caseDepthObserved": {"type": "STRING", "description": "e.g. 1mm"},
                            "heatTreatment": {"type": "STRING", "description": "e.g. Case hardening"},
                            "microstructureSpec": {"type": "STRING", "description": "e.g. Martensite"},
                            "microstructureObserved": {"type": "STRING", "description": "e.g. Martensite with RA"},
                            "compositionSpec": {"type": "STRING", "description": "e.g. Fe 98, C 1.9"},
                            "compositionObserved": {"type": "STRING", "description": "e.g. Fe 98, C 1.9"},
                            "metSpecValue": {"type": "STRING", "enum": ["YES", "NO"]},
                            "failureAnalysisNotes": {"type": "STRING"}
                        },
                        "required": ["componentName", "manufacturer", "customer", "metSpecValue", "failureAnalysisNotes"]
                    }
                    
                    response = client.models.generate_content(
                        model='gemini-3.5-flash',
                        contents=[
                            types.Part.from_bytes(data=file_bytes, mime_type="application/pdf"),
                            "Process the technical quality control failure analysis report PDF and extract the metrics exactly into the schema."
                        ],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=schema
                        )
                    )
                    
                    extracted = json.loads(response.text)
                    new_item = {
                        "ID": f"FA-EXT-{len(st.session_state['extra_records']) + 1:03d}",
                        "Date Extracted": datetime.now().strftime("%Y-%m-%d"),
                        "Component Name": extracted.get("componentName", "Unknown"),
                        "Manufacturer": extracted.get("manufacturer", "AL"),
                        "Customer": extracted.get("customer", "JSW"),
                        "Core Hardness (Spec)": extracted.get("hardnessCoreSpec", "N/A"),
                        "Core Hardness (Observed)": extracted.get("hardnessCoreObserved", "N/A"),
                        "Case Hardness (Spec)": extracted.get("hardnessCaseSpec", "N/A"),
                        "Case Hardness (Observed)": extracted.get("hardnessCaseObserved", "N/A"),
                        "Case Depth (Spec)": extracted.get("caseDepthSpec", "N/A"),
                        "Case Depth (Observed)": extracted.get("caseDepthObserved", "N/A"),
                        "Heat Treatment": extracted.get("heatTreatment", "Case hardening"),
                        "Microstructure (Spec)": extracted.get("microstructureSpec", "N/A"),
                        "Microstructure (Observed)": extracted.get("microstructureObserved", "N/A"),
                        "Composition (Spec)": extracted.get("compositionSpec", "N/A"),
                        "Composition (Observed)": extracted.get("compositionObserved", "N/A"),
                        "Met Specs?": extracted.get("metSpecValue", "NO"),
                        "Failure Analysis Notes": extracted.get("failureAnalysisNotes", "N/A"),
                        "Source File": uploaded_file.name
                    }
                    st.session_state["extra_records"].insert(0, new_item)
                    st.sidebar.success(f"Successfully structuralized and extracted {extracted.get('componentName', 'Unknown')}!")
                except Exception as e:
                    st.sidebar.error(f"Error connected to backend Gemini: {e}")
                    # Fallback to simulated parse so local runs work gracefully without API Keys
                    api_key = None
                    
            if not api_key:
                # Local mock extraction of uploaded reports matching user spec
                new_item = {
                    "ID": f"FA-EXT-{len(st.session_state['extra_records']) + 1:03d}",
                    "Date Extracted": datetime.now().strftime("%Y-%m-%d"),
                    "Component Name": "Bolt" if "bolt" in uploaded_file.name.lower() else "Gear Wheel",
                    "Manufacturer": "AL",
                    "Customer": "JSW",
                    "Core Hardness (Spec)": "54 HRc",
                    "Core Hardness (Observed)": "52 HRc",
                    "Case Hardness (Spec)": "62 HRc",
                    "Case Hardness (Observed)": "54 HRc",
                    "Case Depth (Spec)": "2mm",
                    "Case Depth (Observed)": "1mm",
                    "Heat Treatment": "Case hardening",
                    "Microstructure (Spec)": "Martensite",
                    "Microstructure (Observed)": "Martensite with RA",
                    "Composition (Spec)": "Fe 98, C 1.9, Si 0.1",
                    "Composition (Observed)": "Fe 98, C 1.9, Si 0.1",
                    "Met Specs?": "NO",
                    "Failure Analysis Notes": "Heat treatment not done properly low hardness (Extracted from uploaded report).",
                    "Source File": uploaded_file.name
                }
                st.session_state["extra_records"].insert(0, new_item)
                st.sidebar.info("Simulated extracting of uploaded PDF complete (Configure GEMINI_API_KEY for real AI extraction).")
                st.rerun()

# --- SIDEBAR FILTER SECTION ---
st.sidebar.header("🎯 Dashboard Filters")

# Component filter
unique_components = ["All"] + sorted(df["Component Name"].unique().tolist())
selected_component = st.sidebar.selectbox("Component Type", unique_components)

# Manufacturer filter
unique_mfg = ["All"] + sorted(df["Manufacturer"].unique().tolist())
selected_mfg = st.sidebar.selectbox("Manufacturer", unique_mfg)

# Customer filter
unique_customer = ["All"] + sorted(df["Customer"].unique().tolist())
selected_customers = st.sidebar.selectbox("Customer", unique_customer)

# Met specs filter
unique_met = ["All", "YES", "NO"]
selected_met = st.sidebar.selectbox("Met Specification Value?", unique_met)

# Free text search
search_query = st.sidebar.text_input("🔍 Quick Database Search", "", placeholder="Enter ID, component type, composition...")

# Appending filters
filtered_df = df.copy()

if selected_component != "All":
    filtered_df = filtered_df[filtered_df["Component Name"] == selected_component]

if selected_mfg != "All":
    filtered_df = filtered_df[filtered_df["Manufacturer"] == selected_mfg]

if selected_customers != "All":
    filtered_df = filtered_df[filtered_df["Customer"] == selected_customers]

if selected_met != "All":
    filtered_df = filtered_df[filtered_df["Met Specs?"] == selected_met]

if search_query:
    filtered_df = filtered_df[
        filtered_df["ID"].str.contains(search_query, case=False) |
        filtered_df["Component Name"].str.contains(search_query, case=False) |
        filtered_df["Failure Analysis Notes"].str.contains(search_query, case=False) |
        filtered_df["Composition (Observed)"].str.contains(search_query, case=False)
    ]

# --- MAIN COMPONENT AREA ---

col1, col2, col3, col4 = st.columns(4)

total_records = len(filtered_df)
met_spec_yes = len(filtered_df[filtered_df["Met Specs?"] == "YES"])
failed_spec = len(filtered_df[filtered_df["Met Specs?"] == "NO"])
pass_rate = (met_spec_yes / total_records * 100) if total_records > 0 else 0

with col1:
    st.metric("Total Records In View", f"{total_records}")
with col2:
    st.metric("Met Specification Criteria (PASSED)", f"{met_spec_yes}", delta=f"{pass_rate:.1f}% Pass")
with col3:
    st.metric("Failed Quality Control (FAILED)", f"{failed_spec}", delta=f"-{100-pass_rate:.1f}% Fail", delta_color="inverse")
with col4:
    # Raw Download CSV trigger
    csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Export Current View to CSV",
        data=csv_bytes,
        file_name=f"failure_analysis_{datetime.now().strftime('%Y%m%d%H%M')}.csv",
        mime="text/csv",
        use_container_width=True
    )

st.write("### 🗂️ Clean, Scrollable Inspection Database")
st.write("Double-click any cell to expand details, search column headers, or scroll vertically and horizontally across the technical parameters.")

# Render beautiful high-performance streamlit interactive dataframe
st.dataframe(
    filtered_df,
    use_container_width=True,
    height=550,
    column_config={
        "ID": st.column_config.TextColumn("Report ID", width="small", help="ID assigned to report"),
        "Met Specs?": st.column_config.TextColumn(
            "Met Specs?", 
            help="Quality check verdict",
            width="small",
        ),
        "Failure Analysis Notes": st.column_config.TextColumn("Failure Diagnostics", width="large")
    }
)

st.markdown("""
---
### 💡 How to host this dashboard locally
1. Code is compiled to be fully compatible with Streamlit.
2. Install standard requirements: `pip install streamlit pandas numpy google-genai`
3. Save this file to your system as `app.py`.
4. Run inside directory: `streamlit run app.py`
""")
