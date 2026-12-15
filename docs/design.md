# Design record

## Prior art and scope

The comparison concerns the default workflows in these public projects. It makes no claim that extensions could never implement the same features.

| Reference | Starting point | Decision for a personal archive |
| --- | --- | --- |
| [Mem0](https://github.com/mem0ai/mem0) | Reusable agent memory | Keep a verbatim source even when a shorter representation is easier to retrieve. |
| [Graphiti](https://github.com/getzep/graphiti) | Temporal knowledge graphs | Use dated, directed links with explicit confirmation. A personal collection can start without a graph service. |
| [Logseq](https://github.com/logseq/logseq) | Linked knowledge and notes | A backlink alone leaves the nature and authority of a revision ambiguous. Store the relation and evidence. |
| [jrnl](https://github.com/jrnl-org/jrnl) | Low-friction command-line journaling | Keep stdin capture and add separate editorial and analytical fields. |
| [Screenpipe](https://github.com/screenpipe/screenpipe) | Automatic activity capture and recall | Restrict ingestion to supplied excerpts and declared host events. Continuous capture exceeds the intended scope. |
| [Timelinize](https://github.com/timelinize/timelinize) | Local personal timelines | Add a separate view of intellectual change, including hypotheses, disputes and gaps. |

The central design constraint is the ability to answer both “what did I say then?” and “what would I endorse now?” without confusing them. A single current profile loses the first answer. A chronological dump makes the second difficult. Each excerpt has an immutable source, a structured projection with a shared ID and append-only history, and any number of disposable editions. Original, editorial and analytical fields share the source envelope but have distinct roles. Only the original is hashed. Explicit erasure is the exception to retention.

## Implementation choices

- [Agent Skills format](https://agentskills.io/specification) and [Codex guidance](https://developers.openai.com/codex/skills/) inform the small entry point, optional references and script. CLI and MCP share strict Pydantic schemas and permission checks.
- The [MCP base protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic), [discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover), [tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) and [legacy lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) inform the dual stdio adapter. One local sequential process avoids network authentication and server deployment. No resources, prompts or HTTP support.
- SQLite combines transactions, foreign keys, schema migrations and [FTS5 trigram](https://www.sqlite.org/fts5.html#the_trigram_tokenizer). Short terms use substring scanning. Exact fields constrain candidates. Ranking boosts literal current-text matches, tags and confirmed evidence. It penalizes uncertainty, conflict and superseded claims. Newer event and capture times break ties. Search materializes matching records before paging. Large archives will need benchmarking and indexed projections.
- No embedding model is required. Future local semantic retrieval would need a permission-filtered index and deletion tests. [SQLite secure deletion limits](https://www.sqlite.org/pragma.html#pragma_secure_delete) motivated explicit FTS rebuilding and a narrow erasure claim.
