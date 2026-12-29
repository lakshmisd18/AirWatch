import streamlit as st

def apply_theme():
    st.markdown("""
    <style>
    :root {
        --bg: #07111f;
        --panel: #102238;
        --teal: #22c7b8;
        --text: #edf5fb;
    }
    html, body, .stApp, [data-testid="stAppViewContainer"] {
        background: var(--bg) !important;
        color: var(--text) !important;
    }
    [data-testid="stHeader"] {
        background: rgba(7,17,31,.9) !important;
    }
    .block-container {
        max-width: 1440px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }
    [data-testid="stSidebar"] {
        background: #0c1b2b !important;
    }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg,#142b43,#0d1c2d);
        border: 1px solid #29445b;
        border-radius: 16px;
        padding: 18px;
    }
    [data-testid="stMetricLabel"] { color: #a9bfd2 !important; }
    [data-testid="stMetricValue"] { color: #ffffff !important; }
    h1, h2, h3, h4, p, label {
        color: var(--text);
    }
    .stButton > button,
    [data-testid="stDownloadButton"] button {
        background: var(--teal) !important;
        color: #06151b !important;
        border: 0 !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
    }
    input, textarea, [data-baseweb="select"] > div {
        background: #102238 !important;
        color: white !important;
    }
    [data-testid="stPlotlyChart"] {
        background: #0e1c2d;
        border: 1px solid #29445b;
        border-radius: 15px;
        padding: 8px;
    }
    hr { border-color: #29445b !important; }
    @media(max-width:700px) {
        .block-container { padding: 1rem; }
    }
    </style>
    """, unsafe_allow_html=True)
