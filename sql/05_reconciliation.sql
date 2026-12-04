-- 05_reconciliation.sql
-- Admin system against valuation system. Counts and face amounts, in force only, by product.
-- A break is any difference. Each break should have exceptions in dq_exceptions (REC01 to REC04).

DROP TABLE IF EXISTS rpt_recon_by_product;
CREATE TABLE rpt_recon_by_product AS
WITH admin_side AS (
    SELECT s.product_code, COUNT(*) AS admin_count, SUM(s.face_amount) AS admin_face
    FROM stg_policy_admin AS s
    JOIN mdm_policy_status AS m ON m.status_code = s.status_code AND m.in_force_flag = 1
    GROUP BY s.product_code
),
val_side AS (
    SELECT v.product_code, COUNT(*) AS val_count, SUM(v.face_amount) AS val_face
    FROM stg_policy_valuation AS v
    JOIN mdm_policy_status AS m ON m.status_code = v.status_code AND m.in_force_flag = 1
    GROUP BY v.product_code
),
joined AS (
    SELECT p.product_code,
           COALESCE(a.admin_count, 0) AS admin_count,
           COALESCE(a.admin_face, 0)  AS admin_face,
           COALESCE(v.val_count, 0)   AS val_count,
           COALESCE(v.val_face, 0)    AS val_face
    FROM mdm_product AS p
    LEFT JOIN admin_side AS a ON a.product_code = p.product_code
    LEFT JOIN val_side   AS v ON v.product_code = p.product_code
)
SELECT
    product_code,
    admin_count,
    val_count,
    admin_count - val_count                          AS count_diff,
    ROUND(admin_face, 0)                             AS admin_face,
    ROUND(val_face, 0)                               AS val_face,
    ROUND(admin_face - val_face, 0)                  AS face_diff,
    CASE WHEN admin_count = val_count AND admin_face = val_face
         THEN 'PASS' ELSE 'BREAK' END                AS recon_status
FROM joined
ORDER BY product_code;

-- Break counts by check, so the dashboard can show what is wrong.
DROP TABLE IF EXISTS rpt_recon_breaks;
CREATE TABLE rpt_recon_breaks AS
SELECT check_id, check_name, root_cause_category, COUNT(*) AS exception_count
FROM dq_exceptions
WHERE check_id LIKE 'REC%'
GROUP BY check_id, check_name, root_cause_category
ORDER BY check_id;
