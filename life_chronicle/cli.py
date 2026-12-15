import argparse
import json
import sqlite3
import sys

from . import __version__
from .engine import chat_tools, execute
from .models import TOOLS
from .storage import connect


def main():
    parser = argparse.ArgumentParser(
        description="Read one JSON object on stdin. Run init before use."
    )
    parser.add_argument(
        "action", choices=["init", "doctor", "confirm", "confirm-link", *TOOLS]
    )
    parser.add_argument(
        "--schema",
        action="store_true",
        help="Print the JSON input schema for an agent operation",
    )
    parser.add_argument(
        "--chat",
        action="store_true",
        help="For init only. Create a new, isolated chat-only collection.",
    )
    options = parser.parse_args()
    if options.chat and options.action != "init":
        parser.error("--chat is only valid with init")
    name = options.action
    if options.schema and name not in TOOLS:
        parser.error("Select an agent operation")
    if options.schema and name in TOOLS:
        print(json.dumps(TOOLS[name].model_json_schema(), indent=2, ensure_ascii=False))
        return
    try:
        if name in ("init", "doctor"):
            conn, policy = connect(name == "init", chat=options.chat)
            conn.close()
            result = {"ready": True}
            if name == "doctor":
                result.update(version=__version__, chat_tools=chat_tools(policy))
        else:
            args = json.load(sys.stdin)
            result = execute(
                "link" if name == "confirm-link" else name,
                args,
                owner=name in ("confirm", "confirm-link"),
            )
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, OSError, sqlite3.Error, OverflowError, RecursionError) as exc:
        if isinstance(exc, FileExistsError):
            message = (
                "Chat setup requires a new directory. Existing policy left unchanged."
            )
        elif isinstance(exc, PermissionError):
            message = "Denied or unavailable. Check policy and private permissions."
        elif isinstance(exc, FileNotFoundError):
            message = "Archive missing. Run chronicle init."
        elif isinstance(exc, sqlite3.Error):
            message = (
                "Storage error. Check SQLite FTS5 trigram support and archive access."
            )
        else:
            message = "Invalid input, policy, integrity or schema. Check format and run init for migrations."
        parser.exit(2, message + "\n")


if __name__ == "__main__":
    main()
