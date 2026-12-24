# Synthetic retention contract

Access ends immediately at loss of grant, invalidation or expiry. All times below run on the simulated company clock unless marked wall time. The operations owner handles overdue alerts through Evidence, isolates the affected workspace and escalates to engineering. There is no legal hold in the synthetic lab. If a hold is requested, stop ingestion and restoration pending a separately authorized policy. An encrypted offline backup never extends availability and expires in 24 hours.

| Class and purpose | Owner | Clock, trigger and deletion deadline |
|---|---|---|
| Session and CSRF, authentication | App | Rotate or logout immediately, 2 hours wall time maximum access, sweep expired grants at sign-in and maintenance |
| Private turns and clarification | App | Last use +30 min or immediately at reset, identity change or forget |
| Shipment, events, cases and attempts for operations | Ops | Erase on reset of synthetic dataset, resolved episode after 30 days, withdrawn access immediate |
| Contributions for engineering review | Engineering | Remove body at withdrawal within 5 min or pending age 30 days |
| Reviewed text, aliases, chunks, queued index work, active and standby vectors | Ops | Expiry, replacement, unsafe report or withdrawal +5 min |
| Response buffers and query embeddings | App | Request memory only, no shared cache, no stored transcripts in model traces |
| Reports, screenshots and exports | QA | Synthetic aggregate or approved test content only, stream exports without server copies, replace screenshots at rerun and expire release evidence with candidate |
| Outcomes and audit proofs | Engineering | Minimized event codes, no case text, 90 days then privileged expiry |
| Queue leases and retry metadata | Ops | Expire abandoned lease, completed work cleared, review dead letters within 24 hours |
| Backup for replay drill | Recovery | Rotate within 24 simulated hours, replay separate ledger before restoring access |

These targets require measured checks. They are not merchant commitments.

The version-removal ledger and installation-only diagnostics are separate from application text. Recovery retains the minimal ledger for the lifetime of the synthetic installation to prevent older archives from reinstating a retired article. Operations retains the payload-free runtime error IDs and wall timestamps for that same installation. They carry no prompt, private question or procedure text. The demo clock's **Reset** control leaves all installation state intact. The three high-priority timing targets are exercised in C04 and C10. Long-duration operating schedules are synthetic policies and have no independent production validation.
