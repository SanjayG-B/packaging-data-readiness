"""
Page 4: Data Validation
Deterministic rule-based quality auditing across all ingested packaging records.
"""

import streamlit as st
import pandas as pd
from database.db import fetch_dataframe, get_db_summary
from modules.ui_theme import apply_enterprise_theme, render_sidebar_header, render_page_header, render_empty_state
from modules.validation_engine import ValidationEngine

st.set_page_config(page_title="Data Validation | Packaging Readiness", page_icon="📦", layout="wide")
apply_enterprise_theme()
render_sidebar_header()

render_page_header(
    title="Data Quality & Integrity Validation",
    subtitle="Rule-based auditing to detect missing mandatory values, out-of-range metrics, and formatting anomalies.",
    badge_text="Quality Assurance",
    badge_type="info"
)

tab_audit, tab_rules = st.tabs(["🛡️ Validation Audit", "📜 Active Rule Dictionary"])

with tab_audit:
    db_stats = get_db_summary()
    total_records = db_stats["total_records"]

    if total_records == 0:
        render_empty_state(
            title="No Records Available for Validation",
            description="Please import packaging records before initiating the quality validation engine.",
            icon="🛡️"
        )
    else:
        # Audit Trigger Bar
        col_run1, col_run2 = st.columns([3, 1])
        with col_run1:
            st.markdown(
                """
                <div style="background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 8px; padding: 16px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);">
                    <div style="font-weight: 700; color: #0f172a; margin-bottom: 4px; font-size: 0.98rem;">Automated Integrity Audit</div>
                    <div style="font-size: 0.88rem; color: #334155; font-weight: 500;">
                        Runs all 11 active validation rules across packaging records and persists findings in the audit database.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        with col_run2:
            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            run_btn = st.button("▶ Run Full Validation Audit", use_container_width=True)

        if run_btn:
            with st.spinner("Executing rule engine against packaging records..."):
                engine = ValidationEngine()
                results = engine.run_validation()
                st.success(
                    f"Audit complete: Evaluated {results['total_records']} records. "
                    f"Identified {results['errors']} errors, {results['warnings']} warnings, {results['info']} notices."
                )

        # Current Validation Findings
        findings_df = fetch_dataframe("""
            SELECT 
                v.id,
                v.severity AS "Severity",
                v.rule_code AS "Rule Code",
                v.field_name AS "Affected Field",
                v.message AS "Validation Finding",
                p.packaging_id AS "Packaging ID",
                p.product_name AS "Product Name",
                v.created_at AS "Audited At"
            FROM validation_results v
            JOIN packaging_records p ON v.record_id = p.id
            ORDER BY CASE v.severity WHEN 'ERROR' THEN 1 WHEN 'WARNING' THEN 2 ELSE 3 END, v.id ASC
        """)

        # KPI summary
        err_count = len(findings_df[findings_df["Severity"] == "ERROR"])
        warn_count = len(findings_df[findings_df["Severity"] == "WARNING"])
        info_count = len(findings_df[findings_df["Severity"] == "INFO"])

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Total Findings", f"{len(findings_df):,}")
        with m2:
            st.metric("Critical Errors", f"{err_count:,}", delta=f"-{err_count}" if err_count > 0 else "0", delta_color="inverse")
        with m3:
            st.metric("Warnings", f"{warn_count:,}", delta=f"-{warn_count}" if warn_count > 0 else "0", delta_color="inverse")
        with m4:
            st.metric("Informational Notices", f"{info_count:,}")

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

        if findings_df.empty:
            st.success("🎉 No validation issues detected! Either all records satisfy active rules or audit has not been run.")
        else:
            # Filter findings
            f_col1, f_col2 = st.columns([1, 2])
            with f_col1:
                sev_filter = st.multiselect("Filter by Severity", ["ERROR", "WARNING", "INFO"], default=["ERROR", "WARNING"])
            with f_col2:
                field_filter = st.text_input("Filter by Field or Keyword", placeholder="e.g. weight, dimensions, packaging_id")

            filtered_findings = findings_df.copy()
            if sev_filter:
                filtered_findings = filtered_findings[filtered_findings["Severity"].isin(sev_filter)]
            if field_filter:
                term = field_filter.strip().lower()
                filtered_findings = filtered_findings[
                    filtered_findings["Affected Field"].str.lower().str.contains(term) |
                    filtered_findings["Validation Finding"].str.lower().str.contains(term) |
                    filtered_findings["Packaging ID"].str.lower().str.contains(term)
                ]

            st.dataframe(
                filtered_findings[["Severity", "Rule Code", "Packaging ID", "Product Name", "Affected Field", "Validation Finding"]],
                use_container_width=True,
                hide_index=True
            )

with tab_rules:
    st.markdown("### Configured Validation Rule Repository")
    st.write("The platform evaluates data against these deterministically enforced rules:")
    rules_df = fetch_dataframe("""
        SELECT rule_code AS "Rule Code", rule_name AS "Rule Name", field_name AS "Target Field", 
               severity AS "Severity", description AS "Rule Description", is_active AS "Active"
        FROM validation_rules
        ORDER BY CASE severity WHEN 'ERROR' THEN 1 WHEN 'WARNING' THEN 2 ELSE 3 END
    """)
    st.dataframe(rules_df, use_container_width=True, hide_index=True)
