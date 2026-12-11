"""
Rule-Based Validation Engine for Packaging Data.
Evaluates packaging records against active validation rules and generates actionable findings.
"""

from typing import Dict, List, Any, Optional
import pandas as pd
from database.db import get_db_connection, execute_query, execute_statement


class ValidationEngine:
    """
    Deterministic rule-based validation engine.
    Checks completeness, numeric ranges, formats, and structural coherence.
    """

    def __init__(self):
        self.rules = self.load_rules()

    @staticmethod
    def load_rules() -> List[Dict[str, Any]]:
        """Loads active validation rules from database."""
        sql = "SELECT rule_code, rule_name, field_name, severity, description FROM validation_rules WHERE is_active = 1"
        try:
            return execute_query(sql)
        except Exception:
            # Fallback if DB is not yet initialized
            return []

    def validate_record(self, record: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Validates a single record against standard packaging integrity rules.
        Returns a list of issue dictionaries.
        """
        issues = []
        record_id = record.get("id")

        # VAL-001: Mandatory Packaging ID
        pkg_id = record.get("packaging_id")
        if not pkg_id or str(pkg_id).strip() == "":
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-001",
                "field_name": "packaging_id",
                "severity": "ERROR",
                "message": "Missing packaging identifier. Traceability cannot be verified."
            })

        # VAL-002: Product Association
        prod_name = record.get("product_name")
        if not prod_name or str(prod_name).strip() == "":
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-002",
                "field_name": "product_name",
                "severity": "ERROR",
                "message": "Missing associated product name or SKU."
            })

        # VAL-003: Material Type Definition
        mat_type = record.get("material_type")
        if not mat_type or str(mat_type).strip() == "":
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-003",
                "field_name": "material_type",
                "severity": "ERROR",
                "message": "Missing primary substrate material (e.g. Corrugated, PET, Glass)."
            })

        # VAL-004: Weight Boundary Check
        weight = record.get("weight_g")
        if weight is None or pd.isna(weight):
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-004",
                "field_name": "weight_g",
                "severity": "ERROR",
                "message": "Weight (g) is empty or non-numeric."
            })
        elif weight <= 0:
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-004",
                "field_name": "weight_g",
                "severity": "ERROR",
                "message": f"Weight must be greater than 0g (found: {weight}g)."
            })

        # VAL-005: Packaging Category Required
        pkg_cat = record.get("packaging_category")
        if not pkg_cat or str(pkg_cat).strip() == "":
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-005",
                "field_name": "packaging_category",
                "severity": "WARNING",
                "message": "Packaging category (Primary / Secondary / Tertiary) is unassigned."
            })

        # VAL-006: Material Grade
        mat_grade = record.get("material_grade")
        if not mat_grade or str(mat_grade).strip() == "":
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-006",
                "field_name": "material_grade",
                "severity": "WARNING",
                "message": "Specific polymer grade, resin code, or paper flute is unspecified."
            })

        # VAL-007: Dimension Completeness
        l, w, h = record.get("length_mm"), record.get("width_mm"), record.get("height_mm")
        if any(dim is None or pd.isna(dim) for dim in (l, w, h)):
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-007",
                "field_name": "dimensions",
                "severity": "WARNING",
                "message": "Incomplete dimensions: Length, Width, or Height is missing."
            })
        elif any(dim <= 0 for dim in (l, w, h) if dim is not None):
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-007",
                "field_name": "dimensions",
                "severity": "ERROR",
                "message": "Dimensions must be strictly positive values in millimeters."
            })

        # VAL-008: Recycled Content Range
        pcr = record.get("recycled_content_pct")
        if pcr is not None and not pd.isna(pcr):
            if pcr < 0 or pcr > 100:
                issues.append({
                    "record_id": record_id,
                    "rule_code": "VAL-008",
                    "field_name": "recycled_content_pct",
                    "severity": "WARNING",
                    "message": f"Recycled content percentage must be 0-100% (found: {pcr}%)."
                })

        # VAL-009: Supplier Name
        supplier = record.get("supplier_name")
        if not supplier or str(supplier).strip() == "":
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-009",
                "field_name": "supplier_name",
                "severity": "WARNING",
                "message": "Packaging converter or supplier name is missing."
            })

        # VAL-010: End of life
        eol = record.get("end_of_life_info")
        if not eol or str(eol).strip() == "":
            issues.append({
                "record_id": record_id,
                "rule_code": "VAL-010",
                "field_name": "end_of_life_info",
                "severity": "INFO",
                "message": "End-of-life disposal stream documentation is missing."
            })

        return issues

    def run_validation(self, batch_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Runs validation across all records (or specific batch_id) and records findings into validation_results.
        Returns a summary dictionary of validation results.
        """
        # Fetch records
        if batch_id:
            sql = "SELECT * FROM packaging_records WHERE import_batch_id = ?"
            params = (batch_id,)
        else:
            sql = "SELECT * FROM packaging_records"
            params = ()

        records = execute_query(sql, params)
        if not records:
            return {"total_records": 0, "issues_count": 0, "errors": 0, "warnings": 0, "info": 0}

        all_issues = []
        for r in records:
            issues = self.validate_record(r)
            for iss in issues:
                iss["import_batch_id"] = r.get("import_batch_id")
                all_issues.append(iss)

        # Clear previous validation results for the target scope
        with get_db_connection() as conn:
            cursor = conn.cursor()
            if batch_id:
                cursor.execute("DELETE FROM validation_results WHERE import_batch_id = ?", (batch_id,))
            else:
                cursor.execute("DELETE FROM validation_results")

            # Insert new findings
            insert_sql = """
            INSERT INTO validation_results (record_id, import_batch_id, rule_code, field_name, severity, message)
            VALUES (?, ?, ?, ?, ?, ?)
            """
            rows_to_insert = [
                (iss["record_id"], iss["import_batch_id"], iss["rule_code"], iss["field_name"], iss["severity"], iss["message"])
                for iss in all_issues
            ]
            cursor.executemany(insert_sql, rows_to_insert)

        error_cnt = sum(1 for iss in all_issues if iss["severity"] == "ERROR")
        warn_cnt = sum(1 for iss in all_issues if iss["severity"] == "WARNING")
        info_cnt = sum(1 for iss in all_issues if iss["severity"] == "INFO")

        return {
            "total_records": len(records),
            "issues_count": len(all_issues),
            "errors": error_cnt,
            "warnings": warn_cnt,
            "info": info_cnt
        }


PLASTIC_MATERIAL_VARIANTS = {"plastic", "pet", "hdpe", "ldpe", "pp"}
PPWR_PLASTIC_RECYCLED_TARGET = 30.0


def evaluate_ppwr_plastic_alignment(records_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Independently evaluates plastic packaging records against the PPWR-aligned 30% recycled content target.
    Does not read or write validation_results.
    """
    columns = ["Packaging ID", "Product Name", "Material Type", "Recycled Content (%)", "Gap to Target"]
    if records_df is None or records_df.empty:
        return {"total_plastic": 0, "meeting_target": 0, "below_target_df": pd.DataFrame(columns=columns)}

    total_plastic = 0
    meeting_target = 0
    below_rows = []

    for _, row in records_df.iterrows():
        mat_raw = row.get("material_type")
        mat_norm = str(mat_raw).strip().lower() if mat_raw is not None and not pd.isna(mat_raw) else ""
        if mat_norm not in PLASTIC_MATERIAL_VARIANTS:
            continue

        total_plastic += 1
        pcr = row.get("recycled_content_pct")
        if pcr is None or pd.isna(pcr):
            continue

        try:
            pcr_val = float(pcr)
        except (TypeError, ValueError):
            continue

        if pcr_val >= PPWR_PLASTIC_RECYCLED_TARGET:
            meeting_target += 1
        elif 0 <= pcr_val < PPWR_PLASTIC_RECYCLED_TARGET:
            gap_val = round(PPWR_PLASTIC_RECYCLED_TARGET - pcr_val, 2)
            pcr_disp = int(pcr_val) if pcr_val.is_integer() else round(pcr_val, 2)
            gap_disp = int(gap_val) if float(gap_val).is_integer() else gap_val
            pkg_id = row.get("packaging_id")
            prod_name = row.get("product_name")
            below_rows.append({
                "Packaging ID": str(pkg_id).strip() if pkg_id is not None and not pd.isna(pkg_id) and str(pkg_id).strip() else "—",
                "Product Name": str(prod_name).strip() if prod_name is not None and not pd.isna(prod_name) and str(prod_name).strip() else "—",
                "Material Type": str(mat_raw).strip(),
                "Recycled Content (%)": f"{pcr_disp}%",
                "Gap to Target": f"{gap_disp}%",
            })

    return {
        "total_plastic": total_plastic,
        "meeting_target": meeting_target,
        "below_target_df": pd.DataFrame(below_rows, columns=columns),
    }
