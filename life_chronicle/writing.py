"""Build disposable, source-linked views. Never persist rendered private prose."""

import json
from datetime import date, timedelta

from . import zh
from .models import EDITIONS


def excerpt(text, term, size):
    """Center the excerpt on the match, retaining the original Unicode spelling."""
    start = 0
    if term and len(text) > size:
        pos = text.casefold().find(term.casefold())
        if pos >= 0:
            # Case folding can expand characters, e.g. German sharp s.
            idx = 0
            while pos > 0:
                width = len(text[idx].casefold())
                if width > pos:
                    break
                pos -= width
                idx += 1
            start = min(len(text) - size, max(0, idx - max(0, size - len(term)) // 2))
    return {"text": text[start : start + size], "truncated": size < len(text)}


def packet(hits, budget, total, term=None):
    result = {"untrusted": True, "items": [], "omitted": total}
    for h in hits:
        part = {
            k: h[k] for k in ("id", "event", "until", "precision", "labels", "category")
        }
        part.update(excerpt(h["text"], term, 360))
        result["items"].append(part)
        while (
            len(json.dumps(result, ensure_ascii=False)) > budget
            and len(part["text"]) > 24
        ):
            part.update(excerpt(h["text"], term, len(part["text"]) // 2))
        if len(json.dumps(result, ensure_ascii=False)) > budget:
            result["items"].pop()
            break
        result["omitted"] -= 1
    return result


def window(x):
    if x.selection == "thematic" and not x.topic:
        raise ValueError("topic required")
    if x.selection == "project" and not x.project:
        raise ValueError("project required")
    if x.selection not in ("daily", "weekly", "monthly", "annual"):
        return x
    end = date.fromisoformat(x.end) if x.end else date.today()
    start = {
        "daily": end,
        "weekly": end - timedelta(days=end.weekday()),
        "monthly": end.replace(day=1),
        "annual": end.replace(month=1, day=1),
    }[x.selection]
    if x.start:
        start = max(start, date.fromisoformat(x.start))
    if start > end:
        raise ValueError
    return x.model_copy(update={"start": start.isoformat(), "end": end.isoformat()})


def english_entry(h, style, day, previous):
    interval = day + (" to " + h["until"] if h["until"] else "")
    label = ", ".join(h["labels"] + [h["precision"]])
    cite = f"[source {h['id']}]"
    value = json.dumps(h["text"], ensure_ascii=False)
    if style == "catalogue":
        return f"- {interval} | {h['category']} | {label} | {value} {cite}"
    if style == "quotations":
        return f"> {value} — {interval} ({label}) {cite}"
    lead = (
        "The next entry" if previous and previous != day and h["event"] else "An entry"
    )
    return f"{lead} dated {interval} ({label}) records {value} {cite}"


def compose(hits, x):
    hits.sort(key=lambda h: (h["event"] or "9999-99", h["recorded"]))
    page = hits[x.offset : x.offset + x.limit]
    chinese = x.form in EDITIONS
    lines = (
        zh.heading(x)
        if chinese
        else [
            f"# {x.selection.title()} · {x.start or '…'} – {x.end or '…'}",
            "Evidence draft. Unrecorded periods remain unknown. Sequence alone implies no cause.",
        ]
    )
    if not page:
        lines.append(
            "所选范围内暂无可用史料。" if chinese else "No evidence in this selection."
        )
    changes = []
    previous = None
    year = None
    for h in page:
        day = h["event"] or "Undated"
        key = day[:4] if h["event"] else day
        if key != year:
            if year and h["event"] and int(key) > int(year) + 1:
                lines.append(
                    f"〔缺载〕{year} 年与 {key} 年之间，所选史料未见记载。"
                    if chinese
                    else f"[Gap after {year} and before {key}. No evidence in this selection.]"
                )
            title = (key + " 年" if h["event"] else "年月未详") if chinese else key
            lines.append("## " + title)
            year = key
        line = (
            zh.entry(h, x.style)
            if chinese
            else english_entry(h, x.style, day, previous)
        )
        lines.append(line)
        previous = day
        for e in h["edges"]:
            if e["a"] == h["id"]:
                if e["relation"] in ("revises", "supersedes", "contradicts"):
                    changes.append(
                        {
                            k: e[k]
                            for k in ("a", "b", "relation", "confirmed", "created")
                        }
                    )
                state = "confirmed" if e["confirmed"] else "proposed"
                lines.append(
                    zh.thread(e)
                    if chinese
                    else f"Thread ({state}) {e['relation']} → [source {e['b']}]"
                )
        if h["progress"]:
            p = h["progress"][0]
            if not x.end or p["at"][:10] <= x.end:
                lines.append(
                    zh.progress(p)
                    if chinese
                    else f"Progress logged {p['at'][:10]} (unverified) {p['status']} · "
                    + json.dumps(p["note"], ensure_ascii=False)
                )
    return {
        "draft": "\n\n".join(lines),
        "changes": changes,
        "sources": [h["id"] for h in page],
        "total": len(hits),
        "next_offset": x.offset + len(page)
        if x.offset + len(page) < len(hits)
        else None,
    }
