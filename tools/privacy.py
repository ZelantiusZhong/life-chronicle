"""Fail closed on unexpected release paths or common private material in the Git index."""

import hashlib
import re
import subprocess
import sys

FILES = re.compile(
    r"(?:\.gitignore|LICENSE|pyproject\.toml|\.githooks/pre-commit|\.github/workflows/tests\.yml"
    r"|(?:docs/)?[A-Za-z0-9_.-]+\.md|(?:tests|tools|life_chronicle)/[a-z_]+\.py"
    r"|skills/life-chronicle/(?:SKILL\.md|scripts/run\.py|references/(?:capture|writing|qijuzhu|chat)\.md"
    r"|agents/openai\.yaml|examples/lantern(?:\.zh)?\.json|schemas/record\.json))"
)
PRIVATE = re.compile(
    rb"(?i)(?:/[U]sers/[^/\s]+/|/[h]ome/[^/\s]+/|[a-z0-9_.+-]+@[a-z0-9.-]+\.[a-z]{2,}"
    rb"|gh[pousr]_[0-9a-z]{30,}|github_pat_[a-z0-9_]{40,}|sk-[a-z0-9_-]{30,}"
    rb"|-----BEGIN [A-Z ]*PRIVATE KEY-----|[s]qlite format 3|\x00)"
)


def safe(path, blob):
    # Only the reviewed public cover may bypass the binary-file rejection.
    if path == "docs/qijuzhu-cover.png":
        return (
            hashlib.sha256(blob).hexdigest()
            == "50360586511309c4c3a2f09b25a6aae49014648c47da3aab88293f13940aa35f"
        )
    return bool(FILES.fullmatch(path) and not PRIVATE.search(blob))


def main():
    listing = subprocess.check_output(["git", "ls-files", "--stage", "-z"])
    for item in listing.split(b"\0"):
        if not item:
            continue
        meta, path = item.split(b"\t", 1)
        mode, oid, _ = meta.split()
        if mode not in (b"100644", b"100755") or not safe(
            path.decode(), subprocess.check_output(["git", "cat-file", "blob", oid])
        ):
            sys.exit(
                "Release guard rejected a staged file. Review paths and content locally."
            )
    print("Index passed release guard.")


if __name__ == "__main__":
    main()
