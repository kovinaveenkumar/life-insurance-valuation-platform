# As-is: how year-end valuation works today

This describes a typical life insurer's valuation cycle, built from the steps in this project. The company is fictional. The process is written the way it usually runs, and the pain points are the ones that cause the most rework.

## Who is involved

| Team | Role in the cycle |
|---|---|
| Policy Admin IT | Runs the nightly and month-end extract from the policy admin system |
| Data Engineering | Loads the extracts, cleans and types them |
| Valuation Ops | Loads the valuation system, reconciles counts and face amounts, runs the reserve calc |
| Actuarial | Reviews assumptions, reserve results and movements |
| Finance Controller | Signs off the numbers for the financial close |

## Steps

1. Policy Admin IT pulls the in-force and status file at month end.
2. Data Engineering loads it to the staging area. Codes are fixed by hand where needed.
3. Valuation Ops loads the valuation system with the file. The system has its own copy of each policy.
4. Valuation Ops compares the admin count and face amount with the valuation system. This is done in a spreadsheet.
5. Breaks go back to Policy Admin IT or Data Engineering by email.
6. Once the breaks are fixed, the reserve calc runs.
7. Actuarial reviews the results. Questions come back to Valuation Ops.
8. Finance signs off.

## Pain points

- **Product and status codes are not agreed.** Each team keeps its own list. A code that works in admin fails in valuation, and the fix is a manual mapping in a spreadsheet.
- **Reconciliation happens in a spreadsheet.** Counts are checked, face amounts are checked, but nobody keeps a record of why a break happened.
- **Exceptions live in email.** When a break is fixed, there is no record of the root cause. The same break comes back next month.
- **Rework.** About one run in three is rerun because bad data reached the reserve calc. Each rerun pushes the actuarial review back.
- **No single definition of "in force".** Some teams count lapsed policies that are still in a grace period. Others do not.
- **Documentation is out of date.** The last process description was written several years ago and does not show the spreadsheet steps.

## Measures we can see today

- Total cycle time from extract to sign-off, measured per month
- Number of reruns per cycle
- Number of breaks found at reconciliation, and how many were repeats

The project uses synthetic logs to show these measures. See `data/raw/process_run_log.csv`.
