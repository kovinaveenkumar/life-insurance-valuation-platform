# To-be: the target valuation process

The target keeps the same teams and the same sign-off, but moves the checks into the pipeline. Bad data is stopped before it reaches the reserve calc, and every exception has an owner and a root-cause tag.

## Process map

```mermaid
flowchart LR
    A[Policy admin extract] --> B[Raw landing<br/>text, no changes]
    B --> C[Staging<br/>trim, type, approved aliases]
    C --> D{Data quality checks<br/>DQ01 to DQ10}
    D -- CRITICAL fail --> E[Exceptions queue<br/>owner and root cause]
    D -- pass --> F[Valuation population<br/>in force, clean]
    V[Valuation system extract] --> G{Reconciliation<br/>REC01 to REC04}
    F --> G
    G -- break --> E
    G -- pass --> H[Reserve calculation]
    E -- fixed at source<br/>and re-run --> B
    H --> I[Reserve report and<br/>control dashboard]
    I --> J[Actuarial review]
    J --> K[Finance sign-off]
```

## Steps in the target process

| # | Step | What happens | Owner | Control |
|---|---|---|---|---|
| 1 | Extract | Admin extract lands unchanged, with a row count and control total | Policy Admin IT | Row count and face total file |
| 2 | Stage | Values are trimmed and typed. Approved aliases are applied. Nothing is dropped. | Data Engineering | Alias list owned by Product Governance |
| 3 | Data quality | Checks DQ01 to DQ10 run. Failures are logged with a root-cause tag. | Data Engineering | DQ check suite, results kept each run |
| 4 | Population | Clean, in-force policies form the valuation population | Data Engineering | Population bridge adds to the admin row count |
| 5 | Reconcile | Admin and valuation system compared by product, count and face. Breaks logged. | Valuation Ops | Recon sign-off by product |
| 6 | Reserve | Net level premium reserve calc on the population | Valuation Ops | Reserve at issue is zero test, no negatives test |
| 7 | Review | Actuarial reviews assumptions and results against last month | Actuarial | Review checklist |
| 8 | Sign-off | Finance signs off the numbers | Finance Controller | Sign-off record in the run log |

## What changes for each team

- **Policy Admin IT** gets a clear list of what the pipeline rejects, with the policy ids. Fixes go to the source system, not to a spreadsheet.
- **Data Engineering** owns the checks and the alias list. Every new code goes through the Product Governance Committee.
- **Valuation Ops** stops doing manual counts. The reconciliation tab shows the same numbers every time.
- **Actuarial** gets the same population every run, with the excluded records explained.
- **Finance** sees a control dashboard instead of a stack of emails.

## Expected effect (targets, to be measured)

- Reruns of the reserve calc fall, because bad data is stopped earlier
- Recon breaks that repeat from one month to the next are visible, and their root causes are tracked
- Stage hours fall for the manual steps (reconciliation and staging)
