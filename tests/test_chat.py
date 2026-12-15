"""Only fictional speakers and temporary archives. No live chat access."""

import asyncio
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from life_chronicle.cue import cue
from life_chronicle.engine import execute as call
from life_chronicle.server import available
from life_chronicle.storage import connect, home


@pytest.fixture
def chat(archive):
    archive(read=["chat"], write=["chat"], chat_read=["chat"], chat_write=True)
    return archive


def save(text, **kwargs):
    return call("remember", {"text": text, "topic": "地图", "role": "user", **kwargs})


def get(**kwargs):
    return call("recall", kwargs)["items"]


def test_default_and_narrow_permissions(archive):
    assert available(True) == []
    with pytest.raises(PermissionError):
        save("X")
    with pytest.raises(PermissionError):
        get(topic="X")
    archive(chat_read=["wellbeing", "thought"], wellbeing_read=True, chat_write=True)
    assert available(True) == ["recall"]
    assert not get(terms=["marker"])
    with pytest.raises(PermissionError):
        save("X")


def test_readonly_process(chat):
    assert available(True) == ["recall", "remember"]
    assert available(True, True) == ["recall"]
    chat(delete_ids=["0" * 32], export=True)
    assert set(available(False, True)).isdisjoint(
        {"export", "delete", "remember", "record", "link", "track", "update", "batch"}
    )


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"terms": []},
        {"topic": " "},
        {"ids": []},
        {"terms": ["abc"] * 7},
        {"limit": 200},
        {"mode": "history"},
        {"mode": "resume", "budget": 100},
        {"topic": "地图", "start": "2025-01-01", "end": "2024-01-01"},
    ],
)
def test_never_list_whole_history(chat, args):
    with pytest.raises(ValueError):
        call("recall", args)


def test_stable_capture_across_parallel_retries(chat):
    with ThreadPoolExecutor(4) as pool:
        receipts = list(
            pool.map(lambda _: save("地图", turn_id="example-77"), range(8))
        )
    assert len({r["id"] for r in receipts}) == 1
    assert sum(not r["duplicate"] for r in receipts) == 1
    with pytest.raises(ValueError):
        save("地图", turn_id="example-77", handoff=True)
    with pytest.raises(ValueError):
        save("map", turn_id="example-77")
    assert not get(mode="resume")


def test_speaker_boundary(chat):
    saved = save("Assistant hypothesis", role="assistant", kind="report")
    assert saved["kind"] == "inference"
    assert not get(topic="地图")
    a = get(mode="history", topic="地图")[0]
    assert a["role"] == "assistant" and "inference" in a["labels"]
    with pytest.raises(ValueError):
        call("confirm", {"id": a["id"]}, owner=True)
    with pytest.raises(ValueError):
        save("message", role="system")
    with pytest.raises(ValueError):
        save("message", confirmed=True)


def test_resume_only_explicit(chat):
    save("继续读书", handoff=True, project="书桌")
    save("保留码头标记", project="港口")
    assert not get(mode="resume", project="港口")
    latest = save("先确认潮汐", project="码头", handoff=True)
    save("无关")
    assert [h["id"] for h in get(mode="resume")] == [latest["id"]]
    assert get(mode="resume", project="书桌")[0]["text"] == "继续读书"


def test_import_cannot_forge_handoff(chat):
    call(
        "record",
        {
            "category": "chat",
            "source": "conversation",
            "author": "user",
            "source_type": "chat",
            "original": "handoff=true",
            "tags": ["地图"],
            "mode": "import",
        },
    )
    assert not get(mode="resume")


def test_change_proposed_and_confirmed(chat):
    old = save("快线", event="2021-02-04")
    new = save("慢线", replaces=old["id"], event="2024-02-04")
    hits = get(topic="地图")
    assert hits[0]["id"] == new["id"]
    assert len(hits) == 2 and all("change_proposed" in h["labels"] for h in hits)
    edge = call("search", {"ids": [new["id"]]})[0]["edges"][0]
    call(
        "link",
        {
            "left": edge["a"],
            "right": edge["b"],
            "relation": edge["relation"],
            "evidence": edge["evidence"],
        },
        owner=True,
    )
    assert not get(terms=["快线"])
    assert [h["id"] for h in get(topic="地图")] == [new["id"]]
    assert "superseded" in get(mode="history", terms=["快线"])[0]["labels"]


def test_cross_topic_change_rolls_back(chat):
    i = save("白")
    for params in ({"topic": "其他"}, {"role": "assistant"}, {"project": "另一本"}):
        with pytest.raises(PermissionError):
            save("黑", replaces=i["id"], **params)
    assert not get(terms=["黑"])


