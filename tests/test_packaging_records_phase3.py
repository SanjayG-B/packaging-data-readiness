"""
Unit tests for Phase 3: Packaging Records Edit & Delete functionality.
"""

import unittest
import sqlite3
from database.db import (
    get_db_connection,
    update_packaging_record,
    delete_packaging_record,
    get_db_summary
)


class TestPackagingRecordsPhase3(unittest.TestCase):

    def setUp(self):
        """Insert a known test packaging record before each test."""
        self.test_pkg_id = "PKG_TEST_PHASE3"
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM packaging_records WHERE packaging_id = ?", (self.test_pkg_id,))
            cursor.execute(
                """
                INSERT INTO packaging_records (
                    packaging_id, product_name, packaging_category, material_type,
                    material_grade, weight_g, length_mm, width_mm, height_mm,
                    recycled_content_pct, supplier_name, recyclability_info, end_of_life_info
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self.test_pkg_id, "Test Shampoo", "Primary", "PET",
                    "Virgin PET", 30.0, 100.0, 50.0, 200.0,
                    25.0, "Original Supplier Ltd", "Widely Recycled", "Curbside Blue Bin"
                )
            )

    def tearDown(self):
        """Clean up the test record."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM packaging_records WHERE packaging_id = ?", (self.test_pkg_id,))

    def test_update_record_success(self):
        """Test successful update of multiple fields."""
        updates = {
            "supplier_name": "Updated Supplier Corp",
            "weight_g": 35.5,
            "packaging_category": "Secondary",
            "recycled_content_pct": 50.0
        }
        success, err = update_packaging_record(self.test_pkg_id, updates)
        self.assertTrue(success, f"Update failed: {err}")
        self.assertIsNone(err)

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT supplier_name, weight_g, packaging_category, recycled_content_pct FROM packaging_records WHERE packaging_id = ?",
                (self.test_pkg_id,)
            )
            row = cursor.fetchone()
            self.assertEqual(row["supplier_name"], "Updated Supplier Corp")
            self.assertEqual(row["weight_g"], 35.5)
            self.assertEqual(row["packaging_category"], "Secondary")
            self.assertEqual(row["recycled_content_pct"], 50.0)

    def test_update_record_not_found(self):
        """Test update on non-existent record returns clean error."""
        success, err = update_packaging_record("NON_EXISTENT_ID_999", {"supplier_name": "Ghost"})
        self.assertFalse(success)
        self.assertIn("not found", err.lower())

    def test_update_record_empty_fields(self):
        """Test update with no fields returns clean error."""
        success, err = update_packaging_record(self.test_pkg_id, {})
        self.assertFalse(success)
        self.assertIn("no valid fields", err.lower())

    def test_delete_record_success(self):
        """Test successful deletion of a record and associated audit results."""
        # Insert a mock validation result
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM packaging_records WHERE packaging_id = ?", (self.test_pkg_id,))
            rec_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO validation_results (record_id, rule_code, field_name, severity, message)
                VALUES (?, ?, ?, ?, ?)
                """,
                (rec_id, "VAL-001", "packaging_id", "INFO", "Test audit record")
            )

        success, err = delete_packaging_record(self.test_pkg_id)
        self.assertTrue(success, f"Delete failed: {err}")
        self.assertIsNone(err)

        # Confirm deleted from database
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM packaging_records WHERE packaging_id = ?", (self.test_pkg_id,))
            self.assertEqual(cursor.fetchone()[0], 0)
            cursor.execute("SELECT COUNT(*) FROM validation_results WHERE record_id = ?", (rec_id,))
            self.assertEqual(cursor.fetchone()[0], 0)

    def test_delete_record_not_found(self):
        """Test delete on non-existent record returns clean error."""
        success, err = delete_packaging_record("NON_EXISTENT_ID_999")
        self.assertFalse(success)
        self.assertIn("not found", err.lower())


if __name__ == "__main__":
    unittest.main()
