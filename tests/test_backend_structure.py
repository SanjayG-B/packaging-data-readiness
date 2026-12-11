"""
Unit Tests for Frontend and Backend Folder Structure
Verifies that backend modules and database can be imported cleanly both directly and via backend package.
"""

import unittest
from pathlib import Path

class TestBackendFrontendStructure(unittest.TestCase):
    def test_backend_folders_exist(self):
        root = Path(__file__).resolve().parent.parent
        self.assertTrue((root / "backend").is_dir(), "backend folder does not exist")
        self.assertTrue((root / "frontend").is_dir(), "frontend folder does not exist")
        self.assertTrue((root / "backend" / "database").is_dir(), "backend/database does not exist")
        self.assertTrue((root / "backend" / "modules").is_dir(), "backend/modules does not exist")
        self.assertTrue((root / "frontend" / "views").is_dir(), "frontend/views does not exist")
        self.assertTrue((root / "frontend" / "app.py").is_file(), "frontend/app.py does not exist")
        self.assertTrue((root / "app.py").is_file(), "root app.py does not exist")

    def test_backend_imports(self):
        import backend.database.db as db
        import backend.modules.data_cleaning as data_cleaning
        import backend.modules.data_import as data_import
        import backend.modules.validation_engine as validation_engine
        import backend.modules.scoring_engine as scoring_engine
        import backend.modules.gap_analysis as gap_analysis

        self.assertIsNotNone(db.get_db_connection)
        self.assertIsNotNone(data_cleaning.clean_text)
        self.assertIsNotNone(data_import.analyze_import_dataset)
        self.assertIsNotNone(validation_engine.ValidationEngine)
        self.assertIsNotNone(scoring_engine.ReadinessScoringEngine)
        self.assertIsNotNone(gap_analysis.compute_field_completeness)

    def test_frontend_views_import(self):
        import frontend.views as views
        self.assertTrue(hasattr(views, "render_dashboard_view"))
        self.assertTrue(hasattr(views, "render_data_import_view"))
        self.assertTrue(hasattr(views, "render_packaging_records_view"))
        self.assertTrue(hasattr(views, "render_data_validation_view"))
        self.assertTrue(hasattr(views, "render_readiness_assessment_view"))
        self.assertTrue(hasattr(views, "render_analytics_view"))
        self.assertTrue(hasattr(views, "render_reports_view"))

if __name__ == "__main__":
    unittest.main()
