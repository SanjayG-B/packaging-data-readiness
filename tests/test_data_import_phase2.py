"""
Automated Comprehensive Test Suite for Phase 2: Data Import Module.
Tests all 10 scenarios specified in the requirements:
1. Valid Excel file (.xlsx)
2. Valid CSV file (.csv)
3. Excel file with multiple sheets
4. File with missing optional fields
5. File with missing Packaging IDs
6. File with duplicate Packaging IDs within the file
7. File with invalid numeric values
8. Empty file
9. File with unexpected column names
10. File containing records already present in SQLite.
"""

import io
import os
import sys
import unittest
import pandas as pd
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import database.db as db
import modules.data_import as data_import
import modules.data_cleaning as data_cleaning


class TestPhase2DataImport(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Ensure database schema is initialized and up to date."""
        ok, msg = db.init_database()
        assert ok, f"DB init failed: {msg}"

    def test_01_valid_excel_file(self):
        """1. A valid Excel file (.xlsx)."""
        df = pd.DataFrame({
            "Packaging ID": ["PKG-EXCEL-01", "PKG-EXCEL-02"],
            "Product Name": ["Organic Milk 1L", "Almond Beverage 1L"],
            "Weight (g)": [32.5, 34.0],
            "Material Type": ["HDPE", "PET"]
        })
        buffer = io.BytesIO()
        df.to_excel(buffer, index=False, engine="openpyxl")
        file_bytes = buffer.getvalue()

        info = data_import.inspect_file(file_bytes, "catalog_valid.xlsx")
        self.assertIsNone(info["error"])
        self.assertEqual(info["file_type"], "excel")

        loaded_df, err = data_import.load_file_data(file_bytes, "catalog_valid.xlsx")
        self.assertIsNone(err)
        self.assertEqual(len(loaded_df), 2)

        mapping = data_import.suggest_mappings(list(loaded_df.columns))
        self.assertEqual(mapping["packaging_id"], "Packaging ID")
        self.assertEqual(mapping["weight_g"], "Weight (g)")

        mapped_df = data_import.prepare_mapped_dataframe(loaded_df, mapping)
        existing_ids = db.get_existing_packaging_ids()
        analysis = data_import.analyze_import_dataset(mapped_df, existing_ids)
        self.assertEqual(analysis["summary"]["total_rows"], 2)
        self.assertEqual(analysis["summary"]["missing_id_count"], 0)

    def test_02_valid_csv_file(self):
        """2. A valid CSV file (.csv)."""
        csv_text = "Packaging ID,Product Name,Material Type,Weight (g)\nPKG-CSV-01,Green Tea 500ml,PET,24.5\nPKG-CSV-02,Black Tea 500ml,PET,24.5\n"
        file_bytes = csv_text.encode("utf-8")

        info = data_import.inspect_file(file_bytes, "catalog_valid.csv")
        self.assertIsNone(info["error"])
        self.assertEqual(info["file_type"], "csv")

        loaded_df, err = data_import.load_file_data(file_bytes, "catalog_valid.csv")
        self.assertIsNone(err)
        self.assertEqual(len(loaded_df), 2)

        mapping = data_import.suggest_mappings(list(loaded_df.columns))
        self.assertEqual(mapping["packaging_id"], "Packaging ID")

    def test_03_excel_multiple_sheets(self):
        """3. An Excel file with multiple sheets."""
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            pd.DataFrame({"Packaging ID": ["PKG-S1-01"], "Product Name": ["Sheet 1 Item"]}).to_excel(writer, sheet_name="Bottles", index=False)
            pd.DataFrame({"Packaging ID": ["PKG-S2-01", "PKG-S2-02"], "Product Name": ["Sheet 2 Item A", "Sheet 2 Item B"]}).to_excel(writer, sheet_name="Cartons", index=False)
        file_bytes = buffer.getvalue()

        info = data_import.inspect_file(file_bytes, "multisheet.xlsx")
        self.assertIsNone(info["error"])
        self.assertEqual(info["sheet_names"], ["Bottles", "Cartons"])

        # Load first sheet
        df_sheet1, err1 = data_import.load_file_data(file_bytes, "multisheet.xlsx", sheet_name="Bottles")
        self.assertIsNone(err1)
        self.assertEqual(len(df_sheet1), 1)

        # Load second sheet
        df_sheet2, err2 = data_import.load_file_data(file_bytes, "multisheet.xlsx", sheet_name="Cartons")
        self.assertIsNone(err2)
        self.assertEqual(len(df_sheet2), 2)

    def test_04_missing_optional_fields(self):
        """4. A file with missing optional fields."""
        # Only Packaging ID and Material Type provided
        df = pd.DataFrame({
            "Packaging ID": ["PKG-MIN-01", "PKG-MIN-02"],
            "Material Type": ["Glass", "Aluminum"]
        })
        mapping = data_import.suggest_mappings(list(df.columns))
        mapped_df = data_import.prepare_mapped_dataframe(df, mapping)
        existing_ids = db.get_existing_packaging_ids()
        analysis = data_import.analyze_import_dataset(mapped_df, existing_ids)

        # Should be eligible despite missing dimensions/weights/suppliers
        self.assertEqual(analysis["summary"]["missing_id_count"], 0)
        self.assertEqual(analysis["summary"]["total_rows"], 2)
        self.assertIn("length_mm", mapped_df.columns)
        self.assertTrue(mapped_df["length_mm"].isna().all())

    def test_05_missing_packaging_ids(self):
        """5. A file with missing Packaging IDs."""
        df = pd.DataFrame({
            "Packaging ID": ["PKG-OK-01", None, "", "   ", "PKG-OK-02"],
            "Product Name": ["Valid 1", "Missing 1", "Missing 2", "Missing 3", "Valid 2"]
        })
        mapping = {"packaging_id": "Packaging ID", "product_name": "Product Name"}
        mapped_df = data_import.prepare_mapped_dataframe(df, mapping)
        analysis = data_import.analyze_import_dataset(mapped_df, set())

        # 3 rows lack packaging_id
        self.assertEqual(analysis["summary"]["missing_id_count"], 3)
        self.assertEqual(analysis["summary"]["total_rows"], 5)
        # Only 2 rows have valid IDs
        self.assertEqual(len(analysis["unique_file_df"]), 2)

    def test_06_duplicate_packaging_ids_in_file(self):
        """6. A file with duplicate Packaging IDs within the file."""
        df = pd.DataFrame({
            "Packaging ID": ["PKG-DUP-01", "PKG-DUP-02", "PKG-DUP-01", "PKG-DUP-03", "PKG-DUP-02"],
            "Product Name": ["First", "Second", "Duplicate of First", "Third", "Duplicate of Second"]
        })
        mapping = {"packaging_id": "Packaging ID", "product_name": "Product Name"}
        mapped_df = data_import.prepare_mapped_dataframe(df, mapping)
        analysis = data_import.analyze_import_dataset(mapped_df, set())

        # Total 5 rows, 2 are duplicate in file
        self.assertEqual(analysis["summary"]["total_rows"], 5)
        self.assertEqual(analysis["summary"]["file_duplicate_count"], 2)
        self.assertEqual(len(analysis["unique_file_df"]), 3)

    def test_07_invalid_numeric_values(self):
        """7. A file with invalid numeric values."""
        df = pd.DataFrame({
            "Packaging ID": ["PKG-NUM-01", "PKG-NUM-02", "PKG-NUM-03"],
            "Weight (g)": ["45.5", "not_a_number", "12,50"], # comma / text
            "Recycled Content (%)": ["100%", "invalid_pct", "50"]
        })
        mapping = {
            "packaging_id": "Packaging ID",
            "weight_g": "Weight (g)",
            "recycled_content_percent": "Recycled Content (%)"
        }
        mapped_df = data_import.prepare_mapped_dataframe(df, mapping)
        analysis = data_import.analyze_import_dataset(mapped_df, set())

        # Invalid strings detected without rejecting the rows
        self.assertGreater(analysis["summary"]["numeric_anomaly_count"], 0)
        self.assertEqual(analysis["summary"]["total_rows"], 3)
        # Check that 'not_a_number' was coerced to None/NaN
        cleaned = analysis["cleaned_df"]
        self.assertTrue(pd.isna(cleaned.loc[1, "weight_g"]))
        self.assertEqual(cleaned.loc[0, "weight_g"], 45.5)

    def test_08_empty_file(self):
        """8. An empty file."""
        empty_bytes = b""
        info = data_import.inspect_file(empty_bytes, "empty_file.csv")
        self.assertIsNotNone(info["error"])

        loaded_df, err = data_import.load_file_data(empty_bytes, "empty_file.csv")
        self.assertIsNotNone(err)
        self.assertIsNone(loaded_df)

    def test_09_unexpected_column_names(self):
        """9. A file with unexpected column names."""
        df = pd.DataFrame({
            "Custom Col Alpha": ["PKG-UNEXP-01"],
            "Custom Col Beta": ["Product X"],
            "Mystery Header Gamma": [120]
        })
        mapping = data_import.suggest_mappings(list(df.columns))
        # Packaging ID won't match automatically
        self.assertIsNone(mapping["packaging_id"])

        # Manual mapping handles it gracefully
        mapping["packaging_id"] = "Custom Col Alpha"
        mapping["product_name"] = "Custom Col Beta"
        mapped_df = data_import.prepare_mapped_dataframe(df, mapping)
        analysis = data_import.analyze_import_dataset(mapped_df, set())
        self.assertEqual(analysis["summary"]["total_rows"], 1)
        self.assertEqual(analysis["summary"]["missing_id_count"], 0)

    def test_10_records_already_present_in_sqlite(self):
        """10. A file containing records already present in SQLite."""
        existing_ids = db.get_existing_packaging_ids()
        if not existing_ids:
            existing_ids = {"PKG-PREV-001"}

        known_id = list(existing_ids)[0]
        df = pd.DataFrame({
            "Packaging ID": [known_id, "PKG-BRAND-NEW-999"],
            "Product Name": ["Existing Conflict", "Completely Brand New"]
        })
        mapping = {"packaging_id": "Packaging ID", "product_name": "Product Name"}
        mapped_df = data_import.prepare_mapped_dataframe(df, mapping)
        analysis = data_import.analyze_import_dataset(mapped_df, existing_ids)

        # 1 duplicate in DB, 1 net-new eligible
        self.assertEqual(analysis["summary"]["db_duplicate_count"], 1)
        self.assertEqual(analysis["summary"]["eligible_count"], 1)
        self.assertEqual(analysis["eligible_df"].iloc[0]["packaging_id"], "PKG-BRAND-NEW-999")


if __name__ == "__main__":
    unittest.main()
