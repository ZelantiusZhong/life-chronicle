# Changelog

## 0.3.0 · 2026-12-15

- Added chat-only MCP, a read-only process restriction and dedicated remember and recall operations. Resume an explicit handoff across sessions with a source ID.
- Added a session-scoped Codex launcher, an optional prompt cue, a local diagnostic and a two-process offline demo.
- Added reversible chat exclusions, speaker labels, proposal-aware changes and term-centered excerpts. Improved retrieval of long notes.
- **Migration required.** Back up the closed archive and run `chronicle init` after upgrading. Schema 3 adds chat metadata. Existing policies keep chat access off.

See [release notes](docs/release.md) and the [chat guide](docs/chat.md).

## 0.2.0 · 2026-12-15

- Introduced 起居注 as the Chinese name of Life Chronicle. The package name, Skill ID, commands and archive location stay the same.
- Added nine Chinese form values to review and four calendar titles to brief across CLI and MCP. Chinese headings, provenance notes and thread labels preserve verbatim quotations.
- Added Chinese Skill metadata and instructions, a fictional Chinese archive, a sample chapter and a new cover.
- Added regression tests comparing both languages, permission boundaries, the Skill runner and MCP. No database migration required for 0.2.0. See [release notes](docs/release-0.2.0.md).

## 0.1.0 · 2026-12-15

- First public edition of the Python memory engine, portable Agent Skill and MCP stdio server.
- Added source integrity checks, dated memory, structured search, proposed and confirmed threads, revision history and nine cited review forms.
- Added scoped capture, host-driven reviews, progress tracking, selective export and erasure.
- Included a fictional seven-year collection, privacy checks, migration tests and Skill evaluations.

See [0.1.0 release notes](docs/release-0.1.0.md) for scope and limitations.
