# Set up a project

For work split between several chats, see the [project card, roles and handoffs](conversation-roles.md) or [wersja polska](coordination.pl.md). Desktop automation is optional.

## ChatGPT

**One project.** Pick matching files from the table. Create a project, open its settings and merge the short text into its project instructions. Add the guide as a project source. Keep a plain text copy of the old instructions before editing. Start a chat in that project. If you have limited room, ask ChatGPT to use the relevant parts of the attached collaboration guide and keep your own constraints.

| Language | Project instructions | Upload one file |
| --- | --- | --- |
| English | [Short text](../chatgpt/core.en.txt) | [Full guide](../chatgpt/guide.md) |
| Polski | [Krótka instrukcja](../chatgpt/core.pl.txt) | [Pełny przewodnik](../chatgpt/guide.pl.md) |

Use the download button on the guide's GitHub page to get the file. The English guide is generated from the fourteen methods. The Polish guide is a localized edition. Either can be used independently.

**Across chats.** For a lighter setup, merge the short text into Custom Instructions under Personalization, if available. Preserve existing instructions and check the remaining field length. The short text works on its own. Project instructions may take precedence. Do not copy a personal profile into a shared project.

**Optional skill.** If the workspace allows uploads, inspect the text-only archive first. It contains one SKILL.md, fourteen references and the license. In ChatGPT, open Plugins, then Skills, Add and Upload from your computer. Follow any scan and review prompts. If your account cannot upload a skill, use the project method above. To build the ZIP locally from the downloaded source run `python tools/build.py --skill`. The output is `dist/human-agent-collaboration.zip`.

**Conversation controls.** Use the [effort and delegation choices](../methods/resource-management.md) only within the client's capabilities and your permissions. A request to spend more effort can change the checks without changing the model configuration. A request for a short answer can still require careful review. The text does not activate agents, log messages or change a subscription. Test with [these scenarios](evaluation.md#check-effort-and-delegation).

**Removal.** Remove only the text you added and the uploaded guide or skill. This does not erase the contents of existing conversations.

## Code assistants

Use Python 3.10 or later from the unpacked source folder. The installer uses only the standard library. Read the script before running it. Use a project you control. Project instruction files are visible to other users if you commit them.

| Target | Instruction file | Local guide |
| --- | --- | --- |
| `codex` | `AGENTS.md` | `.human-agent/guide.md` |
| `claude` | `CLAUDE.md` | `.human-agent/guide.md` |
| `copilot` | `.github/copilot-instructions.md` | `.human-agent/guide.md` |

Replace `../my-project` with an existing folder. Choose one target for the client you use.

```sh
python tools/setup_project.py install ../my-project --target codex --dry-run
python tools/setup_project.py install ../my-project --target codex
python tools/setup_project.py status ../my-project --target codex
python tools/setup_project.py remove ../my-project --target codex
```

The installer adds a managed section and copies the shared guide. It refuses to overwrite a modified section or a conflicting guide. If your assistant already reads AGENTS.md, avoid duplicating the same instructions in another format. Removal keeps the shared guide for other clients. Delete that file yourself only after all users of it have been removed. No client credentials, global settings or background services are required.

**Upgrade from 0.2, 0.3.0, 0.4.0 or 0.5.0.** Keep the previous release files. Preview the update on an existing project while other editors are idle. It updates the installed managed sections together with the shared guide.

```sh
python -B tools/setup_project.py upgrade ../my-project --dry-run
python -B tools/setup_project.py upgrade ../my-project
```

The update refuses modified or conflicting managed content. If it stops, compare the local edits with the older instructions, keep the user's independent instructions and reconcile the changed sections manually. Back up or version the affected files before a manual change. Do not remove unrelated instructions. Keep the optional card pointer outside the managed section and out of shared files where its ID is private. A guide upgrade does not migrate stored preferences or alter the user's earlier conversations.

**Restore 0.5.0, 0.4.0 or 0.3.0.** Run the 0.6 installer from this folder. Supply the previous unpacked release root containing its original `chatgpt/core.en.txt` and `chatgpt/guide.md`. The installer verifies their normalized digests, updates all installed targets and the shared guide, and leaves preference ledgers, cards and unrelated instructions untouched.

```sh
python -B tools/setup_project.py rollback ../my-project --from-release ../hac-0.5.0 --dry-run
python -B tools/setup_project.py rollback ../my-project --from-release ../hac-0.5.0
```

To restore 0.3.0, substitute its unpacked directory in both commands. Verify the restored instructions against the earlier release. For manual setups and ChatGPT, switch only the text, guide or skill you added, keeping a copy for rollback. Review any separately added card instruction when reverting. Avoid having two versions in active use.

**Manual setup.** Merge one short text into the instruction file and copy the matching guide to `.human-agent/guide.md` in your project. Add a sentence asking the assistant to consult that path when relevant. Start a new session and try an [acceptance case](evaluation.md). Client versions, policies and context limits affect what is read.

