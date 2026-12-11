"""
Unit tests for Phase 2 Enhancement: Delete Batch in Import History.
"""

import unittest
import sqlite3
from database.db import (
    get_db_connection,
    delete_import_batch,
    get_existing_packaging_ids,
    execute_full_import_transaction
)


class TestDeleteBatch(unittest.TestCase):

    def setUp(self):
        """Create two distinct test batches with packaging records."""
        self.batch1_records = [
            {"packaging_id": "PKG_BATCH1_A", "product_name": "Batch 1 Item A", "weight_g": 10.0},
            {"packaging_id": "PKG_BATCH1_B", "product_name": "Batch 1 Item B", "weight_g": 20.0}
        ]
        self.batch2_records = [
            {"packaging_id": "PKG_BATCH2_A", "product_name": "Batch 2 Item A", "weight_g": 30.0},
            {"packaging_id": "PKG_BATCH2_B", "product_name": "Batch 2 Item B", "weight_g": 40.0}
        ]

        self.b1_id, _ = execute_full_import_transaction(
            records=self.batch1_records,
            filename="test_batch1.xlsx",
            file_type="excel",
            total_rows=2,
            rejected_rows=0,
            duplicate_rows=0,
            sheet_name="Sheet1"
        )

        self.b2_id, _ = execute_full_import_transaction(
            records=self.batch2_records,
            filename="test_batch2.xlsx",
            file_type="excel",
            total_rows=2,
            rejected_rows=0,
            duplicate_rows=0,
            sheet_name="Sheet1"
        )

    def tearDown(self):
        """Clean up test batches if still existing."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM packaging_records WHERE import_batch_id IN (?, ?)", (self.b1_id, self.b2_id))
            cursor.execute("DELETE FROM import_batches WHERE id IN (?, ?)", (self.b1_id, self.b2_id))
            cursor.execute("DELETE FROM import_history WHERE import_id IN (?, ?)", (self.b1_id, self.b2_id))

    def test_delete_batch_strictly_scoped(self):
        """Confirm deleting batch 1 removes only batch 1 records, leaving batch 2 records untouched."""
        # Pre-check: both batches exist
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM packaging_records WHERE import_batch_id = ?", (self.b1_id,))
            self.assertEqual(cursor.fetchone()[0], 2)
            cursor.execute("SELECT COUNT(*) FROM packaging_records WHERE import_batch_id = ?", (self.b2_id,))
            self.assertEqual(cursor.fetchone()[0], 2)

        # Execute delete on batch 1 only
        success, deleted_count, err = delete_import_batch(self.b1_id)
        self.assertTrue(success, f"Delete batch failed: {err}")
        self.assertEqual(deleted_count, 2)
        self.assertIsNone(err)

        # Verify batch 1 records are completely gone
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM packaging_records WHERE import_batch_id = ?", (self.b1_id,))
            self.assertEqual(cursor.fetchone()[0], 0)

            # Verify batch 2 records are completely untouched
            cursor.execute("SELECT COUNT(*) FROM packaging_records WHERE import_batch_id = ?", (self.b2_id,))
            self.assertEqual(cursor.fetchone()[0], 2)

            # Verify batch 1 status updated to 'deleted' in import_batches
            cursor.execute("SELECT status, valid_records FROM import_batches WHERE id = ?", (self.b1_id,))
            row = cursor.fetchone()
            self.assertEqual(row["status"], "deleted")
            self.assertEqual(row["valid_records"], 0)

            # Verify batch 1 status updated to 'DELETED' in import_history
            cursor.execute("SELECT import_status, imported_rows FROM import_history WHERE import_id = ?", (self.b1_id,))
            h_row = cursor.fetchone()
            self.assertEqual(h_row["import_status"], "DELETED")
            self.assertEqual(h_row["imported_rows"], 0)

    def test_reimport_after_batch_delete_allowed(self):
        """Confirm deleted batch's packaging IDs are fresh and can be re-imported without duplicate errors."""
        existing_before = get_existing_packaging_ids()
        self.assertIn("PKG_BATCH1_A", existing_before)

        # Delete batch 1
        success, _, _ = delete_import_batch(self.b1_id)
        self.assertTrue(success)

        # Check existing IDs now
        existing_after = get_existing_packaging_ids()
        self.assertNotIn("PKG_BATCH1_A", existing_after)
        self.assertNotIn("PKG_BATCH1_B", existing_after)
        # But batch 2 items are still there
        self.assertIn("PKG_BATCH2_A", existing_after)

    def test_delete_nonexistent_batch(self):
        """Confirm deleting non-existent batch returns a clean error."""
        success, count, err = delete_import_batch(999999)
        self.assertFalse(success)
        self.assertEqual(count, 0)
        self.assertIn("not found", err.lower())


if __name__ == "__main__":
    unittest.main()
