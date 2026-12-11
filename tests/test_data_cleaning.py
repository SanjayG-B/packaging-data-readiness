import unittest
import numpy as np
import pandas as pd
from modules.data_cleaning import (
    clean_text,
    clean_numeric,
    standardize_category,
    clean_packaging_dataframe
)
from modules.data_import import analyze_import_dataset, prepare_mapped_dataframe, STANDARD_FIELDS

class TestDataCleaning(unittest.TestCase):
    def test_clean_text_null_and_nan(self):
        self.assertIsNone(clean_text(None))
        self.assertIsNone(clean_text(np.nan))
        self.assertIsNone(clean_text(float('nan')))
        self.assertIsNone(clean_text(""))
        self.assertIsNone(clean_text("   "))
        self.assertIsNone(clean_text("nan"))
        self.assertIsNone(clean_text("NaN"))
        self.assertIsNone(clean_text("none"))
        self.assertIsNone(clean_text("null"))
        self.assertIsNone(clean_text("N/A"))
        self.assertIsNone(clean_text("-"))
        self.assertIsNone(clean_text("undefined"))

    def test_clean_text_valid(self):
        self.assertEqual(clean_text("Corrugated Box"), "Corrugated Box")
        self.assertEqual(clean_text("  HDPE  "), "HDPE")
        self.assertEqual(clean_text("100% Recyclable"), "100% Recyclable")

    def test_clean_numeric(self):
        val, invalid = clean_numeric(None)
        self.assertIsNone(val)
        self.assertFalse(invalid)

        val, invalid = clean_numeric(np.nan)
        self.assertIsNone(val)
        self.assertFalse(invalid)

        val, invalid = clean_numeric("  ")
        self.assertIsNone(val)
        self.assertFalse(invalid)

        val, invalid = clean_numeric("25.5")
        self.assertEqual(val, 25.5)
        self.assertFalse(invalid)

        val, invalid = clean_numeric("30%")
        self.assertEqual(val, 30.0)
        self.assertFalse(invalid)

        val, invalid = clean_numeric("1,250.50")
        self.assertEqual(val, 1250.5)
        self.assertFalse(invalid)

        val, invalid = clean_numeric("abc")
        self.assertIsNone(val)
        self.assertTrue(invalid)

    def test_standardize_category(self):
        # Missing / blank inputs must return None without raising AttributeError
        self.assertIsNone(standardize_category(None))
        self.assertIsNone(standardize_category(np.nan))
        self.assertIsNone(standardize_category(float('nan')))
        self.assertIsNone(standardize_category(""))
        self.assertIsNone(standardize_category("   "))
        self.assertIsNone(standardize_category("nan"))
        self.assertIsNone(standardize_category("NaN"))
        self.assertIsNone(standardize_category("none"))
        self.assertIsNone(standardize_category("null"))
        self.assertIsNone(standardize_category("N/A"))
        self.assertIsNone(standardize_category("-"))

        # Numeric / non-string input edge cases
        self.assertEqual(standardize_category(123), "123")

        # Primary hierarchy variants
        self.assertEqual(standardize_category("primary"), "Primary")
        self.assertEqual(standardize_category("Primary Packaging"), "Primary")
        self.assertEqual(standardize_category("inner box"), "Primary")
        self.assertEqual(standardize_category("unit pack"), "Primary")

        # Secondary hierarchy variants
        self.assertEqual(standardize_category("secondary"), "Secondary")
        self.assertEqual(standardize_category("carton"), "Secondary")
        self.assertEqual(standardize_category("outer box"), "Secondary")
        self.assertEqual(standardize_category("shipping case"), "Secondary")

        # Tertiary hierarchy variants
        self.assertEqual(standardize_category("tertiary"), "Tertiary")
        self.assertEqual(standardize_category("pallet"), "Tertiary")
        self.assertEqual(standardize_category("shipper"), "Tertiary")
        self.assertEqual(standardize_category("bulk transport"), "Tertiary")

        # Custom categories
        self.assertEqual(standardize_category("display stand"), "Display stand")

    def test_clean_packaging_dataframe_with_empty_optional_fields(self):
        # Simulates an uploaded file with empty/missing optional text fields
        df = pd.DataFrame([
            {
                "packaging_id": "PKG001",
                "product_name": "Test Product 1",
                "packaging_category": np.nan,  # Missing optional float NaN
                "material_type": "Cardboard",
                "material_grade": None,         # Missing optional None
                "weight_g": 150.0,
                "length_mm": 200.0,
                "width_mm": 100.0,
                "height_mm": 50.0,
                "recycled_content_pct": 30.0,
                "supplier_name": float('nan'), # Missing optional float NaN
                "recyclability_info": "",       # Empty string
                "end_of_life_info": "   "       # Blank whitespace string
            },
            {
                "packaging_id": "PKG002",
                "product_name": "Test Product 2",
                "packaging_category": "primary bottle",
                "material_type": "PET",
                "material_grade": "Grade A",
                "weight_g": 45.0,
                "length_mm": 80.0,
                "width_mm": 80.0,
                "height_mm": 220.0,
                "recycled_content_pct": 50.0,
                "supplier_name": "Acme Plastics",
                "recyclability_info": "100% Recyclable",
                "end_of_life_info": "Curbside Recycling"
            }
        ])

        cleaned_df, anomalies = clean_packaging_dataframe(df)

        self.assertEqual(len(anomalies), 0)
        # Row 1 optional fields must be None
        self.assertIsNone(cleaned_df.iloc[0]["packaging_category"])
        self.assertIsNone(cleaned_df.iloc[0]["material_grade"])
        self.assertIsNone(cleaned_df.iloc[0]["supplier_name"])
        self.assertIsNone(cleaned_df.iloc[0]["recyclability_info"])
        self.assertIsNone(cleaned_df.iloc[0]["end_of_life_info"])

        # Row 2 fields must be properly populated and standardized
        self.assertEqual(cleaned_df.iloc[1]["packaging_category"], "Primary")
        self.assertEqual(cleaned_df.iloc[1]["material_grade"], "Grade A")
        self.assertEqual(cleaned_df.iloc[1]["supplier_name"], "Acme Plastics")
        self.assertEqual(cleaned_df.iloc[1]["recyclability_info"], "100% Recyclable")
        self.assertEqual(cleaned_df.iloc[1]["end_of_life_info"], "Curbside Recycling")

    def test_analyze_import_dataset_with_missing_optional_columns(self):
        # Raw source data with missing optional values
        source_df = pd.DataFrame([
            {"Pkg ID": "PKG_TEST_01", "Prod": "Item 1", "Mat": "Glass", "Cat": np.nan, "Grade": float('nan'), "Supplier": None},
            {"Pkg ID": "PKG_TEST_02", "Prod": "Item 2", "Mat": "Aluminium", "Cat": "Outer Carton", "Grade": "6061", "Supplier": "Metals Inc"}
        ])

        mapping = {
            "packaging_id": "Pkg ID",
            "product_name": "Prod",
            "material_type": "Mat",
            "packaging_category": "Cat",
            "material_grade": "Grade",
            "supplier_name": "Supplier"
        }

        mapped_df = prepare_mapped_dataframe(source_df, mapping)
        analysis = analyze_import_dataset(mapped_df, existing_db_ids=set())

        self.assertEqual(analysis["summary"]["total_rows"], 2)
        eligible_df = analysis["eligible_df"]
        self.assertEqual(len(eligible_df), 2)

        self.assertIsNone(eligible_df.iloc[0]["packaging_category"])
        self.assertIsNone(eligible_df.iloc[0]["material_grade"])
        self.assertIsNone(eligible_df.iloc[0]["supplier_name"])

        self.assertEqual(eligible_df.iloc[1]["packaging_category"], "Secondary")
        self.assertEqual(eligible_df.iloc[1]["material_grade"], "6061")
        self.assertEqual(eligible_df.iloc[1]["supplier_name"], "Metals Inc")

if __name__ == "__main__":
    unittest.main()
