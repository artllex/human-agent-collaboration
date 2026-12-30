# Human–Agent Collaboration

**A practical guide to working with AI agents.** Get help that fits the request, keeps decisions in context and spends effort where a mistake would matter.

[Polski](README.pl.md) · [ChatGPT setup](#start-in-chatgpt) · [Other assistants](docs/platforms.md#code-assistants) · [Try eight scenarios](docs/evaluation.md) · [MIT](LICENSE)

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

## Start in ChatGPT

**Quick setup for everyday use** · No Python, server or extension required.

1. Open [English instructions](chatgpt/core.en.txt) or [Polish instructions](chatgpt/core.pl.txt). Copy the text.
2. In ChatGPT, open Settings → Personalization → Custom Instructions. Merge the text with any instructions you already use. Keep a copy of the original.
3. Start a new chat. Try the two examples above and ask what needs checking.

**Full setup for a project** · Put the same short text in your project instructions and upload the [English guide](chatgpt/guide.md) or [Polish guide](chatgpt/guide.pl.md) as a project source. Use the download button on the guide page. The assistant can then consult the eleven methods without you naming them.

**Optional skill** · If your workspace accepts skill uploads, use the [text-only ZIP](https://github.com/artllex/human-agent-collaboration/raw/refs/heads/main/packages/human-agent-collaboration.zip). Review the [build source](tools/build.py) and [installation steps](docs/platforms.md) first. Availability depends on your client and workspace. The two setups above work independently of the ZIP.

## Use it in a code project

From this repository, preview the change on an existing project. Replace the sample path with your own.

```sh
python tools/setup_project.py install ../my-project --target codex --dry-run
python tools/setup_project.py install ../my-project --target codex
```

Choose `codex`, `claude` or `copilot`. The optional installer uses Python 3.10+ and the standard library. It preserves unrelated instructions. [Read about removal, updates and manual setup](docs/platforms.md).

## What's inside v0.2

| When you need to… | Methods |
| --- | --- |
| Build or improve a feature | [Engineering](methods/engineering.md) · [Refactoring](methods/refactoring.md) |
| Resume work or check a delivery | [Audit](methods/audit.md) · [Verification V0–V4](methods/verification.md) |
| Choose an option or explore an idea | [Decision support](methods/decision-support.md) · [Concept development](methods/concept-development.md) |
| Challenge a conclusion or learn a technique | [Independent review](methods/agent-consultation.md) · [Learning](methods/learning.md) |
| Preserve decisions and adapt over time | [Context recovery](methods/context-recovery.md) · [Knowledge capture](methods/knowledge-capture.md) · [Working preferences](methods/collaboration-learning.md) |

## What stays private

Use the [fictional profile template](examples/profile.example.md) in a private location. Keep personal notes, conversations and databases outside your public project. The optional [SQLite ledger](tools/memory.py) stores decisions locally and supports project-specific exceptions, revisions and withdrawals. It is unencrypted and independent of ChatGPT memory.

These instructions guide an assistant's choices. Results depend on the model, available tools and supplied evidence. No background service runs, no conversations are imported automatically, and the guide grants no additional access.

## Develop and evaluate

Edit the English methods in `methods/` and update their Polish counterparts in `chatgpt/guide.pl.md`. Rebuild with `python tools/build.py --skill`. Inspect the generated ZIP in `dist/` and replace the matching file in `packages/` after review. The ZIP contains only the instructions, their eleven references and the license. [Run the checks and compare behavior](docs/evaluation.md) before proposing a change. Use fictional examples in public discussions.
