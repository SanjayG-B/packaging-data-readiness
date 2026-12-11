"""
Data Import View — Section 2: Import Packaging Data
Enterprise-grade file import interface with sheet selection, automated column mapping,
integrity auditing (missing IDs, intra-file duplicates, DB duplicates, numeric checks),
and transactional SQLite commitment.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from database.db import fetch_dataframe, get_existing_packaging_ids, delete_import_batch, clear_all_import_history
from modules.ui_theme import render_page_header, render_empty_state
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


def render_data_import_view():
    """Renders the Data Ingestion and Column Mapping workflow."""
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
        st.markdown(
            """
            <div style="background: var(--card-bg); border: 1px solid var(--card-border); border-radius: 8px; padding: 18px 22px; margin-bottom: 20px; box-shadow: var(--card-shadow);">
                <div style="font-weight: 700; color: var(--text-heading); margin-bottom: 6px; font-size: 0.98rem;">Supported File Specifications</div>
                <div style="font-size: 0.9rem; color: var(--text-body); line-height: 1.55; font-weight: 500;">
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
                            <div style="background: var(--card-bg); border: 1px solid var(--card-border); border-radius: 8px; padding: 16px; box-shadow: var(--card-shadow);">
                                <div style="font-size: 0.82rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase;">Source Rows</div>
                                <div style="font-size: 1.45rem; font-weight: 800; color: var(--text-heading); margin-bottom: 8px;">{len(raw_df):,}</div>
                                <div style="font-size: 0.82rem; color: var(--text-muted); font-weight: 700; text-transform: uppercase;">Source Columns</div>
                                <div style="font-size: 1.45rem; font-weight: 800; color: var(--text-heading);">{len(raw_df.columns)}</div>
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

                    # Check mapping conflicts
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

                        existing_db_ids = get_existing_packaging_ids()
                        mapped_df = prepare_mapped_dataframe(raw_df, active_mapping)
                        analysis = analyze_import_dataset(mapped_df, existing_db_ids)
                        summary = analysis["summary"]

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

                        if summary["db_duplicate_count"] > 0:
                            st.markdown(
                                f"""
                                <div style="background: var(--warning-banner-bg); border: 1.5px solid var(--warning-banner-border); border-radius: 8px; padding: 14px 18px; margin: 16px 0;">
                                    <div style="font-weight: 700; color: var(--warning-banner-text); font-size: 0.95rem;">⚠️ Database Duplicates Detected ({summary['db_duplicate_count']} records)</div>
                                    <div style="font-size: 0.88rem; color: var(--warning-banner-text); font-weight: 500; margin-top: 4px;">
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
                                    st.session_state.pop("session_active_assessment_id", None)
                                    st.session_state.pop("session_assessed_records_count", None)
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
                <div style="background: var(--success-banner-bg); border: 1.5px solid var(--success-banner-border); border-radius: 8px; padding: 20px; margin-top: 16px;">
                    <div style="display: flex; align-items: center; justify-content: space-between;">
                        <div style="font-size: 1.2rem; font-weight: 800; color: var(--success-banner-text);">
                            🎉 Import Batch #{res['import_id']} Completed Successfully!
                        </div>
                        <span class="badge-success">Transaction Committed</span>
                    </div>
                    <div style="margin-top: 12px; font-size: 0.92rem; color: var(--success-banner-text); line-height: 1.6; font-weight: 500;">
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
                if st.button("📦 Inspect Records in Inventory", use_container_width=True, key="goto_records_btn"):
                    st.session_state["app_active_section"] = "Packaging Records"
                    st.rerun()
            with nav_col2:
                if st.button("🛡️ Run Quality Audit", use_container_width=True, key="goto_validation_btn"):
                    st.session_state["app_active_section"] = "Data Validation"
                    st.rerun()
            with nav_col3:
                if st.button("🔄 Import Another Catalog File", use_container_width=True, key="import_another_btn"):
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
        h_col1, h_col2 = st.columns([3, 1.2])
        with h_col1:
            st.markdown("### Import History & Audit Trail")
            st.write("Review all file ingestion batches, inspect catalog impact, and manage previously imported batches:")
        with h_col2:
            st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
            st.markdown("""
                <style>
                div.clear-history-wrap button {
                    background-color: #D95757 !important;
                    color: #FFFFFF !important;
                    border: 1px solid #D95757 !important;
                    font-weight: 600 !important;
                    font-size: 0.85rem !important;
                    border-radius: 6px !important;
                }
                div.clear-history-wrap button:hover {
                    background-color: #B83D3D !important;
                    border-color: #B83D3D !important;
                    color: #FFFFFF !important;
                }
                div.clear-history-wrap button:disabled {
                    background-color: var(--card-border-subtle) !important;
                    border-color: var(--card-border) !important;
                    color: var(--text-muted) !important;
                }
                </style>
            """, unsafe_allow_html=True)
            st.markdown('<div class="clear-history-wrap">', unsafe_allow_html=True)
            batches_count_res = fetch_dataframe("SELECT COUNT(*) as c FROM import_batches")
            has_batches = int(batches_count_res.iloc[0]["c"]) > 0 if not batches_count_res.empty else False
            if st.button("Clear All History", key="btn_clear_all_history_trigger", disabled=not has_batches, use_container_width=True):
                st.session_state["confirm_clear_all_history"] = True
                st.session_state["batch_pending_delete"] = None
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

        # Clear All History Confirmation step
        if st.session_state.get("confirm_clear_all_history"):
            st.warning(
                "⚠️ This will permanently delete all import batch history records. Active packaging records will NOT be affected. Continue?"
            )
            c_conf, c_canc, _ = st.columns([1.5, 1.5, 5])
            with c_conf:
                st.markdown("""
                    <style>
                    div.conf-del-btn button {
                        background-color: #D95757 !important;
                        color: #FFFFFF !important;
                        border: 1px solid #D95757 !important;
                        font-weight: 700 !important;
                    }
                    div.conf-del-btn button:hover {
                        background-color: #B83D3D !important;
                    }
                    </style>
                """, unsafe_allow_html=True)
                st.markdown('<div class="conf-del-btn">', unsafe_allow_html=True)
                if st.button("Yes, Clear History", key="btn_confirm_clear_all_history_exec", use_container_width=True):
                    success, err_msg = clear_all_import_history()
                    st.session_state["confirm_clear_all_history"] = False
                    if success:
                        st.session_state["history_cleared_success"] = "All import batch history has been cleared successfully. Active catalog records are preserved."
                        st.rerun()
                    else:
                        st.error(f"Failed to clear import history: {err_msg}")
                st.markdown('</div>', unsafe_allow_html=True)
            with c_canc:
                if st.button("Cancel", key="btn_cancel_clear_all_history", use_container_width=True):
                    st.session_state["confirm_clear_all_history"] = False
                    st.rerun()
            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

        # Success notification banners
        if "history_cleared_success" in st.session_state and st.session_state["history_cleared_success"]:
            st.success(st.session_state["history_cleared_success"])
            st.session_state["history_cleared_success"] = None

        if "batch_delete_success" in st.session_state and st.session_state["batch_delete_success"]:
            st.success(st.session_state["batch_delete_success"])
            st.session_state["batch_delete_success"] = None

        # Fetch all batches with real-time live packaging record counts
        batches_df = fetch_dataframe("""
            SELECT 
                b.id AS batch_id,
                b.filename,
                b.file_type,
                b.total_records,
                b.valid_records,
                b.error_records,
                b.status,
                b.notes,
                b.imported_at,
                (SELECT COUNT(*) FROM packaging_records pr WHERE pr.import_batch_id = b.id) AS live_records
            FROM import_batches b
            ORDER BY b.id DESC
        """)

        # Confirmation Box if user clicked "Delete Batch"
        pending_batch_id = st.session_state.get("batch_pending_delete")
        if pending_batch_id:
            pending_row = batches_df[batches_df["batch_id"] == pending_batch_id]
            if not pending_row.empty:
                p_item = pending_row.iloc[0]
                p_fname = p_item["filename"]
                p_live = int(p_item["live_records"])
                st.error(
                    f"⚠️ **Confirm Batch Deletion:** Delete all **{p_live}** records imported from **{p_fname}** (Batch {pending_batch_id})? "
                    "This cannot be undone."
                )
                c_conf, c_canc, _ = st.columns([1.5, 1.5, 5])
                with c_conf:
                    if st.button("🔴 Confirm Delete", type="primary", key="btn_confirm_batch_del", use_container_width=True):
                        success, deleted_count, err_msg = delete_import_batch(pending_batch_id)
                        if success:
                            st.session_state["batch_pending_delete"] = None
                            st.session_state["batch_delete_success"] = f"Batch {pending_batch_id} ({p_fname}, {deleted_count} records) deleted successfully."
                            st.rerun()
                        else:
                            st.error(f"Failed to delete batch: {err_msg}")
                with c_canc:
                    if st.button("Cancel", key="btn_cancel_batch_del", use_container_width=True):
                        st.session_state["batch_pending_delete"] = None
                        st.rerun()
                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

        if batches_df.empty:
            render_empty_state(
                title="No Import History",
                description="No import history — upload a file to get started.",
                icon="📜"
            )
        else:
            # Header Row
            hdr_cols = st.columns([1, 2.5, 1, 1.3, 1.2, 2, 1.5])
            hdr_cols[0].markdown("**Batch ID**")
            hdr_cols[1].markdown("**Source File**")
            hdr_cols[2].markdown("**Format**")
            hdr_cols[3].markdown("**Records**")
            hdr_cols[4].markdown("**Status**")
            hdr_cols[5].markdown("**Imported At**")
            hdr_cols[6].markdown("**Action**")

            st.markdown("<hr style='margin: 4px 0 10px 0; border: none; border-top: 1px solid var(--card-border);'/>", unsafe_allow_html=True)

            for _, row in batches_df.iterrows():
                b_id = int(row["batch_id"])
                live_cnt = int(row["live_records"])
                status_raw = str(row["status"]).lower()
                is_deleted = (status_raw == "deleted" or live_cnt == 0)

                r_cols = st.columns([1, 2.5, 1, 1.3, 1.2, 2, 1.5])
                r_cols[0].write(f"**#{b_id}**")
                r_cols[1].write(f"{row['filename']}")
                r_cols[2].write(f"`{str(row['file_type']).upper()}`")
                r_cols[3].write(f"{live_cnt} active")
                if is_deleted:
                    r_cols[4].markdown("<span style='color: var(--color-error-text); font-weight: 700; font-size: 0.85rem;'>DELETED</span>", unsafe_allow_html=True)
                else:
                    r_cols[4].markdown("<span style='color: var(--color-success-text); font-weight: 700; font-size: 0.85rem;'>COMPLETED</span>", unsafe_allow_html=True)
                r_cols[5].caption(str(row["imported_at"]))

                with r_cols[6]:
                    if is_deleted:
                        st.button("Deleted", key=f"btn_del_b_{b_id}", disabled=True, use_container_width=True)
                    else:
                        if st.button("🗑️ Delete Batch", key=f"btn_del_b_{b_id}", use_container_width=True):
                            st.session_state["batch_pending_delete"] = b_id
                            st.rerun()

                st.markdown("<hr style='margin: 4px 0 8px 0; border: none; border-top: 1px solid var(--card-border-subtle);'/>", unsafe_allow_html=True)

            # Detailed Audit Trail Expander
            with st.expander("📋 Detailed Audit Trail & Ingestion Log", expanded=False):
                audit_display_df = batches_df[[
                    "batch_id", "filename", "file_type", "total_records",
                    "valid_records", "error_records", "status", "notes", "imported_at"
                ]].rename(columns={
                    "batch_id": "Batch ID",
                    "filename": "Filename",
                    "file_type": "Format",
                    "total_records": "Raw Rows",
                    "valid_records": "Valid",
                    "error_records": "Rejected/Dupes",
                    "status": "Audit Status",
                    "notes": "Audit Notes",
                    "imported_at": "Timestamp"
                })
                st.dataframe(audit_display_df, use_container_width=True, hide_index=True)
