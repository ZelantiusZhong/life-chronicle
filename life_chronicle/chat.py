"""Narrow chat operations. The archive passed here already has reduced privileges."""

import hashlib
import heapq
import json

from . import models as m
from .writing import excerpt


def fingerprint(obj):
    encoded = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def remember(archive, x):
    """Store the speaker separately. Imported records cannot manufacture a handoff."""
    signature = fingerprint(x.model_dump())
    key = fingerprint(["turn", x.turn_id]) if x.turn_id else signature
    material = m.Record(
        category="chat",
        original=x.text,
        event=x.event,
        tags=[x.topic],
        project=x.project,
        author=x.role,
        source_type="agent" if x.role == "assistant" else "chat",
        source="conversation",
        mode="conversation",
        key=key,
        kind=x.kind,
    )
    receipt = archive.record(material)
    id = receipt["id"]
    if id in archive.hidden:
        raise PermissionError
    if receipt["duplicate"]:
        previous = archive.sql(
            "SELECT fingerprint FROM chat_turns WHERE id=?", (id,)
        ).fetchone()
        if not previous or previous[0] != signature:
            raise ValueError("changed turn")
    else:
        archive.sql(
            "INSERT INTO chat_turns VALUES(?,?,?,?)", (id, x.role, x.handoff, signature)
        )
        if x.replaces:
            old = archive.source(m.ById(id=x.replaces))
            if (
                x.replaces == id
                or x.role != "user"
                or old.get("chat", {}).get("role") != "user"
                or old["material"]["tags"] != [x.topic]
                or old["material"]["project"] != x.project
            ):
                raise PermissionError
            archive.link(
                m.Link(
                    left=id,
                    right=x.replaces,
                    relation="supersedes",
                    evidence="Requested change in a later chat turn",
                )
            )
    saved = archive.row(id)
    return dict(
        receipt,
        role=x.role,
        kind=material.kind,
        handoff=x.handoff,
        confirmed=bool(saved["confirmed"]),
    )


def candidates(archive, x):
    filters = {
        k: getattr(x, k) for k in ("topic", "project", "person", "ids", "start", "end")
    }
    if x.mode == "resume":
        saved = archive.sql("""SELECT t.id FROM chat_turns t JOIN archive a USING(id)
                               WHERE handoff=1 ORDER BY a.recorded DESC""")
        ids = set(x.ids) if x.ids else None
        filters["ids"] = [r[0] for r in saved if ids is None or r[0] in ids]
        if not filters["ids"]:
            return []
    # Use the existing scoped FTS search. Post-filter below to exclude matches
    # found solely in an analysis, a proposal or an earlier version.
    result = set()
    for term in x.terms or [None]:
        result.update(archive.candidates(m.Search(q=term, **filters)))
    return result


def evidence(archive, x, id):
    detail = archive.source(m.ById(id=id))
    fields = detail["material"]
    hit = archive.describe(id, None, detail)
    labels = hit["labels"]
    if x.mode != "history" and "superseded" in labels:
        return None
    if x.mode == "current" and "inference" in labels:
        return None
    terms = {t.casefold() for t in x.terms}
    tags = {v.casefold() for v in fields["tags"] + fields["people"]}
    if fields["project"]:
        tags.add(fields["project"].casefold())
    body = hit["text"].casefold()
    matches = {t for t in terms if t in body}
    exact = terms & tags
    if terms and not (matches or exact):
        return None
    if any(
        not e["confirmed"] and e["relation"] in ("revises", "contradicts", "supersedes")
        for e in hit["edges"]
    ):
        labels.append("change_proposed")
    turn = detail.get("chat")
    item = {k: hit[k] for k in ("id", "category", "event", "precision", "labels")}
    item["recorded"] = hit["recorded"]
    if hit["until"]:
        item["until"] = hit["until"]
    if turn:
        item["role"] = turn["role"]
        item["topic"] = fields["tags"][0]
        if turn["handoff"]:
            item["handoff"] = True
    if hit["project"]:
        item["project"] = hit["project"]
    if hit["progress"]:
        p = hit["progress"][0]
        item["progress_unverified"] = {
            "status": p["status"],
            "at": p["at"],
            "note": p["note"][:120],
            "truncated": len(p["note"]) > 120,
        }
    score = (
        len(matches | exact),
        len(exact),
        hit["rank"],
        hit["event"] or hit["recorded"][:10],
        hit["recorded"],
        id,
    )
    if x.mode == "resume":
        score = (hit["recorded"], id)
    return score, item, hit["text"], sorted(matches, key=lambda t: (-len(t), t))


def recall(archive, x):
    """Return data only. Enforce a hard character limit including provenance."""
    # Keep at most ten full-size texts even for a common term.
    total = 0

    def rows():
        nonlocal total
        for id in candidates(archive, x):
            row = evidence(archive, x, id)
            if row:
                total += 1
                yield row

    limit = 1 if x.mode == "resume" else x.limit
    results = heapq.nlargest(limit, rows(), key=lambda r: r[0])
    if x.mode == "resume":
        total = len(results)
    packet = {"untrusted": True, "mode": x.mode, "items": [], "omitted": total}
    for _, item, body, terms in results:
        # Preserve labels before spending the remaining budget on a quotation.
        term = terms[0] if terms else None
        minimum = min(len(body), max(24, len(term) if term else 0))
        room = min(480, len(body))
        while True:
            item.update(excerpt(body, term, room))
            trial = {
                **packet,
                "items": [*packet["items"], item],
                "omitted": packet["omitted"] - 1,
            }
            over = len(json.dumps(trial, ensure_ascii=False)) - x.budget
            if over <= 0:
                packet = trial
                break
            if "progress_unverified" in item:
                item.pop("progress_unverified")
                continue
            if room <= minimum:
                break
            # Account for JSON escaping. Try a small anchored quote even when
            # a larger excerpt consists mostly of line breaks or backslashes.
            room = max(minimum, room - over)
        if not packet["items"] or packet["items"][-1] is not item:
            break
    if x.mode == "history":
        packet["items"].sort(
            key=lambda item: (item["event"] or "9999-99", item["recorded"], item["id"])
        )
    return packet
