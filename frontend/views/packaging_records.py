"""
Packaging Records View — Section 3: Packaging Records Repository
Searchable catalog repository for inspecting packaging items, material grades,
dimensions, and sustainability attributes.
"""

import streamlit as st
import pandas as pd
from database.db import fetch_dataframe, update_packaging_record, delete_packaging_record
from modules.ui_theme import render_page_header, render_empty_state


def clean_display_value(val, suffix: str = "", is_html: bool = True) -> str:
    """Formats missing or null values as an em dash with muted grey color (--text-muted)."""
    if val is None or pd.isna(val):
        return '<span style="color: var(--text-muted);">—</span>' if is_html else "—"
    s = str(val).strip()
    if s.lower() in ("nan", "none", "null", ""):
        return '<span style="color: var(--text-muted);">—</span>' if is_html else "—"
    if suffix:
        return f"{s}{suffix}"
    return s


def render_packaging_records_view():
    """Renders the Packaging Records Repository and item specification inspector."""
    render_page_header(
        title="Packaging Records Repository",
        subtitle="Search, filter, and inspect detailed item specifications, dimensions, and material compositions.",
        badge_text="Catalog Browser",
        badge_type="info"
    )

    # Fetch all records
    records_df = fetch_dataframe("""
        SELECT 
            id, packaging_id, product_name, packaging_category, material_type, 
            material_grade, weight_g, length_mm, width_mm, height_mm, 
            recycled_content_pct, supplier_name, recyclability_info, end_of_life_info, created_at
        FROM packaging_records
        ORDER BY id DESC
    """)

    if records_df.empty:
        render_empty_state(
            title="No Packaging Records Found",
            description="The packaging records repository is currently empty. Ingest data using the Data Import section.",
            icon="📦"
        )
    else:
        # Filter Controls
        filter_expander = st.expander("🔍 Filter & Search Inventory", expanded=True)
        with filter_expander:
            f_col1, f_col2, f_col3, f_col4 = st.columns(4)

            categories = ["All"] + sorted([c for c in records_df["packaging_category"].dropna().unique() if c])
            materials = ["All"] + sorted([m for m in records_df["material_type"].dropna().unique() if m])
            suppliers = ["All"] + sorted([s for s in records_df["supplier_name"].dropna().unique() if s])

            with f_col1:
                sel_cat = st.selectbox("Packaging Category", categories)
            with f_col2:
                sel_mat = st.selectbox("Material Type", materials)
            with f_col3:
                sel_sup = st.selectbox("Supplier", suppliers)
            with f_col4:
                search_query = st.text_input("Search ID or Product", placeholder="e.g. PKG-101 or Bottle")

        # Apply filters
        filtered_df = records_df.copy()
        if sel_cat != "All":
            filtered_df = filtered_df[filtered_df["packaging_category"] == sel_cat]
        if sel_mat != "All":
            filtered_df = filtered_df[filtered_df["material_type"] == sel_mat]
        if sel_sup != "All":
            filtered_df = filtered_df[filtered_df["supplier_name"] == sel_sup]
        if search_query:
            q = search_query.strip().lower()
            filtered_df = filtered_df[
                filtered_df["packaging_id"].astype(str).str.lower().str.contains(q) |
                filtered_df["product_name"].astype(str).str.lower().str.contains(q)
            ]

        st.markdown(f"**Showing {len(filtered_df):,} of {len(records_df):,} total records**")

        # Display Table with renamed clean columns and null-display formatting
        display_cols = {
            "packaging_id": "Packaging ID",
            "product_name": "Product Name",
            "packaging_category": "Category",
            "material_type": "Material",
            "material_grade": "Grade",
            "weight_g": "Weight (g)",
            "recycled_content_pct": "PCR %",
            "supplier_name": "Supplier"
        }

        table_df = filtered_df[list(display_cols.keys())].rename(columns=display_cols).copy()
        for col in table_df.columns:
            table_df[col] = table_df[col].apply(
                lambda v: "—" if (v is None or pd.isna(v) or str(v).strip().lower() in ("nan", "none", "null", "")) else v
            )
        try:
            styled_table = table_df.style.map(lambda v: "color: #6B7785;" if str(v).strip() == "—" else "")
        except AttributeError:
            styled_table = table_df.style.applymap(lambda v: "color: #6B7785;" if str(v).strip() == "—" else "")

        st.dataframe(
            styled_table,
            use_container_width=True,
            hide_index=True
        )

        # Notifications / Feedback
        if "pkg_success_message" in st.session_state and st.session_state["pkg_success_message"]:
            st.success(st.session_state["pkg_success_message"])
            st.session_state["pkg_success_message"] = None

        if "pkg_error_message" in st.session_state and st.session_state["pkg_error_message"]:
            st.error(st.session_state["pkg_error_message"])
            st.session_state["pkg_error_message"] = None

        # Detailed Record Inspector
        st.markdown("---")
        if not filtered_df.empty:
            pkg_options = filtered_df["packaging_id"].dropna().tolist()
            if pkg_options:
                # Header row with Inspector title and Edit/Delete controls
                insp_hdr_col, btn_col1, btn_col2 = st.columns([3.5, 1.25, 1.25])
                with insp_hdr_col:
                    st.markdown("### Item Specification Inspector")

                # Track and persist selected packaging record
                curr_selected = st.session_state.get("pkg_inspector_selected")
                sel_idx = pkg_options.index(curr_selected) if curr_selected in pkg_options else 0

                selected_pkg_id = st.selectbox(
                    "Select Packaging ID to Inspect",
                    pkg_options,
                    index=sel_idx,
                    key="pkg_inspector_dropdown"
                )
                st.session_state["pkg_inspector_selected"] = selected_pkg_id

                # Reset edit/delete state if user changes the selected item
                if st.session_state.get("last_inspected_pkg_id") != selected_pkg_id:
                    st.session_state["last_inspected_pkg_id"] = selected_pkg_id
                    st.session_state["pkg_edit_mode"] = False
                    st.session_state["pkg_delete_confirm"] = False

                is_editing = st.session_state.get("pkg_edit_mode", False)
                is_deleting = st.session_state.get("pkg_delete_confirm", False)

                with btn_col1:
                    if not is_editing and not is_deleting:
                        if st.button("✏️ Edit Record", key="btn_activate_edit", use_container_width=True):
                            st.session_state["pkg_edit_mode"] = True
                            st.session_state["pkg_delete_confirm"] = False
                            st.rerun()

                with btn_col2:
                    if not is_editing and not is_deleting:
                        if st.button("🗑️ Delete Record", key="btn_activate_delete", use_container_width=True):
                            st.session_state["pkg_delete_confirm"] = True
                            st.session_state["pkg_edit_mode"] = False
                            st.rerun()

                # Delete Confirmation Box
                if is_deleting:
                    st.warning(
                        f"⚠️ **Are you sure you want to delete `{selected_pkg_id}`? This action cannot be undone.**"
                    )
                    c_del_confirm, c_del_cancel, _ = st.columns([1.5, 1.5, 4])
                    with c_del_confirm:
                        if st.button("🔴 Confirm Delete", type="primary", key="btn_confirm_delete", use_container_width=True):
                            if st.session_state.get("import_in_progress"):
                                st.error("Cannot delete records while a data import is actively in progress.")
                            else:
                                success, err_msg = delete_packaging_record(selected_pkg_id)
                                if success:
                                    st.session_state["pkg_delete_confirm"] = False
                                    st.session_state["pkg_edit_mode"] = False
                                    st.session_state["pkg_inspector_selected"] = None
                                    st.session_state["last_inspected_pkg_id"] = None
                                    st.session_state["pkg_success_message"] = f"Record '{selected_pkg_id}' was successfully deleted."
                                    st.rerun()
                                else:
                                    st.error(f"Failed to delete record: {err_msg}")
                    with c_del_cancel:
                        if st.button("Cancel", key="btn_cancel_delete", use_container_width=True):
                            st.session_state["pkg_delete_confirm"] = False
                            st.rerun()

                sel_row = filtered_df[filtered_df["packaging_id"] == selected_pkg_id].iloc[0]

                if is_editing:
                    st.info(f"📝 **Edit Mode:** Modifying specifications for `{selected_pkg_id}`. Enter new values and click **Save Changes**.")
                    edit_col1, edit_col2, edit_col3 = st.columns(3)

                    with edit_col1:
                        st.markdown(
                            """
                            <div class="enterprise-card" style="margin-bottom: 12px;">
                                <div class="enterprise-card-header">
                                    <h4 class="enterprise-card-title">General Identification</h4>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
                        st.text_input("Packaging ID (Read-only)", value=sel_row["packaging_id"], disabled=True, key="edit_f_pkg_id", help="Packaging ID is a permanent unique identifier and cannot be modified.")
                        p_name_val = str(sel_row["product_name"]) if pd.notna(sel_row["product_name"]) else ""
                        edit_prod_name = st.text_input("Product Name", value=p_name_val, key="edit_f_prod_name")

                        cat_options = ["-- Unassigned --", "Primary", "Secondary", "Tertiary"]
                        current_cat = str(sel_row["packaging_category"]) if pd.notna(sel_row["packaging_category"]) else "-- Unassigned --"
                        if current_cat not in cat_options:
                            cat_options.append(current_cat)
                        cat_idx = cat_options.index(current_cat)
                        edit_category = st.selectbox("Packaging Category", cat_options, index=cat_idx, key="edit_f_category")

                        sup_val = str(sel_row["supplier_name"]) if pd.notna(sel_row["supplier_name"]) else ""
                        edit_supplier = st.text_input("Supplier Name", value=sup_val, key="edit_f_supplier")

                    with edit_col2:
                        st.markdown(
                            """
                            <div class="enterprise-card" style="margin-bottom: 12px;">
                                <div class="enterprise-card-header">
                                    <h4 class="enterprise-card-title">Physical Metrics</h4>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
                        w_val = f"{sel_row['weight_g']}" if pd.notna(sel_row["weight_g"]) else ""
                        edit_weight = st.text_input("Weight (g)", value=w_val, key="edit_f_weight", help="Tare weight in grams. Must be greater than 0.")

                        l_val = f"{sel_row['length_mm']}" if pd.notna(sel_row["length_mm"]) else ""
                        edit_length = st.text_input("Length (mm)", value=l_val, key="edit_f_length", help="Outer length in millimeters.")

                        width_val = f"{sel_row['width_mm']}" if pd.notna(sel_row["width_mm"]) else ""
                        edit_width = st.text_input("Width (mm)", value=width_val, key="edit_f_width", help="Outer width in millimeters.")

                        h_val = f"{sel_row['height_mm']}" if pd.notna(sel_row["height_mm"]) else ""
                        edit_height = st.text_input("Height (mm)", value=h_val, key="edit_f_height", help="Outer height in millimeters.")

                    with edit_col3:
                        st.markdown(
                            """
                            <div class="enterprise-card" style="margin-bottom: 12px;">
                                <div class="enterprise-card-header">
                                    <h4 class="enterprise-card-title">Circularity Attributes</h4>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
                        mat_val = str(sel_row["material_type"]) if pd.notna(sel_row["material_type"]) else ""
                        edit_material = st.text_input("Material Substrate", value=mat_val, key="edit_f_material")

                        grd_val = str(sel_row["material_grade"]) if pd.notna(sel_row["material_grade"]) else ""
                        edit_grade = st.text_input("Resin / Grade", value=grd_val, key="edit_f_grade")

                        pcr_val = f"{sel_row['recycled_content_pct']}" if pd.notna(sel_row["recycled_content_pct"]) else ""
                        edit_pcr = st.text_input("PCR Recycled Content (%)", value=pcr_val, key="edit_f_pcr", help="Post-consumer recycled content percentage (0 - 100).")

                        rec_val = str(sel_row["recyclability_info"]) if pd.notna(sel_row["recyclability_info"]) else ""
                        edit_recyclability = st.text_input("Recyclability Info", value=rec_val, key="edit_f_recyclability")

                        eol_val = str(sel_row["end_of_life_info"]) if pd.notna(sel_row["end_of_life_info"]) else ""
                        edit_eol = st.text_input("End-of-Life Info", value=eol_val, key="edit_f_eol")

                    # Edit Action Buttons
                    btn_save_col, btn_cancel_col, _ = st.columns([1.5, 1.5, 4])
                    with btn_save_col:
                        if st.button("💾 Save Changes", type="primary", key="btn_save_record", use_container_width=True):
                            val_errors = []

                            # Validate Weight
                            parsed_weight = None
                            if edit_weight.strip():
                                try:
                                    w_num = float(edit_weight.strip())
                                    if w_num <= 0:
                                        val_errors.append("Weight (g) must be a positive number greater than 0.")
                                    else:
                                        parsed_weight = w_num
                                except ValueError:
                                    val_errors.append("Weight (g) must be a valid numeric value.")

                            # Validate Dimensions
                            parsed_dims = {}
                            for d_label, d_val_str, d_key in [
                                ("Length (mm)", edit_length, "length_mm"),
                                ("Width (mm)", edit_width, "width_mm"),
                                ("Height (mm)", edit_height, "height_mm")
                            ]:
                                if d_val_str.strip():
                                    try:
                                        d_num = float(d_val_str.strip())
                                        if d_num <= 0:
                                            val_errors.append(f"{d_label} must be a positive number greater than 0.")
                                        else:
                                            parsed_dims[d_key] = d_num
                                    except ValueError:
                                        val_errors.append(f"{d_label} must be a valid numeric value.")
                                else:
                                    parsed_dims[d_key] = None

                            # Validate PCR %
                            parsed_pcr = None
                            if edit_pcr.strip():
                                try:
                                    p_num = float(edit_pcr.strip().replace("%", ""))
                                    if not (0.0 <= p_num <= 100.0):
                                        val_errors.append("Recycled Content (%) must be between 0% and 100%.")
                                    else:
                                        parsed_pcr = p_num
                                except ValueError:
                                    val_errors.append("Recycled Content (%) must be a valid numeric value.")

                            if val_errors:
                                for err in val_errors:
                                    st.error(f"❌ {err}")
                            elif st.session_state.get("import_in_progress"):
                                st.error("Cannot modify records while a data import is actively in progress.")
                            else:
                                chosen_cat = None if edit_category in ["-- Unassigned --", ""] else edit_category
                                updates = {
                                    "product_name": edit_prod_name.strip() if edit_prod_name.strip() else None,
                                    "packaging_category": chosen_cat,
                                    "material_type": edit_material.strip() if edit_material.strip() else None,
                                    "material_grade": edit_grade.strip() if edit_grade.strip() else None,
                                    "weight_g": parsed_weight,
                                    "length_mm": parsed_dims.get("length_mm"),
                                    "width_mm": parsed_dims.get("width_mm"),
                                    "height_mm": parsed_dims.get("height_mm"),
                                    "recycled_content_pct": parsed_pcr,
                                    "supplier_name": edit_supplier.strip() if edit_supplier.strip() else None,
                                    "recyclability_info": edit_recyclability.strip() if edit_recyclability.strip() else None,
                                    "end_of_life_info": edit_eol.strip() if edit_eol.strip() else None
                                }
                                success, err_msg = update_packaging_record(selected_pkg_id, updates)
                                if success:
                                    st.session_state["pkg_edit_mode"] = False
                                    st.session_state["pkg_success_message"] = f"Record '{selected_pkg_id}' successfully updated."
                                    st.rerun()
                                else:
                                    st.error(f"Failed to update record: {err_msg}")

                    with btn_cancel_col:
                        if st.button("Cancel", key="btn_cancel_edit", use_container_width=True):
                            st.session_state["pkg_edit_mode"] = False
                            st.rerun()

                else:
                    # View Mode: Display the 3 detailed specification cards with clean null-value formatting
                    def is_valid_metric(v):
                        if v is None or pd.isna(v):
                            return False
                        return str(v).strip().lower() not in ("nan", "none", "null", "")

                    if all(is_valid_metric(sel_row[d]) for d in ['length_mm', 'width_mm', 'height_mm']):
                        try:
                            l_val = float(sel_row['length_mm'])
                            w_val = float(sel_row['width_mm'])
                            h_val = float(sel_row['height_mm'])
                            dim_disp = f"{l_val:g} × {w_val:g} × {h_val:g} mm"
                            vol_disp = f"{(l_val * w_val * h_val) / 1000.0:,.1f} cm³"
                        except (ValueError, TypeError):
                            dim_disp = '<span style="color: var(--text-muted);">—</span>'
                            vol_disp = '<span style="color: var(--text-muted);">—</span>'
                    else:
                        dim_disp = '<span style="color: var(--text-muted);">—</span>'
                        vol_disp = '<span style="color: var(--text-muted);">—</span>'

                    weight_disp = clean_display_value(sel_row['weight_g'], suffix=" g") if is_valid_metric(sel_row['weight_g']) else '<span style="color: var(--text-muted);">—</span>'
                    pcr_disp = clean_display_value(sel_row['recycled_content_pct'], suffix="%") if is_valid_metric(sel_row['recycled_content_pct']) else '<span style="color: var(--text-muted);">—</span>'

                    insp_col1, insp_col2, insp_col3 = st.columns(3)
                    with insp_col1:
                        st.markdown(
                            f"""
                            <div class="enterprise-card">
                                <div class="enterprise-card-header">
                                    <h4 class="enterprise-card-title">General Identification</h4>
                                </div>
                                <p><strong>Packaging ID:</strong> <code>{clean_display_value(sel_row['packaging_id'], is_html=False)}</code></p>
                                <p><strong>Product Name:</strong> {clean_display_value(sel_row['product_name'])}</p>
                                <p><strong>Category:</strong> {clean_display_value(sel_row['packaging_category'])}</p>
                                <p><strong>Supplier:</strong> {clean_display_value(sel_row['supplier_name'])}</p>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                    with insp_col2:
                        st.markdown(
                            f"""
                            <div class="enterprise-card">
                                <div class="enterprise-card-header">
                                    <h4 class="enterprise-card-title">Physical Metrics</h4>
                                </div>
                                <p><strong>Weight:</strong> {weight_disp}</p>
                                <p><strong>Dimensions (L×W×H):</strong> {dim_disp}</p>
                                <p><strong>Calculated Volume:</strong> {vol_disp}</p>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )

                    with insp_col3:
                        st.markdown(
                            f"""
                            <div class="enterprise-card">
                                <div class="enterprise-card-header">
                                    <h4 class="enterprise-card-title">Circularity Attributes</h4>
                                </div>
                                <p><strong>Material Substrate:</strong> {clean_display_value(sel_row['material_type'])}</p>
                                <p><strong>Resin / Grade:</strong> {clean_display_value(sel_row['material_grade'])}</p>
                                <p><strong>PCR Recycled Content:</strong> {pcr_disp}</p>
                                <p><strong>Recyclability Info:</strong> {clean_display_value(sel_row['recyclability_info'])}</p>
                                <p><strong>End-of-Life:</strong> {clean_display_value(sel_row['end_of_life_info'])}</p>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
