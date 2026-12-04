-- 01_master_data.sql
-- Master data for valuation. These tables are the one agreed list of codes.
-- Changes go through the data steward, not through ad hoc fixes in the pipeline.

DROP TABLE IF EXISTS mdm_policy_status;
CREATE TABLE mdm_policy_status (
    status_code          TEXT PRIMARY KEY,
    status_name          TEXT NOT NULL,
    in_force_flag        INTEGER NOT NULL,   -- 1 = liability included in valuation
    valuation_treatment  TEXT NOT NULL
);
INSERT INTO mdm_policy_status VALUES
    ('A', 'ACTIVE',      1, 'Include in reserve valuation'),
    ('L', 'LAPSED',      0, 'Exclude: no remaining liability'),
    ('D', 'DEATH_CLAIM', 0, 'Exclude: death claim settled'),
    ('S', 'SURRENDERED', 0, 'Exclude: cash value paid out'),
    ('M', 'MATURED',     0, 'Exclude: term period ended');

DROP TABLE IF EXISTS mdm_product;
CREATE TABLE mdm_product (
    product_code     TEXT PRIMARY KEY,
    product_family   TEXT NOT NULL,      -- Term or Whole Life
    term_years       INTEGER,            -- NULL for whole life
    valuation_basis  TEXT NOT NULL
);
INSERT INTO mdm_product VALUES
    ('TERM10',  'Term',       10, 'Net level premium, CSO proxy'),
    ('TERM20',  'Term',       20, 'Net level premium, CSO proxy'),
    ('TERM30',  'Term',       30, 'Net level premium, CSO proxy'),
    ('WL_PERM', 'Whole Life', NULL, 'Net level premium to age 120, CSO proxy');

-- Product codes that the product team approved as spelling variants.
-- Anything not in this list and not in mdm_product is an exception.
DROP TABLE IF EXISTS mdm_product_alias;
CREATE TABLE mdm_product_alias (
    raw_code       TEXT PRIMARY KEY,
    standard_code  TEXT NOT NULL REFERENCES mdm_product(product_code),
    approved_by    TEXT NOT NULL
);
INSERT INTO mdm_product_alias VALUES
    ('TRM20', 'TERM20', 'Product Governance Committee'),
    ('TRM10', 'TERM10', 'Product Governance Committee');

-- One row per valuation date. Interest and table are set here, not in code.
DROP TABLE IF EXISTS mdm_valuation_date;
CREATE TABLE mdm_valuation_date (
    valuation_date   TEXT PRIMARY KEY,   -- ISO date
    valuation_type   TEXT NOT NULL,      -- YEAR_END, QUARTER_END
    interest_rate    REAL NOT NULL,
    mortality_table  TEXT NOT NULL
);
INSERT INTO mdm_valuation_date VALUES
    ('2025-12-31', 'YEAR_END', 0.04, 'CSO2017_PROXY');
