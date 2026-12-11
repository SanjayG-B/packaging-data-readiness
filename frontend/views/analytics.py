"""
Analytics View — Section 6: Packaging Portfolio Analytics
Interactive Plotly visual analytics covering packaging material mixes,
weight envelopes, and digital completeness distributions.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from database.db import fetch_dataframe, get_db_summary
from modules.ui_theme import render_page_header, render_empty_state, apply_plotly_theme, get_current_theme
from modules.gap_analysis import compute_field_completeness


MATERIAL_FAMILY_COLORS = {
    "Plastics": "#20C997",
    "Paper": "#F0B44C",
    "Glass": "#55D6BE",
    "Metal": "#7B93A8",
    "Wood": "#B8926A",
    "Other": "#8B98A8",
}


def _classify_material_family(material: str) -> str:
    """Maps a packaging material substrate string to its high-level material family."""
    m = str(material or "").strip().lower()
    if m in {"plastic", "pet", "hdpe", "ldpe", "pp"}:
        return "Plastics"
    if m in {"paper", "cardboard", "kraft", "corrugated"}:
        return "Paper"
    if m == "glass":
        return "Glass"
    if m in {"metal", "aluminium", "aluminum", "steel", "tin"}:
        return "Metal"
    if m == "wood":
        return "Wood"
    return "Other"


def render_analytics_view():
    """Renders the Portfolio Analytics visualizations."""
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
            is_dark_theme = (get_current_theme() == "dark")
            unassigned_color = "#8B98A8" if is_dark_theme else "#6B7785"
            cat_color_map = {
                "Primary": "#20C997",
                "Secondary": "#F0B44C",
                "Tertiary": "#0D5C4A",
                "Unassigned": unassigned_color,
            }

            fig_cat = px.pie(
                cat_counts,
                names="Category",
                values="Count",
                color="Category",
                hole=0.45,
                color_discrete_map=cat_color_map,
                color_discrete_sequence=["#20C997", "#F0B44C", "#0D5C4A", unassigned_color, "#55D6BE"]
            )
            apply_plotly_theme(fig_cat, is_donut=True)
            st.plotly_chart(fig_cat, use_container_width=True, config={"displayModeBar": False})

        with chart_col2:
            legend_items_html = "".join(
                f'<span style="display:inline-flex; align-items:center; gap:4px; font-size:0.68rem; color:var(--text-muted); font-weight:600;">'
                f'<span style="width:8px; height:8px; border-radius:2px; background:{MATERIAL_FAMILY_COLORS[fam]}; display:inline-block;"></span>'
                f'{fam}</span>'
                for fam in ["Plastics", "Paper", "Glass", "Metal", "Wood"]
            )
            st.markdown(
                f"""
                <div class="enterprise-card">
                    <div class="enterprise-card-header" style="flex-wrap: wrap; gap: 6px;">
                        <h3 class="enterprise-card-title">Primary Substrate Material Breakdown</h3>
                        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                            {legend_items_html}
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            mat_counts = records_df["material_type"].fillna("Unspecified").value_counts().reset_index()
            mat_counts.columns = ["Material", "Count"]
            mat_counts["Family"] = mat_counts["Material"].apply(_classify_material_family)
            family_color_map = dict(MATERIAL_FAMILY_COLORS)
            family_color_map["Other"] = unassigned_color

            fig_mat = px.bar(
                mat_counts,
                x="Count",
                y="Material",
                color="Family",
                orientation="h",
                color_discrete_map=family_color_map,
                category_orders={"Material": mat_counts["Material"].tolist()}
            )
            apply_plotly_theme(fig_mat, is_donut=False, orientation="h")
            fig_mat.update_layout(
                barmode="overlay",
                showlegend=False,
                yaxis=dict(autorange="reversed"),
                xaxis_title="Record Count",
                yaxis_title=""
            )
            st.plotly_chart(fig_mat, use_container_width=True, config={"displayModeBar": False})

        # Row 2: Weight & Dimensional Profiles
        chart_col3, chart_col4 = st.columns(2)

        with chart_col3:
            st.markdown(
                """
                <div class="enterprise-card weight-hist-marker">
                    <div class="enterprise-card-header">
                        <h3 class="enterprise-card-title">Unit Weight Distribution (grams)</h3>
                    </div>
                    <div style="font-size: 0.68rem; color: var(--text-muted); font-weight: 500; margin-top: 2px;">
                        Each bar represents the count of items within that weight range
                    </div>
                    <svg width="0" height="0" style="position:absolute;width:0;height:0;overflow:hidden;pointer-events:none;" aria-hidden="true">
                        <defs>
                            <linearGradient id="weightBarGrad" x1="0%" y1="100%" x2="0%" y2="0%">
                                <stop offset="0%" stop-color="#0E8F6E" />
                                <stop offset="50%" stop-color="#20C997" />
                                <stop offset="100%" stop-color="#55D6BE" />
                            </linearGradient>
                        </defs>
                    </svg>
                </div>
                <style>
                    div[data-testid="stElementContainer"]:has(.weight-hist-marker) + div[data-testid="stElementContainer"] .barlayer .bars .point path,
                    div.element-container:has(.weight-hist-marker) + div.element-container .barlayer .bars .point path {
                        fill: url(#weightBarGrad) !important;
                        transition: opacity 0.15s ease;
                    }
                    div[data-testid="stElementContainer"]:has(.weight-hist-marker) + div[data-testid="stElementContainer"] .barlayer .bars .point path:hover,
                    div.element-container:has(.weight-hist-marker) + div.element-container .barlayer .bars .point path:hover {
                        opacity: 0.88;
                    }
                </style>
                """,
                unsafe_allow_html=True
            )
            weight_valid = records_df[records_df["weight_g"].notna() & (records_df["weight_g"] > 0)]
            if not weight_valid.empty:
                fig_weight = px.histogram(
                    weight_valid,
                    x="weight_g",
                    nbins=20,
                    color_discrete_sequence=["#20C997"]
                )
                apply_plotly_theme(fig_weight, is_donut=False, orientation="v")
                grid_color = "#2A3648" if is_dark_theme else "#E1E8E5"
                y_grid_color = "rgba(148, 163, 184, 0.14)" if is_dark_theme else "rgba(24, 36, 51, 0.08)"
                hover_bg = "#1C2738" if is_dark_theme else "#FFFFFF"
                hover_border = "#2A3648" if is_dark_theme else "#D8E2DF"
                hover_text = "#E8EDF2" if is_dark_theme else "#182433"
                max_weight = float(weight_valid["weight_g"].max())
                fig_weight.update_traces(
                    marker_cornerradius=4,
                    marker_line_width=0,
                    hovertemplate="%{x}g: <b>%{y} items</b><extra></extra>",
                )
                fig_weight.update_layout(
                    xaxis_title="Weight (g)",
                    yaxis_title="Items",
                    showlegend=False,
                    bargap=0.08,
                    barcornerradius=4,
                    hoverlabel=dict(
                        bgcolor=hover_bg,
                        bordercolor=hover_border,
                        font=dict(color=hover_text, size=12, family="Inter, sans-serif"),
                    ),
                )
                fig_weight.update_xaxes(
                    showgrid=True,
                    gridcolor=grid_color,
                    gridwidth=1,
                    range=[0, max(10.0, max_weight * 1.05)],
                    tick0=0,
                    nticks=10,
                    zeroline=True,
                    zerolinecolor=grid_color,
                )
                fig_weight.update_yaxes(
                    showgrid=True,
                    gridcolor=y_grid_color,
                    gridwidth=1,
                )
                st.plotly_chart(fig_weight, use_container_width=True, config={"displayModeBar": False})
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
                    color_continuous_scale=["#D95757", "#F0B44C", "#20C997"],
                    range_color=[0, 100],
                    text="Completeness %"
                )
                fig_comp.update_traces(
                    texttemplate="%{x:.1f}%",
                    textposition="outside"
                )
                apply_plotly_theme(fig_comp, is_donut=False, orientation="h")
                fig_comp.update_layout(
                    yaxis=dict(autorange="reversed"),
                    xaxis=dict(range=[0, 115], title="Completeness (%)"),
                    yaxis_title="",
                    coloraxis_showscale=False
                )
                st.plotly_chart(fig_comp, use_container_width=True, config={"displayModeBar": False})
