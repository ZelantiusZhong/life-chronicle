import hashlib
import json
import uuid
from datetime import UTC, date, datetime

from . import models as m
from .chat import recall, remember
from .storage import connect
from .writing import compose, packet, window


def stamp():
    return datetime.now(UTC).isoformat()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def categories(p, access):
    allowed = set(getattr(p, access))
    if not getattr(p, "wellbeing_" + access):
        allowed.discard("wellbeing")
    return allowed


def chat_tools(policy):
    scope = set(policy.chat_read) & categories(policy, "read")
    if not scope:
        return []
    write = policy.chat_write and "chat" in scope & categories(policy, "write")
    return ["recall", "remember"] if write else ["recall"]


def execute(name, args, *, owner=False):
    schema = m.TOOLS.get(name)
    if owner and name == "confirm":
        schema = m.Confirm
    if not schema:
        raise PermissionError
    request = schema.model_validate(args)
    db, policy = connect()
    try:
        with db:
            db.execute(
                "BEGIN IMMEDIATE"
                if name in (*m.WRITE, "remember", "confirm", "delete")
                else "BEGIN"
            )
            if name in m.CHAT and name not in chat_tools(policy):
                raise PermissionError
            engine = Archive(db, policy, owner, chat=name in m.CHAT)
            if name == "export" and not policy.export:
                raise PermissionError
            if name in m.CHAT:
                operation = {"recall": recall, "remember": remember}[name]
                result = operation(engine, request)
            else:
                result = getattr(engine, name)(request)
        return result
    finally:
        db.close()


