"""
Page 3: Packaging Records
Searchable catalog repository for inspecting packaging items, material grades,
dimensions, and sustainability attributes.
"""

import streamlit as st
import pandas as pd
from database.db import fetch_dataframe
from modules.ui_theme import apply_enterprise_theme, render_sidebar_header, render_page_header, render_empty_state

st.set_page_config(page_title="Packaging Records | Packaging Readiness", page_icon="📦", layout="wide")
apply_enterprise_theme()
render_sidebar_header()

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
        description="The packaging records repository is currently empty. Ingest data using the Data Import module.",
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

    # Display Table with renamed clean columns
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
    
    st.dataframe(
        filtered_df[list(display_cols.keys())].rename(columns=display_cols),
        use_container_width=True,
        hide_index=True
    )

    # Detailed Record Inspector
    st.markdown("---")
    st.markdown("### Item Specification Inspector")
    if not filtered_df.empty:
        pkg_options = filtered_df["packaging_id"].dropna().tolist()
        if pkg_options:
            selected_pkg_id = st.selectbox("Select Packaging ID to Inspect", pkg_options)
            sel_row = filtered_df[filtered_df["packaging_id"] == selected_pkg_id].iloc[0]

            insp_col1, insp_col2, insp_col3 = st.columns(3)
            with insp_col1:
                st.markdown(
                    f"""
                    <div class="enterprise-card">
                        <div class="enterprise-card-header">
                            <h4 class="enterprise-card-title">General Identification</h4>
                        </div>
                        <p><strong>Packaging ID:</strong> <code>{sel_row['packaging_id']}</code></p>
                        <p><strong>Product Name:</strong> {sel_row['product_name'] or '<em>Unassigned</em>'}</p>
                        <p><strong>Category:</strong> {sel_row['packaging_category'] or '<em>Unassigned</em>'}</p>
                        <p><strong>Supplier:</strong> {sel_row['supplier_name'] or '<em>Unassigned</em>'}</p>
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
                        <p><strong>Weight:</strong> {f"{sel_row['weight_g']} g" if pd.notna(sel_row['weight_g']) else '<em>Missing</em>'}</p>
                        <p><strong>Dimensions (L×W×H):</strong> 
                            {f"{sel_row['length_mm']} × {sel_row['width_mm']} × {sel_row['height_mm']} mm" 
                             if all(pd.notna(sel_row[d]) for d in ['length_mm', 'width_mm', 'height_mm']) 
                             else '<em>Incomplete</em>'}</p>
                        <p><strong>Calculated Volume:</strong> 
                            {f"{(sel_row['length_mm'] * sel_row['width_mm'] * sel_row['height_mm'])/1000:,.1f} cm³"
                             if all(pd.notna(sel_row[d]) for d in ['length_mm', 'width_mm', 'height_mm'])
                             else '<em>N/A</em>'}</p>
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
                        <p><strong>Material Substrate:</strong> {sel_row['material_type'] or '<em>Unspecified</em>'}</p>
                        <p><strong>Resin / Grade:</strong> {sel_row['material_grade'] or '<em>Unspecified</em>'}</p>
                        <p><strong>PCR Recycled Content:</strong> {f"{sel_row['recycled_content_pct']}%" if pd.notna(sel_row['recycled_content_pct']) else '<em>Missing</em>'}</p>
                        <p><strong>Recyclability Info:</strong> {sel_row['recyclability_info'] or '<em>Unspecified</em>'}</p>
                        <p><strong>End-of-Life:</strong> {sel_row['end_of_life_info'] or '<em>Unspecified</em>'}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
