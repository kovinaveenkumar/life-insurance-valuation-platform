# RACI: valuation data integrity

R = does the work, A = answers for it (one per row), C = consulted, I = kept informed.

| Activity | Policy Admin IT | Data Engineering | Valuation Ops | Actuarial | Product Governance | Finance Controller |
|---|---|---|---|---|---|---|
| Produce the admin extract and control totals | R, A | I | C | I | | |
| Define and maintain master data (status, product, valuation date) | C | C | C | C | A, R | I |
| Approve a product code alias | I | C | C | C | A, R | |
| Staging and typing | C | A, R | I | | | |
| Run data quality checks | | A, R | I | | | |
| Fix a source data failure | A, R | C | I | | | |
| Maintain the exceptions log and root-cause tags | C | A, R | R | I | | |
| Reconcile admin to valuation system | C | C | A, R | | | |
| Define valuation population rules | C | C | C | A | C | I |
| Run the reserve calculation | | C | A, R | C | | |
| Approve reserve assumptions and method | | | C | A, R | | I |
| Review reserve results | | | C | A, R | | I |
| Sign off valuation numbers | | | C | C | | A, R |
| Maintain the control dashboard | | A, R | C | I | | I |
| Own the control matrix and test evidence | | C | A, R | C | | I |

## Notes

- Each row has one "A". If two people think they own a row, the row is wrong and gets fixed at the next review.
- Product Governance is the only group that can change a code. Other teams ask for a change through the governance committee.
