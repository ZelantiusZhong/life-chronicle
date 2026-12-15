"""Chinese reading edition. Field names and archival text are never translated."""

import json

CATEGORIES = {
    "journal": "日记",
    "chat": "对话摘录",
    "event": "记事",
    "thought": "随想",
    "reading": "读书札记",
    "learning": "研习笔记",
    "idea": "新知与设想",
    "decision": "决定",
    "goal": "目标与计划",
    "project": "项目札记",
    "relationship": "交游",
    "milestone": "里程碑",
    "experiment": "习惯与试验",
    "wellbeing": "身心记录",
}

LABELS = {
    "report": "记载",
    "opinion": "观点",
    "hypothesis": "假设",
    "inference": "推断",
    "unknown": "性质未明",
    "confirmed": "已确认",
    "unverified": "待核",
    "conflicting": "记载相左",
    "superseded": "旧说，已有新说取代",
    "revised": "已采纳校订",
}

RELATIONS = {
    "inspired_by": "受此启发",
    "related_to": "与此相关",
    "precedes": "早于此条",
    "follows": "晚于此条",
    "revises": "修正此条",
    "contradicts": "与此条相悖",
    "continues": "接续此条",
    "contributes_to": "促成此事",
    "supersedes": "取代此条",
}

STATUS = {
    "planned": "计划中",
    "active": "进行中",
    "paused": "暂停",
    "done": "完成",
    "cancelled": "取消",
}


def heading(x):
    title = f"# 起居注 · {x.form}"
    if x.start or x.end:
        title += f"（{x.start or '…'} 至 {x.end or '…'}）"
    return [title, "据所选史料编成的草稿。缺载处留白，先后不作因果。"]


def entry(h, style):
    day = h["event"] or "年月未详"
    if h["precision"] == "approximate":
        day = "约 " + day
    if h["until"]:
        day += " 至 " + h["until"]
    category = CATEGORIES.get(h["category"], h["category"])
    state = "、".join(LABELS[tag] for tag in h["labels"])
    kind = "校订文" if "revised" in h["labels"] else "原文"
    # JSON string quoting keeps line breaks in source text from creating fake headings.
    text = json.dumps(h["text"], ensure_ascii=False)
    cite = f"[史料 {h['id']}]"
    if style == "catalogue":
        return f"- {day} ｜ {category} ｜ {state} ｜ {kind} {text} {cite}"
    if style == "quotations":
        return f"> {text}\n>\n> —— {day}，{category}（{kind}，{state}）{cite}"
    return f"**{day} · {category}**　{state}\n\n{kind}　{text} {cite}"


def thread(edge):
    status = "已确认" if edge["confirmed"] else "提议，待核"
    return f"经纬（{status}）　{RELATIONS[edge['relation']]} → [史料 {edge['b']}]"


def progress(item):
    note = json.dumps(item["note"], ensure_ascii=False)
    return f"进展（待核）　{item['at'][:10]} · {STATUS[item['status']]}　{note}"
