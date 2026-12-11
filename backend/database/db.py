"""
Database connection and operation management for Packaging Data & Digital Readiness.
Provides safe SQLite connection handling, schema initialization, and query helpers.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

# Default database path
BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent if BASE_DIR.name == "backend" else BASE_DIR

if (ROOT_DIR / "packaging_readiness.db").exists():
    DB_PATH = ROOT_DIR / "packaging_readiness.db"
elif (BASE_DIR / "packaging_readiness.db").exists():
    DB_PATH = BASE_DIR / "packaging_readiness.db"
else:
    DB_PATH = ROOT_DIR / "packaging_readiness.db"

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db_path() -> Path:
    """Return the absolute path to the SQLite database file."""
    return DB_PATH


@contextmanager
def get_db_connection():
    """
    Context manager for SQLite database connections.
    Ensures safe commit/rollback and clean resource closure.
    """
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def init_database() -> Tuple[bool, str]:
    """
    Initializes database tables from schema.sql and seeds default rules and criteria.
    Returns (success: bool, message: str).
    """
    try:
        db_file = get_db_path()
        db_file.parent.mkdir(parents=True, exist_ok=True)

        if not SCHEMA_PATH.exists():
            return False, f"Schema file not found at {SCHEMA_PATH}"

        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            schema_sql = f.read()

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.executescript(schema_sql)

            # Seed default validation rules if empty
            cursor.execute("SELECT COUNT(*) FROM validation_rules")
            if cursor.fetchone()[0] == 0:
                _seed_default_validation_rules(cursor)
            else:
                # Ensure VAL-012 is not present in standard validation rules or findings
                cursor.execute("DELETE FROM validation_rules WHERE rule_code = 'VAL-012'")
                cursor.execute("DELETE FROM validation_results WHERE rule_code = 'VAL-012'")

            # Seed default assessment criteria if empty
            cursor.execute("SELECT COUNT(*) FROM assessment_criteria")
            if cursor.fetchone()[0] == 0:
                _seed_default_assessment_criteria(cursor)

        return True, "Database initialized successfully."
    except Exception as exc:
        return False, f"Database initialization failed: {str(exc)}"


def _seed_default_validation_rules(cursor: sqlite3.Cursor):
    """Seed baseline standard validation rules for packaging data."""
    rules = [
        ("VAL-001", "Mandatory Packaging ID", "packaging_id", "ERROR", "Packaging ID is required for traceability."),
        ("VAL-002", "Product Association", "product_name", "ERROR", "Product Name must be linked to packaging record."),
        ("VAL-003", "Material Type Definition", "material_type", "ERROR", "Material Type is required for recyclability determination."),
        ("VAL-004", "Weight Boundary Check", "weight_g", "ERROR", "Weight must be a positive number greater than 0."),
        ("VAL-005", "Packaging Category Required", "packaging_category", "WARNING", "Packaging Category (Primary, Secondary, Tertiary) should be specified."),
        ("VAL-006", "Material Grade Specification", "material_grade", "WARNING", "Specific material polymer/grade specification facilitates circularity assessment."),
        ("VAL-007", "Dimension Completeness", "length_mm", "WARNING", "Length, Width, and Height should all be populated for transport density calculation."),
        ("VAL-008", "Recycled Content Percentage Range", "recycled_content_pct", "WARNING", "Recycled content percentage must be between 0% and 100%."),
        ("VAL-009", "Supplier Traceability", "supplier_name", "WARNING", "Supplier Name should be identified for supply chain verification."),
        ("VAL-010", "End-of-Life Guidance", "end_of_life_info", "INFO", "End-of-Life instructions are recommended for consumer labeling compliance."),
        ("VAL-011", "Recyclability Assessment", "recyclability_info", "INFO", "Standardized recyclability designation should be documented.")
    ]
    cursor.executemany(
        """
        INSERT INTO validation_rules (rule_code, rule_name, field_name, severity, description, is_active)
        VALUES (?, ?, ?, ?, ?, 1)
        """,
        rules
    )


def _seed_default_assessment_criteria(cursor: sqlite3.Cursor):
    """Seed baseline digital readiness assessment criteria dimensions."""
    criteria = [
        ("CRIT-COM-01", "Data Completeness", "Mandatory Core Fields", "Proportion of packaging records with all required identification and dimension fields.", 1.2),
        ("CRIT-MAT-01", "Material Traceability", "Polymer / Grade Granularity", "Availability of exact resin or paperboard grade specifications.", 1.0),
        ("CRIT-CIR-01", "Circularity Attributes", "Post-Consumer Recycled Content", "Availability of validated post-consumer recycled (PCR) percentage.", 1.0),
        ("CRIT-DIM-01", "Dimensional Accuracy", "3D Volumetric Measurements", "Completeness of length, width, height, and unit weight parameters.", 0.8),
        ("CRIT-EOL-01", "End-of-Life Guidance", "Disposal & Recyclability Data", "Standardized end-of-life streams and recyclability documentation.", 1.0),
        ("CRIT-SUP-01", "Supply Chain Linkage", "Supplier & Batch Identification", "Linkage between physical packaging units and authenticated supplier records.", 0.8)
    ]
    cursor.executemany(
        """
        INSERT INTO assessment_criteria (criterion_code, dimension, criterion_name, description, weight, is_active)
        VALUES (?, ?, ?, ?, ?, 1)
        """,
        criteria
    )


def get_db_summary() -> Dict[str, Any]:
    """Retrieve database summary counts and health status for dashboards."""
    stats = {
        "connected": False,
        "total_records": 0,
        "total_batches": 0,
        "total_rules": 0,
        "total_issues": 0,
        "total_assessments": 0,
        "db_path": str(get_db_path()),
        "db_size_kb": 0
    }
    try:
        db_file = get_db_path()
        if db_file.exists():
            stats["db_size_kb"] = round(db_file.stat().st_size / 1024, 2)

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM packaging_records")
            stats["total_records"] = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM import_batches")
            stats["total_batches"] = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM validation_rules WHERE is_active = 1")
            stats["total_rules"] = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM validation_results")
            stats["total_issues"] = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM assessment_runs")
            stats["total_assessments"] = cursor.fetchone()[0]

            stats["connected"] = True
    except Exception:
        stats["connected"] = False

    return stats


def execute_query(sql: str, params: Optional[Tuple[Any, ...]] = None) -> List[Dict[str, Any]]:
    """Execute a read query and return records as a list of dictionaries."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params or ())
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def execute_statement(sql: str, params: Optional[Tuple[Any, ...]] = None) -> int:
    """Execute an INSERT/UPDATE/DELETE statement and return affected rows or lastrowid."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params or ())
        return cursor.lastrowid


def fetch_dataframe(sql: str, params: Optional[Tuple[Any, ...]] = None) -> pd.DataFrame:
    """Execute a query and return results as a Pandas DataFrame."""
    with get_db_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params or ())


def get_existing_packaging_ids() -> set:
    """Fetch all unique Packaging IDs currently stored in the database."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT packaging_id FROM packaging_records WHERE packaging_id IS NOT NULL")
        rows = cursor.fetchall()
        return {str(row[0]).strip() for row in rows if row[0] is not None}


