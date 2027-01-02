# Design around user actions and responsibilities

For consequential design choices, apply HPA in section 5 once per decision.

Describe one user action, its visible outcome and what must remain true. Identify who controls the data and when changes take effect.

1. Trace the action through preview, confirmation, cancellation and undo. Where data could be lost, check what happens after an interruption, a retry or reopening. Include the user's likely next step.
2. Group rules that change for the same reason. Keep decisions about product behavior separate from how an action starts, how data is stored and how the result appears.
3. Reuse existing mechanisms where they fit. Choose the simplest complete design. Before changing an interface others rely on, account for existing users, older data and a way to roll back.
4. Implement the authorized change and verify the behavior most at risk.

For example, a form and a bulk import may both create bookings. Apply the same rule against double booking in both places. The form can flag one time slot while the import lists all conflicts.
