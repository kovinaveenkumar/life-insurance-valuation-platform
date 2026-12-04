-- 02_staging.sql
-- Raw extracts come in as text. Here we trim, type, and apply approved aliases.
-- Nothing is dropped in staging. Bad rows stay in, and the checks flag them.

DROP TABLE IF EXISTS stg_policy_admin;
CREATE TABLE stg_policy_admin AS
SELECT
    r.rowid                                                        AS source_row_id,
    TRIM(r.policy_id)                                              AS policy_id,
    COALESCE(a.standard_code, TRIM(r.product_code))                AS product_code,
    TRIM(r.product_code)                                           AS product_code_raw,
    NULLIF(TRIM(r.issue_date), '')                                 AS issue_date,
    CAST(NULLIF(TRIM(r.issue_age), '') AS REAL)                    AS issue_age,
    CAST(NULLIF(TRIM(r.face_amount), '') AS REAL)                  AS face_amount,
    CAST(NULLIF(TRIM(r.annual_premium), '') AS REAL)               AS annual_premium,
    CAST(NULLIF(TRIM(r.term_years), '') AS INTEGER)                AS term_years,
    UPPER(TRIM(r.policy_status_code))                              AS status_code,
    NULLIF(TRIM(r.status_date), '')                                AS status_date
FROM raw_policy_admin AS r
LEFT JOIN mdm_product_alias AS a
       ON a.raw_code = TRIM(r.product_code);

DROP TABLE IF EXISTS stg_policy_valuation;
CREATE TABLE stg_policy_valuation AS
SELECT
    r.rowid                                                        AS source_row_id,
    TRIM(r.policy_id)                                              AS policy_id,
    COALESCE(a.standard_code, TRIM(r.product_code))                AS product_code,
    NULLIF(TRIM(r.issue_date), '')                                 AS issue_date,
    CAST(NULLIF(TRIM(r.issue_age), '') AS REAL)                    AS issue_age,
    CAST(NULLIF(TRIM(r.face_amount), '') AS REAL)                  AS face_amount,
    CAST(NULLIF(TRIM(r.annual_premium), '') AS REAL)               AS annual_premium,
    CAST(NULLIF(TRIM(r.term_years), '') AS INTEGER)                AS term_years,
    UPPER(TRIM(r.policy_status_code))                              AS status_code,
    NULLIF(TRIM(r.valuation_date), '')                             AS valuation_date
FROM raw_valuation_system AS r
LEFT JOIN mdm_product_alias AS a
       ON a.raw_code = TRIM(r.product_code);

DROP TABLE IF EXISTS stg_process_run_log;
CREATE TABLE stg_process_run_log AS
SELECT
    run_id,
    valuation_month,
    stage_name,
    owner_team,
    stage_start,
    stage_end,
    CAST(rerun_count AS INTEGER)                                   AS rerun_count,
    ROUND((julianday(stage_end) - julianday(stage_start)) * 24, 2) AS stage_hours
FROM raw_process_run_log;
