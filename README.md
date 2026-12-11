# Packaging Data & Digital Readiness

**Internal Enterprise Packaging Data Governance & Digital Readiness Assessment Platform**

A specialized, single-organization data management application built with **Python**, **Streamlit**, **Pandas**, **SQLite**, and **Plotly**. The platform helps organizations ingest packaging catalogs, standardize technical attributes, validate record completeness, assess digital readiness for Digital Product Passports (DPP) / Extended Producer Responsibility (EPR), and generate audit-ready reports.

---

## 1. Technology Stack

- **Core Language:** Python 3.11+
- **Application Framework:** Streamlit
- **Data Manipulation & Ingestion:** Pandas, OpenPyXL
- **Relational Storage:** SQLite 3 (Foreign keys enabled, indexed, automatic table creation)
- **Interactive Visualizations:** Plotly Express & Plotly Graph Objects
- **Validation & Readiness Scoring:** Deterministic rule engine and dimensional completeness models (No synthetic/random scores)

---

## 2. Directory Structure

```text
Packaging-Digital-Readiness/
│
├── frontend/                       # Frontend Presentation Layer (Streamlit UI)
│   ├── app.py                      # Frontend main entry point & navigation router
│   ├── .streamlit/                 # UI configuration and themes
│   ├── assets/                     # Frontend static assets (icons, brand marks)
│   └── views/                      # UI presentation views
│       ├── __init__.py
│       ├── dashboard.py            # Executive KPI summary, catalog health, activity logs
│       ├── data_import.py          # CSV/Excel ingestion, column mapping, batch tracking
│       ├── packaging_records.py    # Searchable packaging catalog & 3D dimension inspector
│       ├── data_validation.py      # 11 rule checks (Errors, Warnings, Notices)
│       ├── readiness_assessment.py # Multi-dimensional readiness scoring (Levels 1 to 5)
│       ├── analytics.py            # Interactive Plotly charts (materials, categories, weights)
│       └── reports.py              # CSV/Excel export & supplier discrepancy manifests
│
├── backend/                        # Backend Domain & Data Access Layer
│   ├── __init__.py
│   ├── database/                   # Relational storage & database queries
│   │   ├── __init__.py
│   │   ├── db.py                   # Context-managed SQLite connection handling & queries
│   │   └── schema.sql              # Normalized relational schema with constraints and indexes
│   └── modules/                    # Business engines & core services
│       ├── __init__.py
│       ├── ui_theme.py             # Enterprise CSS, navbar styling, KPI card components
│       ├── data_import.py          # File parsing, header alias matching, batch ingestion
│       ├── data_cleaning.py        # Text trimming, numeric coercion, category standardization
│       ├── validation_engine.py    # Rule-based validation algorithms & persistence
│       ├── gap_analysis.py         # Attribute completeness profiling & missing field scans
│       ├── scoring_engine.py       # Deterministic readiness index calculation across 5 dimensions
│       └── report_generator.py     # Binary CSV & Excel manifest generation
│
├── tests/                          # Automated unit and integration test suites
│   ├── test_backend_structure.py
│   ├── test_data_cleaning.py
│   ├── test_data_import_phase2.py
│   ├── test_delete_batch.py
│   └── test_packaging_records_phase3.py
│
├── sample_data/                    # Test fixtures and reference datasets
│   ├── sample_packaging_data.csv   # 15 realistic packaging records with intentional gaps
│   └── sample_packaging_data.xlsx  # Excel workbook version for spreadsheet testing
│
├── app.py                          # Root launcher (delegates to frontend/app.py)
├── packaging_readiness.db          # Persistent SQLite database
├── requirements.txt                # Project dependencies
└── README.md                       # System documentation and operational guide
```

---

## 3. Database Architecture

The application uses a persistent SQLite database (`packaging_readiness.db`) initialized automatically on startup:

- **`import_batches`**: Records uploaded files, total records, processing status, and timestamp.
- **`packaging_records`**: Stores core packaging attributes (Packaging ID, Product Name, Category, Material, Grade, Weight, Dimensions, Recycled Content, Supplier, Recyclability, End-of-Life). Incomplete records are accepted to allow honest auditing.
- **`validation_rules`**: Stores configurable validation checks (VAL-001 through VAL-011) categorized by severity (`ERROR`, `WARNING`, `INFO`).
- **`validation_results`**: Persists findings linked to specific records and import batches.
- **`assessment_criteria`**: Defines dimensions and weights for digital packaging readiness.
- **`assessment_runs`**: Records historical assessment scores and maturity levels.
- **`assessment_dimension_scores`**: Logs granular scores across the 5 readiness dimensions.

