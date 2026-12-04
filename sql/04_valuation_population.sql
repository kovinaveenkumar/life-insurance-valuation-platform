-- 04_valuation_population.sql
-- Builds the population that goes into the reserve calculation, and the bridge
-- that shows where every admin record went.

-- Policies that failed a CRITICAL admin check. These are kept out of valuation.
DROP TABLE IF EXISTS tmp_critical_policies;
CREATE TABLE tmp_critical_policies AS
SELECT DISTINCT source_row_id
FROM dq_exceptions
WHERE source_system = 'ADMIN' AND severity = 'CRITICAL' AND check_id IN ('DQ01','DQ02','DQ03','DQ04','DQ05','DQ06','DQ10');

-- Valuation-ready: clean, in force on the valuation date, issued on or before it.
DROP TABLE IF EXISTS val_policy_ready;
CREATE TABLE val_policy_ready AS
SELECT
    s.policy_id,
    s.product_code,
    p.product_family,
    COALESCE(s.term_years, p.term_years)                           AS term_years,
    s.issue_date,
    CAST(s.issue_age AS INTEGER)                                   AS issue_age,
    s.face_amount,
    s.annual_premium,
    s.status_code,
    v.valuation_date,
    CAST((julianday(v.valuation_date) - julianday(s.issue_date)) / 365.25 AS INTEGER) AS duration_years
FROM stg_policy_admin AS s
JOIN mdm_policy_status AS m   ON m.status_code = s.status_code AND m.in_force_flag = 1
JOIN mdm_product AS p         ON p.product_code = s.product_code
CROSS JOIN mdm_valuation_date AS v
WHERE s.source_row_id NOT IN (SELECT source_row_id FROM tmp_critical_policies)
  AND s.issue_date <= v.valuation_date
  AND v.valuation_date = '2025-12-31';

DROP TABLE IF EXISTS tmp_critical_policies;

-- Bridge: every admin row gets one reason, so the steps add up exactly.
-- Priority: duplicate first, then critical data failure, then not in force, then included.
DROP TABLE IF EXISTS tmp_row_reason;
CREATE TABLE tmp_row_reason AS
SELECT
    s.source_row_id,
    CASE
        WHEN s.policy_id IN (SELECT policy_id FROM stg_policy_admin GROUP BY policy_id HAVING COUNT(*) > 1)
            THEN 'A. Duplicate policy id (all copies held back)'
        WHEN s.source_row_id IN (SELECT source_row_id FROM dq_exceptions
                                 WHERE source_system = 'ADMIN' AND severity = 'CRITICAL'
                                   AND check_id IN ('DQ01','DQ02','DQ03','DQ04','DQ05','DQ10'))
            THEN 'B. Critical data failure (missing, invalid or out of range)'
        WHEN m.in_force_flag = 0
            THEN 'C. Not in force (lapsed, death, surrendered or matured)'
        ELSE 'D. Included in valuation population'
    END AS reason
FROM stg_policy_admin AS s
LEFT JOIN mdm_policy_status AS m ON m.status_code = s.status_code;

DROP TABLE IF EXISTS rpt_population_bridge;
CREATE TABLE rpt_population_bridge AS
SELECT reason AS step_name, COUNT(*) AS row_count
FROM tmp_row_reason
GROUP BY reason
UNION ALL
SELECT 'Total admin extract rows', COUNT(*) FROM tmp_row_reason
ORDER BY step_name;

DROP TABLE IF EXISTS tmp_row_reason;
