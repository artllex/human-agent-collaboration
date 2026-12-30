# Set up a project

## ChatGPT

**One project.** Pick matching files from the table. Create a project, open its settings and merge the short text into its project instructions. Add the guide as a project source. Keep a plain text copy of the old instructions before editing. Start a chat in that project. If you have limited room, ask ChatGPT to use the relevant parts of the attached collaboration guide and keep your own constraints.

| Language | Project instructions | Upload one file |
| --- | --- | --- |
| English | [Short text](../chatgpt/core.en.txt) | [Full guide](../chatgpt/guide.md) |
| Polski | [Krótka instrukcja](../chatgpt/core.pl.txt) | [Pełny przewodnik](../chatgpt/guide.pl.md) |

Use the download button on the guide's GitHub page to get the file. The English guide is generated from the eleven methods. The Polish guide is a localized edition. Either can be used independently.

**Across chats.** For a lighter setup, merge the short text into Custom Instructions under Personalization, if available. Preserve existing instructions and check the remaining field length. The short text works on its own. Project instructions may take precedence. Do not copy a personal profile into a shared project.

**Optional skill.** If the workspace allows uploads, inspect the text-only archive first. It contains one SKILL.md, eleven references and the license. In ChatGPT, open Plugins, then Skills, Add and Upload from your computer. Follow any scan and review prompts. If your account cannot upload a skill, use the project method above. To build the ZIP locally from the downloaded source run `python tools/build.py --skill`. The output is `dist/human-agent-collaboration.zip`.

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

The installer adds a managed section and copies the shared guide. It refuses to overwrite a modified section or a conflicting guide. If your assistant already reads AGENTS.md, avoid duplicating the same instructions in another format. To upgrade, remove the old managed sections, review any edits and move the old shared guide aside before installing again. Removal keeps the shared guide for other clients. Delete that file yourself only after all users of it have been removed. No client credentials, global settings or background services are required.

**Manual setup.** Merge one short text into the instruction file and copy the matching guide to `.human-agent/guide.md` in your project. Add a sentence asking the assistant to consult that path when relevant. Start a new session and try an [acceptance case](evaluation.md). Client versions, policies and context limits affect what is read.

## Private preferences

The [example](../examples/profile.example.md) is fictional. Store your own version outside the repository. Share only relevant preferences. The optional local command-line ledger uses an unencrypted SQLite database in `~/.human-agent/memory.sqlite3`. Use a private device and protect backups. This location is separate from the guide inside a project.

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
