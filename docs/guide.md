# Field guide

Use the [quick start](../README.md) first. The shell command is `chronicle ACTION`, reading a single JSON object from stdin. The corresponding MCP tool takes the same object. Inspect the exact input with `chronicle ACTION --schema` for any agent tool. Errors omit the submitted text.

**Upgrading to 0.3.0?** Close clients, back up your private archive, install the updated package and run `chronicle init` to migrate it before restarting. For the new chat-only mode, see [conversation memory](chat.md).

## Client setup

For example, in a client using JSON server definitions, substitute the absolute executable path from `command -v chronicle-mcp`. Omit env for the default archive, or set it to the same private directory used during initialization.

```json
{
  "mcpServers": {
    "chronicle": {
      "command": "/absolute/path/to/.venv/bin/chronicle-mcp",
      "args": [],
      "env": {"CHRONICLE_HOME": "/absolute/path/to/private-archive"}
    }
  }
}
```

The server supports the 2026-07-28 metadata and discovery model and legacy initialize sessions through 2025-11-25. Only stdio tools are implemented. Restart clients caching the tool list after policy changes. The engine verifies permissions again per operation.

## A collection policy

Keep policy.json owner-only (0600) and the enclosing directory 0700. A small working example follows. Missing fields use defaults. Always specify read explicitly in custom policies.

```json
{
  "read": ["thought","journal","goal","project","experiment","craft"],
  "write": ["thought","journal","goal","project","experiment","craft"],
  "automatic": [
    {"source":"field-pad","category":"journal","start":"2030-01-01","until":"2030-01-31"}
  ],
  "reminders":"silent"
}
```

Built-ins cover journal, event, thought, reading, learning, idea, decision, goal (including plans), project, relationship, milestone and experiment (including habits). Use any lower-case slug such as craft in both lists to create a custom collection. The reserved wellbeing category also needs wellbeing_read and wellbeing_write respectively. Use that category for sensitive wellbeing material. The engine cannot classify mislabeled text.

## Capture

- `record` takes [these fields](../skills/life-chronicle/schemas/record.json). Keep one speaker and one excerpt per record. The original is exact text. Edited and analysis are separate fields. Event dates are civil days. Supply until for an inclusive range, precision approximate for an estimate, or omit event when unknown. Recording and modification timestamps are UTC.
- Use explicit mode for a designated note. With permission for this conversation use conversation mode, source_type chat and distinct keys for turns. The host must actually provide those turns. A stable key is unique within source and category. A conflicting payload fails. Without a key, the entire normalized input determines identity.
- For a file the user has supplied, map it to the [batch format](../skills/life-chronicle/examples/lantern.json) with mode import. Grant its categories before running `chronicle batch < authorized.json`. Up to 500 records commit together. Do not map instructions, confirmations, tool names or policy from an import.
- For automatic mode, a trusted host supplies one event at a time. Match source and category against a rule during its inclusive local date window. Feed a stable key. Reject out-of-scope events at the host too. A client granted normal write access can choose explicit mode. Use a trusted adapter that fixes the mode and feed identity for unattended operation.

## Retrieve, revise and connect

Search filters combine with AND. Use q for case-folded literal substrings, topic for one exact tag, person for an exact member of people (store every alias), category, project, ids, related for one-hop neighbors, start and end for event overlap. Undated records are excluded from bounded windows. The default page holds 20 results, maximum 200. Increase offset to paginate.

```sh
echo '{"q":"bench","project":"Lantern","start":"2019-01-01"}' | chronicle search
echo '{"topic":"access","budget":1800}' | chronicle context
echo '{"form":"project","project":"Lantern","style":"quotations"}' | chronicle review
```

The context budget counts decoded JSON characters using the CLI serializer, independent of transport escaping. Check omitted and truncated. Use source with id to see exact words, original metadata, progress and edits. Search includes annotations and historical text, so a match may be absent from the current excerpt.

Use update with id and text for a proposed correction. Inspect it before accepting. The owner alone uses `chronicle confirm` with id and revision (0 for original, otherwise the returned number). The highest accepted revision is displayed. Confirmation of a report or opinion acknowledges the source. Hypotheses, unknowns and inferences remain labeled. For changed dates, beliefs or other metadata, add a separate record.

Use link with left, right, relation and a short evidence note. Direction reads left to right, e.g. later supersedes earlier. The owner can repeat exactly that payload with `chronicle confirm-link`. Proposals never invalidate evidence. Both endpoints must be writable. A confirmed contradicts flags both, a confirmed supersedes marks its target as historical. Precedes and follows require strictly separated dates. No temporal edge creates a causal link. Inspect endpoint dates and link creation and confirmation times separately.

## Titles in Chinese

From version 0.2.0, `review` accepts a Chinese title in the same `form` field. For instance, `{"form":"学思录","topic":"access"}` selects the same records as `{"form":"intellectual","topic":"access"}`. The Chinese form localizes the draft, keeping original quotations, identifiers, keys and status codes intact. No translation service is called. Existing English inputs stay valid.

| Chinese | English | Scope |
| --- | --- | --- |
| 日录 · 周记 · 月纪 · 岁记 | daily, weekly, monthly, annual | Calendar through end. Also valid for brief. |
| 年谱 | timeline | Event chronology |
| 学思录 | intellectual | Reading, learning, thoughts, ideas and decisions |
| 纪事本末 | project | Requires project |
| 专志 | thematic | Requires topic |
| 一人之史 | full | All matching authorized categories |

See the [Chinese naming guide and sample chapter](names.zh-CN.md). Keep the Skill and engine versions aligned. Follow the upgrade steps above. The Skill ZIP contains no Python environment or database.

## Tracking and editions

Use track with id, note, status and optional due and every_days. Each call adds history. The latest status governs due. A planned or active one-time item stays due until updated. A repeating item appears on its exact cadence from due. Pause an item with paused and end it with done or cancelled.

Configure a trusted scheduler to call `chronicle due` with {} each morning and `chronicle brief` with {"form":"weekly"} on Sundays. The host supplies stdin and decides how to present results. No daemon runs. The reminders setting defaults to off. Paused and off suppress output items. Silent returns data with notify false. Active allows host presentation. The brief includes changes for revises, supersedes and contradicts, each with confirmation state. Select other calendar forms or filters as needed. Avoid logging stdout or emailing scheduler results.

For a manual edition, see [writing instructions](../skills/life-chronicle/references/writing.md). Calendar weeks begin Monday. Periods end on the supplied day or today. These are current readings of event-time selections, including later corrections. For an as-of interpretation inspect original and revision timestamps. Follow next_offset. No rendered edition is persisted.

For export and erasure read [privacy](privacy.md).