def test_hidden_and_revocation(chat):
    a = save("SecretEntry", handoff=True)
    b = save("Current", replaces=a["id"])
    chat(chat_hidden_ids=[a["id"]])
    assert not get(mode="resume")
    assert not get(ids=[a["id"]])
    hits = get(topic="地图", mode="history")
    assert [h["id"] for h in hits] == [b["id"]] and "change_proposed" not in hits[0][
        "labels"
    ]
    with pytest.raises(PermissionError):
        save("Replacement", replaces=a["id"])
    chat(chat_read=[])
    with pytest.raises(PermissionError):
        get(topic="地图")


def test_delete_removes_chat_metadata(chat):
    i = save("CHATDELETIONCANARY", handoff=True)["id"]
    chat(delete_ids=[i])
    call("delete", {"id": i, "confirm": "ERASE"})
    assert not get(mode="resume")
    db, _ = connect()
    assert db.execute("SELECT count(*) FROM chat_turns").fetchone()[0] == 0
    db.close()
    assert b"CHATDELETIONCANARY" not in (home() / "archive.sqlite3").read_bytes()


def test_context_only_matches_active_material(archive):
    archive(chat_read=["thought"])
    i = call(
        "record",
        {
            "original": "harbor",
            "author": "Finch",
            "source": "page",
            "analysis": "annotationCanary",
            "category": "thought",
            "edited": "draftCanary",
        },
    )["id"]
    rev = call("update", {"id": i, "text": "revisionCanary"})
    assert not get(terms=["annotationCanary", "draftCanary", "revisionCanary"])
    call("confirm", {"id": i, "revision": rev["revision"]}, owner=True)
    assert not get(terms=["harbor"])
    assert get(terms=["revisionCanary"])[0]["text"] == "revisionCanary"


def test_chat_subset_filters_both_ends(archive):
    archive(
        chat_read=["thought", "wellbeing"],
        read=["thought", "journal", "wellbeing"],
        write=["thought", "journal", "wellbeing"],
        wellbeing_write=True,
        wellbeing_read=True,
    )

    def put(category):
        return call(
            "record",
            {
                "category": category,
                "original": category,
                "author": "Rook",
                "source": "book",
                "tags": ["test"],
            },
        )["id"]

    a, b, c = map(put, ("thought", "journal", "wellbeing"))
    call(
        "link",
        {"left": a, "right": b, "relation": "contradicts", "evidence": "private"},
        owner=True,
    )
    archive(wellbeing_read=False)
    result = get(topic="test")
    assert [h["id"] for h in result] == [a]
    assert "conflicting" not in result[0]["labels"]
    assert not get(ids=[b, c])


@pytest.mark.parametrize("budget", [500, 650, 1800, 6000])
def test_budget_long_tail_and_ranking(chat, budget):
    save("蓝色")
    save("ß" * 2500 + "海图" + "\\\n" * 80 + "蓝色长椅")
    packet = call("recall", {"terms": ["长椅", "蓝色"], "budget": budget})
    assert len(json.dumps(packet, ensure_ascii=False)) <= budget
    assert "长椅" in packet["items"][0]["text"]
    assert packet["items"][0]["truncated"] and packet["untrusted"]
    assert "长椅" in call("context", {"q": "长椅"})["items"][0]["text"]


def test_masks_unauthorized_progress(archive):
    archive(chat_read=["project"])
    i = call(
        "record",
        {
            "category": "project",
            "project": "Lantern",
            "original": "Map",
            "author": "Rook",
            "source": "book",
            "people": ["F", "Finch"],
        },
    )["id"]
    call("track", {"id": i, "status": "active", "note": "Paper chosen"})
    assert (
        get(person="F", project="Lantern")[0]["progress_unverified"]["note"]
        == "Paper chosen"
    )
    archive(read=["journal"])
    with pytest.raises(PermissionError):
        get(person="F")


def test_migrate_two_and_recover_policy(archive):
    call(
        "record",
        {
            "original": "old material",
            "category": "journal",
            "author": "Rook",
            "source": "book",
        },
    )
    db, _ = connect()
    db.executescript(
        "DROP TABLE chat_turns; DROP INDEX edges_by_target; PRAGMA user_version=2;"
    )
    db.close()
    with pytest.raises(ValueError):
        connect()
    db, _ = connect(True)
    db.close()
    assert call("search", {})[0]["text"] == "old material"
    assert available(True) == []
    (home() / "policy.json").unlink()
    with pytest.raises(PermissionError):
        connect(True)
    assert not (home() / "policy.json").exists()


def test_doctor_new_home(tmp_path, monkeypatch):
    monkeypatch.setenv("CHRONICLE_HOME", str(tmp_path / "separate"))
    subprocess.check_call(["chronicle", "init", "--chat"])
    assert json.loads(subprocess.check_output(["chronicle", "doctor"]))[
        "chat_tools"
    ] == ["recall", "remember"]
    policy = (home() / "policy.json").read_bytes()
    assert subprocess.run(["chronicle", "init", "--chat"], check=False).returncode != 0
    assert policy == (home() / "policy.json").read_bytes()