def record_import_history(
    filename: str,
    file_type: str,
    total_rows: int,
    imported_rows: int,
    rejected_rows: int,
    duplicate_rows: int,
    sheet_name: Optional[str] = None,
    import_status: str = "COMPLETED",
    notes: Optional[str] = None
) -> int:
    """
    Inserts an import record into both import_history and import_batches for auditing and backward compatibility.
    Guarantees consistent identifier alignment between both tables.
    Returns the new import_id.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Insert into import_batches first
        cursor.execute(
            """
            INSERT INTO import_batches (
                filename, file_type, total_records, valid_records, error_records, status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (filename, file_type, total_rows, imported_rows, rejected_rows + duplicate_rows, import_status.lower(), notes)
        )
        batch_id = cursor.lastrowid

        # Insert into import_history with synchronized identifier
        cursor.execute(
            """
            INSERT INTO import_history (
                import_id, filename, file_type, sheet_name, total_rows, imported_rows,
                rejected_rows, duplicate_rows, import_status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (batch_id, filename, file_type, sheet_name, total_rows, imported_rows, rejected_rows, duplicate_rows, import_status, notes)
        )
        return batch_id


def _clean_sql_text(val: Any) -> Optional[str]:
    """Ensures blank/null/nan text values resolve to SQL NULL (None)."""
    if val is None or pd.isna(val):
        return None
    val_str = str(val).strip()
    if val_str.lower() in ("", "nan", "none", "null", "n/a", "na", "-", "undefined"):
        return None
    return val_str


def _clean_sql_numeric(val: Any) -> Optional[float]:
    """Ensures blank/null/nan numeric values resolve to SQL NULL (None)."""
    if val is None or pd.isna(val):
        return None
    try:
        num = float(val)
        if pd.isna(num):
            return None
        return num
    except (ValueError, TypeError):
        return None


def execute_full_import_transaction(
    records: List[Dict[str, Any]],
    filename: str,
    file_type: str,
    total_rows: int,
    rejected_rows: int,
    duplicate_rows: int,
    sheet_name: Optional[str] = None,
    notes: Optional[str] = None
) -> Tuple[int, Optional[str]]:
    """
    Executes an end-to-end import inside a single atomic SQLite transaction:
    1. Records batch in import_batches and import_history
    2. Inserts all packaging records with foreign key linkage
    If any error occurs, rolls back completely.
    """
    imported_count = len(records)
    status = "COMPLETED" if imported_count > 0 else "REJECTED"

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # 1. Log import batch
            cursor.execute(
                """
                INSERT INTO import_batches (
                    filename, file_type, total_records, valid_records, error_records, status, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (filename, file_type, total_rows, imported_count, rejected_rows + duplicate_rows, status.lower(), notes)
            )
            batch_id = cursor.lastrowid

            # 2. Log import history
            cursor.execute(
                """
                INSERT INTO import_history (
                    import_id, filename, file_type, sheet_name, total_rows, imported_rows,
                    rejected_rows, duplicate_rows, import_status, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (batch_id, filename, file_type, sheet_name, total_rows, imported_count, rejected_rows, duplicate_rows, status, notes)
            )

            # 3. Insert records
            if imported_count > 0:
                insert_sql = """
                INSERT INTO packaging_records (
                    import_batch_id, packaging_id, product_name, packaging_category,
                    material_type, material_grade, weight_g, length_mm, width_mm,
                    height_mm, recycled_content_pct, supplier_name, recyclability_info, end_of_life_info
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """

                rows_to_insert = [
                    (
                        batch_id,
                        _clean_sql_text(r.get("packaging_id")),
                        _clean_sql_text(r.get("product_name")),
                        _clean_sql_text(r.get("packaging_category")),
                        _clean_sql_text(r.get("material_type")),
                        _clean_sql_text(r.get("material_grade")),
                        _clean_sql_numeric(r.get("weight_g")),
                        _clean_sql_numeric(r.get("length_mm")),
                        _clean_sql_numeric(r.get("width_mm")),
                        _clean_sql_numeric(r.get("height_mm")),
                        _clean_sql_numeric(r.get("recycled_content_pct")),
                        _clean_sql_text(r.get("supplier_name")),
                        _clean_sql_text(r.get("recyclability_info")),
                        _clean_sql_text(r.get("end_of_life_info"))
                    )
                    for r in records
                ]
                cursor.executemany(insert_sql, rows_to_insert)

        return batch_id, None
    except Exception as exc:
        return 0, f"Database transaction failed: {str(exc)}"


def insert_packaging_records_transactional(
    records: List[Dict[str, Any]],
    import_batch_id: int
) -> Tuple[int, Optional[str]]:
    """
    Inserts a list of packaging records inside an explicit SQLite transaction.
    Guarantees all-or-nothing atomicity.
    """
    if not records:
        return 0, None

    insert_sql = """
    INSERT INTO packaging_records (
        import_batch_id, packaging_id, product_name, packaging_category,
        material_type, material_grade, weight_g, length_mm, width_mm,
        height_mm, recycled_content_pct, supplier_name, recyclability_info, end_of_life_info
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    rows_to_insert = [
        (
            import_batch_id,
            _clean_sql_text(r.get("packaging_id")),
            _clean_sql_text(r.get("product_name")),
            _clean_sql_text(r.get("packaging_category")),
            _clean_sql_text(r.get("material_type")),
            _clean_sql_text(r.get("material_grade")),
            _clean_sql_numeric(r.get("weight_g")),
            _clean_sql_numeric(r.get("length_mm")),
            _clean_sql_numeric(r.get("width_mm")),
            _clean_sql_numeric(r.get("height_mm")),
            _clean_sql_numeric(r.get("recycled_content_pct")),
            _clean_sql_text(r.get("supplier_name")),
            _clean_sql_text(r.get("recyclability_info")),
            _clean_sql_text(r.get("end_of_life_info"))
        )
        for r in records
    ]

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany(insert_sql, rows_to_insert)
        return len(rows_to_insert), None
    except Exception as exc:
        return 0, f"Database transaction failed: {str(exc)}"


def update_packaging_record(
    packaging_id: str,
    updates: Dict[str, Any]
) -> Tuple[bool, Optional[str]]:
    """
    Updates an existing packaging record using an atomic, parameterized query.
    Returns (True, None) on success or (False, error_message).
    """
    if not packaging_id or not str(packaging_id).strip():
        return False, "Packaging ID is required."

    allowed_fields = [
        "product_name", "packaging_category", "material_type", "material_grade",
        "weight_g", "length_mm", "width_mm", "height_mm", "recycled_content_pct",
        "supplier_name", "recyclability_info", "end_of_life_info"
    ]

    set_clauses = []
    params = []

    for f in allowed_fields:
        if f in updates:
            val = updates[f]
            if isinstance(val, str) and not val.strip():
                val = None
            set_clauses.append(f"{f} = ?")
            params.append(val)

    if not set_clauses:
        return False, "No valid fields provided for update."

    set_clauses.append("updated_at = CURRENT_TIMESTAMP")
    sql = f"UPDATE packaging_records SET {', '.join(set_clauses)} WHERE packaging_id = ?"
    params.append(str(packaging_id).strip())

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            if cursor.rowcount == 0:
                return False, f"Packaging record '{packaging_id}' not found."
        return True, None
    except sqlite3.OperationalError as op_err:
        if "locked" in str(op_err).lower():
            return False, "Database is temporarily busy or locked. Please try again."
        return False, f"Database operation failed: {str(op_err)}"
    except Exception as exc:
        return False, f"Failed to update packaging record: {str(exc)}"


def delete_packaging_record(packaging_id: str) -> Tuple[bool, Optional[str]]:
    """
    Deletes an existing packaging record and its related audit results inside an atomic transaction.
    Returns (True, None) on success or (False, error_message).
    """
    if not packaging_id or not str(packaging_id).strip():
        return False, "Packaging ID is required."

    pid = str(packaging_id).strip()
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # 1. Verify existence and retrieve integer ID
            cursor.execute("SELECT id FROM packaging_records WHERE packaging_id = ?", (pid,))
            row = cursor.fetchone()
            if not row:
                return False, f"Packaging record '{pid}' not found."
            rec_id = row[0]

            # 2. Delete linked validation results
            cursor.execute("DELETE FROM validation_results WHERE record_id = ?", (rec_id,))

            # 3. Delete packaging record
            cursor.execute("DELETE FROM packaging_records WHERE id = ?", (rec_id,))

        return True, None
    except sqlite3.OperationalError as op_err:
        if "locked" in str(op_err).lower():
            return False, "Database is temporarily busy or locked. Please try again."
        return False, f"Database operation failed: {str(op_err)}"
    except Exception as exc:
        return False, f"Failed to delete packaging record: {str(exc)}"


def delete_import_batch(batch_id: int) -> Tuple[bool, int, Optional[str]]:
    """
    Deletes all packaging records associated with a specific import batch and
    updates the audit trail (marking status as 'deleted') inside an atomic transaction.
    Returns (success: bool, records_deleted: int, error_message: Optional[str]).
    """
    try:
        b_id = int(batch_id)
    except (ValueError, TypeError):
        return False, 0, "Invalid Batch ID."

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # 1. Verify batch existence
            cursor.execute("SELECT id, filename FROM import_batches WHERE id = ?", (b_id,))
            b_row = cursor.fetchone()
            if not b_row:
                cursor.execute("SELECT import_id, filename FROM import_history WHERE import_id = ?", (b_id,))
                h_row = cursor.fetchone()
                if not h_row:
                    return False, 0, f"Import batch #{b_id} not found."
                filename = h_row["filename"]
            else:
                filename = b_row["filename"]

            # 2. Count records belonging to this batch
            cursor.execute(
                "SELECT id FROM packaging_records WHERE import_batch_id = ?",
                (b_id,)
            )
            records = cursor.fetchall()
            deleted_count = len(records)
            rec_ids = [r[0] for r in records]

            # 3. Delete linked validation results
            if rec_ids:
                placeholders = ",".join("?" * len(rec_ids))
                cursor.execute(
                    f"DELETE FROM validation_results WHERE record_id IN ({placeholders})",
                    rec_ids
                )

            # 4. Delete packaging records belonging to this batch only
            cursor.execute(
                "DELETE FROM packaging_records WHERE import_batch_id = ?",
                (b_id,)
            )

            # 5. Update audit trail in both import_batches and import_history
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            note_msg = f"Reverted batch: deleted {deleted_count} records on {now_str}"

            cursor.execute(
                """
                UPDATE import_batches 
                SET status = 'deleted',
                    valid_records = 0,
                    notes = CASE WHEN notes IS NULL OR notes = '' THEN ? ELSE notes || ' | ' || ? END
                WHERE id = ?
                """,
                (note_msg, note_msg, b_id)
            )

            cursor.execute(
                """
                UPDATE import_history
                SET import_status = 'DELETED',
                    imported_rows = 0,
                    notes = CASE WHEN notes IS NULL OR notes = '' THEN ? ELSE notes || ' | ' || ? END
                WHERE import_id = ?
                """,
                (note_msg, note_msg, b_id)
            )

        return True, deleted_count, None
    except sqlite3.OperationalError as op_err:
        if "locked" in str(op_err).lower():
            return False, 0, "Database is temporarily busy or locked. Please try again."
        return False, 0, f"Database error during batch deletion: {str(op_err)}"
    except Exception as exc:
        return False, 0, f"Failed to delete batch: {str(exc)}"


def clear_all_import_history() -> Tuple[bool, Optional[str]]:
    """
    Deletes all import batch history entries from import_batches and import_history
    within an atomic transaction while keeping active packaging records and audit findings intact.
    Returns (success: bool, error_message: Optional[str]).
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Disassociate active packaging records and validation results so they are NOT deleted
            cursor.execute("UPDATE packaging_records SET import_batch_id = NULL WHERE import_batch_id IS NOT NULL")
            cursor.execute("UPDATE validation_results SET import_batch_id = NULL WHERE import_batch_id IS NOT NULL")

            # Wipe all import batch history tables completely
            cursor.execute("DELETE FROM import_batches")
            cursor.execute("DELETE FROM import_history")

            # Reset autoincrement sequence for batch tables if sqlite_sequence exists
            try:
                cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('import_batches', 'import_history')")
            except sqlite3.OperationalError:
                pass

            conn.commit()
            return True, None
    except sqlite3.OperationalError as op_err:
        if "locked" in str(op_err).lower():
            return False, "Database is temporarily busy or locked. Please try again."
        return False, f"Database error while clearing history: {str(op_err)}"
    except Exception as e:
        return False, f"Unexpected error while clearing history: {str(e)}"

