# Human–Agent Collaboration

## HAC 0.6.0 · HPA

[Historical Precedent Analysis](methods/decision-support.md) compares past debates and outcomes before a major decision. Try “Should we support third-party extensions now? Look for a counterexample.” Choose Light, Standard or Deep, or let the agent scale effort. Skip routine edits.

**A practical guide to working with AI agents.** Get help that fits the request, keeps decisions in context and spends effort where a mistake would matter.

[Polski](README.pl.md) · [ChatGPT setup](#start-in-chatgpt) · [Other assistants](docs/platforms.md#code-assistants) · [Try evaluation scenarios](docs/evaluation.md) · [MIT](LICENSE)

> “The panel works. Move the label four pixels to the left.”
>
> Keep the prior logic checks. Inspect the result in a narrow window and confirm that the next control stays put.
>
> “We changed how every panel saves its state.”
>
> Check the shared state, switch between views, close the app and reopen it. The earlier layout check tells us little about persistence.

The distinction is the point of this project. The same agent can respond differently when the risk changes, even when both requests sound like small edits.

## What changes in everyday use?

In a regular chat, you can get excellent results by specifying the constraints, level of checking and output style each time. This guide supplies reusable defaults. You still decide which trade-offs to accept. You can describe the job in ordinary language without naming a method.

| Try this request | What the short request leaves open | Behavior to look for |
| --- | --- | --- |
| “I only changed a chart caption. What should I recheck?” | Which earlier checks still apply? | Inspect the rendered caption, nearby labels and export. Reuse valid checks of the calculation. If the change touched the shared unit formatter, also check affected charts. |
| “Can we use a cheaper plan?” | Which requirements can change? | Keep the existing minimum number of seats and export requirement. Compare like-for-like annual cost. Flag any lost feature before recommending a downgrade. |
| “I knew the right answer. Can I do this on my own?” | What evidence would show independent skill? | Ask for one new task without hints. Wait for the attempt, then diagnose the gap. |
| “Review this process before we change anything.” | How far should the agent go? | Separate confirmed problems from missing evidence. Give a next step and leave the process unchanged. |

**Try a fair comparison.** Use two fresh chats with the same model, tools and source material. Enable the guide in just one. If you already set global instructions, isolate the comparison first. Check how often you must repeat a constraint, whether the assistant redoes valid work and whether it misses a necessary check. A simpler answer can be better on a simple job. The table gives you criteria for that test. Actual results vary.

**Make it your own.** Add one scoped preference to a private project, for example “When explaining two related concepts in this course, finish with one diagram that connects them.” A one-off request for detail need not become a permanent rule. [More evaluation prompts](docs/evaluation.md)

## What is new in 0.5.0?

**Spend effort where it changes the result.** Suppose four reports depend on how export handles IDs. First test an ID like “0017”. If the result contradicts the requirement, fix the shared cause within scope and recheck affected reports. Use earlier checks while their inputs still match. If a method stalls, change approach. Keep the required safeguards.

**Control delegation separately.** By default the assistant works independently. Before an extra review it recommends how many agents to use, what each would check and why. It waits for your approval. A direct request for agents already authorizes that scope. Try these [conversation controls](methods/resource-management.md).

| Choice | What to say |
| --- | --- |
| Delegation | “Work on your own, without agents”, “Ask before using agents” or “Use your judgment about consulting agents” |
| Effort | “Work economically” or “Prioritize quality” |
| Answer length | “Check thoroughly and give me two sentences.” |

**Ask for evidence.** Both “Show the cost of this answer” and “HAC resource microreport” work even with preview off. Look for checks, reused evidence, agents, available counters and gaps. Actual controls and measurements depend on the client and your permissions. No savings are assumed.

## Project cards and preview since 0.4

**Resume across chats.** Configure one [project card and role map](docs/conversation-roles.md) per project and access scope. With the guide and a verified card ID in place, try “Let's continue Atlas.” The assistant should recover the current lead, decision, exception and next check, or tell you what it cannot verify. One archivist conversation covers the whole project. Each initiative has a lead.

**See the work behind an answer.** Preview starts off. Say “Turn on HAC preview” to show up to one line of methods used in subsequent answers here. “Turn off HAC preview” hides it. Ask for a “HAC microreport” in either mode, optionally quoting an answer. The report distinguishes confirmed results, attempts, reconstructions and unknowns. These commands do not start a log.

**Check the cost.** A turn's measured tokens and elapsed time tell you what that turn used. To estimate a method's contribution, follow the [paired comparison plan](docs/evaluation.md#measure-time-and-token-differences). [Optional local tools](docs/local-tools.md) handle project cards, reports and available counters separately from the text-only guide.

## Working preferences since 0.3

Build a shared understanding through ordinary conversations, corrections and deliberate choices. The assistant should distinguish what you stated explicitly from a pattern it merely suspects. It can try a low-cost proposal, check whether a pattern recurs independently and adapt after a correction. The same choice may make sense for one project and be unsuitable for another.

Try asking “What have you learned about the way I work? Which parts did I actually confirm?” Then narrow, correct or withdraw an entry. A preference review should include the source, scope, status and any exception. You can start without a profile or onboarding questionnaire.

Persistent memory is optional. The local [preference ledger](docs/platforms.md#private-preferences) separates owners and scopes, shows stored evidence and active rules, supports expiry, withdrawal, pause and deletion of managed records. It requires explicit setup and local access. Its presence does not establish that inferred preferences improve model performance. [Evaluate the approach](docs/evaluation.md#evaluate-personalization-separately) on your own tasks.

## Start in ChatGPT

**Quick setup for everyday use** · No Python, server or extension required.

1. Open [English instructions](chatgpt/core.en.txt) or [Polish instructions](chatgpt/core.pl.txt). Copy the text.
2. In ChatGPT, open Settings → Personalization → Custom Instructions. Merge the text with any instructions you already use. Keep a copy of the original.
3. Start a new chat. Try the two examples above and ask what needs checking.

**Full setup for a project** · Put the same short text in your project instructions and upload the [English guide](chatgpt/guide.md) or [Polish guide](chatgpt/guide.pl.md) as a project source. Use the download button on the guide page. The assistant can then consult the fourteen methods without you naming them. For cross-chat work, add the [project-specific instruction](docs/conversation-roles.md#configure-one-card) only where authorized.

**Optional skill** · If your workspace accepts skill uploads, use the [text-only ZIP](packages/human-agent-collaboration.zip) from this version. Review the [build source](tools/build.py) and [installation steps](docs/platforms.md) first. Availability depends on your client and workspace. The two setups above work independently of the ZIP.

## Use it in a code project

From this repository, preview the change on an existing project. Replace the sample path with your own.

```sh
python tools/setup_project.py install ../my-project --target codex --dry-run
python tools/setup_project.py install ../my-project --target codex
```

Choose `codex`, `claude` or `copilot`. The optional installer uses Python 3.10+ and the standard library. It preserves unrelated instructions. [Read about removal, updates and manual setup](docs/platforms.md).

For an existing installation, use `python -B tools/setup_project.py upgrade ../my-project --dry-run` and review the plan before running it without the dry-run flag. See the [upgrade instructions](docs/platforms.md#code-assistants).

## What's inside 0.6.0

| When you need to… | Methods |
| --- | --- |
| Build or improve a feature | [Engineering](methods/engineering.md) · [Refactoring](methods/refactoring.md) |
| Resume work or check a delivery | [Audit](methods/audit.md) · [Verification V0–V4](methods/verification.md) |
| Choose an option or explore an idea | [Decision support](methods/decision-support.md) · [Concept development](methods/concept-development.md) |
| Challenge a conclusion or learn a technique | [Independent review](methods/agent-consultation.md) · [Learning](methods/learning.md) |
| Preserve decisions and adapt over time | [Context recovery](methods/context-recovery.md) · [Knowledge capture](methods/knowledge-capture.md) · [Working preferences](methods/collaboration-learning.md) |
| Resume in another conversation or explain a reply | [Conversation roles and the project card](methods/conversation-coordination.md) · [Preview, microreports and cost](methods/observation.md) |
| Decide how much work to do and when to delegate | [Time, context and agents](methods/resource-management.md) |

## What stays private

Use the [fictional profile template](examples/profile.example.md) in a private location. Keep personal notes, conversations and databases outside your public project. The optional [preference ledger](tools/preferences.py) stores authorized records in a separate local SQLite database. Set up one database per owner. The 0.2 [ledger](tools/memory.py) is still available for existing records, with its original limits. Neither is encrypted or synchronized with ChatGPT memory. Deleting a record in the new ledger does not remove existing chats, backups or external copies.

These instructions guide an assistant's choices. Results depend on the model, available tools and supplied evidence. No background service runs, no conversations are imported automatically, and the guide grants no additional access.

## Develop and evaluate

Edit the English methods in `methods/` and update their Polish counterparts in `chatgpt/guide.pl.md`. Rebuild with `python tools/build.py --skill`. Inspect the generated ZIP in `dist/` and replace the matching file in `packages/` after review. The ZIP contains only the instructions, their fourteen references and the license. [Run the checks and compare behavior](docs/evaluation.md) before proposing a change. Use fictional examples in public discussions.
