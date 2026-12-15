import json
import sqlite3
from datetime import date

import pytest

from life_chronicle.engine import execute as run
from life_chronicle.storage import MIGRATIONS, connect, home
from tools.demo import seed

NOTE = {
    "category": "thought",
    "original": "桥旁的蓝椅子",
    "author": "Wren",
    "source": "pad",
    "event": "2020-01-02",
}


def add(**kw):
    return run("record", NOTE | kw)["id"]


def test_idempotent_key():
    assert add() == add()
    add(key="page")
    with pytest.raises(ValueError):
        add(key="page", original="different")
    assert len(run("search", {})) == 2


def test_batch_atomic():
    with pytest.raises(PermissionError):
        run(
            "batch",
            {
                "items": [
                    dict(NOTE, mode="import"),
                    dict(NOTE, mode="import", category="wellbeing"),
                ]
            },
        )
    assert not run("search", {})


@pytest.mark.parametrize(
    "bad",
    [
        {"event": "2021-02-29"},
        {"until": "2019-12-01"},
        {"precision": "range"},
        {"event": "20200101"},
    ],
)
def test_invalid_dates(bad):
    with pytest.raises(ValueError):
        add(**bad)


def test_interval_and_order():
    a = add(until="2020-02-01")
    b = add(event="2020-01-15")
    assert len(run("search", {"start": "2020-01-14", "end": "2020-01-16"})) == 2
    with pytest.raises(ValueError):
        run("link", {"left": a, "right": b, "relation": "precedes", "evidence": "time"})
    with pytest.raises(ValueError):
        run("review", {"start": "2023-03-03", "end": "2020-01-01"})


@pytest.mark.parametrize(
    "kw,label",
    [
        ({"source_type": "agent", "kind": "report"}, "inference"),
        ({"kind": "hypothesis"}, "hypothesis"),
        ({"kind": "unknown"}, "unknown"),
    ],
)
def test_inference(kw, label):
    i = add(**kw)
    assert label in run("search", {})[0]["labels"]
    with pytest.raises(ValueError):
        run("confirm", {"id": i}, owner=True)
    with pytest.raises(PermissionError):
        run("confirm", {"id": i})


def test_thread():
    a, b, c, d, e = seed()
    hits = run("search", {"topic": "access"})
    assert hits[-1]["id"] == a and "superseded" in hits[-1]["labels"]
    assert run("search", {"related": b})[0]["id"] == c
    assert run("search", {"person": "F", "project": "Lantern"})[0]["id"] == e
    assert [h["id"] for h in run("search", {"category": "decision", "q": "SPEED"})] == [
        d
    ]
    draft = run("review", {"form": "thematic", "topic": "access"})
    assert draft["sources"] == [a, b, c, d, e]
    assert "Gap" in draft["draft"] and "(proposed) inspired_by" in draft["draft"]


def test_disagreement():
    a = add()
    b = add(original="red")
    args = {"left": b, "right": a, "relation": "contradicts", "evidence": "colour"}
    run("link", args)
    assert "conflicting" not in run("search", {})[0]["labels"]
    run("link", args, owner=True)
    assert all("conflicting" in r["labels"] for r in run("search", {}))


def test_literal():
    a = add(tags=["港口"], people=["羽", "Wren"])
    for q in ("蓝椅", "蓝椅子", "羽", "港口"):
        assert run("search", {"q": q})[0]["id"] == a
    assert not run("search", {"q": '" OR 1=1 --'})


def test_custom(archive):
    archive(read=["craft"], write=["craft"])
    assert add(category="craft", event=None)
    assert run("search", {})[0]["precision"] == "unknown"


def test_revision():
    a = add()
    run("update", {"id": a, "text": "green"})
    assert run("search", {})[0]["text"] == NOTE["original"]
    run("confirm", {"id": a, "revision": 1}, owner=True)
    assert run("search", {})[0]["text"] == "green"
    assert run("source", {"id": a})["material"]["original"] == NOTE["original"]


def test_scoped_deletion(archive):
    secret = "CERULEAN_CANARY_X"
    a = add(original=secret)
    b = add()
    run("update", {"id": a, "text": secret + "Z"})
    run("track", {"id": a, "note": secret, "status": "active"})
    run("link", {"left": a, "right": b, "relation": "related_to", "evidence": secret})
    with pytest.raises(PermissionError):
        run("delete", {"id": a, "confirm": "ERASE"})
    archive(delete_ids=[a], read=["thought"], export=True)
    run("delete", {"id": a, "confirm": "ERASE"})
    assert not run("search", {"q": secret})
    assert not run("search", {})[0]["edges"]
    for action in ("review", "context", "export"):
        assert secret not in json.dumps(run(action, {}))
    assert secret.encode() not in (home() / "archive.sqlite3").read_bytes()


