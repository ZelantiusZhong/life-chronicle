"""One source selection per form, with language-specific presentation."""

import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest
import yaml

from life_chronicle.engine import execute
from life_chronicle.models import EDITIONS, Brief, Review
from tools.demo import seed
from tools.privacy import safe

SKILL = Path("skills/life-chronicle")


@pytest.mark.parametrize("title,canonical", EDITIONS.items())
def test_same_evidence(title, canonical):
    seed(zh=True)
    params = {"end": "2023-09-12", "topic": "路线设计", "project": "灯影"}
    english = execute("review", dict(params, form=canonical))
    chinese = execute("review", dict(params, form=title))
    assert chinese["sources"]
    assert chinese.pop("draft").startswith("# 起居注 · " + title)
    english.pop("draft")
    assert chinese == english


def test_input_schema_and_guide():
    schema = Review.model_json_schema()["properties"]["form"]
    assert set(schema["enum"]) == set(EDITIONS) | set(EDITIONS.values())
    periods = Brief.model_json_schema()["properties"]["form"]["enum"]
    assert set(periods) == {
        "日录",
        "周记",
        "月纪",
        "岁记",
        "daily",
        "weekly",
        "monthly",
        "annual",
    }
    manual = (SKILL / "references/qijuzhu.md").read_text()
    assert all(name in manual and code in manual for name, code in EDITIONS.items())
    interface = yaml.safe_load((SKILL / "agents/openai.yaml").read_text())["interface"]
    assert interface["display_name"] == "起居注 · Life Chronicle"
    assert "$life-chronicle" in interface["default_prompt"]
    record = json.loads((SKILL / "schemas/record.json").read_text())
    for item in json.loads((SKILL / "examples/lantern.zh.json").read_text())["items"]:
        jsonschema.validate(item, record)


@pytest.mark.parametrize("title", ["纪事本末", "专志"])
def test_required_scope(title):
    with pytest.raises(ValueError):
        execute("review", {"form": title})


@pytest.mark.parametrize("style", ["quotations", "documentary", "catalogue"])
def test_draft_evidence_status(style):
    ids = seed(zh=True)
    r = execute("review", {"form": "专志", "topic": "路线设计", "style": style})
    assert r["sources"] == ids
    assert all(i in r["draft"] for i in ids)
    for token in (
        "旧说",
        "待核",
        "提议",
        "约 2022",
        "假设",
        "缺载",
        "已确认",
        "黄铜夹",
    ):
        assert token in r["draft"]
    assert r["changes"][0]["b"] == ids[0]


def test_foreign_quote_and_correction():
    ids = seed()
    args = {"form": "年谱", "ids": [ids[0]]}
    assert "I think the harbor map" in execute("review", args)["draft"]
    edit = execute("update", {"id": ids[0], "text": "A corrected sentence."})
    execute("confirm", {"id": ids[0], "revision": edit["revision"]}, owner=True)
    draft = execute("review", args)["draft"]
    assert "校订文" in draft and "A corrected sentence." in draft
    assert (
        "I think the harbor map"
        in execute("source", {"id": ids[0]})["material"]["original"]
    )


def test_scope_and_silent_brief(archive):
    ids = seed(zh=True)
    archive(read=["decision"], reminders="silent")
    result = execute("brief", {"form": "岁记", "end": "2023-12-31"})
    assert result["sources"] == [ids[3]] and not result["notify"]
    assert "岁记" in result["draft"] and ids[0] not in result["draft"]
    assert not result["changes"]
    assert (
        "暂无可用史料"
        in execute("review", {"form": "一人之史", "end": "2019-12-31"})["draft"]
    )


def test_readme_demo_is_temporary():
    out = subprocess.check_output([sys.executable, "tools/demo.py", "--zh"], text=True)
    assert "纪事本末" in out and "蓝色的小逗号" in out
    assert not execute("search", {})


def test_exact_cover_only():
    path = "docs/qijuzhu-cover.png"
    content = Path(path).read_bytes()
    assert safe(path, content)
    assert not safe(path, content + b"extra")
    assert not safe("docs/private.png", content)
