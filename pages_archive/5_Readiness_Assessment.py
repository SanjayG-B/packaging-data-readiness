"""
Page 5: Readiness Assessment
Evaluates digital packaging readiness across 5 structural dimensions
using objective mathematical scoring based on actual catalog completeness.
"""

import streamlit as st
import pandas as pd
from database.db import fetch_dataframe, get_db_summary
from modules.ui_theme import apply_enterprise_theme, render_sidebar_header, render_page_header, render_empty_state
from modules.scoring_engine import ReadinessScoringEngine

st.set_page_config(page_title="Readiness Assessment | Packaging Readiness", page_icon="📦", layout="wide")
apply_enterprise_theme()
render_sidebar_header()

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
        # Trigger assessment
        col_t1, col_t2 = st.columns([3, 1])
        with col_t1:
            run_name = st.text_input("Assessment Run Identifier", value="Annual Catalog Audit 2026")
        with col_t2:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            eval_btn = st.button("▶ Calculate Readiness Index", use_container_width=True)

        if eval_btn:
            with st.spinner("Computing dimensional scores from database attributes..."):
                engine = ReadinessScoringEngine()
                res = engine.evaluate_readiness(run_name=run_name)
                st.success(f"Assessment completed! Overall Digital Readiness Score: {res['overall_score']}% ({res['readiness_level']})")

        # Fetch latest assessment
        latest_run_df = fetch_dataframe("""
            SELECT id, run_name, total_records_assessed, overall_score, readiness_level, executed_at
            FROM assessment_runs ORDER BY id DESC LIMIT 1
        """)

        if not latest_run_df.empty:
            run_row = latest_run_df.iloc[0]
            run_id = run_row["id"]
            overall_score = run_row["overall_score"]
            level_str = run_row["readiness_level"]

            st.markdown("---")
            # Executive Score Card
            c_score, c_level, c_records = st.columns([1, 1, 1])
            with c_score:
                st.metric("Overall Readiness Score", f"{overall_score}%", help="Weighted aggregate across all 5 dimensions.")
            with c_level:
                st.metric("Maturity Level", level_str)
            with c_records:
                st.metric("Assessed Records", f"{run_row['total_records_assessed']:,}", help=f"Evaluated on {run_row['executed_at']}")

            st.markdown("### Dimension Breakdown")
            dim_scores_df = fetch_dataframe("""
                SELECT dimension AS "Dimension", score AS "Score (%)", coverage_pct AS "Coverage (%)", summary AS "Summary"
                FROM assessment_dimension_scores
                WHERE assessment_run_id = ?
            """, (run_id,))

            if not dim_scores_df.empty:
                for _, row in dim_scores_df.iterrows():
                    d_col1, d_col2 = st.columns([1, 2])
                    with d_col1:
                        st.markdown(f"**{row['Dimension']}**")
                        st.caption(row["Summary"])
                    with d_col2:
                        score_val = float(row["Score (%)"])
                        st.progress(score_val / 100.0)
                        st.write(f"**{score_val}%** Attribute Completeness")
                    st.markdown("<hr style='margin: 8px 0; border: none; border-top: 1px solid #f1f5f9;'/>", unsafe_allow_html=True)
        else:
            st.info("No assessment has been calculated yet. Click **Calculate Readiness Index** above to evaluate your data.")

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
    st.markdown("### Historic Assessment Runs")
    history_df = fetch_dataframe("""
        SELECT id AS "Run ID", run_name AS "Run Name", total_records_assessed AS "Records",
               overall_score AS "Score (%)", readiness_level AS "Readiness Level", executed_at AS "Executed Timestamp"
        FROM assessment_runs ORDER BY id DESC
    """)
    if history_df.empty:
        st.caption("No historic assessment runs logged.")
    else:
        st.dataframe(history_df, use_container_width=True, hide_index=True)
