"""
Unit Tests for Separating PPWR Alignment Check from Standard 11 Validation Rules
"""

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import db
from modules.validation_engine import ValidationEngine, evaluate_ppwr_plastic_alignment


class TestPPWRSeparation(unittest.TestCase):
    def setUp(self):
        self.engine = ValidationEngine()

    def _base_record(self, **overrides):
        rec = {
            "id": 1,
            "packaging_id": "PKG-TEST-1",
            "product_name": "Test Product",
            "packaging_category": "Primary",
            "material_type": "Plastic",
            "material_grade": "PET",
            "weight_g": 25.0,
            "length_mm": 100.0,
            "width_mm": 50.0,
            "height_mm": 40.0,
            "recycled_content_pct": 15.0,
            "supplier_name": "Test Supplier",
            "end_of_life_info": "Recyclable",
            "recyclability_info": "Yes",
        }
        rec.update(overrides)
        return rec

    def test_validation_engine_does_not_emit_val012(self):
        for variant in ["Plastic", "PET", "HDPE", "LDPE", "PP"]:
            issues = self.engine.validate_record(
                self._base_record(material_type=variant, recycled_content_pct=15.0)
            )
            val012 = [i for i in issues if i["rule_code"] == "VAL-012"]
            self.assertEqual(val012, [], f"VAL-012 must not fire in standard audit for {variant}")

    def test_init_database_keeps_only_11_rules_and_cleans_val012(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_db = Path(tmpdir) / "test.db"
            orig_get_db_path = db.get_db_path
            try:
                db.get_db_path = lambda: tmp_db
                schema_sql = (BACKEND_DIR / "database" / "schema.sql").read_text(encoding="utf-8")
                conn = sqlite3.connect(tmp_db)
                try:
                    conn.executescript(schema_sql)
                    conn.execute(
                        "INSERT INTO validation_rules (rule_code, rule_name, field_name, severity, description, is_active) VALUES ('VAL-001', 'Mandatory Packaging ID', 'packaging_id', 'ERROR', 'desc', 1)"
                    )
                    conn.execute(
                        "INSERT INTO validation_rules (rule_code, rule_name, field_name, severity, description, is_active) VALUES ('VAL-012', 'PPWR Recycled Content Threshold', 'recycled_content_pct', 'WARNING', 'desc', 1)"
                    )
                    conn.commit()
                finally:
                    conn.close()

                ok, msg = db.init_database()
                self.assertTrue(ok, msg)
                val012_rules = db.execute_query("SELECT * FROM validation_rules WHERE rule_code = 'VAL-012'")
                self.assertEqual(val012_rules, [])
            finally:
                db.get_db_path = orig_get_db_path

        # Fresh DB should have exactly 11 rules
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_db = Path(tmpdir) / "fresh.db"
            orig_get_db_path = db.get_db_path
            try:
                db.get_db_path = lambda: tmp_db
                ok, msg = db.init_database()
                self.assertTrue(ok, msg)
                rules = db.execute_query("SELECT rule_code FROM validation_rules ORDER BY id")
                self.assertEqual(len(rules), 11)
                self.assertNotIn("VAL-012", [r["rule_code"] for r in rules])
            finally:
                db.get_db_path = orig_get_db_path

    def test_ppwr_alignment_filters_and_computes_gaps(self):
        df = pd.DataFrame([
            {"packaging_id": "PKG001", "product_name": "Bottle", "material_type": "PET", "recycled_content_pct": 35.0},
            {"packaging_id": "PKG002", "product_name": "Yogurt Cup", "material_type": "PP", "recycled_content_pct": 15.0},
            {"packaging_id": "PKG003", "product_name": "Shampoo Sachet", "material_type": "LDPE", "recycled_content_pct": 5.0},
            {"packaging_id": "PKG004", "product_name": "Milk Jug", "material_type": "HDPE", "recycled_content_pct": None},
            {"packaging_id": "PKG005", "product_name": "Glass Jar", "material_type": "Glass", "recycled_content_pct": 0.0},
            {"packaging_id": "PKG006", "product_name": "Tray", "material_type": "Plastic", "recycled_content_pct": 30.0},
            {"packaging_id": "PKG007", "product_name": "Bread Bag", "material_type": "Plastic", "recycled_content_pct": 22.0},
            {"packaging_id": "PKG008", "product_name": "Carton", "material_type": "Paper", "recycled_content_pct": 10.0},
        ])
        res = evaluate_ppwr_plastic_alignment(df)
        self.assertEqual(res["total_plastic"], 6)
        self.assertEqual(res["meeting_target"], 2)

        below = res["below_target_df"]
        self.assertEqual(list(below["Packaging ID"]), ["PKG002", "PKG003", "PKG007"])
        self.assertEqual(list(below["Recycled Content (%)"]), ["15%", "5%", "22%"])
        self.assertEqual(list(below["Gap to Target"]), ["15%", "25%", "8%"])

    def test_ppwr_alignment_empty_when_all_meet_target(self):
        df = pd.DataFrame([
            {"packaging_id": "PKG001", "product_name": "Bottle", "material_type": "PET", "recycled_content_pct": 50.0},
            {"packaging_id": "PKG002", "product_name": "Box", "material_type": "Paper", "recycled_content_pct": 10.0},
        ])
        res = evaluate_ppwr_plastic_alignment(df)
        self.assertEqual(res["total_plastic"], 1)
        self.assertEqual(res["meeting_target"], 1)
        self.assertTrue(res["below_target_df"].empty)


if __name__ == "__main__":
    unittest.main()
