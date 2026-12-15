"""Two real MCP processes, one temporary collection, no model or network."""

import json
import os
import subprocess
import tempfile
from pathlib import Path


def visit(env, name, arguments, read_only=False):
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "demo", "version": "1"},
        },
    }
    sequence = [
        request,
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        },
    ]
    cmd = ["chronicle-mcp", "--chat-only"]
    if read_only:
        cmd.append("--read-only")
    response = subprocess.check_output(
        cmd,
        env=env,
        text=True,
        timeout=15,
        input="".join(json.dumps(r) + "\n" for r in sequence),
    )
    result = json.loads(response.splitlines()[-1])["result"]
    if result["isError"]:
        raise RuntimeError("Tool call failed")
    return json.loads(result["content"][0]["text"])


def main():
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, CHRONICLE_HOME=str(Path(tmp) / "fiction"))
        subprocess.run(
            ["chronicle", "init", "--chat"],
            check=True,
            env=env,
            stdout=subprocess.DEVNULL,
        )
        message = "先把长椅标到地图上，再走一遍沿河的小路。"
        receipt = visit(
            env,
            "remember",
            {
                "role": "user",
                "topic": "路线设计",
                "project": "灯影",
                "text": message,
                "handoff": True,
            },
        )
        print("A · 留给下次 / Remembered", receipt["id"])
        packet = visit(env, "recall", {"mode": "resume"}, read_only=True)
        item = packet["items"][0]
        if item["id"] != receipt["id"] or item["text"] != message:
            raise RuntimeError("Handoff mismatch")
        print("B · 新会话 / Resumed", item["id"], item["text"])


if __name__ == "__main__":
    main()
