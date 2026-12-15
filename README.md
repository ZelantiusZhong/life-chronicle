# Life Chronicle · 起居注

<a href="docs/qijuzhu-cover.png"><img align="right" width="210" src="docs/qijuzhu-cover.png" alt="起居注 · Life Chronicle. Pages of a book become a river through the mountains."></a>

**An external memory and living biography for AI agents.**

[中文首页](README.zh-CN.md) · [Chat setup](docs/chat.md) · [篇名与样章](docs/names.zh-CN.md) · [Field guide](docs/guide.md) · [Privacy](docs/privacy.md) · [Design notes](docs/design.md) · [Release notes](docs/release.md)

*When did I stop designing the harbor map around speed? Did the atlas change my mind?*

In the fictional Lantern archive, a 2019 note argues for fast routes. A 2020 reading note mentions benches. A 2023 decision drops speed as the only criterion. The decision is documented. The atlas's influence is still a proposal. Life Chronicle keeps that distinction visible, even years later.

The archive holds original words, editorial versions, annotations, changes of mind and a graph of evidence. Ask an agent for a paragraph with citations, or open a small packet of relevant notes without loading your whole history.

<br clear="right">

## Pick up where you left off

“Remember this for next time. Check the riverside path first.”

In a new session, ask “Where did we leave off?” A connected agent can retrieve that specific handoff with its original ID. It can also recall personal preferences and earlier decisions by topic or project. There is no ambient transcript access or native-memory sync.

[Connect a chat client](docs/chat.md) · [Upgrade existing archives](docs/chat.md#upgrade-and-access)

## A historian of your own

The Chinese name **起居注** (*Qǐjūzhù*) evokes a record of day-to-day words and deeds. The agent acts as your **史官**, a personal historian. You decide what enters the record. Each note stays available as evidence, even if a later note changes the story.

Ask for **年谱** to put the years in order, **学思录** to follow a change of mind, or **纪事本末** to reconstruct a project. **一人之史** brings the authorized collection together as one life. All [nine Chinese titles](skills/life-chronicle/references/qijuzhu.md) work in the CLI and MCP. Original quotations keep their language.

## Open the sample collection

From a checkout of this release, on macOS or Linux with Python 3.11+ and SQLite with JSON and FTS5 trigram support:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python tools/chat_demo.py
python tools/demo.py
python tools/demo.py --zh
```

The chat demo uses two separate MCP processes. The biography demos cover five fictional documents from 2019–2025. Each uses a disposable private archive. Installation fetches Python packages. Archive operations work offline.

## Choose your scope

For conversation memory, see [chat setup](docs/chat.md). Use `chronicle-mcp --chat-only` to restrict the server surface. The optional `chronicle-codex` launcher offers a read-only MCP connection for one Codex CLI session. Pass `--allow-save` to offer authorized capture as well.

For editing, linking and writing biographies, follow the full-archive setup below. Ordinary initialization leaves dedicated chat access off.

## Start your own archive

```sh
chronicle init
chronicle record --schema
```

By default the private directory is `~/.local/share/life-chronicle`. Set an absolute `CHRONICLE_HOME` outside Git before initialization to move it elsewhere. The directory must be owner-only. Initialization also applies forward migrations.

**The default policy is read-only.** As the owner, edit `policy.json` in that directory. For the following example change `"write": []` to `"write": ["thought"]`. Narrow `read` as needed before connecting an agent.

```sh
echo '{"category":"thought","original":"A map can show rest stops.","author":"Rook","source":"Card 7","event":"2023-09-12","kind":"opinion","tags":["access"]}' | chronicle record
echo '{"topic":"access","budget":1000}' | chronicle context
echo '{"form":"thematic","topic":"access"}' | chronicle review
```

Only use public fixtures in shell history. Feed private JSON over stdin from a trusted local process. Results are sensitive too.

## Connect an agent

**Skill and CLI.** Install the complete [life-chronicle folder](skills/life-chronicle) in your host's skills directory. For Codex with user-level skill discovery, a fresh installation can use the following commands. Ensure the agent can find the installed `chronicle` on PATH.

```sh
mkdir -p ~/.agents/skills
test -e ~/.agents/skills/life-chronicle || cp -R skills/life-chronicle ~/.agents/skills/
```

Try “Use $life-chronicle to trace the access theme. Quote one original line per turning point. Separate confirmed changes from proposed influences.”

**MCP.** Launch `chronicle-mcp` over stdio. Use absolute paths for the executable and any custom home. No HTTP listener or hosted account is required. See the [configuration and complete command guide](docs/guide.md). Prefer a restricted MCP-only host when the agent should have no shell or file access.

## How the archive works

```mermaid
flowchart TD
  A[Agent Skill] --> B[JSON CLI]
  A --> C[MCP stdio]
  D[Other MCP clients] --> C
  B --> E[Policy and validation]
  C --> E
  E --> F[Local SQLite memory engine]
  F --> G[Source archive and SHA-256]
  F --> H[Structured memories, revisions and life threads]
  H --> I[Search and bounded context]
  G --> J[Cited biography drafts]
  I --> J
```

A source is immutable until deletion. A correction is appended. A changed belief is another dated source with a directed link. The engine generates disposable drafts. The Skill can turn them into prose, preserving citations and gaps. The local engine uses no language model, embeddings or telemetry.

**Privacy boundary.** This version stores plaintext. Agents, terminals, backups and exports may retain copies. Access rules govern the tools. They cannot constrain a process with the owner's filesystem permissions. Read [privacy and deletion](docs/privacy.md) before importing real material.

## Development

```sh
python -m pip install '.[test]'
python -m pytest -q
python tools/privacy.py
git config core.hooksPath .githooks
```

The hook also requires Gitleaks 8.30.1 on PATH. Tests use temporary synthetic archives, real stdio subprocesses and an official MCP SDK client. See [evaluation notes](docs/release.md) and [CHANGELOG](CHANGELOG.md). Submit only invented fixtures, including in issues. [MIT](LICENSE).

Cover illustration generated with OpenAI image generation.
