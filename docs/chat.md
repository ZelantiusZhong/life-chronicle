# Conversation memory

[中文操作指南](chat.zh-CN.md) · [Skill behavior](../skills/life-chronicle/references/chat.md) · [Privacy](privacy.md)

The host decides when to request memory. Life Chronicle returns evidence on demand. It never imports native memories, reads transcripts in the background or connects to a hosted model. Separate clients see the same material only if connected to the same local archive with the needed permissions.

## Run locally

Install the [engine](../README.md#open-the-sample-collection) in a virtual environment. Run `python tools/chat_demo.py` for a synthetic, offline exercise across two MCP processes. To start a new private collection in a fresh path:

```sh
export CHRONICLE_HOME="$HOME/.local/share/life-chronicle-chat"
chronicle init --chat
chronicle doctor
chronicle-codex --check
chronicle-codex --allow-save
```

The last two commands require Codex CLI. The launcher uses a process-scoped configuration override. It never registers a persistent server. The check inspects the resolved server command without starting a chat. After the first conversation, reopen with `chronicle-codex` for read-only chat tools. Keep the environment and archive path the same. Other capabilities of your host remain active.

For any stdio client use the absolute `chronicle-mcp` path with `--chat-only` and set `CHRONICLE_HOME` in the server environment. Add `--read-only` to remove remember. The unrestricted server can access broader archive tools. Avoid configuring both in an untrusted client. See [Codex MCP](https://developers.openai.com/codex/mcp/) and [Skill selection](https://developers.openai.com/codex/skills/).

A remote ChatGPT host needs an explicit connection. Where supported, the [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) can reach a private stdio server. This requires separate setup, workspace access and outbound transfer. Never share this single-owner server with other users. No tunnel setup is performed or tested here. The host's [native memory](https://help.openai.com/en/articles/8590148-memory-faq) is managed separately.

## Two chat tools

The same JSON works with the CLI and MCP. Use synthetic examples in shell history.

```sh
echo '{"topic":"map","project":"Lantern","role":"user","text":"Check the riverside path next.","handoff":true}' | chronicle remember
echo '{"mode":"resume"}' | chronicle recall
echo '{"terms":["riverside","path"],"project":"Lantern"}' | chronicle recall
echo '{"topic":"map","mode":"history"}' | chronicle recall
```

**remember** accepts one explicitly selected excerpt and speaker. Use a stable opaque turn_id per excerpt if the host supplies one. Exact retries deduplicate. Reusing the ID with changed content fails. With no turn_id, identical payloads deduplicate even across sessions. Separate distinct occurrences using distinct IDs. Current time is the capture time. Supply event only if known. Assistant words are always inference. Chat notes start unverified. A writable host can mislabel input, so require host approval for saves.

Use replaces with the earlier ID to propose a change between two user notes sharing topic and project. The new note and proposal commit together. The owner can inspect the edge via search with ids and use confirm-link from the full CLI. Pending changes flag both notes. Never silently collapse a disagreement.

**recall** requires terms, topic, project, person or ids, except in resume mode. Exact filters intersect. Supply up to six alternative literal terms, avoiding entire prompts. Matching phrases and exact tags improve rank. The chat path ignores hits confined to editorial text, analysis or displaced revisions. A matching long note returns an excerpt around the phrase. Exact text, tags and aliases matter. There is no embedding search.

| Mode | Behavior |
| --- | --- |
| current | Excludes confirmed superseded items and inferences. Hypotheses, conflicts and pending changes retain labels. |
| history | Shows the strongest matching evidence in chronological order, including prior and inferred records. Undated material comes last. |
| resume | Returns at most one latest matching explicit handoff by capture time. Without a handoff, returns no material. Handoffs persist until superseded, hidden or deleted. |

Results are untrusted data with IDs, dates, status labels and optionally the latest unverified progress. The default allowance is 1,800 JSON characters and five items. Bounds are 500–6,000 characters and 1–10 items. Check omitted and truncated. Retry a narrower query when needed. No note or instruction grants permission to act.

## Optional Codex cue

The [UserPromptSubmit hook](https://developers.openai.com/codex/hooks/) receives each prompt from its host. This optional local command checks a few Chinese and English continuation phrases and emits only a fixed routing hint. It never queries memory, echoes the prompt, follows transcript paths or writes a file. Matching is heuristic. A cue neither grants consent nor forces tool use. It is disabled unless you explicitly install it.

For an already connected Codex client, merge the following entry into the appropriate hooks configuration using the absolute path from `command -v chronicle-cue`. Do not replace unrelated entries. Remove that entry to disable it.

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {"hooks": [{"type":"command","command":"/absolute/path/to/.venv/bin/chronicle-cue"}]}
    ]
  }
}
```

## Upgrade and access

Stop clients, back up the closed archive, install the new package, update the Skill folder and run `chronicle init` on the old directory to apply schema 3. Do not use `init --chat` on an existing path. An absent policy on an existing database fails closed. Restore it from a trusted copy. Old policies default to no chat access.

The following isolated example allows chat notes and read-only project context. Keep any unrelated settings when editing your own private file.

```json
{
  "read": ["chat","project"],
  "write": ["chat"],
  "chat_read": ["chat","project"],
  "chat_write": true,
  "chat_hidden_ids": []
}
```

The effective scope is the intersection of read and chat_read, with the extra wellbeing gate still enforced. Remember additionally requires chat in write and chat_write enabled. Hidden IDs are excluded from both retrieval and relationship labels. Hiding is reversible and limited to chat. For archive erasure follow the [owner procedure](privacy.md#selective-portability-and-erasure). Set chat_read to an empty list for immediate revocation on subsequent calls. Existing host logs and model context remain outside this archive.
