"""
Data Import Module for Packaging Data & Digital Readiness.
Handles file inspection, multi-sheet Excel and CSV parsing, automated column mapping suggestions,
pre-import review validation (missing IDs, intra-file duplicates, DB duplicates, numeric checks),
and transactional SQLite ingestion.
"""

import io
import re
from typing import Any, Dict, List, Optional, Set, Tuple
import pandas as pd
from database.db import (
    get_existing_packaging_ids,
    record_import_history,
    execute_full_import_transaction
)
from modules.data_cleaning import clean_packaging_dataframe, clean_text

# 13 Standard Packaging Field Definitions
STANDARD_FIELDS = {
    "packaging_id": {
        "name": "packaging_id",
        "display_name": "Packaging ID",
        "db_column": "packaging_id",
        "required": True,
        "type": "text",
        "description": "Unique packaging identifier or SKU code (Mandatory)",
        "aliases": ["packaging id", "pkg id", "packaging_id", "package id", "sku", "item code", "id", "item id", "code", "part number"]
    },
    "product_name": {
        "name": "product_name",
        "display_name": "Product Name",
        "db_column": "product_name",
        "required": False,
        "type": "text",
        "description": "Associated consumer or product SKU name",
        "aliases": ["product name", "product", "product_name", "item name", "sku name", "title", "product title"]
    },
    "packaging_category": {
        "name": "packaging_category",
        "display_name": "Packaging Category",
        "db_column": "packaging_category",
        "required": False,
        "type": "text",
        "description": "Packaging level (Primary, Secondary, Tertiary)",
        "aliases": ["packaging category", "category", "packaging_type", "type", "packaging level", "level", "hierarchy", "pkg category"]
    },
    "material_type": {
        "name": "material_type",
        "display_name": "Material Type",
        "db_column": "material_type",
        "required": False,
        "type": "text",
        "description": "Primary material substrate (e.g. PET, Corrugated Board, Glass, Aluminum)",
        "aliases": ["material type", "material", "material_type", "substrate", "base material", "material name", "packaging material"]
    },
    "material_grade": {
        "name": "material_grade",
        "display_name": "Material Grade",
        "db_column": "material_grade",
        "required": False,
        "type": "text",
        "description": "Specific resin code, polymer grade, or paper flute spec",
        "aliases": ["material grade", "grade", "resin code", "polymer grade", "material_grade", "specification", "resin", "flute"]
    },
    "weight_g": {
        "name": "weight_g",
        "display_name": "Weight (g)",
        "db_column": "weight_g",
        "required": False,
        "type": "numeric",
        "description": "Tare unit weight in grams",
        "aliases": ["weight (g)", "weight_g", "weight", "weight (grams)", "unit weight (g)", "mass (g)", "tare weight", "weight_grams", "unit weight"]
    },
    "length_mm": {
        "name": "length_mm",
        "display_name": "Length (mm)",
        "db_column": "length_mm",
        "required": False,
        "type": "numeric",
        "description": "Outer length in millimeters",
        "aliases": ["length (mm)", "length_mm", "length", "l (mm)", "outer length", "length mm", "length_milli"]
    },
    "width_mm": {
        "name": "width_mm",
        "display_name": "Width (mm)",
        "db_column": "width_mm",
        "required": False,
        "type": "numeric",
        "description": "Outer width in millimeters",
        "aliases": ["width (mm)", "width_mm", "width", "w (mm)", "outer width", "width mm", "width_milli"]
    },
    "height_mm": {
        "name": "height_mm",
        "display_name": "Height (mm)",
        "db_column": "height_mm",
        "required": False,
        "type": "numeric",
        "description": "Outer height in millimeters",
        "aliases": ["height (mm)", "height_mm", "height", "h (mm)", "outer height", "height mm", "depth (mm)", "height_milli"]
    },
    "recycled_content_percent": {
        "name": "recycled_content_percent",
        "display_name": "Recycled Content (%)",
        "db_column": "recycled_content_pct",
        "required": False,
        "type": "numeric",
        "description": "Certified post-consumer recycled content percentage (0-100%)",
        "aliases": [
            "recycled content (%)", "recycled (%)", "recycled(%)", "recycled %", "recycled",
            "recycled content", "recycled content pct", "recycled content percent", "recycled_content_pct",
            "recycled_content_percent", "recycled_content", "recycled pct", "recycled percentage",
            "pcr %", "pcr (%)", "pcr(%)", "pcr", "pcr content", "pcr percentage", "pcr_pct",
            "post consumer recycled", "post-consumer recycled", "post consumer recycled (%)",
            "% recycled", "% pcr", "recycled material %", "recycled content %"
        ]
    },
    "supplier_name": {
        "name": "supplier_name",
        "display_name": "Supplier Name",
        "db_column": "supplier_name",
        "required": False,
        "type": "text",
        "description": "Packaging converter, vendor or manufacturer entity",
        "aliases": ["supplier name", "supplier", "vendor", "supplier_name", "manufacturer", "converter", "vendor name"]
    },
    "recyclability_information": {
        "name": "recyclability_information",
        "display_name": "Recyclability Information",
        "db_column": "recyclability_info",
        "required": False,
        "type": "text",
        "description": "Standard recyclability claim or certification",
        "aliases": ["recyclability information", "recyclability", "recyclable", "recyclability_info", "recyclability classification", "recyclability_information", "recycling claim"]
    },
    "end_of_life_information": {
        "name": "end_of_life_information",
        "display_name": "End-of-Life Information",
        "db_column": "end_of_life_info",
        "required": False,
        "type": "text",
        "description": "Disposal stream instructions or consumer sorting guidance",
        "aliases": ["end-of-life information", "end of life", "eol", "disposal info", "end_of_life_info", "disposal stream", "end_of_life_information", "sorting instructions"]
    }
}

