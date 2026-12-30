# Match verification to risk

Describe what could fail and how to detect it. Reuse earlier results when behavior, versions, data and environment still match. Keep required checks. Go directly to the least costly level that covers the risk.

- **V0 — Inspect.** Read the change or existing evidence. A wording correction may need only a careful reread.
- **V1 — Test a case.** Exercise the changed behavior and any relevant boundary.
- **V2 — Check related components.** Test each affected component that relies on a shared rule or format. Include behavior it must retain.
- **V3 — Follow a workflow.** Test interactions across components, including saving, reopening or recovery where relevant.
- **V4 — Run full regression.** Run the entire required suite when release rules demand it or significant risk is hard to contain.

Repeat checks when a change undermines a result or new evidence reveals a risk. Stop when the evidence is sufficient. Distinguish fresh results, reused evidence, skipped checks and remaining uncertainty.
