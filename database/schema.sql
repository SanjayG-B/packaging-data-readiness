-- Packaging Data & Digital Readiness - SQLite Database Schema

PRAGMA foreign_keys = ON;

-- 1. Import Batches Table
CREATE TABLE IF NOT EXISTS import_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    total_records INTEGER DEFAULT 0,
    valid_records INTEGER DEFAULT 0,
    error_records INTEGER DEFAULT 0,
    status TEXT DEFAULT 'imported', -- 'imported', 'validated', 'archived'
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

-- 1b. Import History Table (Phase 2 Auditing)
CREATE TABLE IF NOT EXISTS import_history (
    import_id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    sheet_name TEXT,
    total_rows INTEGER DEFAULT 0,
    imported_rows INTEGER DEFAULT 0,
    rejected_rows INTEGER DEFAULT 0,
    duplicate_rows INTEGER DEFAULT 0,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    import_status TEXT DEFAULT 'COMPLETED', -- 'COMPLETED', 'PARTIAL', 'FAILED'
    notes TEXT
);

-- 2. Packaging Records Table
CREATE TABLE IF NOT EXISTS packaging_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    import_batch_id INTEGER,
    packaging_id TEXT NOT NULL,
    product_name TEXT,
    packaging_category TEXT,
    material_type TEXT,
    material_grade TEXT,
    weight_g REAL,
    length_mm REAL,
    width_mm REAL,
    height_mm REAL,
    recycled_content_pct REAL,
    supplier_name TEXT,
    recyclability_info TEXT,
    end_of_life_info TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (import_batch_id) REFERENCES import_batches (id) ON DELETE SET NULL
);

-- Indices for packaging records
CREATE INDEX IF NOT EXISTS idx_pkg_packaging_id ON packaging_records(packaging_id);
CREATE INDEX IF NOT EXISTS idx_pkg_import_batch ON packaging_records(import_batch_id);
CREATE INDEX IF NOT EXISTS idx_pkg_material_type ON packaging_records(material_type);
CREATE INDEX IF NOT EXISTS idx_pkg_category ON packaging_records(packaging_category);

-- 3. Validation Rules Table (Configurable rules)
CREATE TABLE IF NOT EXISTS validation_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_code TEXT UNIQUE NOT NULL,
    rule_name TEXT NOT NULL,
    field_name TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('ERROR', 'WARNING', 'INFO')),
    description TEXT NOT NULL,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Validation Results Table
CREATE TABLE IF NOT EXISTS validation_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id INTEGER NOT NULL,
    import_batch_id INTEGER,
    rule_code TEXT NOT NULL,
    field_name TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('ERROR', 'WARNING', 'INFO')),
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (record_id) REFERENCES packaging_records (id) ON DELETE CASCADE,
    FOREIGN KEY (import_batch_id) REFERENCES import_batches (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_val_record_id ON validation_results(record_id);
CREATE INDEX IF NOT EXISTS idx_val_severity ON validation_results(severity);
CREATE INDEX IF NOT EXISTS idx_val_rule_code ON validation_results(rule_code);

-- 5. Assessment Criteria Table (Digital readiness dimensions)
CREATE TABLE IF NOT EXISTS assessment_criteria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    criterion_code TEXT UNIQUE NOT NULL,
    dimension TEXT NOT NULL,
    criterion_name TEXT NOT NULL,
    description TEXT NOT NULL,
    weight REAL DEFAULT 1.0,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 6. Assessment Runs Table
CREATE TABLE IF NOT EXISTS assessment_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_name TEXT NOT NULL,
    total_records_assessed INTEGER NOT NULL,
    overall_score REAL,
    readiness_level TEXT, -- 'Level 1: Unstructured', 'Level 2: Formatted', 'Level 3: Verified', 'Level 4: Integrated', 'Level 5: Optimized'
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

-- 7. Assessment Dimension Scores Table
CREATE TABLE IF NOT EXISTS assessment_dimension_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_run_id INTEGER NOT NULL,
    dimension TEXT NOT NULL,
    score REAL NOT NULL,
    max_score REAL DEFAULT 100.0,
    coverage_pct REAL,
    summary TEXT,
    FOREIGN KEY (assessment_run_id) REFERENCES assessment_runs (id) ON DELETE CASCADE
);