## Private preferences

The [example](../examples/profile.example.md) is fictional. Store your own profile outside the repository. Share only relevant preferences. A private profile is optional, and the guide also works within a conversation or with a short profile supplied by the user.

### Preference ledger (0.3)

The optional local `tools/preferences.py` tool uses an unencrypted SQLite database at an explicit path. Use one database per owner, outside public or shared projects. Choose a stable owner identifier and authorize only the required scopes. The local owner identifier checks the expected owner of the file. It is not authentication against other people with operating system access. Restrict file access, and protect any backups.

The following illustrative commands use a fictional owner and project. Replace the sample path with a private destination. Initialization creates the authorized store only when confirmed. Add `--allow-evidence` to initialization only if you also want to retain observations and hypotheses. Apply an explicit preference without assuming consent to a persistent write.

```sh
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner init --scope global --scope demo --confirmed
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner add demo style preference "Use short examples" --source demo-original-message-1 --confirmed
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner show demo --key style
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner review demo
```

The first invocation establishes the allowed owner and scopes. `show` returns applicable active explicit rules, including authorized global rules unless a matching project rule overrides them. It is the usual read before responding to an affected task. `review` inspects stored records and their history, including evidence and expired entries. Use `review --all` only when the owner requests a complete review. Keep observations and unconfirmed interpretations distinguishable from explicit standing preferences.

Choose a stable identifier for the original source. Refer to the same ID when the original is copied. An optional `--until YYYY-MM-DD` on an entry expires it at the start of that date in UTC. Use `--based-on ID` to record dependencies on earlier entries. These links let the tool address derived entries when their support changes. Replace placeholders with IDs obtained from the review.

```sh
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner allow another-project --confirmed
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner replace ENTRY_ID "Use short worked examples" --source demo-original-message-2 --confirmed
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner withdraw ENTRY_ID "Requested by owner" --source demo-original-message-3 --confirmed
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner pause --confirmed
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner resume --confirmed
```

Replacement inherits the prior expiry and dependencies unless specified otherwise. Withdrawal stops use of the affected entry and its dependent conclusions while preserving history. Pausing stops regular use and learning through this ledger. Review and forgetting remain available during a pause. The consent flags record the caller's assertion, so verify the owner's actual request.

To delete a managed record, first preview the affected records, then confirm only as authorized by the owner.

```sh
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner forget ENTRY_ID
python -B tools/preferences.py --db ../private/demo.sqlite3 --owner fictional-owner forget ENTRY_ID --confirmed
```

Forgetting removes affected history, dependent records and records that share affected sources. It rejects later additions referring to the same original source identifiers. It cannot recognize every paraphrase or copy that uses a different identifier. It is not a forensic erasure guarantee or a deletion request to ChatGPT, backups or external services. Inform the owner of such limits and do not reload forgotten material from those sources. The tool has no automatic conversation import or connection to a hosted model.

Use `revoke SCOPE --confirmed` to stop using and learning in a previously authorized scope while keeping its history available for explicit review and forgetting. `allow SCOPE --confirmed` restores access, so inspect surviving rules before doing so. The active view excludes disabled scopes and dependent rules. The owner ID checks profile selection; it is not authentication. Keep the database protected by operating-system permissions. The file is unencrypted. Profile writes require SQLite's normal DELETE journal mode.

### Legacy ledger (0.2)

Existing users can retain their previous records in `tools/memory.py`, which uses an unencrypted SQLite database in `~/.human-agent/memory.sqlite3` by default. It predates the new explicit owner, permission, expiry and forgetting controls. There is no automatic migration or merging into 0.3. Review any old entries and transfer only authorized, relevant records, using their original source IDs and preserving the distinction between hypotheses and explicit preferences.

```sh
python tools/memory.py show demo --key explanations
python tools/memory.py add demo explanations preference "Use short examples" --source demo-meeting-1 --confirmed
python tools/memory.py history demo explanations
```

The middle command writes a sample preference. Run it only if you want to keep it. For a test, supply `--db PATH` before the command to select a separate database. Use `--help` to see replace and withdraw. Withdrawal retains history. Decisions and preferences require explicit confirmation. The flag records the caller's assertion, so review the user's actual statement first.

The ledger is optional and has no automatic connection to ChatGPT. A local assistant with the necessary access can run a targeted query or you can share a relevant excerpt yourself. No proprietary conversation archive is required.

## Official setup references

- [ChatGPT instructions](https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions), [projects](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) and [skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)
- [OpenAI Codex](https://developers.openai.com/codex/guides/agents-md/)
- [Claude Code](https://code.claude.com/docs/en/memory)
- [GitHub Copilot in VS Code](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference)
