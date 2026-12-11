"""
Views package for Packaging Data & Digital Readiness Platform.
Modular view renderers for single-URL in-place navigation.
"""

from views.dashboard import render_dashboard_view
from views.data_import import render_data_import_view
from views.packaging_records import render_packaging_records_view
from views.data_validation import render_data_validation_view
from views.readiness_assessment import render_readiness_assessment_view
from views.analytics import render_analytics_view
from views.reports import render_reports_view

__all__ = [
    "render_dashboard_view",
    "render_data_import_view",
    "render_packaging_records_view",
    "render_data_validation_view",
    "render_readiness_assessment_view",
    "render_analytics_view",
    "render_reports_view",
]
