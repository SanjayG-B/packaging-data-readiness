"""
Page 1: Executive Dashboard
Provides high-level real-time KPIs, data quality assurance, and digital readiness indicators.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from database.db import init_database, get_db_summary, fetch_dataframe
from modules.ui_theme import apply_enterprise_theme, render_sidebar_header, render_page_header
from modules.gap_analysis import compute_field_completeness

# Set page configuration
st.set_page_config(
    page_title="Executive Dashboard | Packaging Readiness",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply enterprise styling and render sidebar header
apply_enterprise_theme()
render_sidebar_header()

# Initialize Database safely on startup
db_ok, db_msg = init_database()

# Main Header
render_page_header(
    title="Executive Dashboard",
    subtitle="Real-time operational metrics, data quality assurance, and digital readiness indicators.",
    badge_text="Live Catalog",
    badge_type="info"
)

# -----------------------------------------------------------------------------
# 1. Real Database Metrics Extraction
# -----------------------------------------------------------------------------
db_stats = get_db_summary()
total_records = db_stats["total_records"]
total_batches = db_stats["total_batches"]
total_rules = db_stats["total_rules"]
total_issues = db_stats["total_issues"]

# Compute valid vs invalid records and missing data counts from real SQLite records
err_records_df = fetch_dataframe(
    "SELECT COUNT(DISTINCT record_id) as count FROM validation_results WHERE severity = 'ERROR'"
)
invalid_records = int(err_records_df.iloc[0]["count"]) if (not err_records_df.empty and total_records > 0) else 0
valid_records = max(0, total_records - invalid_records) if total_records > 0 else 0

missing_df = fetch_dataframe(
    "SELECT COUNT(*) as count FROM packaging_records WHERE packaging_id IS NULL OR product_name IS NULL OR material_type IS NULL OR weight_g IS NULL"
)
missing_data_count = int(missing_df.iloc[0]["count"]) if (not missing_df.empty and total_records > 0) else 0

# Readiness Score from latest assessment run
latest_run_df = fetch_dataframe(
    "SELECT overall_score, readiness_level FROM assessment_runs ORDER BY id DESC LIMIT 1"
)
if not latest_run_df.empty and total_records > 0:
    readiness_score_val = float(latest_run_df.iloc[0]["overall_score"])
    readiness_score_str = f"{readiness_score_val:.1f}%"
    readiness_sub = str(latest_run_df.iloc[0]["readiness_level"])
else:
    readiness_score_str = "N/A"
    readiness_sub = "No assessment run yet"

# -----------------------------------------------------------------------------
# 2. Primary Real-Time KPI Cards (Row 1: 4 Core Live KPI cards)
# -----------------------------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Packaging Records", f"{total_records:,}")
with col2:
    st.metric("Import Batches", f"{total_batches:,}")
with col3:
    st.metric("Active Validation Rules", f"{total_rules:,}")
with col4:
    st.metric("Validation Discrepancies", f"{total_issues:,}")

st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 3. Secondary Real-Time KPI Cards (Row 2: 4 Additional Spec KPIs from SQLite)
# -----------------------------------------------------------------------------
col5, col6, col7, col8 = st.columns(4)
with col5:
    st.metric("Average Readiness Score", readiness_score_str, help=readiness_sub)
with col6:
    st.metric("Valid Records", f"{valid_records:,}", delta=f"{valid_records} clean" if total_records > 0 else None)
with col7:
    st.metric(
        "Invalid Records (Errors)",
        f"{invalid_records:,}",
        delta=f"-{invalid_records}" if invalid_records > 0 else "0",
        delta_color="inverse"
    )
with col8:
    st.metric(
        "Missing Core Data",
        f"{missing_data_count:,}",
        delta=f"-{missing_data_count}" if missing_data_count > 0 else "0",
        delta_color="inverse",
        help="Records missing Packaging ID, Product Name, Material Type, or Unit Weight"
    )

st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 4. Functional Real-Data Plotly Visualizations
# -----------------------------------------------------------------------------
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.markdown(
        """
        <div class="enterprise-card" style="padding-bottom: 8px;">
            <div class="enterprise-card-header">
                <h3 class="enterprise-card-title">Data Quality Distribution</h3>
                <span class="badge-info">Integrity Audit</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    val_dist_df = fetch_dataframe(
        "SELECT severity AS 'Severity', COUNT(*) AS 'Count' FROM validation_results GROUP BY severity"
    )
    if not val_dist_df.empty and total_issues > 0:
        color_map = {"ERROR": "#dc2626", "WARNING": "#d97706", "INFO": "#2563eb"}
        fig_val = px.pie(
            val_dist_df,
            names="Severity",
            values="Count",
            hole=0.48,
            color="Severity",
            color_discrete_map=color_map
        )
        fig_val.update_layout(
            margin=dict(t=10, b=10, l=10, r=10),
            height=280,
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_val, use_container_width=True)
    elif total_records > 0 and total_issues == 0:
        st.info("✅ All audited records satisfy active validation rules with zero errors or warnings.")
    else:
        st.info("ℹ️ No data yet — import a file to get started.")

