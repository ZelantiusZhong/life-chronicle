"""Build disposable, source-linked views. Never persist rendered private prose."""

import json
from datetime import date, timedelta


def packet(hits, budget, total):
    result = {"untrusted": True, "items": [], "omitted": total}
    for h in hits:
        excerpt = {
            k: h[k] for k in ("id", "event", "until", "precision", "labels", "category")
        }
        excerpt["text"] = h["text"][:360]
        excerpt["truncated"] = len(h["text"]) > 360
        result["items"].append(excerpt)
        while (
            len(json.dumps(result, ensure_ascii=False)) > budget
            and len(excerpt["text"]) > 24
        ):
            excerpt["truncated"] = True
            excerpt["text"] = excerpt["text"][: len(excerpt["text"]) // 2]
        if len(json.dumps(result, ensure_ascii=False)) > budget:
            result["items"].pop()
            break
        result["omitted"] -= 1
    return result


def window(x):
    if x.form == "thematic" and not x.topic:
        raise ValueError("topic required")
    if x.form == "project" and not x.project:
        raise ValueError("project required")
    if x.form not in ("daily", "weekly", "monthly", "annual"):
        return x
    end = date.fromisoformat(x.end) if x.end else date.today()
    start = {
        "daily": end,
        "weekly": end - timedelta(days=end.weekday()),
        "monthly": end.replace(day=1),
        "annual": end.replace(month=1, day=1),
    }[x.form]
    if x.start:
        start = max(start, date.fromisoformat(x.start))
    if start > end:
        raise ValueError
    return x.model_copy(update={"start": start.isoformat(), "end": end.isoformat()})


def compose(hits, x):
    hits.sort(key=lambda h: (h["event"] or "9999-99", h["recorded"]))
    page = hits[x.offset : x.offset + x.limit]
    lines = [
        f"# {x.form.title()} · {x.start or '…'} – {x.end or '…'}",
        "Evidence draft. Unrecorded periods remain unknown. Sequence alone implies no cause.",
    ]
    if not page:
        lines.append("No evidence in this selection.")
    changes = []
    previous = None
    year = None
    for h in page:
        day = h["event"] or "Undated"
        key = day[:4] if h["event"] else day
        if key != year:
            if year and h["event"] and int(key) > int(year) + 1:
                lines.append(
                    f"[Gap after {year} and before {key}. No evidence in this selection.]"
                )
            lines.append("## " + key)
            year = key
        interval = day + (" to " + h["until"] if h["until"] else "")
        label = ", ".join(h["labels"] + [h["precision"]])
        cite = f"[source {h['id']}]"
        value = json.dumps(h["text"], ensure_ascii=False)
        if x.style == "catalogue":
            line = f"- {interval} | {h['category']} | {label} | {value} {cite}"
        elif x.style == "quotations":
            line = f"> {value} — {interval} ({label}) {cite}"
        else:
            lead = (
                "The next entry"
                if previous and previous != day and h["event"]
                else "An entry"
            )
            line = f"{lead} dated {interval} ({label}) records {value} {cite}"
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
                lines.append(f"Thread ({state}) {e['relation']} → [source {e['b']}]")
        if h["progress"]:
            p = h["progress"][0]
            if not x.end or p["at"][:10] <= x.end:
                lines.append(
                    f"Progress logged {p['at'][:10]} (unverified) {p['status']} · "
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
