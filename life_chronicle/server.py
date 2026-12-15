"""Tools-only MCP over stdio. No shell, network or file paths in requests."""

import json
import sys

from . import __version__, models
from .engine import categories, execute
from .storage import connect

NS = "io.modelcontextprotocol/"
MODERN = "2026-07-28"
LEGACY = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
INFO = {"name": "life-chronicle", "version": __version__}
CAP = {"tools": {}}


def available():
    conn, p = connect()
    conn.close()
    names = list(models.READ)
    if categories(p, "write") & categories(p, "read"):
        names.extend(models.WRITE)
        if p.delete_ids:
            names.append("delete")
    if p.export:
        names.append("export")
    return names


def tool(name):
    model = models.TOOLS[name]
    return {
        "name": name,
        "description": model.__doc__,
        "inputSchema": model.model_json_schema(),
        "annotations": {
            "readOnlyHint": name in models.READ or name == "export",
            "destructiveHint": name == "delete",
            "openWorldHint": False,
        },
    }


def content(value, error=False):
    return {
        "content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}],
        "isError": error,
    }


class Session:
    legacy = False

    def respond(self, msg):
        err = {"jsonrpc": "2.0", "id": None}

        def fail(code, message, **extra):
            return {**err, "error": dict(code=code, message=message, **extra)}

        if (
            not isinstance(msg, dict)
            or msg.get("jsonrpc") != "2.0"
            or not isinstance(msg.get("method"), str)
        ):
            return fail(-32600, "Invalid request")
        if "id" not in msg:
            return None
        if type(msg["id"]) not in (int, str):
            return fail(-32600, "Invalid request")
        err["id"] = msg["id"]
        method = msg["method"]
        params = msg.get("params", {})
        if not isinstance(params, dict):
            return fail(-32602, "Invalid params")
        meta = params.get("_meta", {})
        if not isinstance(meta, dict):
            return fail(-32602, "Invalid metadata")
        version = meta.get(NS + "protocolVersion")
        modern = version is not None
        if modern:
            if version != MODERN:
                return fail(
                    -32022,
                    "Unsupported protocol version",
                    data={"requested": version, "supported": [MODERN]},
                )
            if not all(
                isinstance(meta.get(NS + k), dict)
                for k in ("clientInfo", "clientCapabilities")
            ):
                return fail(-32602, "Missing client metadata")
        elif method == "initialize":
            self.legacy = True
            v = params.get("protocolVersion")
            return {
                **err,
                "result": {
                    "protocolVersion": v if v in LEGACY else LEGACY[0],
                    "capabilities": CAP,
                    "serverInfo": INFO,
                },
            }
        elif not self.legacy:
            return fail(-32602, "Missing protocol metadata")
        if method == "server/discover" and modern:
            result = {"supportedVersions": [MODERN], "capabilities": CAP}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": [tool(name) for name in available()]}
        elif method == "tools/call":
            name = params.get("name")
            if name not in available():
                return fail(-32602, "Unavailable tool")
            try:
                result = content(execute(name, params.get("arguments", {})))
            except PermissionError:
                result = content("Denied or unavailable", True)
            except (ValueError, OverflowError):
                result = content("Invalid input or archive integrity error", True)
        else:
            return fail(-32601, "Method not found")
        if modern:
            result.update(resultType="complete", _meta={NS + "serverInfo": INFO})
        return {**err, "result": result}


def main():
    session = Session()
    for line in sys.stdin.buffer:
        msg = None
        try:
            msg = json.loads(line)
            reply = session.respond(msg)
        except json.JSONDecodeError:
            reply = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
        except Exception:  # noqa: BLE001 - keep private values out of protocol errors
            reply = {
                "jsonrpc": "2.0",
                "id": msg.get("id") if isinstance(msg, dict) else None,
                "error": {"code": -32603, "message": "Archive unavailable"},
            }
        if reply is not None:
            print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
