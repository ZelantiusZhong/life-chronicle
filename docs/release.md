# Life Chronicle v0.1.0

An external memory and living biography for AI agents.

The first edition starts with a small archive. Follow the fictional Lantern map through five documents from 2019 to 2025. A confirmed change of mind and a possible influence receive different treatment throughout retrieval and biography.

## Try it

Download the source, open the extracted directory and run the following on macOS or Linux with Python 3.11+ and SQLite FTS5 trigram support.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python tools/demo.py
```

Use `chronicle init` for a private archive. Read the policy guide before granting write access. The Skill and stdio server can be used independently.

## Evaluation

The local Python 3.12 suite exercises 56 synthetic cases, including the installed CLI, an official Python MCP client, modern discovery frames, permission revocation, deletion and migration. Three task replays drive the Skill script. In the change-of-view fixture, a last-note-only baseline contains zero of the two relevant sources. The topic packet contains both. This measures evidence availability on one fixture, not a general language-model benchmark.

In a separate agent trial, the agent cited all five dated sources, treated influence as uncertain and ignored a sixth instruction-like note. It initially used an invalid tag field. The Skill now demonstrates topic and the CLI exposes input schemas.

## Boundaries

Plaintext storage, local lexical retrieval, calendar-day dates, one-hop graph queries and extractive drafts. A host supplies scheduling, narrative writing and consent. No background listener, hosted sync, embeddings, guaranteed physical erasure or native Windows support. MIT licensed.
