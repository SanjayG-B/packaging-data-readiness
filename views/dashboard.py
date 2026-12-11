"""
Dashboard View — Section 1: Executive Dashboard Command Center
Provides high-level real-time KPIs, digital readiness benchmark, operational action alerts,
and recent ingestion audit logs without redundant charts.
"""

import json
import math
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from database.db import init_database, get_db_summary, fetch_dataframe
from modules.ui_theme import render_page_header, render_readiness_hero_card


def render_dashboard_view():
    """Renders the Executive Dashboard operational interface."""
    # Initialize Database safely on render
    db_ok, db_msg = init_database()

    # Main Header
    render_page_header(
        title="Executive Dashboard",
        subtitle="High-level operational metrics, digital readiness index, and data governance command center.",
        badge_text="Live Catalog",
        badge_type="info"
    )

    # -------------------------------------------------------------------------
    # 1. Real Database Metrics Extraction
    # -------------------------------------------------------------------------
    db_stats = get_db_summary()
    total_records = db_stats["total_records"]
    total_batches = db_stats["total_batches"]
    total_issues = db_stats["total_issues"]

    # Compute valid vs invalid records and missing data counts from real SQLite records
    err_records_df = fetch_dataframe(
        "SELECT COUNT(DISTINCT record_id) as count FROM validation_results WHERE severity = 'ERROR'"
    )
    invalid_records = int(err_records_df.iloc[0]["count"]) if (not err_records_df.empty and total_records > 0) else 0
    valid_records = max(0, total_records - invalid_records) if total_records > 0 else 0

    missing_df = fetch_dataframe(
        "SELECT COUNT(*) as count FROM packaging_records WHERE packaging_id IS NULL OR product_name IS NULL OR material_type IS NULL OR weight_g IS NULL"
    )
    missing_data_count = int(missing_df.iloc[0]["count"]) if (not missing_df.empty and total_records > 0) else 0

    # Readiness Score from latest assessment run
    latest_run_df = fetch_dataframe(
        "SELECT id, run_name, overall_score, readiness_level, total_records_assessed, executed_at FROM assessment_runs ORDER BY id DESC LIMIT 1"
    )

    batch_time_df = fetch_dataframe(
        "SELECT MAX(imported_at) as last_import, COUNT(*) as batch_count FROM import_batches WHERE status != 'deleted'"
    )
    has_active_batches = False
    last_import_time = ""
    if not batch_time_df.empty and pd.notna(batch_time_df.iloc[0]["last_import"]):
        last_import_time = str(batch_time_df.iloc[0]["last_import"])
        has_active_batches = int(batch_time_df.iloc[0]["batch_count"]) > 0

    # Also check packaging_records creation timestamp
    pkg_time_df = fetch_dataframe(
        "SELECT MAX(created_at) as last_created FROM packaging_records"
    )
    if not pkg_time_df.empty and pd.notna(pkg_time_df.iloc[0]["last_created"]):
        pkg_created = str(pkg_time_df.iloc[0]["last_created"])
        if pkg_created > last_import_time:
            last_import_time = pkg_created

    score_color = "#20C997"  # Always teal accent
    score_pct = None

    if total_records == 0 and not has_active_batches:
        ring_center_text = "N/A"
        hero_title = "No data imported"
        assessed_records_str = "0 records assessed"
        assessed_sub_str = "Import packaging data to evaluate organizational digital readiness."
    elif latest_run_df.empty:
        # Data exists, but no assessment has been run yet
        ring_center_text = "N/A"
        hero_title = "Data changed, re-run assessment"
        assessed_records_str = f"{total_records:,} records in catalog"
        assessed_sub_str = f"Catalog has {total_records:,} imported records awaiting digital readiness assessment."
    else:
        last_assessment_time = str(latest_run_df.iloc[0]["executed_at"])
        rec_assessed = int(latest_run_df.iloc[0]["total_records_assessed"]) if pd.notna(latest_run_df.iloc[0].get("total_records_assessed")) else total_records

        # Compare timestamps:
        # If most recent import timestamp is NEWER than most recent assessment timestamp -> score is stale
        is_stale = False
        if last_import_time and (last_import_time > last_assessment_time):
            is_stale = True
        elif rec_assessed != total_records:
            is_stale = True

        if is_stale:
            ring_center_text = "N/A"
            hero_title = "Data changed, re-run assessment"
            assessed_records_str = f"{rec_assessed:,} records assessed previously"
            assessed_sub_str = f"Catalog has {total_records:,} records ({rec_assessed:,} assessed previously). Re-run assessment to compute updated score."
        else:
            readiness_score_val = float(latest_run_df.iloc[0]["overall_score"])
            score_pct = max(0.0, min(100.0, readiness_score_val))
            ring_center_text = f"{readiness_score_val:.1f}%"
            hero_title = str(latest_run_df.iloc[0]["readiness_level"])
            assessed_records_str = f"Assessed Records: {rec_assessed:,}"
            assessed_sub_str = f"{rec_assessed:,} records assessed across 5 digital readiness dimensions"

    # Validation finding counts
    val_counts_df = fetch_dataframe(
        "SELECT severity, COUNT(*) as count FROM validation_results GROUP BY severity"
    )
    has_validation_run = (not fetch_dataframe("SELECT 1 FROM validation_results LIMIT 1").empty) or (total_issues > 0)
    critical_errors = int(val_counts_df[val_counts_df["severity"] == "ERROR"]["count"].sum()) if not val_counts_df.empty else 0
    warnings_count = int(val_counts_df[val_counts_df["severity"] == "WARNING"]["count"].sum()) if not val_counts_df.empty else 0

    # -------------------------------------------------------------------------
    # 2. Prominent Executive Readiness Score Hero Card (Circular Progress Ring)
    # -------------------------------------------------------------------------
    render_readiness_hero_card(
        score_pct=score_pct,
        kicker="Average Digital Readiness Score",
        title=hero_title,
        assessed_text=assessed_records_str,
        subtitle_text=assessed_sub_str,
        score_color=score_color,
        frosted=True,
    )

    # -------------------------------------------------------------------------
    # 3. Standard Real-Time KPI Cards (3 Cards in a Clean Balanced Single Row)
    # -------------------------------------------------------------------------
    kpi_col1, kpi_col2, kpi_col3 = st.columns(3)
    with kpi_col1:
        st.metric("Validation Discrepancies", f"{critical_errors + warnings_count:,}")
    with kpi_col2:
        st.metric(
            "Invalid Records by Critical Error",
            f"{invalid_records:,}",
            delta=f"-{invalid_records}" if invalid_records > 0 else "0",
            delta_color="inverse"
        )
    with kpi_col3:
        st.metric(
            "Missing Core Data",
            f"{missing_data_count:,}",
            delta=f"-{missing_data_count}" if missing_data_count > 0 else "0",
            delta_color="inverse",
            help="Records missing Packaging ID, Product Name, Material Type, or Unit Weight"
        )

    # -------------------------------------------------------------------------
    # 4. Operational Command Center: Recent Ingestion Batches
    # -------------------------------------------------------------------------
    st.markdown(
        """
        <div class="enterprise-card" style="padding: 0.5rem 0.8rem 0.35rem 0.8rem; margin-bottom: 0.35rem;">
            <div class="enterprise-card-header">
                <h3 class="enterprise-card-title">Recent Ingestion Batches</h3>
                <span class="badge-success">Audit Trail</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    batches_df = fetch_dataframe("""
        SELECT id AS "Batch ID", filename AS "Filename", total_records AS "Records",
               status AS "Status", imported_at AS "Timestamp"
        FROM import_batches 
        ORDER BY id DESC LIMIT 6
    """)
    if not batches_df.empty and total_records > 0:
        st.dataframe(batches_df, use_container_width=True, hide_index=True)
    else:
        st.info("ℹ️ No data yet — import a file to get started.")

    # -------------------------------------------------------------------------
    # 5. Count-Up Animation for Hero Readiness Ring (800ms) & KPI Numbers (600ms)
    # Runs once per page load or when underlying values change; skips unrelated reruns.
    # -------------------------------------------------------------------------
    val_discrepancies = critical_errors + warnings_count
    anim_payload = json.dumps({
        "score": round(float(score_pct), 1) if score_pct is not None else None,
        "circumference": round(2.0 * math.pi * 50.0, 2),
        "kpis": [int(val_discrepancies), int(invalid_records), int(missing_data_count)],
    })
    components.html(
        f"""
        <script>
        (function() {{
            const cfg = {anim_payload};
            const pWin = window.parent;
            const pDoc = pWin.document;
            const sig = JSON.stringify(cfg);

            if (pWin.__packagingDashCountUpSig === sig) {{
                return;
            }}

            function easeOutCubic(t) {{
                return 1 - Math.pow(1 - t, 3);
            }}

            function startAnimation(root) {{
                pWin.__packagingDashCountUpSig = sig;
                const raf = pWin.requestAnimationFrame.bind(pWin);

                // 1. Hero ring arc + percentage count-up (~800ms)
                const labelEl = root.querySelector('.readiness-hero-ring-label');
                const circleEl = root.querySelector('.readiness-hero-ring-progress');
                if (cfg.score !== null && labelEl) {{
                    const targetScore = cfg.score;
                    const circ = cfg.circumference;
                    const targetOffset = circ * (1 - Math.max(0, Math.min(100, targetScore)) / 100);
                    if (circleEl) {{
                        circleEl.style.strokeDashoffset = circ.toFixed(2);
                    }}
                    labelEl.textContent = '0.0%';

                    const ringDuration = 800;
                    const ringStart = pWin.performance.now();
                    function stepRing(now) {{
                        const t = Math.min(1, (now - ringStart) / ringDuration);
                        const eased = easeOutCubic(t);
                        const cur = targetScore * eased;
                        labelEl.textContent = cur.toFixed(1) + '%';
                        if (circleEl) {{
                            const curOffset = circ * (1 - Math.max(0, Math.min(100, cur)) / 100);
                            circleEl.style.strokeDashoffset = curOffset.toFixed(2);
                        }}
                        if (t < 1) {{
                            raf(stepRing);
                        }} else {{
                            labelEl.textContent = targetScore.toFixed(1) + '%';
                            if (circleEl) {{
                                circleEl.style.strokeDashoffset = targetOffset.toFixed(2);
                            }}
                        }}
                    }}
                    raf(stepRing);
                }}

                // 2. KPI card numbers count-up (~600ms)
                const metricEls = root.querySelectorAll('[data-testid="stMetricValue"]');
                const kpiTargets = [];
                cfg.kpis.forEach(function(targetVal, idx) {{
                    const wrapper = metricEls[idx];
                    if (!wrapper) return;
                    const textTarget = wrapper.querySelector('div') || wrapper;
                    if (targetVal > 0) {{
                        textTarget.textContent = '0';
                        kpiTargets.push({{ el: textTarget, target: targetVal }});
                    }} else {{
                        textTarget.textContent = '0';
                    }}
                }});

                if (kpiTargets.length > 0) {{
                    const kpiDuration = 600;
                    const kpiStart = pWin.performance.now();
                    function stepKpis(now) {{
                        const t = Math.min(1, (now - kpiStart) / kpiDuration);
                        const eased = easeOutCubic(t);
                        kpiTargets.forEach(function(item) {{
                            const cur = Math.round(item.target * eased);
                            item.el.textContent = cur.toLocaleString('en-US');
                        }});
                        if (t < 1) {{
                            raf(stepKpis);
                        }} else {{
                            kpiTargets.forEach(function(item) {{
                                item.el.textContent = item.target.toLocaleString('en-US');
                            }});
                        }}
                    }}
                    raf(stepKpis);
                }}
            }}

            let attempts = 0;
            function waitForDashboard() {{
                const root = pDoc.querySelector('div[class*="st-key-section_view_dashboard"]');
                const metrics = root ? root.querySelectorAll('[data-testid="stMetricValue"]') : [];
                const heroReady = root && root.querySelector('.readiness-hero-ring-label');
                if (root && heroReady && metrics.length >= 3) {{
                    startAnimation(root);
                    return;
                }}
                attempts += 1;
                if (attempts < 30) {{
                    pWin.requestAnimationFrame(waitForDashboard);
                }}
            }}
            waitForDashboard();
        }})();
        </script>
        """,
        height=0,
    )
