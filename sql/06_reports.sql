-- 06_reports.sql
-- Reporting tables for the controls dashboard. These need val_policy_reserve,
-- which the Python reserve step writes before this file runs.

-- Reserves by product.
DROP TABLE IF EXISTS rpt_reserve_by_product;
CREATE TABLE rpt_reserve_by_product AS
SELECT
    p.product_code,
    p.product_family,
    COUNT(*)                                    AS policies,
    ROUND(SUM(v.face_amount), 0)                AS face_amount,
    ROUND(SUM(r.reserve_amount), 0)             AS total_reserve,
    ROUND(SUM(r.reserve_amount) / SUM(v.face_amount) * 100, 2) AS reserve_pct_of_face
FROM val_policy_ready AS v
JOIN val_policy_reserve AS r ON r.policy_id = v.policy_id
JOIN mdm_product AS p        ON p.product_code = v.product_code
GROUP BY p.product_code, p.product_family
ORDER BY p.product_code;

-- Exceptions by check, with how many are still open.
DROP TABLE IF EXISTS rpt_exceptions_by_check;
CREATE TABLE rpt_exceptions_by_check AS
SELECT
    check_id,
    check_name,
    severity,
    root_cause_category,
    COUNT(*)                                           AS exception_count,
    SUM(CASE WHEN status = 'OPEN' THEN 1 ELSE 0 END)   AS open_count
FROM dq_exceptions
GROUP BY check_id, check_name, severity, root_cause_category
ORDER BY check_id;

-- Exceptions by root cause category, for the controls owners.
DROP TABLE IF EXISTS rpt_exceptions_by_root_cause;
CREATE TABLE rpt_exceptions_by_root_cause AS
SELECT root_cause_category, COUNT(*) AS exception_count
FROM dq_exceptions
GROUP BY root_cause_category
ORDER BY exception_count DESC;

-- Cycle time: hours per stage, averaged across the 12 monthly runs.
DROP TABLE IF EXISTS rpt_cycle_time_by_stage;
CREATE TABLE rpt_cycle_time_by_stage AS
SELECT
    stage_name,
    owner_team,
    ROUND(AVG(stage_hours), 2)  AS avg_hours,
    ROUND(MAX(stage_hours), 2)  AS max_hours,
    SUM(rerun_count > 0)        AS runs_with_rerun
FROM stg_process_run_log
GROUP BY stage_name, owner_team
ORDER BY MIN(rowid);

-- Cycle time per monthly run, end to end.
DROP TABLE IF EXISTS rpt_cycle_time_by_run;
CREATE TABLE rpt_cycle_time_by_run AS
SELECT
    run_id,
    valuation_month,
    ROUND(SUM(stage_hours), 2) AS total_hours,
    MAX(rerun_count)           AS rerun_count
FROM stg_process_run_log
GROUP BY run_id, valuation_month
ORDER BY valuation_month;
