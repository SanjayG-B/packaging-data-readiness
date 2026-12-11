"""
Data Cleaning and Normalization Module.
Provides preprocessing utilities for string trimming, numeric coercion,
standardizing category nomenclature, and detecting invalid numeric formats.
"""

from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import numpy as np


def clean_text(val: Any) -> Optional[str]:
    """Clean string whitespace and standardize empty/null values to None."""
    if pd.isna(val) or val is None:
        return None
    val_str = str(val).strip()
    if val_str.lower() in ("", "nan", "none", "null", "n/a", "na", "-", "undefined"):
        return None
    return val_str


def clean_numeric(val: Any) -> Tuple[Optional[float], bool]:
    """
    Coerce value to float or None.
    Returns: (coerced_value, has_invalid_format)
    has_invalid_format is True if a non-empty string was provided that could not be parsed as a float.
    """
    if pd.isna(val) or val is None:
        return None, False
    
    val_str = str(val).strip()
    if val_str.lower() in ("", "nan", "none", "null", "n/a", "na", "-"):
        return None, False

    # Strip currency or percent signs or thousands separators if present
    cleaned_str = val_str.replace(",", "").replace("%", "").strip()
    try:
        num = float(cleaned_str)
        if np.isnan(num) or np.isinf(num):
            return None, True
        return num, False
    except (ValueError, TypeError):
        return None, True


def standardize_category(val: Any) -> Optional[str]:
    """Standardizes packaging hierarchy level into Primary, Secondary, or Tertiary."""
    if val is None or pd.isna(val):
        return None
    val_str = str(val).strip()
    if not val_str or val_str.lower() in ("", "nan", "none", "null", "n/a", "na", "-", "undefined"):
        return None
    v = val_str.lower()
    if "prim" in v or "inner" in v or "unit" in v or "individual" in v:
        return "Primary"
    elif "sec" in v or "carton" in v or "case" in v or "outer" in v or "box" in v:
        return "Secondary"
    elif "tert" in v or "pallet" in v or "transport" in v or "shipper" in v or "bulk" in v:
        return "Tertiary"
    return val_str.capitalize()


def clean_packaging_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """
    Cleans and standardizes an ingested DataFrame with canonical columns.
    Returns:
        (cleaned_df, numeric_anomalies_list)
        where numeric_anomalies_list contains details on any field values that had invalid formats.
    """
    cleaned_df = df.copy()
    numeric_anomalies = []

    text_fields = [
        "packaging_id", "product_name", "packaging_category",
        "material_type", "material_grade", "supplier_name",
        "recyclability_info", "end_of_life_info"
    ]

    for field in text_fields:
        if field in cleaned_df.columns:
            cleaned_vals = [clean_text(v) for v in cleaned_df[field]]
            cleaned_df[field] = pd.Series(cleaned_vals, index=cleaned_df.index, dtype=object)

    # Standardize category
    if "packaging_category" in cleaned_df.columns:
        cat_vals = [standardize_category(v) for v in cleaned_df["packaging_category"]]
        cleaned_df["packaging_category"] = pd.Series(cat_vals, index=cleaned_df.index, dtype=object)

    # Clean numeric fields and log invalid values
    numeric_fields = ["weight_g", "length_mm", "width_mm", "height_mm", "recycled_content_pct"]
    for field in numeric_fields:
        if field in cleaned_df.columns:
            new_vals = []
            for idx, val in enumerate(cleaned_df[field]):
                num_val, is_invalid = clean_numeric(val)
                new_vals.append(num_val)
                if is_invalid:
                    pkg_id = cleaned_df.iloc[idx].get("packaging_id", f"Row {idx + 1}")
                    numeric_anomalies.append({
                        "row_index": idx + 1,
                        "packaging_id": str(pkg_id) if pkg_id else f"Row {idx + 1}",
                        "field": field,
                        "raw_value": str(val)
                    })
            cleaned_df[field] = pd.Series(new_vals, index=cleaned_df.index, dtype=object)

    return cleaned_df, numeric_anomalies
