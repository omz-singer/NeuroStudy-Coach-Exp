"""
NeuroStudy Coach – Streamlit entry point.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st
from src.config import APP_NAME
from src.db import init_db
from src.ui.components import render_placeholder_section
from src.ui.assignments import render_assignments_page

# Initialise DB on startup
init_db()

# Page config
st.set_page_config(page_title=APP_NAME, page_icon="📚", layout="wide")

# Sidebar navigation
SECTION_OPTIONS = [
    "Assignments",
    "Study Schedule",
    "Learning Materials",
    "Progress Dashboard",
]

st.sidebar.title(APP_NAME)
st.sidebar.markdown("Adaptive study planning and learning support for neurodivergent students.")
selected = st.sidebar.radio("Section", SECTION_OPTIONS, label_visibility="collapsed")

# Route to pages
if selected == "Assignments":
    render_assignments_page()
elif selected == "Study Schedule":
    render_placeholder_section("Study Schedule", "Scaffold placeholder. Day-by-day study plan will appear here.")
elif selected == "Learning Materials":
    render_placeholder_section("Learning Materials", "Coming soon. Upload and search course materials here.")
elif selected == "Progress Dashboard":
    render_placeholder_section("Progress Dashboard", "Scaffold placeholder. Completed time, remaining workload, and deadlines will appear here.")
