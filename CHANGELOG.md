# Changelog

## 0.3.0

- Learn from deliberate choices and corrections during ordinary work, distinguishing explicit preferences, observations, and hypotheses. Apply only relevant context and preserve exceptions.
- Review preferences with their source, scope, status, expiry, and dependencies. Support correction, withdrawal, pause, scope grants and revocation.
- Optional local `tools/preferences.py` with an explicitly initialized per-owner profile. Forgetting removes affected versions, dependent records and records sharing their original source IDs from the managed database, and blocks reusing those IDs.
- Preserve the 0.2 ledger as a separate legacy tool. No automatic migration, account-memory access, archive import, or background processing.
- Upgrade existing Codex, Claude and Copilot project instructions together; preview with `tools/setup_project.py upgrade PROJECT --dry-run` and preserve unrelated edits.
- Updated English and Polish guides, text-only skill archive, and evaluation scenarios.

The local tools use Python 3.10+ and the standard library. The owner ID is a logical check, and database security depends on the device's access controls. Erasure is limited to the managed database. Prior conversations, copies and backups have separate retention. Personalization improvements remain a hypothesis to evaluate with real users; this release does not claim proven superiority or token savings.

## 0.2.0

First public MIT-licensed release with eleven collaboration methods, guides, project installation adapters, an optional local ledger and evaluation examples.
