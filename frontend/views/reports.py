"""
Reports View — Section 7: Data Governance & Audit Reports
Generates audit-ready reports, CSV/Excel data exports, and supplier discrepancy manifests.
"""

import streamlit as st
import pandas as pd
from database.db import fetch_dataframe, get_db_summary
from modules.ui_theme import render_page_header, render_empty_state
from modules.report_generator import generate_packaging_audit_export, generate_validation_issues_export


def render_reports_view():
    """Renders the Governance Reports and Data Export hub."""
    render_page_header(
        title="Data Governance & Audit Reports",
        subtitle="Export catalog specifications, supplier discrepancy manifests, and regulatory audit summaries.",
        badge_text="Report Generator",
        badge_type="info"
    )

    db_stats = get_db_summary()
    total_records = db_stats["total_records"]

    if total_records == 0:
        render_empty_state(
            title="No Catalog Data Available for Reporting",
            description="Data exports and compliance manifests will become active once packaging records are uploaded.",
            icon="📑"
        )
    else:
        col_rep1, col_rep2 = st.columns(2)

        with col_rep1:
            st.markdown(
                """
                <div class="enterprise-card">
                    <div class="enterprise-card-header">
                        <h3 class="enterprise-card-title">Full Packaging Catalog Export</h3>
                        <span class="badge-success">Audit Complete</span>
                    </div>
                    <p style="font-size: 0.9rem; color: var(--text-body); line-height: 1.55; font-weight: 500;">
                        Download the complete packaging inventory with canonical field mappings, 
                        source batch associations, dimensions, and circularity indicators.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

            csv_data, excel_data = generate_packaging_audit_export()

            dl_col1, dl_col2 = st.columns(2)
            with dl_col1:
                st.download_button(
                    label="📥 Download CSV Catalog",
                    data=csv_data,
                    file_name="packaging_catalog_export.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            with dl_col2:
                st.download_button(
                    label="📥 Download Excel (.xlsx)",
                    data=excel_data,
                    file_name="packaging_catalog_export.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )

        with col_rep2:
            st.markdown(
                """
                <div class="enterprise-card">
                    <div class="enterprise-card-header">
                        <h3 class="enterprise-card-title">Supplier Discrepancy Manifest</h3>
                        <span class="badge-warning">Action Items</span>
                    </div>
                    <p style="font-size: 0.9rem; color: var(--text-body); line-height: 1.55; font-weight: 500;">
                        Generate an issue manifest containing all validation errors and warnings. 
                        Used to request missing technical specifications directly from packaging converters.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )

            issues_csv = generate_validation_issues_export()
            st.download_button(
                label="⚠️ Download Discrepancy Manifest (CSV)",
                data=issues_csv,
                file_name="packaging_discrepancy_manifest.csv",
                mime="text/csv",
                use_container_width=True
            )

        st.markdown("---")
        st.markdown("### Executive Governance Summary Preview")

        summary_preview = fetch_dataframe("""
            SELECT 
                p.packaging_id AS "Packaging ID",
                p.product_name AS "Product Name",
                p.material_type AS "Material Substrate",
                p.weight_g AS "Weight (g)",
                p.recycled_content_pct AS "PCR %",
                p.supplier_name AS "Supplier",
                (SELECT COUNT(*) FROM validation_results v WHERE v.record_id = p.id) AS "Active Issues"
            FROM packaging_records p
            ORDER BY "Active Issues" DESC, p.id ASC
            LIMIT 10
        """)

        if summary_preview.empty:
            render_empty_state(
                title="No Catalog Records Available",
                description="Import catalog data to review the executive governance summary.",
                icon="📊"
            )
        else:
            def render_active_issues_pill(count) -> str:
                try:
                    c = int(count)
                except (ValueError, TypeError):
                    c = 0
                if c == 0:
                    return '<span style="display:inline-block; padding: 2px 10px; border-radius: 9999px; background-color: #167653; color: #FFFFFF; font-weight: 700; font-size: 0.78rem;">✓ 0</span>'
                elif c in (1, 2):
                    return f'<span style="display:inline-block; padding: 2px 10px; border-radius: 9999px; background-color: #F0B44C; color: #182433; font-weight: 700; font-size: 0.78rem;">{c}</span>'
                else:
                    return f'<span style="display:inline-block; padding: 2px 10px; border-radius: 9999px; background-color: #D95757; color: #FFFFFF; font-weight: 700; font-size: 0.78rem;">{c}</span>'

            display_preview = summary_preview.copy()
            for col in ["Product Name", "Material Substrate", "Weight (g)", "PCR %", "Supplier"]:
                if col in display_preview.columns:
                    display_preview[col] = display_preview[col].apply(
                        lambda v: '<span style="color: var(--text-muted);">—</span>' if (v is None or pd.isna(v) or str(v).strip().lower() in ("nan", "none", "null", "")) else v
                    )
            display_preview["Active Issues"] = display_preview["Active Issues"].apply(render_active_issues_pill)

            table_html = display_preview.to_html(escape=False, index=False)
            st.markdown(
                f"""
                <div style="background: var(--card-bg); border: 1px solid var(--card-border); border-radius: 8px; overflow-x: auto; box-shadow: var(--card-shadow); margin-top: 14px;">
                    <style>
                        .rep-table-container table {{
                            width: 100%;
                            border-collapse: collapse;
                            font-family: 'Inter', -apple-system, sans-serif;
                            font-size: 0.88rem;
                            color: var(--text-body);
                        }}
                        .rep-table-container th {{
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
                        .rep-table-container td {{
                            padding: 12px 14px;
                            border-bottom: 1px solid var(--card-border);
                            vertical-align: middle;
                        }}
                        .rep-table-container tr:hover {{
                            background-color: var(--table-hover-bg);
                        }}
                    </style>
                    <div class="rep-table-container">
                        {table_html}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
