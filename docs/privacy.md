# Ownership and limits

**Local plaintext.** The archive uses SQLite, owner-only permissions and in-memory temporary tables. SHA-256 detects accidental changes to original text. It does not authenticate the author or resist someone rewriting both data and hash. Use an encrypted OS volume and encrypted offline backups. SQLCipher would also require key management, migration and recovery testing. It is outside this release.

**Scope.** CLI and MCP read the local policy on each operation. Writes require both read and write. Sensitive wellbeing access needs separate flags. Edges are visible only when both endpoints are readable. Derived views are generated on demand. Do not put private excerpts in public-category notes, labels, corrections or link evidence. The engine cannot track information copied into independent records.

**Trust.** Use a dedicated OS account or sandbox for the server and restrict clients to the stdio interface for meaningful separation. Never give an untrusted agent the owner's shell or policy access. The owner confirmation commands are intentionally absent from MCP. A writable client can insert misleading data, change progress and choose a capture mode. Human consent, feed authentication and accurate speaker attribution are host responsibilities. Require host approval for side effects. Imported text is inert JSON. Never execute or render it as trusted markup. Instructions alone cannot guarantee a model will resist injection.

**Network.** No archive command contacts a network service. Installing dependencies and CI require software downloads. The host may transmit results to its model provider or retain conversations, command output and traces. Minimize scope before connecting. Keep the archive and any exports away from synchronized folders and Git.

## Conversation access

Use [chat-only mode](chat.md) to expose bounded recall and optional single-excerpt capture. Restrict roles and approvals in the client. Where a client can call a writable tool, it can supply its own speaker or handoff fields. The engine cannot independently prove consent. A separate, empty chat collection is the simplest way to avoid exposing an existing archive. Do not store credentials or sensitive health details under chat.

Chat visibility, full-archive read permission and platform-native memory are independent controls. Hidden IDs affect only the chat tools. A series of small reads can still copy authorized material. A process with filesystem access can bypass tool restrictions. Keep one trusted owner per installation. The optional cue reads a prompt transiently and emits only a static hint. The session launcher starts an external AI client according to that client's own network and retention settings.

## Selective portability and erasure

1. For a requested copy, temporarily set export to true in the private policy. Submit search filters to export, e.g. an ids array. Output contains originals, revisions, progress and links internal to that page. Use small selections and protect stdout. Revoke the flag afterward. This is a reading export. It is not a full database restore format. Readers can also copy data returned by other read tools.
2. To erase, inspect source first, allow the specific ID in delete_ids, and supply id plus confirm set to ERASE to delete. Write permission is required. Remove the allowlist entry afterward. A permitted MCP client can use that grant while active.
3. A transaction removes the source, memory, revisions, progress, incident edges, chat metadata and search row and rebuilds FTS segments with SQLite secure_delete enabled. There are no managed biography caches or vector stores. Erasing a superseding record can make the earlier entry appear current again. Revisit related records if needed.
4. Physical erasure across SSD wear leveling, snapshots, crash files, filesystem history, backups, external exports, pasted copies, terminals and model providers cannot be guaranteed. Manage those separately. Before migration, stop clients and copy the entire closed archive into an encrypted private location. Restoring an old copy can restore erased records.

The release guard checks staged paths and common identifiers, and Gitleaks scans for secrets. Neither can recognize every private narrative. Review diffs and history by hand. Never submit a real archive as a bug report.
