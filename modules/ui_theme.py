"""
UI Theme and Enterprise Styling Module for Packaging Data & Digital Readiness.
Provides consistent global CSS injection, CSS variable palette, high-contrast typography,
enterprise headers, KPI card components, and accessible status styling conforming to
industrial SaaS standards.
"""

import html
import math
from typing import Optional
import streamlit as st


def get_current_theme() -> str:
    """Returns the active UI theme ('light' or 'dark') from session_state, defaulting to 'light'."""
    theme = st.session_state.get("app_theme", "light")
    return "dark" if str(theme).lower() == "dark" else "light"


def apply_enterprise_theme(theme: str = None, active_nav_index: int = 0):
    """
    Injects global enterprise CSS ensuring strict WCAG AA contrast (>4.5:1),
    standardized CSS variables for Light and Dark themes, dark navy sidebar (#0F172A),
    raised cards, and consistent semantic colors without altering any sizing or layout.
    """
    active_theme = theme if theme in ("light", "dark") else get_current_theme()
    is_dark = (active_theme == "dark")
    nav_step_px = 38  # 32px nav button height + 6px nav group gap
    indicator_offset_px = max(0, int(active_nav_index)) * nav_step_px

    if is_dark:
        theme_vars = """
            /* Layered Dark Elevation System: Page (#0D1420) < Card (#161F2E) < Nested (#1C2738) */
            --app-bg: #0D1420;
            --header-bg: #111927;
            --card-bg: #161F2E;
            --nested-bg: #1C2738;
            --input-bg: #1C2738;
            --secondary-btn-bg: #1C2738;
            --card-bg-subtle: #1C2738;
            --table-header-bg: #1C2738;
            --table-stripe-bg: #192334;
            --table-hover-bg: #222F43;
            --ppwr-header-bg: #182C32;
            --ppwr-banner-border: #1F5B4F;
            --ring-track: #2A3648;
            --card-border: #2A3648;
            --card-border-subtle: #222D3D;
            --uploader-border: #38475E;
            --card-shadow: 0 2px 8px rgba(0, 0, 0, 0.4);
            --card-shadow-hover: 0 4px 12px rgba(0, 0, 0, 0.5);

            /* Sidebar Colors (Always Dark Navy) */
            --sidebar-bg: #0F172A;
            --sidebar-border: #1E293B;
            --sidebar-text: #E2E8F0;
            --sidebar-text-muted: #8B98A8;
            --sidebar-hover: #1E293B;

            /* Primary Accent (Teal) */
            --primary: #20C997;
            --primary-hover: #1BB386;
            --primary-active: #158F6B;
            --primary-subtle: rgba(32, 201, 151, 0.16);
            --secondary-accent: #55D6BE;

            /* Semantic / Status Colors */
            --color-success: #167653;
            --color-success-bg: #142E22;
            --color-success-text: #4ADE80;

            --color-warning: #F0B44C;
            --color-warning-bg: #2E2410;
            --color-warning-text: #F0B44C;

            --color-error: #D95757;
            --color-error-bg: #2E1416;
            --color-error-text: #F87171;

            --color-info: #20C997;
            --color-info-bg: #1A2638;
            --color-info-text: #93C5FD;

            /* Banner & Code Surfaces */
            --warning-banner-bg: #2E2410;
            --warning-banner-border: #694D18;
            --warning-banner-text: #F0B44C;
            --success-banner-bg: #142E22;
            --success-banner-border: #1E563B;
            --success-banner-text: #4ADE80;
            --code-bg: #1C2738;
            --code-text: #55D6BE;

            /* High-Contrast Typography */
            --text-heading: #E8EDF2;
            --text-body: #E8EDF2;
            --text-muted: #8B98A8;

            /* Frosted-Glass Hero Card Tokens (Opaque 96%, Soft Top Sheen & Grain) */
            --frosted-hero-bg: rgba(22, 31, 46, 0.96);
            --frosted-hero-sheen: linear-gradient(180deg, rgba(255, 255, 255, 0.05) 0%, rgba(255, 255, 255, 0.015) 42%, rgba(255, 255, 255, 0) 75%);
            --frosted-hero-inset: inset 0 1px 0 rgba(255, 255, 255, 0.08);
            --frosted-hero-grain-opacity: 0.04;
        """
    else:
        theme_vars = """
            /* Page & Card Canvas (Light Mode - Default Unchanged) */
            --app-bg: #FAF8F5;
            --header-bg: #FFFFFF;
            --card-bg: #FFFFFF;
            --nested-bg: #FFFFFF;
            --input-bg: #FFFFFF;
            --secondary-btn-bg: #FFFFFF;
            --card-bg-subtle: #F0EDE8;
            --table-header-bg: #FAF8F5;
            --table-stripe-bg: transparent;
            --table-hover-bg: #FDFCFB;
            --ppwr-header-bg: #F0FDF9;
            --ppwr-banner-border: #A3E9D9;
            --ring-track: #E1E8E5;
            --card-border: #E1E8E5;
            --card-border-subtle: #EDF2F0;
            --uploader-border: #cbd5e1;
            --card-shadow: 0 1px 3px 0 rgba(24, 36, 51, 0.05), 0 1px 2px -1px rgba(24, 36, 51, 0.03);
            --card-shadow-hover: 0 4px 6px -1px rgba(24, 36, 51, 0.08), 0 2px 4px -2px rgba(24, 36, 51, 0.04);

            /* Sidebar Colors */
            --sidebar-bg: #0F172A;
            --sidebar-border: #1E293B;
            --sidebar-text: #E2E8F0;
            --sidebar-text-muted: #6B7785;
            --sidebar-hover: #1E293B;

            /* Primary Accent (Teal) */
            --primary: #20C997;
            --primary-hover: #1BB386;
            --primary-active: #158F6B;
            --primary-subtle: #E6FBF5;
            --secondary-accent: #55D6BE;

            /* Semantic / Status Colors */
            --color-success: #167653;
            --color-success-bg: #E2F4EC;
            --color-success-text: #167653;

            --color-warning: #F0B44C;
            --color-warning-bg: #FEF5E7;
            --color-warning-text: #A06A14;

            --color-error: #D95757;
            --color-error-bg: #FCE8E8;
            --color-error-text: #9E2E2E;

            --color-info: #20C997;
            --color-info-bg: #E0F7F3;
            --color-info-text: #0C6B58;

            /* Banner & Code Surfaces */
            --warning-banner-bg: #fffbeb;
            --warning-banner-border: #fde68a;
            --warning-banner-text: #78350f;
            --success-banner-bg: #f0fdf4;
            --success-banner-border: #86efac;
            --success-banner-text: #14532d;
            --code-bg: #F1F5F9;
            --code-text: #0F172A;

            /* High-Contrast Typography */
            --text-heading: #182433;
            --text-body: #182433;
            --text-muted: #6B7785;

            /* Frosted-Glass Hero Card Tokens (Opaque 97%, Soft Top Sheen & Grain) */
            --frosted-hero-bg: rgba(255, 255, 255, 0.97);
            --frosted-hero-sheen: linear-gradient(180deg, rgba(255, 255, 255, 0.95) 0%, rgba(247, 250, 249, 0.55) 48%, rgba(238, 244, 242, 0.38) 100%);
            --frosted-hero-inset: inset 0 1px 0 rgba(255, 255, 255, 0.95);
            --frosted-hero-grain-opacity: 0.032;
        """

    dark_overrides = ""
    if is_dark:
        dark_overrides = """
        /* Dark Mode Native Streamlit Component Overrides */
        [data-testid="stAppViewContainer"],
        section.main,
        [data-testid="stMain"] {
            background-color: var(--app-bg) !important;
            color: var(--text-body) !important;
        }

        header[data-testid="stHeader"],
        header[data-testid="stHeader"] * {
            color: var(--text-heading) !important;
        }

        /* Native st.dataframe canvas & container dark adaptation */
        div[data-testid="stDataFrame"] {
            background-color: var(--card-bg) !important;
            border: 1px solid var(--card-border) !important;
            box-shadow: var(--card-shadow) !important;
        }
        div[data-testid="stDataFrame"] canvas {
            filter: invert(0.90) hue-rotate(180deg) brightness(0.95) contrast(0.96) !important;
        }

        /* Native st.table dark styling */
        [data-testid="stTable"] table,
        [data-testid="stTable"] tbody,
        [data-testid="stTable"] tr {
            background-color: var(--card-bg) !important;
            color: var(--text-body) !important;
            border-color: var(--card-border) !important;
        }
        [data-testid="stTable"] tbody tr:nth-child(even),
        [data-testid="stTable"] tbody tr:nth-child(even) td {
            background-color: var(--table-stripe-bg) !important;
        }
        [data-testid="stTable"] th,
        [data-testid="stTable"] thead tr th {
            background-color: var(--table-header-bg) !important;
            color: var(--text-heading) !important;
            border-bottom: 1px solid var(--card-border) !important;
        }
        [data-testid="stTable"] td {
            background-color: var(--card-bg) !important;
            color: var(--text-body) !important;
            border-bottom: 1px solid var(--card-border) !important;
        }

        /* HTML Table alternating rows & hover on Dark Mode */
        .val-table-container tbody tr:nth-child(even) td,
        .rules-table-container tbody tr:nth-child(even) td,
        .rep-table-container tbody tr:nth-child(even) td,
        .ppwr-table-container tbody tr:nth-child(even) td {
            background-color: var(--table-stripe-bg) !important;
        }

        /* Text Input, Selectbox & MultiSelect (Streamlit 1.67 + BaseWeb) */
        [data-testid="stSelectbox"] > div > div,
        [data-testid="stSelectbox"] div:has(> input),
        [data-testid="stSelectbox"] div:has(> [aria-label="Open"]),
        [data-testid="stMultiSelect"] > div > div,
        [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]),
        [data-testid="stMultiSelect"] [data-testid="stMultiSelectTagsContainer"],
        [data-testid="stTextInputRootElement"],
        [data-testid="stTextArea"] > div,
        [data-testid="stNumberInput"] > div,
        div[data-baseweb="input"] > div,
        div[data-baseweb="select"] > div {
            background-color: var(--input-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 6px !important;
            color: var(--text-heading) !important;
        }
        [data-testid="stMultiSelect"] [data-testid="stMultiSelectTagsContainer"] {
            border: none !important;
        }
        [data-testid="stSelectbox"] > div *,
        [data-testid="stMultiSelect"] > div *,
        [data-testid="stTextInputField"],
        [data-testid="stTextArea"] textarea,
        [data-testid="stNumberInput"] input {
            color: var(--text-heading) !important;
        }
        [data-testid="stTextInputField"],
        [data-testid="stSelectbox"] input,
        [data-testid="stMultiSelect"] input,
        [data-testid="stTextArea"] textarea {
            background-color: transparent !important;
        }
        [data-testid="stSelectboxVirtualDropdown"],
        [data-testid="stMultiSelectDropdown"],
        [data-testid="stSelectboxVirtualDropdown"] ul,
        [data-testid="stMultiSelectDropdown"] ul {
            background-color: var(--card-bg) !important;
            border: 1px solid var(--card-border) !important;
            color: var(--text-heading) !important;
        }
        [data-testid="stSelectboxVirtualDropdown"] [role="option"],
        [data-testid="stMultiSelectDropdown"] [role="option"] {
            background-color: var(--card-bg) !important;
            color: var(--text-heading) !important;
        }
        [data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover,
        [data-testid="stMultiSelectDropdown"] [role="option"]:hover,
        [data-testid="stSelectboxVirtualDropdown"] [aria-selected="true"],
        [data-testid="stMultiSelectDropdown"] [aria-selected="true"] {
            background-color: var(--primary-subtle) !important;
            color: var(--secondary-accent) !important;
        }

        /* Input placeholders, disabled inputs, and selectbox icons */
        [data-testid="stTextInputField"]::placeholder,
        div[data-baseweb="input"] input::placeholder,
        div[data-baseweb="textarea"] textarea::placeholder {
            color: var(--text-muted) !important;
            opacity: 1 !important;
        }
        [data-testid="stTextInputField"]:disabled,
        div[data-baseweb="input"] input:disabled {
            background-color: #131B28 !important;
            color: var(--text-muted) !important;
            -webkit-text-fill-color: var(--text-muted) !important;
        }
        [data-testid="stSelectbox"] svg,
        [data-testid="stMultiSelect"] svg,
        div[data-baseweb="select"] svg {
            fill: var(--text-muted) !important;
            color: var(--text-muted) !important;
        }

        /* Metric Delta neutral '0' pills & Help Tooltip icons */
        [data-testid="stMetricDelta"] {
            background-color: var(--nested-bg) !important;
            border: 1px solid var(--card-border) !important;
        }
        [data-testid="stMetricDelta"]:not(:has(svg)),
        [data-testid="stMetricDelta"]:not(:has(svg)) * {
            color: var(--text-muted) !important;
        }
        [data-testid="stMetric"] [data-testid="stTooltipIcon"],
        [data-testid="stMetric"] [data-testid="stTooltipIcon"] *,
        [data-testid="stTooltipIcon"] button,
        [data-testid="stTooltipIcon"] svg {
            color: var(--secondary-accent) !important;
            stroke: var(--secondary-accent) !important;
            opacity: 1 !important;
        }

        /* Tabs & Tab Overflow Buttons (Streamlit 1.67) */
        [data-testid="stTabs"] [role="tablist"] {
            border-bottom: 1px solid var(--card-border) !important;
        }
        [data-testid="stTab"],
        [data-testid="stTab"] * {
            color: var(--text-muted) !important;
            background-color: transparent !important;
        }
        [data-testid="stTab"]:hover,
        [data-testid="stTab"]:hover * {
            color: var(--text-heading) !important;
        }
        [data-testid="stTab"][aria-selected="true"],
        [data-testid="stTab"][aria-selected="true"] * {
            color: var(--primary) !important;
        }
        [data-testid="stTab"][aria-selected="true"] {
            border-bottom: 2px solid var(--primary) !important;
        }
        [data-testid="stTabsScrollLeft"],
        [data-testid="stTabsScrollRight"] {
            background: var(--card-bg) !important;
            background-color: var(--card-bg) !important;
            color: var(--text-heading) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 4px !important;
        }
        [data-testid="stTabsScrollLeft"] svg,
        [data-testid="stTabsScrollRight"] svg {
            color: var(--text-heading) !important;
            fill: var(--text-heading) !important;
        }

        /* Multiselect tags (Streamlit 1.67 + BaseWeb) */
        [data-testid="stMultiSelectTagsContainer"] [data-tag],
        span[data-baseweb="tag"] {
            background-color: var(--primary-subtle) !important;
            color: var(--secondary-accent) !important;
            border: 1px solid rgba(32, 201, 151, 0.35) !important;
        }
        [data-testid="stMultiSelectTagsContainer"] [data-tag] *,
        span[data-baseweb="tag"] * {
            color: var(--secondary-accent) !important;
        }

        /* Inline code pills */
        [data-testid="stMain"] code,
        .main code,
        section.main code {
            background-color: var(--code-bg) !important;
            color: var(--code-text) !important;
            border: 1px solid var(--card-border) !important;
        }

        /* Semantic Dark Alerts (Streamlit 1.67 uses stAlertContainer + stAlertContent*) */
        div[data-testid="stAlert"] {
            background-color: transparent !important;
            border: none !important;
        }
        div[data-testid="stAlertContainer"] {
            border-radius: 6px !important;
            box-shadow: var(--card-shadow) !important;
        }
        div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) {
            background-color: #1A2638 !important;
            border: 1px solid #2B4263 !important;
            color: #93C5FD !important;
        }
        div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) * {
            color: #93C5FD !important;
        }
        div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {
            background-color: #142E22 !important;
            border: 1px solid #1E563B !important;
            color: #4ADE80 !important;
        }
        div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) * {
            color: #4ADE80 !important;
        }
        div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {
            background-color: #2E2410 !important;
            border: 1px solid #694D18 !important;
            color: #F0B44C !important;
        }
        div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) * {
            color: #F0B44C !important;
        }
        div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) {
            background-color: #2E1416 !important;
            border: 1px solid #6E242B !important;
            color: #F87171 !important;
        }
        div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) * {
            color: #F87171 !important;
        }

        /* Secondary, Outline & Download buttons in Dark Mode */
        [data-testid="stMain"] button[kind="secondary"],
        [data-testid="stMain"] button[data-testid="stBaseButton-secondary"],
        [data-testid="stMain"] [data-testid="stDownloadButton"] > button,
        .main [data-testid="stDownloadButton"] > button,
        section.main [data-testid="stDownloadButton"] > button {
            background-color: var(--secondary-btn-bg) !important;
            color: var(--text-heading) !important;
            border: 1px solid var(--card-border) !important;
            box-shadow: var(--card-shadow) !important;
        }
        [data-testid="stMain"] button[kind="secondary"]:hover,
        [data-testid="stMain"] button[data-testid="stBaseButton-secondary"]:hover,
        [data-testid="stMain"] [data-testid="stDownloadButton"] > button:hover,
        .main [data-testid="stDownloadButton"] > button:hover,
        section.main [data-testid="stDownloadButton"] > button:hover {
            background-color: var(--table-hover-bg) !important;
            border-color: var(--primary) !important;
            color: var(--text-heading) !important;
        }

        /* Expander header, chevron icon & body */
        div[data-testid="stExpander"] details,
        div[data-testid="stExpander"] details > summary,
        div[data-testid="stExpander"] summary,
        div[data-testid="stExpander"] summary:hover,
        div[data-testid="stExpander"] summary:focus {
            background-color: var(--nested-bg) !important;
            color: var(--text-heading) !important;
            border-radius: 6px !important;
        }
        div[data-testid="stExpander"] summary *,
        div[data-testid="stExpander"] summary svg {
            color: var(--text-heading) !important;
            fill: var(--text-heading) !important;
        }
        [data-testid="stExpanderDetails"] {
            background-color: var(--card-bg) !important;
        }

        /* File uploader inner dropzone & button */
        [data-testid="stFileUploader"] section,
        [data-testid="stFileUploaderDropzone"] {
            background-color: var(--nested-bg) !important;
            border-color: var(--uploader-border) !important;
        }
        [data-testid="stFileUploaderDropzone"] svg {
            fill: var(--primary) !important;
            color: var(--primary) !important;
        }
        [data-testid="stFileUploaderDropzone"] small {
            color: var(--text-muted) !important;
        }
        [data-testid="stFileUploaderDropzone"] button {
            background-color: var(--card-bg) !important;
            color: var(--text-heading) !important;
            border: 1px solid var(--card-border) !important;
        }

        /* Plotly Chart Cards in Dark Mode */
        [data-testid="stPlotlyChart"] {
            background-color: var(--card-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 8px !important;
            box-shadow: var(--card-shadow) !important;
            overflow: hidden !important;
        }

        /* Divider lines */
        [data-testid="stMain"] hr,
        .main hr,
        section.main hr {
            border-color: var(--card-border) !important;
        }
        """

    st.markdown(
        f"""
        <style>
        /* 0. Enterprise CSS Custom Properties (Theme Variables) */
        :root {{
            {theme_vars}
            --sidebar-indicator-y: {indicator_offset_px}px;
        }}
        """
        + """
        /* 1. Base Typography & Font System */

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            color: var(--text-body);
        }

        /* App Background - #F8FAFC (Light Grey) */
        .stApp {
            background-color: var(--app-bg) !important;
            color: var(--text-body) !important;
        }

        /* Main Content Container - Restored Top Padding: minimum breathing room so Page Title is never cut off */
        .main .block-container,
        [data-testid="stMainBlockContainer"],
        section.main > div.block-container {
            padding-top: 3.75rem !important;
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
            padding-bottom: 1.5rem !important;
            max-width: 100% !important;
            background-color: var(--app-bg) !important;
        }

        /* Section Switch Content Slide-Up Fade (replays cleanly whenever active section key changes) */
        div[class*="st-key-section_view_"] {
            animation: pageFadeIn 220ms ease-out backwards;
        }

        /* 0-height helper iframes (e.g. KPI count-up script) must take zero layout space */
        div[data-testid="stElementContainer"]:has(iframe[height="0"]),
        div.element-container:has(iframe[height="0"]) {
            position: absolute !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
            pointer-events: none !important;
            visibility: hidden !important;
        }

        /* 13. Section spacing between components: 0.5rem gap */
        div[data-testid="stVerticalBlock"] {
            gap: 0.5rem !important;
        }
        div[data-testid="stVerticalBlock"] > div {
            gap: 0.5rem !important;
        }

        @keyframes pageFadeIn {
            0% {
                opacity: 0;
                transform: translateY(10px);
            }
            100% {
                opacity: 1;
                transform: translateY(0);
            }
        }

        /* 1. Page Title (h1) - 1.1rem, 600 */
        h1, [data-testid="stHeadingWithActionElements"] h1 {
            color: var(--text-heading) !important;
            font-size: 1.1rem !important;
            font-weight: 600 !important;
            letter-spacing: -0.015em;
            margin-bottom: 0.2rem !important;
        }

        /* 6. Section Headers inside pages - 0.82rem, 600 */
        h2, [data-testid="stHeadingWithActionElements"] h2,
        h3, [data-testid="stHeadingWithActionElements"] h3,
        .enterprise-card-title {
            color: var(--text-heading) !important;
            font-size: 0.82rem !important;
            font-weight: 600 !important;
            letter-spacing: -0.015em;
            margin-bottom: 0.2rem !important;
        }

        h4, h5, h6,
        [data-testid="stHeadingWithActionElements"] h4,
        [data-testid="stHeadingWithActionElements"] h5,
        [data-testid="stHeadingWithActionElements"] h6 {
            color: var(--text-heading) !important;
            font-size: 0.78rem !important;
            font-weight: 600 !important;
            letter-spacing: -0.015em;
        }

        /* 7. Paragraph and general body / table text - 0.75rem */
        .main p, .main li, .main td, .main th,
        section.main p, section.main li, section.main td, section.main th {
            color: var(--text-body);
            font-size: 0.75rem !important;
            line-height: 1.4;
        }

        /* 2. Top Header */
        header[data-testid="stHeader"] {
            background-color: var(--header-bg) !important;
            border-bottom: 1px solid var(--card-border) !important;
        }

        /* 3. Sidebar Styling - Deep Navy #0F172A */
        [data-testid="stSidebar"] {
            background-color: var(--sidebar-bg) !important;
            border-right: 1px solid var(--sidebar-border) !important;
        }

        [data-testid="stSidebar"] * {
            color: var(--sidebar-text) !important;
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
            color: #ffffff !important;
            font-weight: 700 !important;
        }

        /* 3b. Sidebar Navigation Rows (Full-Width Rounded Button Menu) - Compact & Contained */
        [data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {
            gap: 0.25rem !important;
        }

        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] {
            position: relative !important;
            gap: 6px !important;
        }

        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] div[data-testid="stElementContainer"]:has(.sidebar-nav-indicator),
        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] div.element-container:has(.sidebar-nav-indicator) {
            position: absolute !important;
            top: 0 !important;
            left: 0 !important;
            right: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: visible !important;
            pointer-events: none !important;
            z-index: 0 !important;
        }

        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] div[data-testid="stElementContainer"]:has(button),
        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] div.element-container:has(button) {
            position: relative !important;
            z-index: 1 !important;
        }

        .sidebar-nav-indicator {
            width: 100%;
            height: 32px;
            box-sizing: border-box;
            background-color: var(--primary);
            background: var(--primary);
            border: 1px solid var(--primary-hover);
            border-left: 3px solid var(--secondary-accent);
            border-radius: 6px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
            transform: translateY(var(--sidebar-indicator-y));
            transition: transform 250ms ease-out;
            will-change: transform;
            pointer-events: none;
        }

        [data-testid="stSidebar"] div.stButton {
            margin-top: 0 !important;
            margin-bottom: 2px !important;
            width: 100% !important;
        }

        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] div.stButton {
            margin-bottom: 0 !important;
        }

        /* Enforce identical dimensions, padding, height, and box-sizing on BOTH active and inactive */
        [data-testid="stSidebar"] div.stButton > button,
        [data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-primary"],
        [data-testid="stSidebar"] div.stButton > button[kind="primary"],
        [data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"],
        [data-testid="stSidebar"] div.stButton > button[kind="secondary"] {
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
            text-align: left !important;
            width: 100% !important;
            box-sizing: border-box !important;
            padding: 0.35rem 0.75rem !important;
            min-height: 32px !important;
            max-height: 32px !important;
            height: 32px !important;
            border-radius: 6px !important;
            font-size: 0.84rem !important;
            letter-spacing: -0.01em !important;
            line-height: 1.3 !important;
            margin: 0 !important;
            margin-top: 0 !important;
            position: relative !important;
            top: 0 !important;
            transform: none !important;
            overflow: hidden !important;
            transition: background-color 0.15s ease-in-out, border-color 0.15s ease-in-out !important;
        }

        /* Inactive Nav Row Button: Transparent dark-navy matching background */
        [data-testid="stSidebar"] div.stButton > button:not([data-testid="stBaseButton-primary"]):not([kind="primary"]),
        [data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"],
        [data-testid="stSidebar"] div.stButton > button[kind="secondary"] {
            background-color: transparent !important;
            background: transparent !important;
            border: 1px solid transparent !important;
            border-left: 3px solid transparent !important;
            border-radius: 6px !important;
            box-shadow: none !important;
        }

        /* Inactive Nav Row Text & Icons: Bright, readable light silver-white */
        [data-testid="stSidebar"] div.stButton > button:not([data-testid="stBaseButton-primary"]):not([kind="primary"]) *,
        [data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"] *,
        [data-testid="stSidebar"] div.stButton > button[kind="secondary"] * {
            color: var(--sidebar-text) !important;
            font-size: 0.84rem !important;
            font-weight: 500 !important;
            text-align: left !important;
            line-height: 1.35 !important;
        }

        /* Inactive Nav Row Hover State */
        [data-testid="stSidebar"] div.stButton > button:not([data-testid="stBaseButton-primary"]):not([kind="primary"]):hover,
        [data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"]:hover,
        [data-testid="stSidebar"] div.stButton > button[kind="secondary"]:hover {
            background-color: var(--sidebar-hover) !important;
            background: var(--sidebar-hover) !important;
            border-color: #334155 !important;
            border-left-color: #334155 !important;
        }

        [data-testid="stSidebar"] div.stButton > button:not([data-testid="stBaseButton-primary"]):not([kind="primary"]):hover *,
        [data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"]:hover *,
        [data-testid="stSidebar"] div.stButton > button[kind="secondary"]:hover * {
            color: #ffffff !important;
            font-weight: 600 !important;
        }

        /* Active Nav Row: Transparent shell inside keyed nav group so the sliding indicator shines through */
        [data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-primary"],
        [data-testid="stSidebar"] div.stButton > button[kind="primary"] {
            background-color: var(--primary) !important;
            background: var(--primary) !important;
            border: 1px solid var(--primary-hover) !important;
            border-left: 3px solid var(--secondary-accent) !important;
            border-radius: 6px !important;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2) !important;
        }

        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] div.stButton > button[data-testid="stBaseButton-primary"],
        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] div.stButton > button[kind="primary"] {
            background-color: transparent !important;
            background: transparent !important;
            border: 1px solid transparent !important;
            border-left: 3px solid transparent !important;
            box-shadow: none !important;
        }

        [data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-primary"] *,
        [data-testid="stSidebar"] div.stButton > button[kind="primary"] * {
            color: #ffffff !important;
            font-size: 0.84rem !important;
            font-weight: 700 !important;
            text-align: left !important;
            line-height: 1.35 !important;
        }

        [data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-primary"]:hover,
        [data-testid="stSidebar"] div.stButton > button[kind="primary"]:hover {
            background-color: var(--primary-hover) !important;
            background: var(--primary-hover) !important;
        }

        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] div.stButton > button[data-testid="stBaseButton-primary"]:hover,
        [data-testid="stSidebar"] div[class*="st-key-sidebar_nav_group"] div.stButton > button[kind="primary"]:hover {
            background-color: rgba(255, 255, 255, 0.06) !important;
            background: rgba(255, 255, 255, 0.06) !important;
        }

        /* 4. Form Controls: Selectbox, Inputs, Textarea */
        div[data-baseweb="select"] > div {
            background-color: var(--input-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 6px !important;
            color: var(--text-heading) !important;
            min-height: 42px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03) !important;
        }

        div[data-baseweb="select"] * {
            color: var(--text-heading) !important;
            font-weight: 500 !important;
            font-size: 0.92rem !important;
        }

        div[data-baseweb="select"]:hover > div {
            border-color: #94a3b8 !important;
        }

        div[data-baseweb="select"]:focus-within > div {
            border-color: var(--primary) !important;
            box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.2) !important;
        }

        /* Dropdown Popover Menu (Options List) */
        div[data-baseweb="popover"],
        div[data-baseweb="popover"] ul,
        div[data-baseweb="menu"],
        ul[role="listbox"] {
            background-color: var(--card-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 8px !important;
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.1) !important;
        }

        li[role="option"],
        div[data-baseweb="menu"] li {
            background-color: var(--card-bg) !important;
            color: var(--text-heading) !important;
            font-size: 0.9rem !important;
            font-weight: 500 !important;
            padding: 10px 14px !important;
            transition: background-color 0.1s ease;
        }

        li[role="option"] * {
            color: var(--text-heading) !important;
        }

        li[role="option"]:hover,
        li[role="option"][aria-selected="true"] {
            background-color: var(--primary-subtle) !important;
            color: var(--primary-hover) !important;
            font-weight: 600 !important;
        }

        li[role="option"]:hover *,
        li[role="option"][aria-selected="true"] * {
            color: var(--primary-hover) !important;
        }

        /* Text Input & Number Input */
        div[data-baseweb="input"] {
            background-color: var(--input-bg) !important;
        }

        div[data-baseweb="input"] > div {
            background-color: var(--input-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 6px !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03) !important;
        }

        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea {
            background-color: var(--input-bg) !important;
            color: var(--text-heading) !important;
            font-weight: 500 !important;
            font-size: 0.92rem !important;
            padding: 8px 12px !important;
        }

        div[data-baseweb="input"]:hover > div {
            border-color: #94a3b8 !important;
        }

        div[data-baseweb="input"]:focus-within > div {
            border-color: var(--primary) !important;
            box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.2) !important;
        }

        /* 5. Field Labels and Tags */
        label,
        [data-testid="stWidgetLabel"] label,
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] span {
            color: var(--text-heading) !important;
            font-weight: 600 !important;
            font-size: 0.78rem !important;
            margin-bottom: 2px !important;
        }

        /* Keep sidebar widget labels readable against dark navy sidebar in both modes */
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] label,
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] span {
            color: var(--sidebar-text) !important;
        }

        /* Required Tag Styling - Red #DC2626 */
        .tag-required,
        [data-testid="stWidgetLabel"] :is(span, em, p)[style*="color: rgb(255, 43, 43)"],
        [data-testid="stWidgetLabel"] :is(span, em, p)[style*="red"],
        .required-tag {
            color: var(--color-error) !important;
            font-weight: 700 !important;
            font-style: normal !important;
        }

        /* Optional Tag Styling - Medium Grey #64748B */
        .tag-optional,
        [data-testid="stWidgetLabel"] :is(span, em, p)[style*="color: rgb(128, 132, 149)"],
        [data-testid="stWidgetLabel"] :is(span, em, p)[style*="gray"],
        .optional-tag {
            color: var(--text-muted) !important;
            font-weight: 500 !important;
            font-style: normal !important;
        }

        /* Tooltip Icons */
        div[data-testid="stTooltipIcon"] svg,
        [data-testid="stWidgetLabel"] svg,
        button[data-testid="stBaseButton-headerNoPadding"] svg {
            color: var(--primary) !important;
            opacity: 1 !important;
            width: 14px !important;
            height: 14px !important;
        }

        /* 2. Page Subtitle / Helper / Caption / Description Text - 0.72rem */
        [data-testid="stCaptionContainer"] p,
        [data-testid="stCaptionContainer"],
        small,
        .helper-text,
        .page-subtitle {
            color: var(--text-muted) !important;
            font-weight: 500 !important;
            font-size: 0.72rem !important;
            line-height: 1.35 !important;
        }

        /* 8. Action Buttons in Main Content Area - 0.72rem, padding: 0.2rem 0.6rem */
        [data-testid="stMain"] .stButton > button,
        .main .stButton > button,
        section.main div.stButton > button {
            background-color: var(--primary) !important;
            color: #ffffff !important;
            font-weight: 600 !important;
            font-size: 0.72rem !important;
            border: 1px solid var(--primary-hover) !important;
            border-radius: 6px !important;
            padding: 0.2rem 0.6rem !important;
            min-height: auto !important;
            height: auto !important;
            line-height: 1.3 !important;
            box-shadow: 0 1px 2px rgba(37, 99, 235, 0.15) !important;
            transition: all 0.15s ease-in-out;
        }

        [data-testid="stMain"] .stButton > button:hover,
        .main .stButton > button:hover,
        section.main div.stButton > button:hover {
            background-color: var(--primary-hover) !important;
            border-color: var(--primary-active) !important;
            box-shadow: 0 2px 4px rgba(29, 78, 216, 0.25) !important;
        }

        [data-testid="stMain"] .stButton > button:active,
        .main .stButton > button:active,
        section.main div.stButton > button:active {
            background-color: var(--primary-active) !important;
        }

        /* Secondary & Download Buttons */
        [data-testid="stMain"] button[kind="secondary"],
        [data-testid="stMain"] [data-testid="stDownloadButton"] > button,
        .main button[kind="secondary"],
        section.main button[kind="secondary"],
        .main [data-testid="stDownloadButton"] > button,
        section.main [data-testid="stDownloadButton"] > button {
            background-color: var(--secondary-btn-bg) !important;
            color: var(--text-heading) !important;
            border: 1px solid var(--card-border) !important;
            font-weight: 600 !important;
            font-size: 0.72rem !important;
            padding: 0.2rem 0.6rem !important;
            min-height: auto !important;
            height: auto !important;
            line-height: 1.3 !important;
            box-shadow: var(--card-shadow) !important;
        }

        [data-testid="stMain"] button[kind="secondary"]:hover,
        [data-testid="stMain"] [data-testid="stDownloadButton"] > button:hover,
        .main button[kind="secondary"]:hover,
        section.main button[kind="secondary"]:hover,
        .main [data-testid="stDownloadButton"] > button:hover,
        section.main [data-testid="stDownloadButton"] > button:hover {
            background-color: var(--table-hover-bg) !important;
            border-color: var(--primary) !important;
            color: var(--text-heading) !important;
        }

        /* 3, 4, 5. Metric KPI Cards - 0.58rem label, 1.25rem value, padding: 0.45rem 0.75rem */
        [data-testid="stMetric"] {
            background-color: var(--card-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 6px !important;
            padding: 0.45rem 0.75rem !important;
            box-shadow: var(--card-shadow) !important;
            min-height: auto !important;
            height: auto !important;
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }

        [data-testid="stMetric"]:hover {
            box-shadow: var(--card-shadow-hover) !important;
        }

        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] * {
            font-size: 0.58rem !important;
            font-weight: 600 !important;
            color: var(--text-muted) !important;
            text-transform: uppercase !important;
            letter-spacing: 0.07em !important;
            line-height: 1.2 !important;
        }

        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] * {
            font-size: 1.25rem !important;
            font-weight: 700 !important;
            color: var(--text-heading) !important;
            line-height: 1.15 !important;
        }

        [data-testid="stMetricDelta"],
        [data-testid="stMetricDelta"] * {
            font-size: 0.68rem !important;
        }

        [data-testid="stMetricDelta"] svg {
            vertical-align: middle;
        }

        /* 10. Enterprise Card / Panel Component - padding: 0.5rem 0.8rem */
        .enterprise-card {
            background-color: var(--card-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 6px !important;
            padding: 0.5rem 0.8rem !important;
            margin-bottom: 0.5rem !important;
            box-shadow: var(--card-shadow) !important;
            transition: box-shadow 0.15s ease;
        }

        .enterprise-card:hover {
            box-shadow: var(--card-shadow-hover) !important;
        }

        .enterprise-card-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            border-bottom: 1px solid var(--card-border);
            padding-bottom: 4px !important;
            margin-bottom: 6px !important;
        }

        /* 11. Readiness Score Hero Card & Display (Standard + Frosted) */
        .enterprise-card.readiness-hero-card {
            padding: 1rem 1.25rem !important;
            margin-bottom: 0.65rem !important;
        }
        .enterprise-card.readiness-hero-card.readiness-hero-frosted {
            position: relative !important;
            overflow: hidden !important;
            background: var(--frosted-hero-bg) !important;
            background-color: var(--frosted-hero-bg) !important;
            backdrop-filter: blur(6px) !important;
            -webkit-backdrop-filter: blur(6px) !important;
        }
        .enterprise-card.readiness-hero-card.readiness-hero-frosted::before {
            content: "";
            position: absolute;
            inset: 0;
            border-radius: inherit;
            background: var(--frosted-hero-sheen);
            box-shadow: var(--frosted-hero-inset);
            pointer-events: none;
            z-index: 0;
        }
        .enterprise-card.readiness-hero-card.readiness-hero-frosted::after {
            content: "";
            position: absolute;
            inset: 0;
            border-radius: inherit;
            background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 180 180' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
            opacity: var(--frosted-hero-grain-opacity);
            pointer-events: none;
            z-index: 0;
        }
        .readiness-hero-body {
            position: relative;
            z-index: 1;
            display: flex;
            align-items: center;
            gap: 1.5rem;
            flex-wrap: wrap;
        }
        .readiness-hero-ring-wrap {
            position: relative;
            width: 128px;
            height: 128px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .readiness-hero-ring-label {
            position: absolute;
            inset: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            letter-spacing: -0.02em;
            line-height: 1;
        }
        .readiness-hero-meta {
            display: flex;
            flex-direction: column;
            justify-content: center;
            gap: 4px;
            min-width: 220px;
            flex: 1;
        }
        .readiness-hero-kicker {
            font-size: 0.62rem;
            font-weight: 600;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.07em;
        }
        .readiness-hero-assessed {
            font-size: 0.78rem;
            font-weight: 600;
            margin-top: 2px;
        }
        .readiness-score-display,
        .readiness-score-val {
            font-size: 1.15rem !important;
            font-weight: 700 !important;
            color: var(--primary) !important;
            line-height: 1.1 !important;
            letter-spacing: -0.02em !important;
        }

        /* 12. Maturity Level Text - 0.95rem, 600 */
        .readiness-maturity-level {
            font-size: 0.95rem !important;
            font-weight: 600 !important;
            color: var(--text-heading) !important;
        }

        /* 14. Assessed Small Text - 0.68rem */
        .readiness-sub-text {
            font-size: 0.68rem !important;
            color: var(--text-muted) !important;
            font-weight: 500 !important;
            margin-top: 3px !important;
        }

        /* 15. Attention Required Inline Text - 0.75rem */
        .attention-inline-text {
            font-size: 0.75rem !important;
        }

        /* 9. Semantic Status Badges - Muted Professional Accents */
        .badge-success {
            display: inline-block;
            background-color: var(--color-success-bg) !important;
            color: var(--color-success-text) !important;
            border: 1px solid var(--color-success) !important;
            padding: 3px 9px !important;
            border-radius: 4px !important;
            font-size: 0.78rem !important;
            font-weight: 700 !important;
            letter-spacing: 0.01em;
        }

        .badge-warning {
            display: inline-block;
            background-color: var(--color-warning-bg) !important;
            color: var(--color-warning-text) !important;
            border: 1px solid var(--color-warning) !important;
            padding: 3px 9px !important;
            border-radius: 4px !important;
            font-size: 0.78rem !important;
            font-weight: 700 !important;
            letter-spacing: 0.01em;
        }

        .badge-error {
            display: inline-block;
            background-color: var(--color-error-bg) !important;
            color: var(--color-error-text) !important;
            border: 1px solid var(--color-error) !important;
            padding: 3px 9px !important;
            border-radius: 4px !important;
            font-size: 0.78rem !important;
            font-weight: 700 !important;
            letter-spacing: 0.01em;
        }

        .badge-info {
            display: inline-block;
            background-color: var(--color-info-bg) !important;
            color: var(--color-info-text) !important;
            border: 1px solid var(--color-info) !important;
            padding: 3px 9px !important;
            border-radius: 4px !important;
            font-size: 0.78rem !important;
            font-weight: 700 !important;
            letter-spacing: 0.01em;
        }

        /* 16. DataTables & DataFrames - font-size: 0.72rem, row padding: 0.25rem */
        div[data-testid="stDataFrame"] {
            border: 1px solid var(--card-border) !important;
            border-radius: 6px !important;
            background-color: var(--card-bg) !important;
            box-shadow: var(--card-shadow) !important;
            font-size: 0.72rem !important;
        }

        div[data-testid="stDataFrame"] [role="gridcell"],
        div[data-testid="stDataFrame"] [role="columnheader"] {
            padding: 0.25rem 0.5rem !important;
            font-size: 0.72rem !important;
        }

        /* Custom HTML Table Containers (Data Validation, PPWR Alignment & Reports Preview) */
        .val-table-container th,
        .rep-table-container th,
        .ppwr-table-container th {
            background-color: var(--table-header-bg) !important;
            color: var(--text-heading) !important;
            font-size: 0.68rem !important;
            font-weight: 600 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.04em !important;
            padding: 0.25rem 0.5rem !important;
            border-bottom: 2px solid var(--card-border) !important;
        }

        .ppwr-table-container th {
            background-color: var(--ppwr-header-bg) !important;
            border-bottom: 2px solid var(--primary) !important;
        }

        .val-table-container td,
        .rep-table-container td,
        .ppwr-table-container td {
            color: var(--text-body) !important;
            font-size: 0.72rem !important;
            padding: 0.25rem 0.5rem !important;
            border-bottom: 1px solid var(--card-border) !important;
            line-height: 1.3 !important;
            vertical-align: middle !important;
        }

        /* 9. Tabs Styling - 0.75rem */
        button[data-baseweb="tab"],
        [data-testid="stTab"] {
            color: var(--text-body) !important;
            font-weight: 600 !important;
            font-size: 0.75rem !important;
            padding: 3px 10px !important;
        }

        button[data-baseweb="tab"] *,
        [data-testid="stTab"] * {
            color: var(--text-body) !important;
            font-weight: 600 !important;
            font-size: 0.75rem !important;
        }

        button[data-baseweb="tab"][aria-selected="true"],
        [data-testid="stTab"][aria-selected="true"] {
            color: var(--primary) !important;
            font-weight: 700 !important;
            border-bottom: 2px solid var(--primary) !important;
        }

        button[data-baseweb="tab"][aria-selected="true"] *,
        [data-testid="stTab"][aria-selected="true"] * {
            color: var(--primary) !important;
            font-weight: 700 !important;
        }

        /* 10. Expanders - padding: 0.5rem 0.8rem */
        div[data-testid="stExpander"] {
            background-color: var(--card-bg) !important;
            border: 1px solid var(--card-border) !important;
            border-radius: 6px !important;
            padding: 0.5rem 0.8rem !important;
            box-shadow: var(--card-shadow) !important;
        }

        div[data-testid="stExpander"] summary span p {
            color: var(--text-heading) !important;
            font-weight: 600 !important;
            font-size: 0.82rem !important;
        }

        /* 13. File Uploader */
        [data-testid="stFileUploader"] {
            background-color: var(--card-bg) !important;
            border: 2px dashed var(--uploader-border) !important;
            border-radius: 8px !important;
            padding: 16px !important;
            box-shadow: var(--card-shadow) !important;
        }

        [data-testid="stFileUploader"] * {
            color: var(--text-heading) !important;
            font-weight: 500 !important;
        }

        [data-testid="stFileUploader"] button {
            background-color: var(--app-bg) !important;
            color: var(--text-heading) !important;
            border: 1px solid var(--card-border) !important;
            font-weight: 600 !important;
        }

        [data-testid="stFileUploader"] button:hover {
            background-color: var(--primary-subtle) !important;
            border-color: var(--primary) !important;
            color: var(--primary) !important;
        }

        /* 14. Radio & Checkbox Controls */
        div[data-testid="stRadio"] label,
        div[data-testid="stCheckbox"] label {
            color: var(--text-heading) !important;
            font-weight: 500 !important;
        }

        /* 15. Alert Containers */
        div[data-testid="stAlert"] {
            border-radius: 6px !important;
            font-size: 0.92rem !important;
            font-weight: 500 !important;
            border-width: 1px !important;
        }
        """
        + f"\n{dark_overrides}\n</style>",
        unsafe_allow_html=True,
    )


