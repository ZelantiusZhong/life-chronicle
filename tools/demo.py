"""Run the fictional archive in a fresh directory. Never open an existing archive."""

import json
import os
import tempfile
from pathlib import Path

from life_chronicle.engine import execute
from life_chronicle.models import CATEGORIES, Policy
from life_chronicle.storage import connect


def seed():
    root = Path(os.environ["CHRONICLE_HOME"])
    db, _ = connect(True)
    db.close()
    (root / "policy.json").write_text(
        Policy(write=CATEGORIES).model_dump_json(indent=2)
    )
    example = (
        Path(__file__).resolve().parents[1]
        / "skills/life-chronicle/examples/lantern.json"
    )
    ids = [r["id"] for r in execute("batch", json.loads(example.read_text()))]
    for i in (0, 3, 4):
        execute("confirm", {"id": ids[i]}, owner=True)
    for left, right, relation, why in [
        (3, 0, "supersedes", "The later design log explicitly abandons speed alone."),
        (2, 1, "inspired_by", "Shared path design theme, inspiration uncertain."),
        (4, 3, "continues", "The route appears in the display."),
    ]:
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
    with tempfile.TemporaryDirectory() as d:
        os.environ["CHRONICLE_HOME"] = d
        seed()
        print(execute("review", {"form": "thematic", "topic": "access"})["draft"])
