import streamlit as st
import requests
import json
import pandas as pd
import base64
from pathlib import Path
import time
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
BACKEND_PORT = os.getenv("BACKEND_PORT", "8000")
API_URL = f"http://{BACKEND_HOST}:{BACKEND_PORT}"

# Page Config
st.set_page_config(
    page_title="Smart PDF Analyzer",
    page_icon="📄",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
    }
    .success-text { color: #28a745; font-weight: bold; }
    .error-text { color: #dc3545; font-weight: bold; }
    
    [data-testid="stSidebar"] {
        background-color: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

# Session State Initialization
if "file_id" not in st.session_state:
    st.session_state.file_id = None
if "filename" not in st.session_state:
    st.session_state.filename = None
if "analysis_results" not in st.session_state:
    st.session_state.analysis_results = None

def check_backend_health():
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

# Sidebar
with st.sidebar:
    st.header("Settings & Status")
    
    # Health Check
    is_healthy = check_backend_health()
    if is_healthy:
        st.markdown('Backend Status: <span class="success-text">🟢 Connected</span>', unsafe_allow_html=True)
    else:
        st.markdown('Backend Status: <span class="error-text">🔴 Disconnected</span>', unsafe_allow_html=True)
        st.warning("Please start the FastAPI backend server first.")
        
    st.divider()
    
    uploaded_file = st.file_uploader("Upload PDF Document", type=["pdf"])

# Main Content
st.markdown("<h1 class='main-header'>📄 Smart PDF Analyzer</h1>", unsafe_allow_html=True)
st.markdown("<h4 class='main-header'>AI-powered document analysis using local LLMs</h4>", unsafe_allow_html=True)

if not uploaded_file and not st.session_state.file_id:
    st.info("💡 Please upload a PDF file from the sidebar to begin analysis.")
else:
    # Action Buttons
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("Upload & Parse", type="primary", use_container_width=True, disabled=not uploaded_file):
            if not is_healthy:
                st.error("Backend is not connected.")
            else:
                with st.spinner("Uploading and parsing PDF..."):
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
                    try:
                        res = requests.post(f"{API_URL}/api/upload", files=files)
                        res.raise_for_status()
                        data = res.json()
                        st.session_state.file_id = data["file_id"]
                        st.session_state.filename = data["filename"]
                        st.session_state.analysis_results = None # Reset previous results
                        st.success(f"File uploaded successfully! ID: {data['file_id']}")
                        st.metric("Pages", data["page_count"])
                        st.metric("Size (KB)", data["file_size_kb"])
                    except Exception as e:
                        st.error(f"Upload failed: {str(e)}")
                        
    with col2:
        can_analyze = st.session_state.file_id is not None
        if st.button("Run Full Analysis", use_container_width=True, disabled=not can_analyze):
            if not is_healthy:
                st.error("Backend is not connected.")
            else:
                progress_bar = st.progress(0, text="Initializing analysis...")
                with st.spinner("Analyzing text, tables, and images (This can take a few minutes)..."):
                    progress_bar.progress(20, text="Sending request to LLMs...")
                    try:
                        # 900 second timeout for LLM inference on consumer GPUs
                        res = requests.post(f"{API_URL}/api/analyze/{st.session_state.file_id}", timeout=900) 
                        res.raise_for_status()
                        progress_bar.progress(100, text="Analysis complete!")
                        st.session_state.analysis_results = res.json()
                        time.sleep(1) # Let user see 100%
                        progress_bar.empty()
                    except requests.exceptions.Timeout:
                        progress_bar.empty()
                        st.error("Request timed out after 15 minutes. The model might be too slow for this document.")
                    except requests.exceptions.RequestException as e:
                        progress_bar.empty()
                        error_msg = str(e)
                        if getattr(e, 'response', None) is not None:
                            try:
                                error_msg = e.response.json().get("detail", str(e))
                            except: pass
                        st.error(f"Analysis failed: {error_msg}")
                        
    # Display Results
    if st.session_state.analysis_results:
        results = st.session_state.analysis_results
        st.success(f"✅ Analysis completed in {results['processing_time_seconds']} seconds")
        
        tab1, tab2, tab3, tab4 = st.tabs(["📝 Text Summary", "📊 Tables", "🖼️ Images/Charts", "📋 Full Report"])
        
        with tab1:
            text_data = results["text_analysis"]
            col_a, col_b = st.columns(2)
            
            st.markdown(f"**Document Type:** {text_data.get('document_type', 'Unknown')}")
            
            st.subheader("Summary")
            st.write(text_data.get("summary", ""))
            
            st.subheader("Key Findings")
            for finding in text_data.get("key_findings", []):
                st.markdown(f"- {finding}")
                
            with st.expander("Raw API Response"):
                st.text(text_data.get("raw_response", ""))
                
        with tab2:
            tables = results.get("tables", [])
            if not tables:
                st.info("No tables detected in the document.")
            else:
                for t in tables:
                    with st.expander(f"Table on Page {t['page_number']} (Index {t['table_index']})"):
                        st.markdown("**AI Interpretation:**")
                        st.markdown(t.get("analysis", ""))
                        
                        st.markdown("**Data Preview:**")
                        df = pd.DataFrame(t.get("rows", []))
                        st.dataframe(df, use_container_width=True)
                        
                        if t.get("statistics"):
                            st.markdown("**Column Statistics:**")
                            st.json(t["statistics"])
                            
        with tab3:
            images = results.get("images", [])
            if not images:
                st.info("No substantial images or charts detected in the document.")
            else:
                for img in images:
                    with st.expander(f"Image on Page {img['page_number']} ({img['filename']})"):
                        img_col1, img_col2 = st.columns(2)
                        with img_col1:
                            if os.path.exists(img["image_path"]):
                                st.image(img["image_path"], use_column_width=True)
                            else:
                                st.warning("Image file could not be loaded locally.")
                        with img_col2:
                            st.markdown("**AI Vision Analysis:**")
                            st.markdown(img.get("analysis", ""))
                            st.markdown("**Details:**")
                            st.write(f"- Dimensions: {img['dimensions']['width']}x{img['dimensions']['height']} px")
                            st.write(f"- Size: {img['size_kb']} KB")
                            st.write(f"- Format: {img['format']}")
                            
        with tab4:
            report_text = results.get("unified_report", "")
            st.markdown(report_text)
            st.download_button(
                label="Download Markdown Report",
                data=report_text,
                file_name=f"{st.session_state.filename}_report.md",
                mime="text/markdown"
            )