def render_sidebar_header():
    """Renders the dark enterprise navigation sidebar header with application branding."""
    st.sidebar.markdown(
        """
        <div style="padding: 12px 4px 16px 4px; border-bottom: 1px solid #1e293b; margin-bottom: 16px;">
            <div style="display: flex; align-items: center; gap: 10px;">
                <div style="background: linear-gradient(135deg, #2563eb, #1d4ed8); width: 38px; height: 38px; border-radius: 8px; display: flex; align-items: center; justify-content: center; font-weight: bold; color: white; font-size: 19px; box-shadow: 0 2px 5px rgba(0,0,0,0.35);">
                    📦
                </div>
                <div>
                    <div style="font-size: 0.98rem; font-weight: 700; color: #ffffff; letter-spacing: -0.01em; line-height: 1.2;">
                        Packaging Data
                    </div>
                    <div style="font-size: 0.74rem; color: #94a3b8; letter-spacing: 0.05em; text-transform: uppercase; font-weight: 600;">
                        Digital Readiness Platform
                    </div>
                </div>
            </div>
            <div style="margin-top: 14px; display: flex; align-items: center; gap: 8px;">
                <span style="height: 10px; width: 10px; background-color: #16a34a; border: 2px solid #14532d; border-radius: 50%; display: inline-block;"></span>
                <span style="font-size: 0.78rem; color: #e2e8f0; font-weight: 600;">System Online • SQLite v3</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_page_header(title: str, subtitle: str, badge_text: str = None, badge_type: str = "info"):
    """
    Renders an enterprise page title block with clear hierarchical typography
    and optional status/tag badge.
    """
    badge_html = ""
    if badge_text:
        badge_class = f"badge-{badge_type}"
        badge_html = f'<span class="{badge_class}" style="margin-left: 10px; vertical-align: middle;">{badge_text}</span>'

    st.markdown(
        f"""
        <div style="margin-bottom: 10px; padding-bottom: 4px; border-bottom: 1px solid var(--card-border);">
            <div style="display: flex; align-items: baseline;">
                <h1 style="font-size: 1.1rem; font-weight: 600; color: var(--text-heading); margin: 0; line-height: 1.25;">
                    {title}
                </h1>
                {badge_html}
            </div>
            <p style="font-size: 0.72rem; color: var(--text-muted); margin: 2px 0 0 0; font-weight: 500; line-height: 1.35;">
                {subtitle}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_empty_state(
    title: str,
    description: str,
    icon: str = "📭",
    action_button_label: str = None,
    action_button_key: str = None
) -> bool:
    """
    Renders a clean, high-contrast empty state container when no records or data exist.
    """
    st.markdown(
        f"""
        <div style="background: var(--card-bg-subtle); border: 2px dashed var(--card-border); border-radius: 8px; padding: 24px 16px; text-align: center; margin: 12px 0; box-shadow: var(--card-shadow);">
            <div style="font-size: 2.0rem; margin-bottom: 6px;">{icon}</div>
            <h3 style="font-size: 1.05rem; font-weight: 700; color: var(--text-heading); margin: 0 0 4px 0;">{title}</h3>
            <p style="font-size: 0.8rem; color: var(--text-muted); max-width: 520px; margin: 0 auto 12px auto; line-height: 1.45; font-weight: 500;">
                {description}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )
    if action_button_label:
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            return st.button(action_button_label, key=action_button_key, use_container_width=True)
    return False


def apply_plotly_theme(fig, is_donut: bool = False, orientation: str = "v"):
    """
    Applies consistent enterprise Plotly styling aligned with the active Light/Dark theme:
    - Conditional Plotly template (plotly_white / plotly_dark)
    - Transparent plot and paper backgrounds
    - Clean sans-serif font matching --text-heading / --text-muted
    - Minimal gridlines (horizontal gridlines only on bar/line/hist, none on donut)
    - Clean horizontal legend without border box
    - Compact margins (t=30, b=40, l=40, r=20 approx)
    """
    is_dark = (get_current_theme() == "dark")
    template_name = "plotly_dark" if is_dark else "plotly_white"
    chart_bg = "#161F2E" if is_dark else "rgba(0,0,0,0)"
    heading_color = "#E8EDF2" if is_dark else "#182433"
    muted_color = "#8B98A8" if is_dark else "#6B7785"
    grid_color = "#2A3648" if is_dark else "#E1E8E5"

    layout_update = dict(
        template=template_name,
        paper_bgcolor=chart_bg,
        plot_bgcolor=chart_bg,
        font=dict(
            family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif",
            size=12,
            color=heading_color
        ),
        margin=dict(t=30, b=40, l=40, r=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.25,
            xanchor="center",
            x=0.5,
            borderwidth=0,
            font=dict(size=11, color=heading_color)
        )
    )

    if not is_donut:
        if orientation == "h":
            layout_update.update(
                xaxis=dict(
                    showgrid=True,
                    gridcolor=grid_color,
                    gridwidth=1,
                    zeroline=False,
                    tickfont=dict(color=muted_color, size=11),
                    title_font=dict(color=heading_color, size=12)
                ),
                yaxis=dict(
                    showgrid=False,
                    zeroline=False,
                    tickfont=dict(color=heading_color, size=12),
                    title_font=dict(color=heading_color, size=12)
                )
            )
        else:
            layout_update.update(
                xaxis=dict(
                    showgrid=False,
                    zeroline=False,
                    tickfont=dict(color=heading_color, size=11),
                    title_font=dict(color=heading_color, size=12)
                ),
                yaxis=dict(
                    showgrid=True,
                    gridcolor=grid_color,
                    gridwidth=1,
                    zeroline=False,
                    tickfont=dict(color=muted_color, size=11),
                    title_font=dict(color=heading_color, size=12)
                )
            )

    fig.update_layout(**layout_update)
    return fig


def render_severity_pill(sev: str) -> str:
    """Renders styled inline severity badges for data validation tables."""
    s = str(sev).upper().strip()
    if s == "ERROR":
        return '<span style="display:inline-block; padding: 3px 10px; border-radius: 9999px; background-color: #D95757; color: #FFFFFF; font-weight: 700; font-size: 0.75rem; letter-spacing: 0.04em;">ERROR</span>'
    elif s == "WARNING":
        return '<span style="display:inline-block; padding: 3px 10px; border-radius: 9999px; background-color: #F0B44C; color: #182433; font-weight: 700; font-size: 0.75rem; letter-spacing: 0.04em;">WARNING</span>'
    else:
        return '<span style="display:inline-block; padding: 3px 10px; border-radius: 9999px; background-color: var(--color-info-bg); color: var(--color-info-text); font-weight: 700; font-size: 0.75rem; letter-spacing: 0.04em; border: 1px solid #20C997;">INFO</span>'


def render_readiness_hero_card(
    score_pct: Optional[float],
    kicker: str,
    title: str,
    assessed_text: str,
    subtitle_text: str,
    score_color: str = "#20C997",
    frosted: bool = False,
):
    """
    Renders the executive circular progress ring Readiness Score Hero Card.
    Shared by both Dashboard and Readiness Assessment for consistent Light/Dark styling.
    """
    frosted_cls = " readiness-hero-frosted" if frosted else ""
    bg_style = "" if frosted else " background: var(--card-bg);"
    ring_radius = 50
    ring_circumference = 2.0 * math.pi * ring_radius
    if score_pct is not None and score_pct > 0:
        clamped_pct = max(0.0, min(100.0, float(score_pct)))
        ring_offset = ring_circumference * (1.0 - (clamped_pct / 100.0))
        ring_center_text = f"{clamped_pct:.1f}%"
        progress_circle_svg = (
            f'<circle class="readiness-hero-ring-progress" cx="64" cy="64" r="{ring_radius}" fill="none" stroke="{score_color}" '
            f'stroke-width="11" stroke-linecap="round" stroke-dasharray="{ring_circumference:.2f}" '
            f'stroke-dashoffset="{ring_offset:.2f}" transform="rotate(-90 64 64)" />'
        )
        center_text_color = "var(--text-heading)"
        center_font_size = "1.35rem"
    elif score_pct is not None and score_pct == 0:
        ring_center_text = "0.0%"
        progress_circle_svg = ""
        center_text_color = "var(--text-heading)"
        center_font_size = "1.35rem"
    else:
        ring_center_text = "N/A"
        progress_circle_svg = ""
        center_text_color = "var(--text-muted)"
        center_font_size = "1.15rem"

    safe_kicker = html.escape(str(kicker))
    safe_title = html.escape(str(title))
    safe_assessed = html.escape(str(assessed_text))
    safe_subtitle = html.escape(str(subtitle_text))

    # Build atomic single-line HTML (zero blank lines or leading indents) so CommonMark
    # never terminates the <div> block early when optional SVG fragments are empty.
    hero_html = "".join([
        f'<div class="enterprise-card readiness-card readiness-hero-card{frosted_cls}" style="border-left: 4px solid {score_color};{bg_style}">',
        '<div class="readiness-hero-body">',
        '<div class="readiness-hero-ring-wrap">',
        f'<svg width="128" height="128" viewBox="0 0 128 128" aria-label="Digital Readiness Score {ring_center_text}">',
        f'<circle cx="64" cy="64" r="{ring_radius}" fill="none" stroke="var(--ring-track)" stroke-width="11" />',
        progress_circle_svg,
        '</svg>',
        f'<div class="readiness-hero-ring-label" style="font-size: {center_font_size}; color: {center_text_color};">{ring_center_text}</div>',
        '</div>',
        '<div class="readiness-hero-meta">',
        f'<div class="readiness-hero-kicker">{safe_kicker}</div>',
        f'<div class="readiness-maturity-level" style="line-height: 1.25;">{safe_title}</div>',
        f'<div class="readiness-hero-assessed" style="color: {score_color};">{safe_assessed}</div>',
        f'<div class="readiness-sub-text">{safe_subtitle}</div>',
        '</div>',
        '</div>',
        '</div>',
    ])
    st.markdown(hero_html, unsafe_allow_html=True)