EXPECTED_COLUMNS_DISPLAY = [f["display_name"] for f in STANDARD_FIELDS.values()]


def format_file_size(size_bytes: int) -> str:
    """Format byte size into human-readable string (KB, MB)."""
    if size_bytes < 1024:
        return f"{size_bytes} Bytes"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.2f} MB"


def inspect_file(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """
    Inspects an uploaded file for validity, extension, file size, and Excel sheet names.
    """
    info = {
        "filename": filename,
        "file_type": "unknown",
        "file_size": len(file_bytes),
        "file_size_formatted": format_file_size(len(file_bytes)),
        "sheet_names": [],
        "error": None
    }

    if not file_bytes:
        info["error"] = "The uploaded file is empty (0 bytes)."
        return info

    lower_name = filename.lower()
    if lower_name.endswith(".csv"):
        info["file_type"] = "csv"
    elif lower_name.endswith((".xlsx", ".xls")):
        info["file_type"] = "excel"
        try:
            excel_file = pd.ExcelFile(io.BytesIO(file_bytes))
            info["sheet_names"] = excel_file.sheet_names
            if not info["sheet_names"]:
                info["error"] = "The Excel workbook contains no sheets."
        except Exception as exc:
            info["error"] = f"Unable to read Excel workbook: {str(exc)}"
    else:
        info["error"] = f"Unsupported file type for '{filename}'. Please upload an Excel (.xlsx, .xls) or CSV (.csv) file."

    return info


def load_file_data(
    file_bytes: bytes,
    filename: str,
    sheet_name: Optional[str] = None
) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
    """
    Reads an uploaded CSV or specific Excel sheet into a Pandas DataFrame without altering raw data.
    """
    if not file_bytes:
        return None, "The uploaded file is empty."

    lower_name = filename.lower()
    try:
        if lower_name.endswith(".csv"):
            try:
                df = pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(io.BytesIO(file_bytes), encoding="latin1")
        elif lower_name.endswith((".xlsx", ".xls")):
            sheet = sheet_name if sheet_name else 0
            df = pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet)
        else:
            return None, f"Unsupported file format: {filename}"

        if df is None or df.empty:
            return None, "The selected file or worksheet contains no data rows."

        # Clean column names of leading/trailing whitespace
        df.columns = [str(c).strip() for c in df.columns]

        return df, None
    except Exception as exc:
        return None, f"Error parsing file: {str(exc)}"


