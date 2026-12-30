# Refactor while preserving behavior

Trace one input to its result. Identify affected users, side effects and examples of behavior to preserve. Keep deliberate behavior changes separate. If the task is a review, stop at recommendations.

1. **Organize.** Make names and structure reveal who owns each responsibility.
2. **Shorten.** Remove repetition and unnecessary steps where this improves readability.
3. **Restructure.** Share a rule when all its callers should change together. Check whether similar code serves different purposes.
4. **Clean up.** Before removing apparently unused code, check indirect calls, configuration, automation, external users and older data.
5. **Simplify.** Look for redundant states, layers, exceptions and moving parts.
6. **Speed up.** Locate the bottleneck. Compare time or resource use before and after the change under equivalent loads.

Rank improvements by impact, cost and risk. Look for the same cause elsewhere and change only confirmed cases within scope. Preserve others' work and verify each reversible batch. Leave the code alone when there is no clear benefit.