class Archive:
    def __init__(self, db, policy, owner=False, *, chat=False):
        self.db = db
        self.sql = db.execute
        self.policy = policy
        self.owner = owner
        self.read = categories(policy, "read")
        self.hidden = set()
        if chat:
            self.read.intersection_update(policy.chat_read)
            self.hidden = set(policy.chat_hidden_ids)
        self.write = categories(policy, "write") & self.read

    def row(self, id, write=False):
        row = self.sql(
            "SELECT * FROM archive JOIN memory USING(id) WHERE id=?", (id,)
        ).fetchone()
        if (
            id in self.hidden
            or not row
            or row["category"] not in (self.write if write else self.read)
        ):
            raise PermissionError
        return row

    def record(self, x):
        if x.category not in self.write:
            raise PermissionError
        if x.mode == "automatic":
            today = date.today().isoformat()
            if not any(
                r.category == x.category
                and r.source == x.source
                and r.start <= today <= r.until
                for r in self.policy.automatic
            ):
                raise PermissionError
        data = x.model_dump()
        payload = encode(data)
        # Scope external idempotency keys to a feed and a permission domain.
        key = digest(encode([x.category, x.source, x.key]) if x.key else payload)
        old = self.sql(
            "SELECT id,payload FROM archive WHERE dedupe=?", (key,)
        ).fetchone()
        if old:
            if old["payload"] != payload:
                raise ValueError("key reused with different content")
            return {"id": old["id"], "duplicate": True}
        id = uuid.uuid4().hex
        now = stamp()
        self.sql(
            "INSERT INTO archive VALUES(?,?,?,?,?,?)",
            (id, x.category, payload, digest(x.original), now, key),
        )
        self.sql(
            "INSERT INTO memory(id,event,last_day,updated) VALUES(?,?,?,?)",
            (id, x.event, x.until or x.event, now),
        )
        self.index(id)
        return {"id": id, "duplicate": False}

    def batch(self, x):
        if any(item.mode != "import" for item in x.items):
            raise ValueError("use import mode")
        return [self.record(item) for item in x.items]

    def index(self, id):
        data = json.loads(self.row(id)["payload"])
        parts = [data[k] or "" for k in ("original", "edited", "analysis", "project")]
        parts.extend(data["tags"] + data["people"])
        parts.extend(r[0] for r in self.sql("SELECT body FROM edits WHERE id=?", (id,)))
        self.sql("DELETE FROM words WHERE id=?", (id,))
        self.sql("INSERT INTO words VALUES(?,?)", (id, "\n".join(parts).casefold()))

    def source(self, x):
        row = self.row(x.id)
        data = json.loads(row["payload"])
        if digest(data["original"]) != row["digest"]:
            raise ValueError("integrity mismatch")
        turn = self.sql(
            "SELECT role,handoff FROM chat_turns WHERE id=?", (x.id,)
        ).fetchone()
        return {
            "id": x.id,
            "material": data,
            **({"chat": dict(turn)} if turn else {}),
            "sha256": row["digest"],
            "recorded": row["recorded"],
            "updated": row["updated"],
            "confirmed_at": row["confirmed_at"],
            "revisions": [
                dict(r)
                for r in self.sql(
                    "SELECT * FROM edits WHERE id=? ORDER BY revision", (x.id,)
                )
            ],
            "progress": [
                dict(json.loads(r["body"]), at=r["at"])
                for r in self.sql(
                    "SELECT * FROM progress WHERE id=? ORDER BY seq", (x.id,)
                )
            ],
        }

    def update(self, x):
        self.row(x.id, True)
        num = self.sql(
            "SELECT coalesce(max(revision),0)+1 FROM edits WHERE id=?", (x.id,)
        ).fetchone()[0]
        now = stamp()
        self.sql("INSERT INTO edits VALUES(?,?,?,?,0)", (x.id, num, x.text, now))
        self.sql("UPDATE memory SET updated=? WHERE id=?", (now, x.id))
        self.index(x.id)
        return {"id": x.id, "revision": num, "state": "proposed"}

    def confirm(self, x):
        row = self.row(x.id, True)
        now = stamp()
        if x.revision:
            if not self.sql(
                "UPDATE edits SET accepted=1 WHERE id=? AND revision=?",
                (x.id, x.revision),
            ).rowcount:
                raise ValueError
            self.sql("UPDATE memory SET updated=? WHERE id=?", (now, x.id))
        else:
            if json.loads(row["payload"])["kind"] in (
                "hypothesis",
                "inference",
                "unknown",
            ):
                raise ValueError
            self.sql(
                "UPDATE memory SET confirmed=1, confirmed_at=?,updated=? WHERE id=?",
                (now, now, x.id),
            )
        return {"id": x.id, "confirmed_revision": x.revision}

    def link(self, x):
        a, b = self.row(x.left, True), self.row(x.right, True)
        if x.left == x.right:
            raise ValueError
        if x.relation in ("precedes", "follows"):
            first, last = (a, b) if x.relation == "precedes" else (b, a)
            if (
                not first["last_day"]
                or not last["event"]
                or first["last_day"] >= last["event"]
            ):
                raise ValueError
        now = stamp()
        args = (x.left, x.right, x.relation, x.evidence)
        self.sql("INSERT OR IGNORE INTO edges VALUES(?,?,?,?,?,0,NULL)", (*args, now))
        if self.owner:
            self.sql(
                "UPDATE edges SET confirmed=1, confirmed_at=? WHERE a=? AND b=? AND relation=? AND evidence=?",
                (now, *args),
            )
        return dict(
            self.sql(
                "SELECT * FROM edges WHERE a=? AND b=? AND relation=? AND evidence=?",
                args,
            ).fetchone()
        )

    def edges(self, id):
        result = []
        for row in self.sql(
            """SELECT e.* FROM edges e JOIN archive x ON x.id=e.a JOIN archive y ON y.id=e.b WHERE (a=? OR b=?) AND x.category IN (SELECT value FROM json_each(?)) AND y.category IN (SELECT value FROM json_each(?))""",
            (id, id, encode(sorted(self.read)), encode(sorted(self.read))),
        ):
            if row["a"] not in self.hidden and row["b"] not in self.hidden:
                result.append(dict(row))
        return result

    def track(self, x):
        self.row(x.id, True)
        if x.every_days and not x.due:
            raise ValueError
        now = stamp()
        self.sql(
            "INSERT INTO progress(id,body,at) VALUES(?,?,?)",
            (x.id, x.model_dump_json(), now),
        )
        self.sql("UPDATE memory SET updated=? WHERE id=?", (now, x.id))
        return {"id": x.id, "at": now}

    def due(self, x):
        mode = self.policy.reminders
        items = []
        if mode in ("active", "silent"):
            for r in self.sql(
                """SELECT body FROM progress JOIN archive USING(id) WHERE category IN (SELECT value FROM json_each(?)) AND seq IN (SELECT max(seq) FROM progress GROUP BY id)""",
                (encode(sorted(self.read)),),
            ):
                item = json.loads(r[0])
                if item["status"] not in ("active", "planned") or not item["due"]:
                    continue
                days = (date.today() - date.fromisoformat(item["due"])).days
                if days >= 0 and (
                    not item["every_days"] or days % item["every_days"] == 0
                ):
                    items.append(item)
        return {
            "mode": mode,
            "notify": mode == "active" and bool(items),
            "items": items,
        }

    def delete(self, x):
        self.row(x.id, True)
        if x.id not in self.policy.delete_ids:
            raise PermissionError
        self.sql("DELETE FROM archive WHERE id=?", (x.id,))
        # Recreate all FTS segments, including tombstoned terms.
        self.sql("DELETE FROM words WHERE id=?", (x.id,))
        self.sql("INSERT INTO words(words) VALUES('rebuild')")
        return {"deleted": x.id}

    def candidates(self, x):
        if x.category and x.category not in self.read:
            raise PermissionError
        if x.related:
            self.row(x.related)
        query = [
            "SELECT m.id FROM memory m JOIN archive a USING(id) JOIN words w USING(id) WHERE a.category IN (SELECT value FROM json_each(?))"
        ]
        values = [encode(sorted(self.read))]
        filters = [
            ("a.category=?", x.category),
            ("last_day>=?", x.start),
            ("event<=?", x.end),
            ("json_extract(payload,'$.project')=?", x.project),
            (
                "EXISTS(SELECT 1 FROM json_each(payload,'$.tags') WHERE value=?)",
                x.topic,
            ),
            (
                "EXISTS(SELECT 1 FROM json_each(payload,'$.people') WHERE value=?)",
                x.person,
            ),
        ]
        if x.ids is not None:
            filters.append(("m.id IN (SELECT value FROM json_each(?))", encode(x.ids)))
        if x.q:
            term = x.q.casefold()
            if len(term) >= 3:
                filters.append(("words MATCH ?", '"' + term.replace('"', '""') + '"'))
            filters.append(("instr(w.body,?)>0", term))
        if x.related:
            neighbors = [
                e["b"] if e["a"] == x.related else e["a"] for e in self.edges(x.related)
            ]
            filters.append(
                ("m.id IN (SELECT value FROM json_each(?))", encode(neighbors))
            )
        for expr, value in filters:
            if value is not None:
                query.append("AND " + expr)
                values.append(value)
        return [
            r[0] for r in self.sql(" ".join(query), values) if r[0] not in self.hidden
        ]

    def describe(self, id, term, detail=None):
        if detail is None:
            detail = self.source(m.ById(id=id))
        data = detail["material"]
        edges = self.edges(id)
        labels = [data["kind"], "confirmed" if detail["confirmed_at"] else "unverified"]
        accepted = [e for e in detail["revisions"] if e["accepted"]]
        if accepted:
            labels.append("revised")
        for e in edges:
            if e["confirmed"] and e["relation"] == "contradicts":
                labels.append("conflicting")
            if e["confirmed"] and e["relation"] == "supersedes" and e["b"] == id:
                labels.append("superseded")
        text = accepted[-1]["body"] if accepted else data["original"]
        rank = (
            3 * bool(detail["confirmed_at"] or accepted)
            - 12 * ("superseded" in labels)
            - 2 * ("conflicting" in labels)
        )
        if data["kind"] in ("inference", "unknown", "hypothesis"):
            rank -= 4
        if term:
            rank += 5 * (term.casefold() in text.casefold()) + 3 * (
                term in data["tags"]
            )
        return {
            "id": id,
            "category": data["category"],
            "event": data["event"],
            "until": data["until"],
            "precision": data["precision"],
            "labels": sorted(set(labels)),
            "text": text,
            "tags": data["tags"],
            "project": data["project"],
            "edges": edges,
            "progress": detail["progress"][-1:],
            "recorded": detail["recorded"],
            "updated": detail["updated"],
            "rank": rank,
        }

    def matches(self, x):
        return [self.describe(i, x.q) for i in self.candidates(x)]

    def ranked(self, x):
        hits = self.matches(x)
        hits.sort(
            key=lambda r: (r["rank"], r["event"] or "", r["recorded"]), reverse=True
        )
        return hits[x.offset :]

    def search(self, x):
        return self.ranked(x)[: x.limit]

    def context(self, x):
        hits = self.ranked(x)
        return packet(hits[: x.limit], x.budget, len(hits), x.q)

    def review(self, x):
        query = window(x)
        hits = self.matches(query)
        if query.selection == "intellectual":
            hits = [
                h
                for h in hits
                if h["category"]
                in ("reading", "learning", "thought", "idea", "decision")
            ]
        return compose(hits, query)

    def brief(self, x):
        mode = self.policy.reminders
        if mode in ("paused", "off"):
            return {"mode": mode, "notify": False}
        review = self.review(x)
        return dict(
            review, mode=mode, notify=mode == "active" and bool(review["sources"])
        )

    def export(self, x):
        hits = self.search(x)
        ids = {h["id"] for h in hits}
        return {
            "records": [self.source(m.ById(id=h["id"])) for h in hits],
            "links": [
                e
                for h in hits
                for e in h["edges"]
                if e["a"] == h["id"] and e["b"] in ids
            ],
        }