def _normalize_header_name(header: str) -> str:
    """Normalize a header string for fuzzy matching (strip units, punctuation, casing)."""
    s = str(header).lower().strip()
    # Remove contents inside parentheses e.g. " (g)", " (mm)", " (%)"
    s = re.sub(r"\(.*?\)", "", s)
    # Replace separators with single space
    s = re.sub(r"[-_./\\]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def suggest_mappings(source_columns: List[str]) -> Dict[str, Optional[str]]:
    """
    Automatically suggests standard field mappings for the provided source columns.
    Ensures that a single source column is not mapped to multiple standard fields in suggestion.
    """
    suggestions = {field_key: None for field_key in STANDARD_FIELDS}
    mapped_source_cols = set()

    normalized_source = {col: _normalize_header_name(col) for col in source_columns}

    # Pass 1: Exact alias or exact normalized match
    for field_key, field_meta in STANDARD_FIELDS.items():
        aliases = [a.lower().strip() for a in field_meta["aliases"]]
        for orig_col, norm_col in normalized_source.items():
            if orig_col in mapped_source_cols:
                continue
            orig_lower = orig_col.lower().strip()
            if orig_lower in aliases or norm_col in aliases or orig_lower == field_key:
                suggestions[field_key] = orig_col
                mapped_source_cols.add(orig_col)
                break

    # Pass 2: Fuzzy / substring match for remaining unmapped fields
    for field_key, field_meta in STANDARD_FIELDS.items():
        if suggestions[field_key] is not None:
            continue
        key_tokens = set(_normalize_header_name(field_meta["display_name"]).split())
        for orig_col, norm_col in normalized_source.items():
            if orig_col in mapped_source_cols:
                continue
            source_tokens = set(norm_col.split())
            if key_tokens and key_tokens.issubset(source_tokens):
                suggestions[field_key] = orig_col
                mapped_source_cols.add(orig_col)
                break

    return suggestions


def validate_mapping_conflicts(mapping: Dict[str, Optional[str]]) -> List[str]:
    """
    Checks if multiple standard fields are mapped to the exact same source column.
    Returns a list of warning messages.
    """
    warnings = []
    source_to_targets: Dict[str, List[str]] = {}
    for target_field, source_col in mapping.items():
        if source_col and source_col != "-- Unmapped --":
            source_to_targets.setdefault(source_col, []).append(STANDARD_FIELDS[target_field]["display_name"])

    for source_col, targets in source_to_targets.items():
        if len(targets) > 1:
            warnings.append(
                f"Source column '{source_col}' is assigned to multiple fields: {', '.join(targets)}. "
                f"Please ensure each source column maps to a unique standard field."
            )

    return warnings


def prepare_mapped_dataframe(source_df: pd.DataFrame, mapping: Dict[str, Optional[str]]) -> pd.DataFrame:
    """
    Constructs a standardized DataFrame using canonical database column names.
    Unmapped fields are initialized with None/NaN.
    """
    mapped_df = pd.DataFrame(index=source_df.index)

    for field_key, field_meta in STANDARD_FIELDS.items():
        db_col = field_meta["db_column"]
        source_col = mapping.get(field_key)
        if source_col and source_col != "-- Unmapped --" and source_col in source_df.columns:
            mapped_df[db_col] = source_df[source_col]
        else:
            mapped_df[db_col] = None

    return mapped_df


def analyze_import_dataset(
    mapped_df: pd.DataFrame,
    existing_db_ids: Set[str]
) -> Dict[str, Any]:
    """
    Analyzes mapped data before database commitment:
    - Identifies records missing Packaging IDs.
    - Identifies duplicate Packaging IDs within the uploaded file.
    - Identifies duplicate Packaging IDs already present in SQLite.
    - Detects invalid numeric values in numeric columns.
    - Identifies net eligible records.
    """
    total_rows = len(mapped_df)
    
    # 1. Clean and normalize mapped fields
    cleaned_df, numeric_anomalies = clean_packaging_dataframe(mapped_df)

    # 2. Identify missing Packaging IDs
    is_missing_id = cleaned_df["packaging_id"].isna() | (cleaned_df["packaging_id"] == "")
    missing_id_rows = cleaned_df[is_missing_id].copy()
    valid_id_df = cleaned_df[~is_missing_id].copy()

    # 3. Identify duplicate Packaging IDs within the uploaded file
    is_file_dup = valid_id_df.duplicated(subset=["packaging_id"], keep="first")
    duplicate_file_rows = valid_id_df[is_file_dup].copy()
    unique_file_df = valid_id_df[~is_file_dup].copy()

    # 4. Identify duplicate Packaging IDs already present in SQLite
    is_db_dup = unique_file_df["packaging_id"].astype(str).str.strip().isin(existing_db_ids)
    duplicate_db_rows = unique_file_df[is_db_dup].copy()
    eligible_df = unique_file_df[~is_db_dup].copy()

    summary_counts = {
        "total_rows": total_rows,
        "missing_id_count": len(missing_id_rows),
        "file_duplicate_count": len(duplicate_file_rows),
        "db_duplicate_count": len(duplicate_db_rows),
        "eligible_count": len(eligible_df),
        "numeric_anomaly_count": len(numeric_anomalies)
    }

    return {
        "summary": summary_counts,
        "cleaned_df": cleaned_df,
        "missing_id_rows": missing_id_rows,
        "duplicate_file_rows": duplicate_file_rows,
        "duplicate_db_rows": duplicate_db_rows,
        "numeric_anomalies": numeric_anomalies,
        "eligible_df": eligible_df,
        "unique_file_df": unique_file_df
    }


def execute_import(
    eligible_df: pd.DataFrame,
    filename: str,
    file_type: str,
    total_rows: int,
    rejected_rows: int,
    duplicate_rows: int,
    sheet_name: Optional[str] = None,
    notes: Optional[str] = None
) -> Tuple[int, Optional[str]]:
    """
    Executes atomic database import in a single transaction:
    - Logs metadata in import_history and import_batches.
    - Inserts eligible packaging records with synchronized IDs.
    - Prevents partial imports via transaction rollback.
    """
    records = eligible_df.to_dict(orient="records") if eligible_df is not None and not eligible_df.empty else []
    return execute_full_import_transaction(
        records=records,
        filename=filename,
        file_type=file_type,
        total_rows=total_rows,
        rejected_rows=rejected_rows,
        duplicate_rows=duplicate_rows,
        sheet_name=sheet_name,
        notes=notes
    )
