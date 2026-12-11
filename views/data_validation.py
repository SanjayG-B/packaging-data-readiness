"""
Data Validation View — Section 4: Data Quality & Integrity Validation
Deterministic rule-based quality auditing across all ingested packaging records.
"""

import streamlit as st
import pandas as pd
from database.db import fetch_dataframe, get_db_summary
from modules.ui_theme import render_page_header, render_empty_state, render_severity_pill
from modules.validation_engine import ValidationEngine, evaluate_ppwr_plastic_alignment


def render_data_validation_view():
    """Renders the Data Validation audit and rule dictionary interface."""
    render_page_header(
        title="Data Quality & Integrity Validation",
        subtitle="Rule-based auditing to detect missing mandatory values, out-of-range metrics, and formatting anomalies.",
        badge_text="Quality Assurance",
        badge_type="info"
    )

    tab_audit, tab_rules, tab_ppwr = st.tabs(["🛡️ Validation Audit", "📜 Active Rule Dictionary", "🌿 PPWR Alignment"])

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
            col_run1, col_run2 = st.columns([3, 1])
            with col_run1:
                st.markdown(
                    """
                    <div style="background: var(--card-bg); border: 1.5px solid var(--card-border); border-radius: 8px; padding: 16px; height: auto; min-height: 0; box-sizing: border-box; margin-bottom: 0.65rem; box-shadow: var(--card-shadow);">
                        <div style="font-weight: 700; color: var(--text-heading); font-size: 0.98rem;">Automated Integrity Audit</div>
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

            err_count = len(findings_df[findings_df["Severity"] == "ERROR"])
            warn_count = len(findings_df[findings_df["Severity"] == "WARNING"])

            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric("Total Findings", f"{err_count + warn_count:,}")
            with m2:
                st.metric("Critical Errors", f"{err_count:,}", delta=f"-{err_count}" if err_count > 0 else "0", delta_color="inverse")
            with m3:
                st.metric("Warnings", f"{warn_count:,}", delta=f"-{warn_count}" if warn_count > 0 else "0", delta_color="inverse")

            st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

            if findings_df.empty:
                st.success("🎉 No validation issues detected! Either all records satisfy active rules or audit has not been run.")
            else:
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

                findings_to_show = filtered_findings[["Severity", "Rule Code", "Packaging ID", "Product Name", "Affected Field", "Validation Finding"]].copy()
                if not findings_to_show.empty:
                    display_findings = findings_to_show.copy()
                    display_findings["Severity"] = display_findings["Severity"].apply(render_severity_pill)
                    table_html = display_findings.to_html(escape=False, index=False)
                    st.markdown(
                        f"""
                        <div style="background: var(--card-bg); border: 1px solid var(--card-border); border-radius: 8px; overflow-x: auto; box-shadow: var(--card-shadow); margin-top: 14px;">
                            <style>
                                .val-table-container table {{
                                    width: 100%;
                                    border-collapse: collapse;
                                    font-family: 'Inter', -apple-system, sans-serif;
                                    font-size: 0.88rem;
                                    color: var(--text-body);
                                }}
                                .val-table-container th {{
                                    background-color: var(--table-header-bg);
                                    color: var(--text-heading);
                                    font-weight: 700;
                                    text-align: left;
                                    padding: 12px 14px;
                                    border-bottom: 2px solid var(--card-border);
                                    font-size: 0.82rem;
                                    letter-spacing: 0.02em;
                                    text-transform: uppercase;
                                }}
                                .val-table-container td {{
                                    padding: 12px 14px;
                                    border-bottom: 1px solid var(--card-border);
                                    vertical-align: middle;
                                }}
                                .val-table-container tr:hover {{
                                    background-color: var(--table-hover-bg);
                                }}
                            </style>
                            <div class="val-table-container">
                                {table_html}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                else:
                    st.info("No validation findings match your current filter criteria.")

    with tab_rules:
        st.markdown("### Configured Validation Rule Repository")
        st.write("The platform evaluates data against these deterministically enforced rules:")
        rules_df = fetch_dataframe("""
            SELECT rule_code AS "Rule Code", rule_name AS "Rule Name", field_name AS "Target Field", 
                   severity AS "Severity", description AS "Rule Description", is_active AS "Active"
            FROM validation_rules
            ORDER BY CASE severity WHEN 'ERROR' THEN 1 WHEN 'WARNING' THEN 2 ELSE 3 END
        """)
        display_rules = rules_df.copy()
        display_rules["Severity"] = display_rules["Severity"].apply(render_severity_pill)
        display_rules["Active"] = display_rules["Active"].apply(
            lambda a: '<span class="badge-success" style="padding: 2px 8px; border-radius: 9999px;">Active</span>' if a else '<span class="badge-error" style="padding: 2px 8px; border-radius: 9999px;">Inactive</span>'
        )
        rules_html = display_rules.to_html(escape=False, index=False)
        st.markdown(
            f"""
            <div style="background: var(--card-bg); border: 1px solid var(--card-border); border-radius: 8px; overflow-x: auto; box-shadow: var(--card-shadow); margin-top: 14px;">
                <style>
                    .rules-table-container table {{
                        width: 100%;
                        border-collapse: collapse;
                        font-family: 'Inter', -apple-system, sans-serif;
                        font-size: 0.88rem;
                        color: var(--text-body);
                    }}
                    .rules-table-container th {{
                        background-color: var(--table-header-bg);
                        color: var(--text-heading);
                        font-weight: 700;
                        text-align: left;
                        padding: 12px 14px;
                        border-bottom: 2px solid var(--card-border);
                        font-size: 0.82rem;
                        letter-spacing: 0.02em;
                        text-transform: uppercase;
                    }}
                    .rules-table-container td {{
                        padding: 12px 14px;
                        border-bottom: 1px solid var(--card-border);
                        vertical-align: middle;
                    }}
                    .rules-table-container tr:hover {{
                        background-color: var(--table-hover-bg);
                    }}
                </style>
                <div class="rules-table-container">
                    {rules_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with tab_ppwr:
        st.caption(
            "Core Identification, Circularity & Environmental Data, and Supply Chain Traceability dimensions are informed by "
            "directional alignment with the EU Packaging and Packaging Waste Regulation (PPWR) on recyclability, recycled content, and traceability."
        )

        ppwr_db_stats = get_db_summary()
        if ppwr_db_stats["total_records"] == 0:
            render_empty_state(
                title="No Records Available for PPWR Alignment",
                description="Please import packaging records to evaluate plastic packaging recycled content alignment.",
                icon="🌿"
            )
        else:
            col_ppwr_hdr, col_ppwr_btn = st.columns([3, 1])
            with col_ppwr_hdr:
                st.markdown("### Below PPWR Threshold (Plastic, <30% Recycled Content)")
            with col_ppwr_btn:
                st.button("↻ Check PPWR Alignment", key="btn_check_ppwr_alignment", use_container_width=True)

            records_df = fetch_dataframe(
                "SELECT id, packaging_id, product_name, material_type, recycled_content_pct FROM packaging_records ORDER BY id ASC"
            )
            ppwr_res = evaluate_ppwr_plastic_alignment(records_df)
            below_df = ppwr_res["below_target_df"]

            if below_df.empty:
                st.markdown(
                    """
                    <div style="background: var(--card-bg); border: 1px solid var(--ppwr-banner-border); border-radius: 6px; padding: 0.65rem 0.9rem; color: var(--color-success-text); font-size: 0.78rem; font-weight: 600;">
                        All applicable plastic packaging records meet the PPWR-aligned 30% recycled content target.
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            else:
                ppwr_html = below_df.to_html(escape=True, index=False)
                st.markdown(
                    f"""
                    <div style="background: var(--card-bg); border: 1px solid var(--card-border); border-top: 3px solid var(--primary); border-radius: 8px; overflow-x: auto; box-shadow: var(--card-shadow); margin-top: 8px;">
                        <style>
                            .ppwr-table-container table {{
                                width: 100%;
                                border-collapse: collapse;
                                font-family: 'Inter', -apple-system, sans-serif;
                                color: var(--text-body);
                            }}
                            .ppwr-table-container th {{
                                background-color: var(--ppwr-header-bg);
                                color: var(--text-heading);
                                font-weight: 700;
                                text-align: left;
                                border-bottom: 2px solid var(--primary);
                                text-transform: uppercase;
                            }}
                            .ppwr-table-container td {{
                                border-bottom: 1px solid var(--card-border);
                                vertical-align: middle;
                            }}
                            .ppwr-table-container tr:hover {{
                                background-color: var(--table-hover-bg);
                            }}
                        </style>
                        <div class="ppwr-table-container">
                            {ppwr_html}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
