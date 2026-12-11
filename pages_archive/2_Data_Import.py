"""
Page 2: Import Packaging Data
Enterprise-grade file import interface with sheet selection, automated column mapping,
integrity auditing (missing IDs, intra-file duplicates, DB duplicates, numeric checks),
and transactional SQLite commitment.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from database.db import fetch_dataframe, get_existing_packaging_ids
from modules.ui_theme import apply_enterprise_theme, render_sidebar_header, render_page_header
from modules.data_import import (
    STANDARD_FIELDS,
    EXPECTED_COLUMNS_DISPLAY,
    inspect_file,
    load_file_data,
    suggest_mappings,
    validate_mapping_conflicts,
    prepare_mapped_dataframe,
    analyze_import_dataset,
    execute_import
)

# Page configuration
st.set_page_config(page_title="Import Packaging Data | Packaging Readiness", page_icon="📦", layout="wide")
apply_enterprise_theme()
render_sidebar_header()

# Header
render_page_header(
    title="Import Packaging Data",
    subtitle="Upload, preview, map, and import packaging information.",
    badge_text="Module 2",
    badge_type="info"
)

# Initialize Session State
if "import_file_id" not in st.session_state:
    st.session_state["import_file_id"] = None
if "selected_sheet" not in st.session_state:
    st.session_state["selected_sheet"] = None
if "custom_mappings" not in st.session_state:
    st.session_state["custom_mappings"] = {}
if "last_import_summary" not in st.session_state:
    st.session_state["last_import_summary"] = None

tab_import, tab_template, tab_history = st.tabs([
    "📥 Ingest & Map Packaging Data",
    "📋 Standard Manifest Template",
    "📜 Import Audit History"
])

# =========================================================================
# TAB 1: INGEST & MAP WORKFLOW
# =========================================================================
with tab_import:
    # Supported formats notice
    st.markdown(
        """
        <div style="background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 8px; padding: 18px 22px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);">
            <div style="font-weight: 700; color: #0f172a; margin-bottom: 6px; font-size: 0.98rem;">Supported File Specifications</div>
            <div style="font-size: 0.9rem; color: #334155; line-height: 1.55; font-weight: 500;">
                Upload catalog manifests in <strong>Excel (.xlsx, .xls)</strong> or <strong>CSV (.csv)</strong> formats.
                Multi-sheet workbooks allow selective worksheet parsing. Incomplete records are accepted provided they possess a unique Packaging ID.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 1. File Upload Section
    uploaded_file = st.file_uploader(
        "Choose an Excel (.xlsx, .xls) or CSV (.csv) file",
        type=["csv", "xlsx", "xls"],
        help="Select a file containing packaging specification data.",
        key="packaging_file_uploader"
    )

    if uploaded_file is None:
        st.session_state["import_file_id"] = None
        st.session_state["last_import_summary"] = None
        st.info("👆 Please select an Excel or CSV file to begin the ingestion process.")
    else:
        file_bytes = uploaded_file.getvalue()
        file_info = inspect_file(file_bytes, uploaded_file.name)

        if file_info["error"]:
            st.error(f"❌ File Parsing Error: {file_info['error']}")
        else:
            # File Metadata Banner
            f_col1, f_col2, f_col3, f_col4 = st.columns(4)
            with f_col1:
                st.metric("Filename", uploaded_file.name)
            with f_col2:
                st.metric("Format", file_info["file_type"].upper())
            with f_col3:
                st.metric("File Size", file_info["file_size_formatted"])
            with f_col4:
                num_sheets = len(file_info["sheet_names"])
                st.metric("Worksheets", f"{num_sheets} Sheets" if num_sheets > 0 else "N/A (CSV)")

            # Multi-sheet selector for Excel
            chosen_sheet = None
            if file_info["file_type"] == "excel" and len(file_info["sheet_names"]) > 1:
                st.markdown("#### Select Worksheet")
                chosen_sheet = st.selectbox(
                    "This Excel workbook contains multiple worksheets. Select the sheet to ingest:",
                    options=file_info["sheet_names"],
                    index=0,
                    key="sheet_selector"
                )
            elif file_info["file_type"] == "excel" and len(file_info["sheet_names"]) == 1:
                chosen_sheet = file_info["sheet_names"][0]

            # 2. File Preview
            raw_df, load_err = load_file_data(file_bytes, uploaded_file.name, chosen_sheet)
            if load_err:
                st.error(f"❌ Error loading data: {load_err}")
            elif raw_df is not None:
                st.markdown("---")
                st.markdown("### 1. Source Data Preview")
                st.caption(f"Showing first {min(15, len(raw_df))} rows of source file. Original values are displayed without modification.")

                p_col1, p_col2 = st.columns([1, 4])
                with p_col1:
                    st.markdown(
                        f"""
                        <div style="background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 8px; padding: 16px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);">
                            <div style="font-size: 0.82rem; color: #334155; font-weight: 700; text-transform: uppercase;">Source Rows</div>
                            <div style="font-size: 1.45rem; font-weight: 800; color: #0f172a; margin-bottom: 8px;">{len(raw_df):,}</div>
                            <div style="font-size: 0.82rem; color: #334155; font-weight: 700; text-transform: uppercase;">Source Columns</div>
                            <div style="font-size: 1.45rem; font-weight: 800; color: #0f172a;">{len(raw_df.columns)}</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                with p_col2:
                    st.dataframe(raw_df.head(15), use_container_width=True)

                # 3. Column Mapping Section
                st.markdown("---")
                st.markdown("### 2. Column Mapping")
                st.write(
                    "Map source spreadsheet headers to standard packaging fields. "
                    "Automated suggestions have been pre-selected based on header similarity. "
                    "You may adjust any mapping using the dropdown controls."
                )

                source_cols = list(raw_df.columns)
                dropdown_options = ["-- Unmapped --"] + source_cols

                # Generate automated suggestions if not yet set for this file
                file_signature = f"{uploaded_file.name}_{chosen_sheet}_{len(raw_df)}"
                if st.session_state["import_file_id"] != file_signature:
                    st.session_state["import_file_id"] = file_signature
                    st.session_state["custom_mappings"] = suggest_mappings(source_cols)
                    st.session_state["last_import_summary"] = None

                active_mapping = {}

                # Layout mapping in 2 clean columns
                map_col1, map_col2 = st.columns(2)
                field_keys = list(STANDARD_FIELDS.keys())
                half_idx = (len(field_keys) + 1) // 2

                with map_col1:
                    for k in field_keys[:half_idx]:
                        meta = STANDARD_FIELDS[k]
                        if meta["required"]:
                            field_label = f"🔴 **{meta['display_name']}** :red[**(Required)**]"
                        else:
                            field_label = f"**{meta['display_name']}** :gray[(Optional)]"
                        default_val = st.session_state["custom_mappings"].get(k)
                        def_idx = dropdown_options.index(default_val) if default_val in dropdown_options else 0

                        sel = st.selectbox(
                            field_label,
                            options=dropdown_options,
                            index=def_idx,
                            key=f"map_{k}",
                            help=meta["description"]
                        )
                        active_mapping[k] = None if sel == "-- Unmapped --" else sel

                with map_col2:
                    for k in field_keys[half_idx:]:
                        meta = STANDARD_FIELDS[k]
                        if meta["required"]:
                            field_label = f"🔴 **{meta['display_name']}** :red[**(Required)**]"
                        else:
                            field_label = f"**{meta['display_name']}** :gray[(Optional)]"
                        default_val = st.session_state["custom_mappings"].get(k)
                        def_idx = dropdown_options.index(default_val) if default_val in dropdown_options else 0

                        sel = st.selectbox(
                            field_label,
                            options=dropdown_options,
                            index=def_idx,
                            key=f"map_{k}",
                            help=meta["description"]
                        )
                        active_mapping[k] = None if sel == "-- Unmapped --" else sel

                st.session_state["custom_mappings"] = active_mapping

                # Check mapping conflicts (same source column mapped to multiple target fields)
                conflicts = validate_mapping_conflicts(active_mapping)
                if conflicts:
                    for c_msg in conflicts:
                        st.warning(f"⚠️ {c_msg}")

                # Verify required field
                pkg_id_mapped = active_mapping.get("packaging_id") is not None
                if not pkg_id_mapped:
                    st.error("❌ **Mandatory Mapping Missing:** The **Packaging ID** field must be mapped to proceed with import.")

                # 4. Import Review Section
                if pkg_id_mapped:
                    st.markdown("---")
                    st.markdown("### 3. Pre-Import Integrity Review")
                    st.write("Review catalog records, duplicates, and data-integrity findings prior to database persistence.")

                    # Fetch existing IDs in SQLite
                    existing_db_ids = get_existing_packaging_ids()

                    # Prepare mapped DataFrame
                    mapped_df = prepare_mapped_dataframe(raw_df, active_mapping)

                    # Run pre-import analysis
                    analysis = analyze_import_dataset(mapped_df, existing_db_ids)
                    summary = analysis["summary"]

                    # Display KPI Summary Cards
                    c1, c2, c3, c4 = st.columns(4)
                    with c1:
                        st.metric("Total Rows in File", f"{summary['total_rows']:,}")
                    with c2:
                        st.metric(
                            "Net Eligible for Import",
                            f"{summary['eligible_count']:,}",
                            help="Records with valid unique IDs not currently in SQLite."
                        )
                    with c3:
                        rejected_total = summary["missing_id_count"] + summary["file_duplicate_count"]
                        st.metric(
                            "Rejected Records",
                            f"{rejected_total:,}",
                            delta=f"-{rejected_total}" if rejected_total > 0 else "0",
                            delta_color="inverse",
                            help="Missing Packaging IDs or duplicate IDs within this file."
                        )
                    with c4:
                        st.metric(
                            "Database Duplicates",
                            f"{summary['db_duplicate_count']:,}",
                            delta=f"{summary['db_duplicate_count']} existing" if summary['db_duplicate_count'] > 0 else "0",
                            delta_color="off",
                            help="Records whose Packaging ID already exists in the database."
                        )

                    # Policy selection for Database Duplicates
                    if summary["db_duplicate_count"] > 0:
                        st.markdown(
                            f"""
                            <div style="background: #fffbeb; border: 1.5px solid #fde68a; border-radius: 8px; padding: 14px 18px; margin: 16px 0;">
                                <div style="font-weight: 700; color: #78350f; font-size: 0.95rem;">⚠️ Database Duplicates Detected ({summary['db_duplicate_count']} records)</div>
                                <div style="font-size: 0.88rem; color: #78350f; font-weight: 500; margin-top: 4px;">
                                    These records already exist in your Packaging Database. Existing records are protected and will not be overwritten.
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
                        dup_policy = st.radio(
                            "Choose duplicate handling policy:",
                            options=[
                                "Skip duplicate records (Import only net-new records)",
                                "Cancel / Abort import to resolve duplicates in source file first"
                            ],
                            index=0
                        )
                        can_import = dup_policy.startswith("Skip") and summary["eligible_count"] > 0
                    else:
                        can_import = summary["eligible_count"] > 0

                    # Detailed inspection tabs for review
                    review_tab1, review_tab2, review_tab3, review_tab4 = st.tabs([
                        f"✅ Eligible Records ({summary['eligible_count']})",
                        f"❌ Missing Packaging ID ({summary['missing_id_count']})",
                        f"⚠️ Duplicates in File ({summary['file_duplicate_count']})",
                        f"🔍 Duplicates in DB ({summary['db_duplicate_count']})"
                    ])

                    with review_tab1:
                        if summary["eligible_count"] > 0:
                            st.dataframe(analysis["eligible_df"].head(20), use_container_width=True)
                        else:
                            st.info("No records are currently eligible for import.")

                    with review_tab2:
                        if summary["missing_id_count"] > 0:
                            st.warning(f"The following {summary['missing_id_count']} rows lack a valid Packaging ID and will be rejected:")
                            st.dataframe(analysis["missing_id_rows"], use_container_width=True)
                        else:
                            st.success("All rows possess a valid Packaging ID.")

                    with review_tab3:
                        if summary["file_duplicate_count"] > 0:
                            st.warning(f"The following {summary['file_duplicate_count']} rows have duplicate Packaging IDs within this file (first occurrence is retained, subsequent occurrences rejected):")
                            st.dataframe(analysis["duplicate_file_rows"], use_container_width=True)
                        else:
                            st.success("No duplicate Packaging IDs within this file.")

                    with review_tab4:
                        if summary["db_duplicate_count"] > 0:
                            st.info(f"The following {summary['db_duplicate_count']} rows already exist in the database and will be skipped to protect existing records:")
                            st.dataframe(analysis["duplicate_db_rows"], use_container_width=True)
                        else:
                            st.success("Zero collisions with existing database Packaging IDs.")

                    if analysis["numeric_anomalies"]:
                        with st.expander(f"⚠️ Numeric Format Discrepancies ({len(analysis['numeric_anomalies'])} detected)"):
                            st.write("The following rows contain text or non-numeric characters in numeric fields. They will be normalized to None without rejecting the record:")
                            st.dataframe(pd.DataFrame(analysis["numeric_anomalies"]), use_container_width=True)

                    # 5. Confirmation & Database Commitment
                    st.markdown("---")
                    st.markdown("### 4. Confirm Database Import")

                    import_notes = st.text_input(
                        "Import Notes / Batch Description (Optional)",
                        placeholder="e.g. Q4 2026 Rigid Packaging Manifest from Converter X",
                        key="import_batch_notes"
                    )

                    col_act1, col_act2 = st.columns([2, 1])
                    with col_act1:
                        st.caption("Transactions are used to prevent partial imports. Duplicates and invalid IDs are prevented from corrupting catalog integrity.")
                    with col_act2:
                        btn_label = f"🚀 Confirm & Import {summary['eligible_count']} Records" if can_import else "Cannot Import (0 Eligible Records)"
                        confirm_btn = st.button(
                            btn_label,
                            disabled=not can_import,
                            use_container_width=True,
                            type="primary"
                        )

                    if confirm_btn and can_import:
                        with st.spinner("Executing atomic transaction in SQLite..."):
                            import_id, err_msg = execute_import(
                                eligible_df=analysis["eligible_df"],
                                filename=uploaded_file.name,
                                file_type=file_info["file_type"],
                                total_rows=summary["total_rows"],
                                rejected_rows=summary["missing_id_count"] + summary["file_duplicate_count"],
                                duplicate_rows=summary["db_duplicate_count"],
                                sheet_name=chosen_sheet,
                                notes=import_notes
                            )

                            if err_msg:
                                st.error(f"❌ Ingestion Failed: {err_msg}")
                            else:
                                st.session_state["last_import_summary"] = {
                                    "import_id": import_id,
                                    "filename": uploaded_file.name,
                                    "sheet_name": chosen_sheet,
                                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                    "total_rows": summary["total_rows"],
                                    "imported_count": summary["eligible_count"],
                                    "rejected_count": summary["missing_id_count"] + summary["file_duplicate_count"],
                                    "duplicate_skipped": summary["db_duplicate_count"]
                                }
                                st.rerun()

    # Display Import Result Summary if available
    if st.session_state["last_import_summary"]:
        res = st.session_state["last_import_summary"]
        st.markdown("---")
        st.markdown(
            f"""
            <div style="background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 8px; padding: 20px; margin-top: 16px;">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                    <div style="font-size: 1.2rem; font-weight: 800; color: #14532d;">
                        🎉 Import Batch #{res['import_id']} Completed Successfully!
                    </div>
                    <span class="badge-success">Transaction Committed</span>
                </div>
                <div style="margin-top: 12px; font-size: 0.92rem; color: #14532d; line-height: 1.6; font-weight: 500;">
                    • <strong>Source File:</strong> <code>{res['filename']}</code> {f"(Sheet: {res['sheet_name']})" if res['sheet_name'] else ""}<br/>
                    • <strong>Timestamp:</strong> {res['timestamp']}<br/>
                    • <strong>Total Rows Ingested:</strong> {res['total_rows']:,}<br/>
                    • <strong>Successfully Imported Records:</strong> <strong>{res['imported_count']:,}</strong><br/>
                    • <strong>Rejected Records (Missing ID / Intra-File Duplicates):</strong> {res['rejected_count']:,}<br/>
                    • <strong>Duplicate Database Records Skipped:</strong> {res['duplicate_skipped']:,}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        nav_col1, nav_col2, nav_col3 = st.columns(3)
        with nav_col1:
            st.page_link("pages/3_Packaging_Records.py", label="📦 Inspect Records in Inventory", icon="👉", use_container_width=True)
        with nav_col2:
            st.page_link("pages/4_Data_Validation.py", label="🛡️ Run Quality Audit", icon="👉", use_container_width=True)
        with nav_col3:
            if st.button("🔄 Import Another Catalog File", use_container_width=True):
                st.session_state["last_import_summary"] = None
                st.session_state["import_file_id"] = None
                st.rerun()

# =========================================================================
# TAB 2: STANDARD MANIFEST TEMPLATE
# =========================================================================
with tab_template:
    st.markdown("### Standard Packaging Manifest Schema")
    st.write("Ensure your spreadsheets contain these standard fields to maximize digital readiness score:")

    schema_data = []
    for k, v in STANDARD_FIELDS.items():
        schema_data.append({
            "Standard Field Name": v["name"],
            "Display Name": v["display_name"],
            "Requirement": "Required" if v["required"] else "Optional",
            "Data Type": v["type"].capitalize(),
            "Description": v["description"]
        })
    st.table(pd.DataFrame(schema_data))

    # Blank CSV Download
    blank_template_df = pd.DataFrame(columns=EXPECTED_COLUMNS_DISPLAY)
    csv_bytes = blank_template_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Standard CSV Template",
        data=csv_bytes,
        file_name="standard_packaging_manifest_template.csv",
        mime="text/csv"
    )

# =========================================================================
# TAB 3: IMPORT AUDIT HISTORY
# =========================================================================
with tab_history:
    st.markdown("### Import History & Audit Trail")
    st.write("All file imports are logged with row counts, rejection counts, and duplicate tracking:")

    history_df = fetch_dataframe("""
        SELECT 
            import_id AS "Import ID",
            filename AS "Source File",
            sheet_name AS "Worksheet",
            file_type AS "Type",
            total_rows AS "Total Rows",
            imported_rows AS "Imported",
            rejected_rows AS "Rejected",
            duplicate_rows AS "Skipped Duplicates",
            import_status AS "Status",
            notes AS "Notes",
            imported_at AS "Timestamp"
        FROM import_history
        ORDER BY import_id DESC
    """)

    if history_df.empty:
        # Fallback to import_batches if import_history is just initialized
        history_df = fetch_dataframe("""
            SELECT 
                id AS "Batch ID",
                filename AS "Source File",
                file_type AS "Type",
                total_records AS "Total Rows",
                valid_records AS "Imported",
                error_records AS "Rejected",
                status AS "Status",
                notes AS "Notes",
                imported_at AS "Timestamp"
            FROM import_batches
            ORDER BY id DESC
        """)

    if history_df.empty:
        st.info("No import batches logged yet.")
    else:
        st.dataframe(history_df, use_container_width=True, hide_index=True)
