"""
Page 7: Reports
Generates audit-ready reports, CSV/Excel data exports, and supplier discrepancy manifests.
"""

import streamlit as st
import pandas as pd
from database.db import fetch_dataframe, get_db_summary
from modules.ui_theme import apply_enterprise_theme, render_sidebar_header, render_page_header, render_empty_state
from modules.report_generator import generate_packaging_audit_export, generate_validation_issues_export

st.set_page_config(page_title="Reports | Packaging Readiness", page_icon="📦", layout="wide")
apply_enterprise_theme()
render_sidebar_header()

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
                <p style="font-size: 0.9rem; color: #1e293b; line-height: 1.55; font-weight: 500;">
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
                <p style="font-size: 0.9rem; color: #1e293b; line-height: 1.55; font-weight: 500;">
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

    st.dataframe(summary_preview, use_container_width=True, hide_index=True)