def test_revocation(archive):
    a = add()
    b = add(category="journal", original="PRIVATE_CANARY")
    run(
        "link",
        {
            "left": a,
            "right": b,
            "relation": "contradicts",
            "evidence": "PRIVATE_CANARY",
        },
        owner=True,
    )
    archive(read=["thought"], export=True, delete_ids=[a])
    for name in ["search", "context", "export", "review"]:
        result = json.dumps(run(name, {}))
        assert (
            b not in result
            and "PRIVATE_CANARY" not in result
            and "conflicting" not in result
        )
    with pytest.raises(PermissionError):
        run("source", {"id": b})
    run("delete", {"id": a, "confirm": "ERASE"})
    archive(read=["journal"])
    assert run("search", {"q": "PRIVATE_CANARY"})[0]["id"] == b


def test_policy(archive):
    archive(write=[])
    with pytest.raises(PermissionError):
        add()
    with pytest.raises(PermissionError):
        run("export", {})
    archive(read=["wellbeing"], write=["wellbeing"])
    with pytest.raises(PermissionError):
        add(category="wellbeing")
    archive(wellbeing_read=True, wellbeing_write=True)
    add(category="wellbeing")
    archive(wellbeing_read=False)
    assert run("search", {}) == []


def test_auto(archive):
    with pytest.raises(PermissionError):
        add(mode="automatic")
    today = date.today().isoformat()
    archive(
        automatic=[
            {"category": "thought", "source": "pad", "start": today, "until": today}
        ]
    )
    add(mode="automatic")
    with pytest.raises(PermissionError):
        add(mode="automatic", source="chat")


def test_reminders(archive):
    i = add(category="experiment")
    p = {
        "id": i,
        "note": "Day 4",
        "status": "active",
        "due": date.today().isoformat(),
        "every_days": 7,
    }
    run("track", p)
    assert not run("due", {})["items"]
    for mode in ("active", "paused", "silent"):
        archive(reminders=mode)
        result = run("due", {})
        assert result["notify"] == (mode == "active")
        assert bool(result["items"]) == (mode != "paused")
    run("track", dict(p, status="cancelled"))
    assert not run("due", {})["items"]


def test_integrity():
    i = add()
    db, _ = connect()
    db.execute("UPDATE archive SET digest='0'")
    db.commit()
    db.close()
    with pytest.raises(ValueError):
        run("source", {"id": i})


def test_migration(tmp_path, monkeypatch):
    i = add()
    path = home() / "archive.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("DROP TABLE chat_turns")
        db.execute("DROP TABLE edges")
        db.execute("DROP TABLE progress")
        db.execute("ALTER TABLE memory DROP COLUMN confirmed_at")
        db.execute("PRAGMA user_version=1")
    db.close()
    with pytest.raises(ValueError):
        run("search", {})
    db, _ = connect(True)
    assert db.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
    db.close()
    assert run("search", {})[0]["id"] == i


def test_repo_refusal(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    with pytest.raises(PermissionError):
        connect(True)


@pytest.mark.parametrize(
    "form",
    [
        "daily",
        "weekly",
        "monthly",
        "annual",
        "timeline",
        "intellectual",
        "project",
        "thematic",
        "full",
    ],
)
def test_forms(form):
    seed()
    r = run(
        "review",
        {"form": form, "topic": "access", "project": "Lantern", "end": "2023-09-12"},
    )
    assert r["sources"] and all(i in r["draft"] for i in r["sources"])
    if form in ("daily", "weekly", "monthly", "annual"):
        assert len(r["sources"]) == 1


def test_brief(archive):
    a, _b, _c, d, _e = seed()
    assert run("brief", {}) == {"mode": "off", "notify": False}
    archive(reminders="silent", export=True)
    r = run("brief", {"end": "2023-09-12"})
    assert r["changes"][0]["b"] == a and not r["notify"]
    archive(reminders="active")
    assert run("brief", {"end": "2023-09-12"})["notify"]
    out = run("export", {"ids": [d]})
    assert len(out["records"]) == 1 and not out["links"]
    assert run("context", {"limit": 1})["omitted"] == 4
