"""
Gap Analysis Module for Packaging Data.
Computes attribute completeness, identifies systemic missing values, and profiles data gaps.
"""

from typing import Dict, List, Any
import pandas as pd
from database.db import fetch_dataframe


def compute_field_completeness() -> pd.DataFrame:
    """
    Analyzes all packaging records in database to compute completeness percentage
    for each key technical attribute.
    """
    df = fetch_dataframe("SELECT * FROM packaging_records")
    if df.empty:
        return pd.DataFrame(columns=["Field", "Total Records", "Populated", "Missing", "Completeness %"])

    tracked_fields = {
        "packaging_id": "Packaging ID",
        "product_name": "Product Name",
        "packaging_category": "Packaging Category",
        "material_type": "Material Type",
        "material_grade": "Material Grade",
        "weight_g": "Weight (g)",
        "length_mm": "Length (mm)",
        "width_mm": "Width (mm)",
        "height_mm": "Height (mm)",
        "recycled_content_pct": "Recycled Content (%)",
        "supplier_name": "Supplier Name",
        "recyclability_info": "Recyclability Info",
        "end_of_life_info": "End-of-Life Info"
    }

    total = len(df)
    results = []

    for col, display_name in tracked_fields.items():
        if col in df.columns:
            # Check for non-null and non-blank values
            s = df[col]
            if s.dtype == object or pd.api.types.is_string_dtype(s):
                valid_mask = s.notna() & (s.astype(str).str.strip() != "") & (~s.astype(str).str.strip().str.lower().isin(["none", "nan", "null"]))
                populated = int(valid_mask.sum())
            else:
                populated = int(s.notna().sum())
            missing = total - populated
            pct = round((populated / total) * 100, 1)
        else:
            populated = 0
            missing = total
            pct = 0.0

        results.append({
            "Field": display_name,
            "Total Records": total,
            "Populated": populated,
            "Missing": missing,
            "Completeness %": pct
        })

    return pd.DataFrame(results)


def get_records_with_critical_gaps() -> pd.DataFrame:
    """
    Returns records that are missing mandatory identification or specification attributes.
    """
    sql = """
    SELECT packaging_id, product_name, packaging_category, material_type, weight_g, supplier_name
    FROM packaging_records
    WHERE packaging_id IS NULL OR product_name IS NULL OR material_type IS NULL OR weight_g IS NULL
    """
    return fetch_dataframe(sql)
