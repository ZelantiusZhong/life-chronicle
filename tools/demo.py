"""Run the fictional archive in a fresh directory. Never open an existing archive."""

import argparse
import json
import os
import tempfile
from pathlib import Path

from life_chronicle.engine import execute
from life_chronicle.models import CATEGORIES, Policy
from life_chronicle.storage import connect


def seed(zh=False):
    root = Path(os.environ["CHRONICLE_HOME"])
    db, _ = connect(True)
    db.close()
    (root / "policy.json").write_text(
        Policy(write=CATEGORIES).model_dump_json(indent=2)
    )
    example = (
        Path(__file__).resolve().parents[1]
        / "skills/life-chronicle/examples"
        / ("lantern.zh.json" if zh else "lantern.json")
    )
    ids = [r["id"] for r in execute("batch", json.loads(example.read_text()))]
    for i in (0, 3, 4):
        execute("confirm", {"id": ids[i]}, owner=True)
    threads = (
        [
            (3, 0, "supersedes", "制图日志明确放弃了只标最快路线的主张。"),
            (2, 1, "inspired_by", "同属路线设计，是否受到启发尚待核实。"),
            (4, 3, "continues", "实际展出的路线图延续了此前的设计决定。"),
        ]
        if zh
        else [
            (
                3,
                0,
                "supersedes",
                "The later design log explicitly abandons speed alone.",
            ),
            (2, 1, "inspired_by", "Shared path design theme, inspiration uncertain."),
            (4, 3, "continues", "The route appears in the display."),
        ]
    )
    for left, right, relation, why in threads:
        execute(
            "link",
            {
                "left": ids[left],
                "right": ids[right],
                "relation": relation,
                "evidence": why,
            },
            owner=left != 2,
        )
    return ids


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--zh", action="store_true", help="Read the fictional Chinese edition"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        os.environ["CHRONICLE_HOME"] = d
        seed(zh=args.zh)
        query = (
            {"form": "纪事本末", "project": "灯影"}
            if args.zh
            else {"form": "thematic", "topic": "access"}
        )
        print(execute("review", query)["draft"])
