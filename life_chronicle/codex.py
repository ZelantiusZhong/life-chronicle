"""Launch a local Codex session with a process-scoped MCP override."""

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

from .engine import chat_tools
from .storage import connect, home


def command(allow_save):
    binary = shutil.which("codex")
    server = Path(sys.executable).parent / "chronicle-mcp"
    if not binary or not server.is_file():
        raise RuntimeError(
            "Install Codex CLI and Life Chronicle in a virtual environment."
        )
    db, policy = connect()
    db.close()
    required = "remember" if allow_save else "recall"
    if required not in chat_tools(policy):
        raise RuntimeError(
            "Requested chat access is disabled. Check chronicle doctor and policy."
        )
    args = ["--chat-only"]
    if not allow_save:
        args.append("--read-only")

    # Generate only TOML strings, never shell fragments. Avoid exposing policy or messages.
    def quote(value):
        return json.dumps(str(value), ensure_ascii=False)

    config = (
        "mcp_servers.life_chronicle={"
        f"command={quote(server)}, args={json.dumps(args)}, "
        f"env={{CHRONICLE_HOME={quote(home())}}}}}"
    )
    return [binary, "-c", config]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allow-save",
        action="store_true",
        help="Also offer remember when policy permits it",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify CLI configuration without starting a conversation",
    )
    options = parser.parse_args()
    try:
        cmd = command(options.allow_save)
        if options.check:
            trial = subprocess.run(
                [*cmd, "mcp", "get", "life_chronicle", "--json"],
                capture_output=True,
                check=True,
                timeout=20,
            )
            config = json.loads(trial.stdout)
            transport = config["transport"]
            expected = ["--chat-only"] + ([] if options.allow_save else ["--read-only"])
            if (
                not config["enabled"]
                or transport["type"] != "stdio"
                or transport["env"]["CHRONICLE_HOME"] != str(home())
                or transport["command"]
                != str(Path(sys.executable).parent / "chronicle-mcp")
                or transport["args"] != expected
            ):
                raise ValueError
            print(
                json.dumps(
                    {
                        "configured_for_session": True,
                        "read_only": not options.allow_save,
                    }
                )
            )
        else:
            os.execv(cmd[0], cmd)
    except RuntimeError as exc:
        parser.exit(2, str(exc) + "\n")
    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        sqlite3.Error,
        subprocess.SubprocessError,
    ):
        parser.exit(2, "Session unavailable. Check Codex CLI and chronicle doctor.\n")


if __name__ == "__main__":
    main()
