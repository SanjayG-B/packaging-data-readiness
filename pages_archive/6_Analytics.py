"""
Page 6: Analytics
Interactive Plotly visual analytics covering packaging material mixes,
weight envelopes, and digital completeness distributions.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from database.db import fetch_dataframe, get_db_summary
from modules.ui_theme import apply_enterprise_theme, render_sidebar_header, render_page_header, render_empty_state
from modules.gap_analysis import compute_field_completeness

st.set_page_config(page_title="Analytics | Packaging Readiness", page_icon="📦", layout="wide")
apply_enterprise_theme()
render_sidebar_header()

render_page_header(
    title="Packaging Portfolio Analytics",
    subtitle="Interactive data visualizations of substrate distributions, weight profiles, and completeness distributions.",
    badge_text="Visual Intelligence",
    badge_type="info"
)

db_stats = get_db_summary()
total_records = db_stats["total_records"]

if total_records == 0:
    render_empty_state(
        title="No Catalog Data to Visualize",
        description="Analytics charts will automatically render once packaging records are uploaded via Data Import.",
        icon="📈"
    )
else:
    records_df = fetch_dataframe("""
        SELECT packaging_id, product_name, packaging_category, material_type, 
               material_grade, weight_g, length_mm, width_mm, height_mm, 
               recycled_content_pct, supplier_name
        FROM packaging_records
    """)

    # Row 1: Category & Material Distribution
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown(
            """
            <div class="enterprise-card">
                <div class="enterprise-card-header">
                    <h3 class="enterprise-card-title">Packaging Category Distribution</h3>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        cat_counts = records_df["packaging_category"].fillna("Unassigned").value_counts().reset_index()
        cat_counts.columns = ["Category", "Count"]

        fig_cat = px.pie(
            cat_counts,
            names="Category",
            values="Count",
            hole=0.45,
            color_discrete_sequence=["#2563eb", "#3b82f6", "#60a5fa", "#93c5fd", "#cbd5e1"]
        )
        fig_cat.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=300)
        st.plotly_chart(fig_cat, use_container_width=True)

    with chart_col2:
        st.markdown(
            """
            <div class="enterprise-card">
                <div class="enterprise-card-header">
                    <h3 class="enterprise-card-title">Primary Substrate Material Breakdown</h3>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        mat_counts = records_df["material_type"].fillna("Unspecified").value_counts().reset_index()
        mat_counts.columns = ["Material", "Count"]

        fig_mat = px.bar(
            mat_counts,
            x="Count",
            y="Material",
            orientation="h",
            color_discrete_sequence=["#1d4ed8"]
        )
        fig_mat.update_layout(
            margin=dict(t=10, b=10, l=10, r=10),
            height=300,
            yaxis=dict(autorange="reversed"),
            xaxis_title="Record Count",
            yaxis_title=""
        )
        st.plotly_chart(fig_mat, use_container_width=True)

    # Row 2: Weight & Dimensional Profiles
    chart_col3, chart_col4 = st.columns(2)

    with chart_col3:
        st.markdown(
            """
            <div class="enterprise-card">
                <div class="enterprise-card-header">
                    <h3 class="enterprise-card-title">Unit Weight Distribution (grams)</h3>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        weight_valid = records_df[records_df["weight_g"].notna() & (records_df["weight_g"] > 0)]
        if not weight_valid.empty:
            fig_weight = px.histogram(
                weight_valid,
                x="weight_g",
                color="packaging_category",
                nbins=20,
                color_discrete_sequence=["#2563eb", "#10b981", "#f59e0b", "#64748b"]
            )
            fig_weight.update_layout(
                margin=dict(t=10, b=10, l=10, r=10),
                height=320,
                xaxis_title="Weight (g)",
                yaxis_title="Items",
                legend_title="Category"
            )
            st.plotly_chart(fig_weight, use_container_width=True)
        else:
            st.info("No valid weight data populated.")

    with chart_col4:
        st.markdown(
            """
            <div class="enterprise-card">
                <div class="enterprise-card-header">
                    <h3 class="enterprise-card-title">Attribute Completeness Heatmap</h3>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        comp_df = compute_field_completeness()
        if not comp_df.empty:
            fig_comp = px.bar(
                comp_df,
                x="Completeness %",
                y="Field",
                orientation="h",
                color="Completeness %",
                color_continuous_scale=["#ef4444", "#f59e0b", "#10b981"],
                range_color=[0, 100]
            )
            fig_comp.update_layout(
                margin=dict(t=10, b=10, l=10, r=10),
                height=320,
                yaxis=dict(autorange="reversed"),
                xaxis_title="Completeness (%)",
                yaxis_title="",
                coloraxis_showscale=False
            )
            st.plotly_chart(fig_comp, use_container_width=True)
