import json

import pytest

from life_chronicle.models import CATEGORIES, Policy
from life_chronicle.storage import connect


@pytest.fixture(autouse=True)
def archive(tmp_path, monkeypatch):
    root = tmp_path / "archive"
    monkeypatch.setenv("CHRONICLE_HOME", str(root))
    db, _ = connect(True)
    db.close()
    file = root / "policy.json"

    def change(**kwargs):
        old = json.loads(file.read_text())
        file.write_text(Policy(**(old | kwargs)).model_dump_json(indent=2))

    change(write=CATEGORIES)
    return change
