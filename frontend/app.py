"""
Packaging Data & Digital Readiness Platform
Main Application Entry Point — Single-URL In-App Navigation Hub
All 7 operational modules render under http://localhost:8501 without page reloads or URL changes.
"""

import sys
from pathlib import Path

# Ensure project root, frontend, and backend directories are in sys.path
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent if CURRENT_DIR.name == "frontend" else CURRENT_DIR
BACKEND_DIR = PROJECT_ROOT / "backend"

for path_to_add in [str(PROJECT_ROOT), str(CURRENT_DIR), str(BACKEND_DIR)]:
    if path_to_add not in sys.path:
        sys.path.insert(0, path_to_add)

import streamlit as st
from modules.ui_theme import apply_enterprise_theme, render_sidebar_header
from views import (
    render_dashboard_view,
    render_data_import_view,
    render_packaging_records_view,
    render_data_validation_view,
    render_readiness_assessment_view,
    render_analytics_view,
    render_reports_view
)

# 1. Global Page Configuration (Executed once for entire application)
st.set_page_config(
    page_title="Packaging Data & Digital Readiness",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 1b. Initialize Session Theme & Navigation State
if "app_theme" not in st.session_state:
    st.session_state["app_theme"] = "light"

NAVIGATION_SECTIONS = [
    "Dashboard",
    "Data Import",
    "Packaging Records",
    "Data Validation",
    "Readiness Assessment",
    "Analytics",
    "Reports"
]

NAVIGATION_ICONS = {
    "Dashboard": "📊",
    "Data Import": "📥",
    "Packaging Records": "📦",
    "Data Validation": "🛡️",
    "Readiness Assessment": "📐",
    "Analytics": "📈",
    "Reports": "📑"
}

if "nav_redirect_to" in st.session_state and st.session_state["nav_redirect_to"]:
    st.session_state["app_active_section"] = st.session_state["nav_redirect_to"]
    st.session_state["nav_redirect_to"] = None

if "app_active_section" not in st.session_state:
    st.session_state["app_active_section"] = "Dashboard"

if st.session_state["app_active_section"] not in NAVIGATION_SECTIONS:
    st.session_state["app_active_section"] = "Dashboard"

active_nav_index = NAVIGATION_SECTIONS.index(st.session_state["app_active_section"])

# 2. Apply Global Enterprise CSS & High-Contrast Typography
apply_enterprise_theme(st.session_state["app_theme"], active_nav_index=active_nav_index)

# 3. Render Dark Navy Sidebar Header
render_sidebar_header()

# 4. Sidebar Navigation Control with Sliding Active Indicator
with st.sidebar.container(key="sidebar_nav_group"):
    # Keep indicator HTML static across reruns so React reuses the node and CSS transition slides smoothly
    st.markdown('<div class="sidebar-nav-indicator" aria-hidden="true"></div>', unsafe_allow_html=True)
    for sec in NAVIGATION_SECTIONS:
        icon = NAVIGATION_ICONS.get(sec, "📄")
        is_active = (st.session_state["app_active_section"] == sec)
        btn_type = "primary" if is_active else "secondary"
        if st.button(
            f"{icon}  {sec}",
            type=btn_type,
            use_container_width=True,
            key=f"sidebar_nav_{sec}"
        ):
            if not is_active:
                st.session_state["app_active_section"] = sec
                st.rerun()

# 6b. Sidebar Footer Theme Control (Light / Dark)
st.sidebar.markdown(
    "<div style='border-top: 1px solid #1E293B; margin: 0.75rem 0 0.5rem 0;'></div>",
    unsafe_allow_html=True,
)
_is_dark = (st.session_state["app_theme"] == "dark")
t_col1, t_col2 = st.sidebar.columns([2.2, 1])
with t_col1:
    st.markdown(
        f"""
        <div style="display: flex; align-items: center; gap: 8px; padding-top: 4px; font-size: 0.78rem; font-weight: 600; color: #E2E8F0;" title="Toggle theme">
            <span style="font-size: 0.9rem; line-height: 1;">{'🌙' if _is_dark else '☀️'}</span>
            <span>{'Dark Mode' if _is_dark else 'Light Mode'}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
with t_col2:
    _dark_selected = st.toggle(
        "Theme",
        value=_is_dark,
        key="sidebar_theme_toggle",
        label_visibility="collapsed",
    )
if _dark_selected != _is_dark:
    st.session_state["app_theme"] = "dark" if _dark_selected else "light"
    st.rerun()

selected_section = st.session_state["app_active_section"]
section_slug = selected_section.lower().replace(" ", "_")

# 7. Render Active Module View In-Place inside a section-keyed container
# (Fresh React key per section triggers CSS @keyframes pageFadeIn on each switch)
with st.container(key=f"section_view_{section_slug}"):
    if selected_section == "Dashboard":
        render_dashboard_view()
    elif selected_section == "Data Import":
        render_data_import_view()
    elif selected_section == "Packaging Records":
        render_packaging_records_view()
    elif selected_section == "Data Validation":
        render_data_validation_view()
    elif selected_section == "Readiness Assessment":
        render_readiness_assessment_view()
    elif selected_section == "Analytics":
        render_analytics_view()
    elif selected_section == "Reports":
        render_reports_view()
