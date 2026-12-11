"""
Readiness Scoring Engine for Packaging Data & Digital Readiness.
Computes objective, deterministic digital readiness scores across established dimensions.
Does NOT generate synthetic random numbers or claim unsubstantiated regulatory compliance.
"""

from typing import Dict, List, Any, Optional
import pandas as pd
from database.db import get_db_connection, fetch_dataframe, execute_statement


class ReadinessScoringEngine:
    """
    Evaluates packaging catalog readiness on a deterministic 0-100 scale
    across 5 structural dimensions.
    """

    DIMENSIONS = [
        {
            "code": "DIM-CORE",
            "name": "Core Identification",
            "fields": ["packaging_id", "product_name", "packaging_category"],
            "weight": 0.25,
            "description": "Baseline SKU identification, hierarchical level, and product association."
        },
        {
            "code": "DIM-MAT",
            "name": "Material & Specification Depth",
            "fields": ["material_type", "material_grade", "weight_g"],
            "weight": 0.25,
            "description": "Polymer/substrate classification, technical grade, and exact unit weight."
        },
        {
            "code": "DIM-VOL",
            "name": "Volumetric & Dimensional Rigor",
            "fields": ["length_mm", "width_mm", "height_mm"],
            "weight": 0.15,
            "description": "3D spatial envelope metrics enabling logistics density and cube efficiency calculations."
        },
        {
            "code": "DIM-CIRC",
            "name": "Circularity & Environmental Data",
            "fields": ["recycled_content_pct", "recyclability_info", "end_of_life_info"],
            "weight": 0.20,
            "description": "Post-consumer recycled content, recyclability classification, and waste stream routing."
        },
        {
            "code": "DIM-SUP",
            "name": "Supply Chain Traceability",
            "fields": ["supplier_name"],
            "weight": 0.15,
            "description": "Converter/supplier linkage establishing procurement auditability."
        }
    ]

    @staticmethod
    def calculate_level(overall_score: float) -> str:
        """Determines the digital readiness maturity level based on overall score."""
        if overall_score < 25.0:
            return "Level 1: Unstructured / Nascent"
        elif overall_score < 50.0:
            return "Level 2: Formatted / Siloed"
        elif overall_score < 75.0:
            return "Level 3: Structured / Verified"
        elif overall_score < 90.0:
            return "Level 4: Integrated / Digital-Ready"
        else:
            return "Level 5: Optimized / Automated Exchange"

    def evaluate_readiness(self, run_name: str = "Standard Assessment") -> Dict[str, Any]:
        """
        Executes a deterministic assessment of the current packaging database.
        Returns detailed dimension breakdowns, coverage percentages, and saves run to DB.
        """
        df = fetch_dataframe("SELECT * FROM packaging_records")
        total_records = len(df)

        if total_records == 0:
            return {
                "total_records": 0,
                "overall_score": 0.0,
                "readiness_level": "No Records Available",
                "dimension_scores": [],
                "assessment_run_id": None
            }

        dimension_results = []
        overall_weighted_score = 0.0

        for dim in self.DIMENSIONS:
            fields = dim["fields"]
            field_scores = []
            for f in fields:
                if f in df.columns:
                    populated_count = df[f].notna().sum()
                    field_scores.append(populated_count / total_records)
                else:
                    field_scores.append(0.0)

            # Average completeness for fields in this dimension
            avg_coverage = (sum(field_scores) / len(field_scores)) * 100.0
            dim_score = round(avg_coverage, 1)
            weighted_contrib = dim_score * dim["weight"]
            overall_weighted_score += weighted_contrib

            dimension_results.append({
                "dimension": dim["name"],
                "dimension_code": dim["code"],
                "score": dim_score,
                "weight": dim["weight"],
                "coverage_pct": round(avg_coverage, 1),
                "summary": f"{dim['name']} completeness across {len(fields)} tracked attributes."
            })

        final_score = round(overall_weighted_score, 1)
        readiness_level = self.calculate_level(final_score)

        # Save run into database
        run_sql = """
        INSERT INTO assessment_runs (run_name, total_records_assessed, overall_score, readiness_level)
        VALUES (?, ?, ?, ?)
        """
        run_id = execute_statement(run_sql, (run_name, total_records, final_score, readiness_level))

        # Save dimension scores
        dim_sql = """
        INSERT INTO assessment_dimension_scores (assessment_run_id, dimension, score, max_score, coverage_pct, summary)
        VALUES (?, ?, ?, 100.0, ?, ?)
        """
        with get_db_connection() as conn:
            cursor = conn.cursor()
            for d in dimension_results:
                cursor.execute(dim_sql, (run_id, d["dimension"], d["score"], d["coverage_pct"], d["summary"]))

        return {
            "total_records": total_records,
            "overall_score": final_score,
            "readiness_level": readiness_level,
            "dimension_scores": dimension_results,
            "assessment_run_id": run_id
        }
