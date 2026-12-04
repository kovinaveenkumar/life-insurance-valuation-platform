# Alteryx cleansing workflow (spec)

I could not run Alteryx Designer in this build, so this file is the step-by-step spec. Build it in Designer with these tools in this order. The logic matches the SQL in `sql/02_staging.sql` and `sql/03_dq_checks.sql`, so the two should give the same counts. Check that before you rely on the Alteryx output.

## Inputs

1. **Input Data** tool: `data/raw/policy_admin_extract.csv`. Read every field as a string.
2. **Input Data** tool: `data/raw/valuation_system_extract.csv`. Same.
3. **Input Data** tool: `data/reference/mortality_proxy.csv` is not needed for this workflow. Skip it.
4. **Input Data** tool: the master data tables (status, product, alias). Export them from `sql/01_master_data.sql` to CSV first.

## Cleansing steps

| Step | Tool | Setting | Purpose |
|---|---|---|---|
| 1 | Select | Keep all fields, change types: issue_age and face_amount to Double, term_years to Int32 | Typing |
| 2 | Formula | `Trim([policy_id])`, `Trim([product_code])`, `Uppercase(Trim([policy_status_code]))` | Trim and standard case |
| 3 | Join | Left join product code to the alias table on the trimmed code. Use the standard code if the alias matches. | Approved aliases |
| 4 | Formula | `IF IsNull([standard_code]) THEN [product_code] ELSE [standard_code] ENDIF` | Final product code |
| 5 | Join | Left join status code to the status master. Flag rows with no match. | DQ04 |
| 6 | Join | Left join product code to the product master. Flag rows with no match. | DQ05 |
| 7 | Filter | Use the Filter tool to split rows: `IsNull([issue_age])`, `IsNull([issue_date])`, face out of range, status not in master, product not in master | DQ01 to DQ05 |
| 8 | Summarize | Count by policy_id, keep groups with count above 1 | DQ06 duplicates |
| 9 | Union | Stack all the critical rows, add check_id, severity and root_cause_tag with Formula | `dq_exceptions` |
| 10 | Output Data | Write exceptions to a table or CSV | Exceptions log |
| 11 | Filter | Keep rows with no critical failure and in force status | Valuation population |
| 12 | Output Data | Write the population to a table or CSV | Input to the reserve step |

## Reconciliation in Alteryx

1. Join admin and valuation on `policy_id` (full outer join, using the Join tool's "Unmatched" outputs).
2. Unmatched left rows give REC01. Unmatched right rows give REC04.
3. Matched rows: compare face_amount with a Formula (`[admin_face] != [val_face]`) for REC02 and status for REC03.
4. Summarize by product: count and sum face for each side, and the difference.

## Checks to run before you trust the output

- The count of exception rows by check matches `rpt_exceptions_by_check` in the SQL build.
- The valuation population count matches `rpt_population_bridge` line D.
- The admin row count in Alteryx matches 50,050.

## Notes

- Alteryx can read the approved alias table as a normal input. Keep it in version control with the approver column.
- Date fields are text in the source. Convert them with `ToDate` only after the null checks.
