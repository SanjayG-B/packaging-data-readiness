"""
Readiness Assessment View — Section 5: Digital Packaging Readiness Assessment
Evaluates digital packaging readiness across 5 structural dimensions
using objective mathematical scoring based on actual catalog completeness.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from database.db import fetch_dataframe, get_db_summary
from modules.ui_theme import render_page_header, render_empty_state, apply_plotly_theme, render_readiness_hero_card, get_current_theme
from modules.scoring_engine import ReadinessScoringEngine


def _dimension_tier_color(score: float) -> str:
    """Map a 0-100 dimension score to its readiness tier accent color."""
    if float(score) >= 90.0:
        return "#20C997"  # Strong
    if float(score) >= 75.0:
        return "#F0B44C"  # Needs Attention
    return "#D97757"  # Weak


def render_readiness_assessment_view():
    """Renders the Readiness Assessment evaluation interface and scoring framework."""
    render_page_header(
        title="Digital Packaging Readiness Assessment",
        subtitle="Evaluate your catalog's preparedness for digital product passports, automated supply chain exchange, and sustainability reporting.",
        badge_text="Readiness Engine",
        badge_type="info"
    )

    tab_assess, tab_framework, tab_runs = st.tabs(["🎯 Run Assessment", "📐 Scoring Framework", "📜 Assessment History"])

    with tab_assess:
        db_stats = get_db_summary()
        total_records = db_stats["total_records"]

        if total_records == 0:
            render_empty_state(
                title="No Records Available to Assess",
                description="Import packaging data to evaluate organizational digital readiness across completeness, physical, and circularity dimensions.",
                icon="🎯"
            )
        else:
            col_t1, col_t2 = st.columns([3, 1])
            with col_t1:
                run_name = st.text_input("Assessment Run Identifier", value="Annual Catalog Audit 2026")
            with col_t2:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                eval_btn = st.button("▶ Calculate Readiness Index", type="primary", use_container_width=True)

            if eval_btn:
                with st.spinner("Computing dimensional scores from current packaging records..."):
                    engine = ReadinessScoringEngine()
                    res = engine.evaluate_readiness(run_name=run_name)
                    st.success(f"Assessment completed! Overall Digital Readiness Score: {res['overall_score']}% ({res['readiness_level']})")

            # Check latest assessment run from database
            latest_run_df = fetch_dataframe("""
                SELECT id, run_name, total_records_assessed, overall_score, readiness_level, executed_at
                FROM assessment_runs ORDER BY id DESC LIMIT 1
            """)

            # Check latest import timestamp
            batch_time_df = fetch_dataframe(
                "SELECT MAX(imported_at) as last_import FROM import_batches WHERE status != 'deleted'"
            )
            last_import_time = ""
            if not batch_time_df.empty and pd.notna(batch_time_df.iloc[0]["last_import"]):
                last_import_time = str(batch_time_df.iloc[0]["last_import"])

            pkg_time_df = fetch_dataframe(
                "SELECT MAX(created_at) as last_created FROM packaging_records"
            )
            if not pkg_time_df.empty and pd.notna(pkg_time_df.iloc[0]["last_created"]):
                pkg_created = str(pkg_time_df.iloc[0]["last_created"])
                if pkg_created > last_import_time:
                    last_import_time = pkg_created

            # Determine if latest assessment is fresh and valid for the current catalog
            is_assessment_fresh = False
            if not latest_run_df.empty:
                last_assessment_time = str(latest_run_df.iloc[0]["executed_at"])
                rec_assessed = int(latest_run_df.iloc[0]["total_records_assessed"]) if pd.notna(latest_run_df.iloc[0].get("total_records_assessed")) else total_records

                is_stale = False
                if last_import_time and (last_import_time > last_assessment_time):
                    is_stale = True
                elif rec_assessed != total_records:
                    is_stale = True

                if not is_stale:
                    is_assessment_fresh = True

            # If fresh: Auto-display result on page load with Hero Circular Ring Card
            if is_assessment_fresh:
                run_row = latest_run_df.iloc[0]
                run_id = int(run_row["id"])
                overall_score = float(run_row["overall_score"])
                level_str = str(run_row["readiness_level"])
                calc_time = str(run_row["executed_at"])[:19]
                assessed_cnt = int(run_row["total_records_assessed"])

                render_readiness_hero_card(
                    score_pct=overall_score,
                    kicker="Overall Readiness Score",
                    title=level_str,
                    assessed_text=f"Assessed Records: {assessed_cnt:,}",
                    subtitle_text=f"● Last calculated: {calc_time} (Current Valid Result for {assessed_cnt:,} records)",
                )

                st.markdown("---")
                st.markdown("### Dimension Breakdown")

                dim_scores_df = fetch_dataframe("""
                    SELECT dimension AS "Dimension", score AS "Score", coverage_pct AS "Coverage (%)", summary AS "Summary"
                    FROM assessment_dimension_scores
                    WHERE assessment_run_id = ?
                    ORDER BY id ASC
                """, (run_id,))

                if not dim_scores_df.empty:
                    chart_col, table_col = st.columns([3, 2])
                    with chart_col:
                        is_dark_theme = get_current_theme() == "dark"
                        tier_colors = [_dimension_tier_color(s) for s in dim_scores_df["Score"]]

                        st.markdown(
                            """
                            <div class="dim-breakdown-marker" style="display:flex; flex-wrap:wrap; align-items:center; gap:14px; font-size:0.75rem; font-weight:500; color:var(--text-muted); margin:2px 0 4px 2px;">
                                <span style="display:inline-flex; align-items:center; gap:5px;">
                                    <span style="width:8px; height:8px; border-radius:50%; background:#20C997; display:inline-block;"></span>
                                    <span>90%+ Strong</span>
                                </span>
                                <span style="display:inline-flex; align-items:center; gap:5px;">
                                    <span style="width:8px; height:8px; border-radius:50%; background:#F0B44C; display:inline-block;"></span>
                                    <span>75–89% Needs Attention</span>
                                </span>
                                <span style="display:inline-flex; align-items:center; gap:5px;">
                                    <span style="width:8px; height:8px; border-radius:50%; background:#D97757; display:inline-block;"></span>
                                    <span>&lt;75% Weak</span>
                                </span>
                                <svg width="0" height="0" style="position:absolute;width:0;height:0;overflow:hidden;pointer-events:none;" aria-hidden="true">
                                    <defs>
                                        <linearGradient id="dimGradStrong" x1="0%" y1="0%" x2="100%" y2="0%">
                                            <stop offset="0%" stop-color="#0E8F6E" />
                                            <stop offset="55%" stop-color="#20C997" />
                                            <stop offset="100%" stop-color="#55D6BE" />
                                        </linearGradient>
                                        <linearGradient id="dimGradNeeds" x1="0%" y1="0%" x2="100%" y2="0%">
                                            <stop offset="0%" stop-color="#C98A1E" />
                                            <stop offset="55%" stop-color="#F0B44C" />
                                            <stop offset="100%" stop-color="#F7CE7D" />
                                        </linearGradient>
                                        <linearGradient id="dimGradWeak" x1="0%" y1="0%" x2="100%" y2="0%">
                                            <stop offset="0%" stop-color="#A84E32" />
                                            <stop offset="55%" stop-color="#D97757" />
                                            <stop offset="100%" stop-color="#E99E84" />
                                        </linearGradient>
                                    </defs>
                                </svg>
                            </div>
                            <style>
                                div[data-testid="stElementContainer"]:has(.dim-breakdown-marker) + div[data-testid="stElementContainer"] .barlayer .bars .point path[style*="32, 201, 151"],
                                div[data-testid="stElementContainer"]:has(.dim-breakdown-marker) + div[data-testid="stElementContainer"] .barlayer .bars .point path[style*="#20c997" i],
                                div.element-container:has(.dim-breakdown-marker) + div.element-container .barlayer .bars .point path[style*="32, 201, 151"],
                                div.element-container:has(.dim-breakdown-marker) + div.element-container .barlayer .bars .point path[style*="#20c997" i] {
                                    fill: url(#dimGradStrong) !important;
                                    transition: opacity 0.15s ease;
                                }
                                div[data-testid="stElementContainer"]:has(.dim-breakdown-marker) + div[data-testid="stElementContainer"] .barlayer .bars .point path[style*="240, 180, 76"],
                                div[data-testid="stElementContainer"]:has(.dim-breakdown-marker) + div[data-testid="stElementContainer"] .barlayer .bars .point path[style*="#f0b44c" i],
                                div.element-container:has(.dim-breakdown-marker) + div.element-container .barlayer .bars .point path[style*="240, 180, 76"],
                                div.element-container:has(.dim-breakdown-marker) + div.element-container .barlayer .bars .point path[style*="#f0b44c" i] {
                                    fill: url(#dimGradNeeds) !important;
                                    transition: opacity 0.15s ease;
                                }
                                div[data-testid="stElementContainer"]:has(.dim-breakdown-marker) + div[data-testid="stElementContainer"] .barlayer .bars .point path[style*="217, 119, 87"],
                                div[data-testid="stElementContainer"]:has(.dim-breakdown-marker) + div[data-testid="stElementContainer"] .barlayer .bars .point path[style*="#d97757" i],
                                div.element-container:has(.dim-breakdown-marker) + div.element-container .barlayer .bars .point path[style*="217, 119, 87"],
                                div.element-container:has(.dim-breakdown-marker) + div.element-container .barlayer .bars .point path[style*="#d97757" i] {
                                    fill: url(#dimGradWeak) !important;
                                    transition: opacity 0.15s ease;
                                }
                                div[data-testid="stElementContainer"]:has(.dim-breakdown-marker) + div[data-testid="stElementContainer"] .barlayer .bars .point path:hover,
                                div.element-container:has(.dim-breakdown-marker) + div.element-container .barlayer .bars .point path:hover {
                                    opacity: 0.88;
                                }
                            </style>
                            """,
                            unsafe_allow_html=True
                        )

                        hover_bg = "#1C2738" if is_dark_theme else "#FFFFFF"
                        hover_border = "#2A3648" if is_dark_theme else "#D8E2DF"
                        hover_text = "#E8EDF2" if is_dark_theme else "#182433"

                        fig_dim = px.bar(
                            dim_scores_df,
                            x="Score",
                            y="Dimension",
                            orientation="h",
                            range_x=[0, 115],
                            text="Score"
                        )
                        fig_dim.update_traces(
                            marker_color=tier_colors,
                            marker_cornerradius=4,
                            marker_line_width=0,
                            texttemplate="%{x:.1f}%",
                            textposition="outside",
                            hovertemplate="<b>%{y}</b><br>Score: %{x:.1f}%<extra></extra>",
                        )
                        apply_plotly_theme(fig_dim, is_donut=False, orientation="h")
                        fig_dim.update_layout(
                            barcornerradius=4,
                            yaxis=dict(autorange="reversed"),
                            xaxis_title="Dimension Completeness (%)",
                            yaxis_title="",
                            showlegend=False,
                            hoverlabel=dict(
                                bgcolor=hover_bg,
                                bordercolor=hover_border,
                                font=dict(color=hover_text, size=12, family="Inter, sans-serif"),
                            ),
                        )
                        st.plotly_chart(fig_dim, use_container_width=True, config={"displayModeBar": False})

                    with table_col:
                        st.dataframe(
                            dim_scores_df[["Dimension", "Score", "Summary"]].rename(columns={"Score": "Score (%)"}),
                            use_container_width=True,
                            hide_index=True
                        )
            else:
                # Neutral/stale state: show empty/grey circular ring with N/A centered
                if latest_run_df.empty:
                    render_readiness_hero_card(
                        score_pct=None,
                        kicker="Overall Readiness Score",
                        title="No assessment run yet",
                        assessed_text=f"{total_records:,} records in catalog",
                        subtitle_text="Click Calculate Readiness Index to score current catalog.",
                    )
                else:
                    prior_row = latest_run_df.iloc[0]
                    prior_time = str(prior_row["executed_at"])[:16]
                    prior_score = float(prior_row["overall_score"])
                    prior_level = str(prior_row["readiness_level"])
                    prior_rec = int(prior_row["total_records_assessed"])
                    render_readiness_hero_card(
                        score_pct=None,
                        kicker="Overall Readiness Score",
                        title="Data changed — re-run assessment",
                        assessed_text=f"Last run on {prior_time}: {prior_score:.1f}% ({prior_level}) on {prior_rec:,} records",
                        subtitle_text=f"Click Calculate Readiness Index to score current {total_records:,} records.",
                    )

    with tab_framework:
        st.markdown("### Digital Packaging Readiness Maturity Framework")
        st.write(
            "The readiness engine evaluates packaging catalogs without synthetic estimates. "
            "Scores are computed deterministically based on real database presence and attribute validity."
        )

        levels = [
            {"Level": "Level 1", "Name": "Unstructured / Nascent", "Score Range": "< 25%", "Description": "Ad-hoc packaging records with significant missing IDs and undefined weights. Inadequate for digital reporting."},
            {"Level": "Level 2", "Name": "Formatted / Siloed", "Score Range": "25% - 49%", "Description": "Basic identification and weights present, but dimensional and resin-grade specifications are incomplete."},
            {"Level": "Level 3", "Name": "Structured / Verified", "Score Range": "50% - 74%", "Description": "Consistent 3D dimensions, polymer categories, and supplier linkages verified. Ready for baseline EPR accounting."},
            {"Level": "Level 4", "Name": "Integrated / Digital-Ready", "Score Range": "75% - 89%", "Description": "Certified post-consumer recycled (PCR) content and recyclability classifications documented across products."},
            {"Level": "Level 5", "Name": "Optimized / Automated Exchange", "Score Range": "≥ 90%", "Description": "Comprehensive digital product passport readiness with complete end-of-life guidance and supply chain traceability."}
        ]
        st.table(pd.DataFrame(levels))

    with tab_runs:
        st.markdown("### Historical Assessment Runs")
        st.caption("Point-in-time audit log of all prior assessment runs. Note: These represent historical snapshots, not necessarily the current live catalog state.")
        history_df = fetch_dataframe("""
            SELECT id AS "Run ID", run_name AS "Run Name", total_records_assessed AS "Records",
                   overall_score AS "Score (%)", readiness_level AS "Readiness Level", executed_at AS "Executed Timestamp"
            FROM assessment_runs ORDER BY id DESC
        """)
        if history_df.empty:
            st.caption("No historical assessment runs logged.")
        else:
            st.dataframe(history_df, use_container_width=True, hide_index=True)
