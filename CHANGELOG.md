# Changelog

## 0.6.0 · 2027-01-02

- Add historical precedent analysis to design and decision support. Reuse evidence proportionally and separate first use from announcement. Support rollback to 0.5.0.

## 0.5.0

- Choose effort for the whole task, including corrections and user effort. Resolve critical dependencies early, reuse valid evidence and change course when work stalls.
- Work independently by default. Recommend the smallest useful review with reasons, scope and agent count. Wait for permission before additional delegation unless the user already authorized it. Control delegation, effort and reply length separately.
- Request a resource microreport with preview on or off. Check named local sessions with the optional [usage audit](tools/USAGE.md). Distinguish partial coverage and missing counters from measured zero. No background collection or claim of savings.
- Add a fourteenth method to the English and Polish guides. Preserve the project card and preview controls. Keep the short instructions within 1,500 characters.
- Recognize 0.4.0 project installations alongside earlier supported versions. Restore verified 0.4.0 or 0.3.0 files with the current installer.

## 0.4.0 · 2026-12-31

- Resume ordinary project work from an authorized card by stable ID and project code. Coordinate a single project archivist with a lead per initiative, explicit handovers, corrections, version checks and a manual fallback.
- Toggle HAC preview for the current conversation, initially off. Request a microreport for a specific answer in either mode, with the evidence and limits of each claim.
- Separate optional local card, observation and counter tools from the guide. Compare paired runs for elapsed time, token use and quality. Coverage depends on available, uniquely attributable data.
- Expand the English and Polish guides to thirteen methods. Keep the optional skill text-only and both short instructions within 1,500 characters.
- Upgrade recognized 0.2 and 0.3.0 project installations. Restore 0.3.0 using verified original instructions and guide. Existing preference stores remain separate.

No background synchronization, continuous logging, profile migration or automatic activation. The candidate makes no measured savings claim.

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
