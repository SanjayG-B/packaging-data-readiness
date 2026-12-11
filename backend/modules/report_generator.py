"""
Report Generator Module for Packaging Data & Digital Readiness.
Prepares structured summaries, audit logs, and exportable tabular datasets.
"""

import io
from typing import Dict, Any, Tuple
import pandas as pd
from database.db import fetch_dataframe


def generate_packaging_audit_export() -> Tuple[bytes, bytes]:
    """
    Exports the current packaging catalog with validation status into CSV and Excel formats.
    Returns: (csv_bytes, excel_bytes)
    """
    records_df = fetch_dataframe("""
        SELECT 
            p.packaging_id AS "Packaging ID",
            p.product_name AS "Product Name",
            p.packaging_category AS "Packaging Category",
            p.material_type AS "Material Type",
            p.material_grade AS "Material Grade",
            p.weight_g AS "Weight (g)",
            p.length_mm AS "Length (mm)",
            p.width_mm AS "Width (mm)",
            p.height_mm AS "Height (mm)",
            p.recycled_content_pct AS "Recycled Content (%)",
            p.supplier_name AS "Supplier Name",
            p.recyclability_info AS "Recyclability Info",
            p.end_of_life_info AS "End-of-Life Info",
            b.filename AS "Source File",
            p.created_at AS "Record Date"
        FROM packaging_records p
        LEFT JOIN import_batches b ON p.import_batch_id = b.id
        ORDER BY p.id ASC
    """)

    # CSV bytes
    csv_buffer = io.StringIO()
    records_df.to_csv(csv_buffer, index=False)
    csv_bytes = csv_buffer.getvalue().encode("utf-8")

    # Excel bytes
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        records_df.to_excel(writer, index=False, sheet_name="Packaging Inventory")
    excel_bytes = excel_buffer.getvalue()

    return csv_bytes, excel_bytes


def generate_validation_issues_export() -> bytes:
    """Exports active validation issues to CSV."""
    issues_df = fetch_dataframe("""
        SELECT 
            p.packaging_id AS "Packaging ID",
            p.product_name AS "Product Name",
            v.severity AS "Severity",
            v.rule_code AS "Rule Code",
            v.field_name AS "Affected Field",
            v.message AS "Validation Message",
            v.created_at AS "Detected At"
        FROM validation_results v
        JOIN packaging_records p ON v.record_id = p.id
        ORDER BY CASE v.severity WHEN 'ERROR' THEN 1 WHEN 'WARNING' THEN 2 ELSE 3 END, v.id ASC
    """)
    csv_buffer = io.StringIO()
    issues_df.to_csv(csv_buffer, index=False)
    return csv_buffer.getvalue().encode("utf-8")
