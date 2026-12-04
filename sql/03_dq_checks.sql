-- 03_dq_checks.sql
-- Data quality checks on the policy admin extract.
-- Every failing row goes into dq_exceptions with a check id, a severity and a root-cause tag.
-- CRITICAL means the policy is kept out of the valuation population until it is fixed.

DROP TABLE IF EXISTS dq_exceptions;
CREATE TABLE dq_exceptions (
    exception_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    source_system        TEXT NOT NULL,     -- ADMIN or VALUATION
    source_row_id        INTEGER,
    policy_id            TEXT,
    check_id             TEXT NOT NULL,
    check_name           TEXT NOT NULL,
    severity             TEXT NOT NULL,     -- CRITICAL or WARNING
    root_cause_tag       TEXT NOT NULL,
    root_cause_category  TEXT NOT NULL,
    exception_detail     TEXT,
    status               TEXT NOT NULL DEFAULT 'OPEN'
);

-- DQ01: issue age is missing
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', source_row_id, policy_id, 'DQ01', 'Issue age missing', 'CRITICAL',
       'MISSING_REQUIRED_FIELD', 'Source data entry', 'issue_age is blank'
FROM stg_policy_admin
WHERE issue_age IS NULL;

-- DQ02: issue date is missing
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', source_row_id, policy_id, 'DQ02', 'Issue date missing', 'CRITICAL',
       'MISSING_REQUIRED_FIELD', 'Source data entry', 'issue_date is blank'
FROM stg_policy_admin
WHERE issue_date IS NULL;

-- DQ03: face amount is zero, negative or above the 10 million cap
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', source_row_id, policy_id, 'DQ03', 'Face amount out of range', 'CRITICAL',
       'FACE_OUT_OF_RANGE', 'Source data entry', 'face_amount = ' || face_amount
FROM stg_policy_admin
WHERE face_amount IS NULL OR face_amount <= 0 OR face_amount > 10000000;

-- DQ04: status code not in master data
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', s.source_row_id, s.policy_id, 'DQ04', 'Status code not in master data', 'CRITICAL',
       'INVALID_CODE', 'Source data entry', 'status_code = ' || s.status_code
FROM stg_policy_admin AS s
LEFT JOIN mdm_policy_status AS m ON m.status_code = s.status_code
WHERE m.status_code IS NULL;

-- DQ05: product code not in master data, even after approved aliases
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', s.source_row_id, s.policy_id, 'DQ05', 'Product code not in master data', 'CRITICAL',
       'UNMAPPED_PRODUCT', 'Mapping (master data)', 'product_code = ' || s.product_code_raw
FROM stg_policy_admin AS s
LEFT JOIN mdm_product AS p ON p.product_code = s.product_code
WHERE p.product_code IS NULL;

-- DQ06: policy id appears more than once in the admin extract
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', s.source_row_id, s.policy_id, 'DQ06', 'Duplicate policy id', 'CRITICAL',
       'DUPLICATE_KEY', 'Interface load', 'policy_id appears ' || d.n || ' times'
FROM stg_policy_admin AS s
JOIN (SELECT policy_id, COUNT(*) AS n FROM stg_policy_admin GROUP BY policy_id HAVING COUNT(*) > 1) AS d
  ON d.policy_id = s.policy_id;

-- DQ07: issue age outside 18 to 100 (warning only)
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', source_row_id, policy_id, 'DQ07', 'Issue age outside 18-100', 'WARNING',
       'AGE_OUT_OF_RANGE', 'Source data entry', 'issue_age = ' || issue_age
FROM stg_policy_admin
WHERE issue_age IS NOT NULL AND (issue_age < 18 OR issue_age > 100);

-- DQ08: term product with no term length (warning only)
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', source_row_id, policy_id, 'DQ08', 'Term policy without term years', 'WARNING',
       'MISSING_REQUIRED_FIELD', 'Source data entry', 'product ' || product_code || ' has no term_years'
FROM stg_policy_admin
WHERE product_code LIKE 'TERM%' AND term_years IS NULL;

-- DQ09: annual premium zero or negative (warning only)
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', source_row_id, policy_id, 'DQ09', 'Annual premium zero or negative', 'WARNING',
       'PREMIUM_OUT_OF_RANGE', 'Source data entry', 'annual_premium = ' || annual_premium
FROM stg_policy_admin
WHERE annual_premium IS NOT NULL AND annual_premium <= 0;

-- DQ10: status says active but the term already ended (status vs. dates mismatch)
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', source_row_id, policy_id, 'DQ10', 'Active status after term end', 'CRITICAL',
       'STATUS_DATE_CONFLICT', 'Source data entry',
       'issue_date ' || issue_date || ' plus term ' || term_years || ' years has passed'
FROM stg_policy_admin
WHERE status_code = 'A'
  AND term_years IS NOT NULL
  AND issue_date IS NOT NULL
  AND date(issue_date, '+' || term_years || ' years') <= '2025-12-31';

-- Valuation system checks: compare each admin policy to the valuation system copy.

-- REC01: policy in admin but missing from valuation system
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', s.source_row_id, s.policy_id, 'REC01', 'Policy missing from valuation system', 'CRITICAL',
       'MISSING_IN_VALUATION', 'Interface load', 'not found in valuation extract'
FROM stg_policy_admin AS s
WHERE NOT EXISTS (SELECT 1 FROM stg_policy_valuation AS v WHERE v.policy_id = s.policy_id);

-- REC02: face amount differs between admin and valuation
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', s.source_row_id, s.policy_id, 'REC02', 'Face amount differs admin vs valuation', 'CRITICAL',
       'FACE_MISMATCH', 'Interface load',
       'admin ' || s.face_amount || ' vs valuation ' || v.face_amount
FROM stg_policy_admin AS s
JOIN stg_policy_valuation AS v ON v.policy_id = s.policy_id
WHERE COALESCE(s.face_amount, -1) <> COALESCE(v.face_amount, -1);

-- REC03: status code differs between admin and valuation
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'ADMIN', s.source_row_id, s.policy_id, 'REC03', 'Status differs admin vs valuation', 'CRITICAL',
       'STATUS_MISMATCH', 'Interface load',
       'admin ' || s.status_code || ' vs valuation ' || v.status_code
FROM stg_policy_admin AS s
JOIN stg_policy_valuation AS v ON v.policy_id = s.policy_id
WHERE s.status_code <> v.status_code;

-- REC04: policy in valuation system but not in admin
INSERT INTO dq_exceptions (source_system, source_row_id, policy_id, check_id, check_name, severity, root_cause_tag, root_cause_category, exception_detail)
SELECT 'VALUATION', v.source_row_id, v.policy_id, 'REC04', 'Policy in valuation but not in admin', 'CRITICAL',
       'ORPHAN_IN_VALUATION', 'Interface load', 'not found in admin extract'
FROM stg_policy_valuation AS v
WHERE NOT EXISTS (SELECT 1 FROM stg_policy_admin AS s WHERE s.policy_id = v.policy_id);
