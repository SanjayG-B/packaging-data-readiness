"""
Database Reset Utility for Packaging Data & Digital Readiness.
Wipes all operational data records, import batches, audit findings,
and assessment results to prepare a clean state for live demonstration.
Preserves validation rules and assessment criteria configuration tables.
"""

import sqlite3
from pathlib import Path
from database.db import get_db_path

# Tables containing business configuration that must NOT be cleared
CONFIG_TABLES = {"validation_rules", "assessment_criteria"}

# Data tables to be cleared in order
DATA_TABLES = [
    "validation_results",
    "assessment_dimension_scores",
    "assessment_runs",
    "packaging_records",
    "import_history",
    "import_batches",
]


def reset_database():
    db_path = get_db_path()
    print(f"Connecting to database: {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Discover all user tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    all_tables = [row[0] for row in cursor.fetchall()]
    print(f"Discovered tables in database: {', '.join(all_tables)}")

    cleared_tables = []
    # Temporarily disable foreign keys for safe deletion across child tables
    cursor.execute("PRAGMA foreign_keys = OFF;")

    for table in DATA_TABLES:
        if table in all_tables:
            cursor.execute(f"DELETE FROM {table};")
            # Reset autoincrement sequence if sqlite_sequence exists
            try:
                cursor.execute(f"DELETE FROM sqlite_sequence WHERE name = '{table}';")
            except sqlite3.OperationalError:
                pass
            cleared_tables.append(table)
            print(f"  [✓] Cleared data from: {table}")

    cursor.execute("PRAGMA foreign_keys = ON;")
    conn.commit()

    # Verify validation_rules preserved
    cursor.execute("SELECT COUNT(*) FROM validation_rules;")
    rule_count = cursor.fetchone()[0]

    # Verify assessment_criteria preserved if present
    crit_count = 0
    if "assessment_criteria" in all_tables:
        cursor.execute("SELECT COUNT(*) FROM assessment_criteria;")
        crit_count = cursor.fetchone()[0]

    conn.close()

    print(
        f"\nDatabase reset complete. All {len(cleared_tables)} data tables cleared. "
        f"Validation rules preserved ({rule_count} rules active, {crit_count} criteria active)."
    )


if __name__ == "__main__":
    reset_database()