with chart_col2:
    st.markdown(
        """
        <div class="enterprise-card" style="padding-bottom: 8px;">
            <div class="enterprise-card-header">
                <h3 class="enterprise-card-title">Digital Readiness Dimension Breakdown</h3>
                <span class="badge-success">Maturity Profile</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    dim_scores_df = fetch_dataframe("""
        SELECT dimension AS "Dimension", score AS "Score"
        FROM assessment_dimension_scores
        WHERE assessment_run_id = (SELECT id FROM assessment_runs ORDER BY id DESC LIMIT 1)
    """)
    if not dim_scores_df.empty and total_records > 0:
        fig_dim = px.bar(
            dim_scores_df,
            x="Score",
            y="Dimension",
            orientation="h",
            color="Score",
            color_continuous_scale=["#93c5fd", "#3b82f6", "#1d4ed8"],
            range_x=[0, 100]
        )
        fig_dim.update_layout(
            margin=dict(t=10, b=10, l=10, r=10),
            height=280,
            yaxis=dict(autorange="reversed"),
            xaxis_title="Completeness (%)",
            yaxis_title="",
            coloraxis_showscale=False
        )
        st.plotly_chart(fig_dim, use_container_width=True)
    else:
        st.info("ℹ️ No data yet — import a file to get started.")

# -----------------------------------------------------------------------------
# 5. Operational Tables (Completeness Profile & Recent Batches)
# -----------------------------------------------------------------------------
tab_col1, tab_col2 = st.columns([3, 2])

with tab_col1:
    st.markdown(
        """
        <div class="enterprise-card" style="padding-bottom: 8px;">
            <div class="enterprise-card-header">
                <h3 class="enterprise-card-title">Attribute Completeness Profile</h3>
                <span class="badge-info">Database Audit</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    completeness_df = compute_field_completeness()
    if not completeness_df.empty and total_records > 0:
        st.dataframe(
            completeness_df[["Field", "Total Records", "Populated", "Missing", "Completeness %"]],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("ℹ️ No data yet — import a file to get started.")

with tab_col2:
    st.markdown(
        """
        <div class="enterprise-card" style="padding-bottom: 8px;">
            <div class="enterprise-card-header">
                <h3 class="enterprise-card-title">Recent Ingestion Batches</h3>
                <span class="badge-success">Audit Trail</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    batches_df = fetch_dataframe("""
        SELECT id AS "Batch ID", filename AS "Filename", total_records AS "Records",
               status AS "Status", imported_at AS "Timestamp"
        FROM import_batches 
        ORDER BY id DESC LIMIT 6
    """)
    if not batches_df.empty and total_records > 0:
        st.dataframe(batches_df, use_container_width=True, hide_index=True)
    else:
        st.info("ℹ️ No data yet — import a file to get started.")

# -----------------------------------------------------------------------------
# 6. Minimal Unobtrusive Status Footer
# -----------------------------------------------------------------------------
st.markdown(
    f"""
    <div style="text-align: center; color: #475569; font-size: 0.8rem; font-weight: 500; margin-top: 24px; padding-top: 14px; border-top: 1px solid #cbd5e1;">
        Database Status: <span style="color: {'#15803d' if db_ok else '#dc2626'}; font-weight: 700;">{'Connected' if db_ok else 'Disconnected'}</span>
        • SQLite v3 • Storage: <strong>{db_stats['db_size_kb']} KB</strong>
    </div>
    """,
    unsafe_allow_html=True
)