---

## 4. Digital Readiness Scoring Framework

Rather than generating arbitrary random scores, readiness is calculated **deterministically** across five weighted dimensions:

1. **Core Identification (25%):** Mandatory presence of Packaging ID, Product Name, and Category.
2. **Material & Specification Depth (25%):** Polymer classification, resin/grade specification, and unit weight.
3. **Volumetric & Dimensional Rigor (15%):** Outer length, width, and height enabling 3D logistics density calculations.
4. **Circularity & Environmental Data (20%):** Post-consumer recycled content (% PCR), recyclability classification, and waste stream routing.
5. **Supply Chain Traceability (15%):** Valid converter or supplier business identity.

### Maturity Levels:
- **Level 1: Unstructured / Nascent (< 25%)**
- **Level 2: Formatted / Siloed (25% - 49%)**
- **Level 3: Structured / Verified (50% - 74%)**
- **Level 4: Integrated / Digital-Ready (75% - 89%)**
- **Level 5: Optimized / Automated Exchange (≥ 90%)**

---

## 5. Getting Started & Execution

### Prerequisites
- Python 3.11+
- pip package manager

### Installation

1. Navigate to the project directory:
   ```bash
   cd "Packaging Data"
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Launch the Streamlit application:
   ```bash
   streamlit run app.py
   ```

4. The application will open in your default browser at `http://localhost:8501`.

---

## 6. Testing with Sample Data

A sample packaging dataset is provided in `sample_data/`:
1. In the sidebar, navigate to **2 Data Import**.
2. Upload `sample_data/sample_packaging_data.xlsx` or `sample_data/sample_packaging_data.csv`.
3. Review the column mapping preview and click **Ingest Records into Database**.
4. Navigate to **4 Data Validation** and click **Run Full Validation Audit** to evaluate data quality.
5. Navigate to **5 Readiness Assessment** to view the computed digital maturity level.
6. Explore interactive charts in **6 Analytics** and export findings in **7 Reports**.

---

## 7. Scope & Roadmap

### Phase 1: Architecture & UI Foundation (Completed):
- [x] Complete modular folder and package structure.
- [x] Enterprise SaaS-style UI theme with dark navy sidebar, clean metrics, and status badges.
- [x] Multi-page navigation (7 dedicated pages).
- [x] SQLite schema and auto-initializing database module with baseline rules.
- [x] Rule-based validation engine (11 checks).
- [x] Deterministic 5-dimension readiness scoring engine.
- [x] Interactive Plotly visualizations.
- [x] Full catalog and discrepancy manifest export (CSV & XLSX).

### Phase 2: Data Import Module (Completed):
- [x] Multi-format spreadsheet ingestion (Excel `.xlsx`, `.xls` and CSV `.csv`).
- [x] Multi-sheet Excel workbook inspection and dynamic worksheet selection.
- [x] Automated 13-field column mapping suggestion algorithm with manual dropdown overrides.
- [x] Column conflict detection (preventing single source column mapped to multiple targets).
- [x] Pre-import data integrity review:
  - Missing Packaging IDs identification and rejection tracking.
  - Intra-file duplicate Packaging IDs identification.
  - Database collision detection against existing records in SQLite.
  - Invalid numeric format detection with safe coercion.
- [x] Configurable duplicate handling policy (Skip duplicates vs. Cancel import).
- [x] Atomic transactional SQLite import (`import_history`, `import_batches`, and `packaging_records`).
- [x] Detailed post-import summary with session review drawers and direct navigation.
- [x] 10-scenario automated test suite in `tests/test_data_import_phase2.py` passing 100%.

### Phase 3 (Planned Future Scope):
- Configurable custom validation rule builder UI.
- Supplier portal integration / API webhook connectors.
- Automated Digital Product Passport (DPP) GS1 Digital Link QR generator.
- Multi-tier bill-of-materials (BOM) hierarchy mapping for complex multipacks.
- Role-based user access controls (Admin, Auditor, Supplier).