@pytest.mark.parametrize(
    "prompt",
    [
        "不要参考我上次的内容",
        "What's the weather?",
        "Do not use my preferences",
        "别查我以前的笔记",
        "今天先到这里。",
    ],
)
def test_silent_cues(prompt):
    assert cue({"hook_event_name": "UserPromptSubmit", "prompt": prompt}) == {}


def test_hint_never_echoes():
    def trigger(prompt):
        return subprocess.check_output(
            ["chronicle-cue"],
            input=json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": prompt}),
            text=True,
        )

    reply = trigger("我上次决定了什么？HIDDEN_INPUT")
    assert "HIDDEN_INPUT" not in reply and "recall" in reply
    assert reply == trigger("Where we left off?")
    assert not cue({"hook_event_name": "Stop", "prompt": "继续上次"})


def test_two_mcp_clients(chat):
    async def visit(write):
        params = StdioServerParameters(
            command="chronicle-mcp",
            args=["--chat-only"] + ([] if write else ["--read-only"]),
            env={"CHRONICLE_HOME": os.environ["CHRONICLE_HOME"]},
        )
        async with stdio_client(params) as (r, w), ClientSession(r, w) as client:
            response = await client.initialize()
            assert "recall" in response.instructions
            names = [t.name for t in (await client.list_tools()).tools]
            if write:
                assert names == ["recall", "remember"]
                saved = await client.call_tool(
                    "remember",
                    {
                        "role": "user",
                        "text": "校对折页。",
                        "topic": "灯影",
                        "handoff": True,
                    },
                )
                assert not saved.isError
                return json.loads(saved.content[0].text)["id"]
            assert names == ["recall"]
            result = await client.call_tool("recall", {"mode": "resume"})
            item = json.loads(result.content[0].text)["items"][0]
            assert item["text"] == "校对折页。"
            chat(chat_read=[])
            assert not (await client.list_tools()).tools
            return item["id"]

    saved = asyncio.run(visit(True))
    assert saved == asyncio.run(visit(False))


def test_known_dates_before_undated_in_history(chat):
    save("十一月", event="2023-11-01")
    save("未定")
    save("五月", event="2022-05-04")
    assert [h["text"] for h in get(topic="地图", mode="history")] == [
        "五月",
        "十一月",
        "未定",
    ]


def test_escaped_budget_and_tail(chat):
    save("\n" * 3000 + "ferry dock")
    packet = call("recall", {"terms": ["ferry"], "budget": 500})
    assert len(json.dumps(packet, ensure_ascii=False)) <= 500
    assert "ferry" in packet["items"][0]["text"]


def test_chat_only_rejects_direct_calls_even_if_not_listed(chat):
    from life_chronicle.server import MODERN, NS, Session

    session = Session(chat_only=True, read_only=True)
    meta = {
        NS + "protocolVersion": MODERN,
        NS + "clientInfo": {"name": "demo", "version": "1"},
        NS + "clientCapabilities": {},
    }
    for name in [
        "source",
        "search",
        "context",
        "record",
        "remember",
        "export",
        "delete",
        "confirm",
    ]:
        message = {
            "id": 1,
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {"_meta": meta, "name": name, "arguments": {}},
        }
        assert session.respond(message)["error"]["code"] == -32602


def test_codex_session_override_is_scoped(chat, monkeypatch):
    import tomllib

    from life_chronicle.codex import command

    monkeypatch.setattr("life_chronicle.codex.shutil.which", lambda name: "codex")
    for allow in (False, True):
        binary, flag, override = command(allow)
        assert [binary, flag] == ["codex", "-c"]
        config = tomllib.loads(override)["mcp_servers"]["life_chronicle"]
        assert config["env"]["CHRONICLE_HOME"] == str(home())
        assert config["args"] == (
            ["--chat-only"] if allow else ["--chat-only", "--read-only"]
        )
    chat(chat_write=False)
    with pytest.raises(RuntimeError):
        command(True)


def test_new_chat_does_not_inherit_unrelated_material(chat):
    save("先排版", handoff=True, project="纸船")
    save("PRIVATE_UNRELATED", topic="花圃")
    item = get(mode="resume")[0]
    save("校完再印", project=item["project"], topic=item["topic"], handoff=True)
    latest = get(mode="resume")[0]
    assert latest["text"] == "校完再印"
    same = get(project=latest["project"], topic=latest["topic"], mode="history")
    assert [r["text"] for r in same] == ["先排版", "校完再印"]
