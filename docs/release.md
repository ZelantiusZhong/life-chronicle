# 起居注 · Life Chronicle v0.3.0

**换一场对话，接着上次聊。**

先说“请记住，留给下次：先标出长椅，再走一遍河边的小路。”下次连接到同一个库，再问“我们上次说好先做什么？”AI 可以带着原话和编号回答。没有指定续谈内容时，系统不会把最近一段聊天当作答案。

- 记住指定片段用 `remember`。按话题、关键词、项目、人物别名回查用 `recall`。可分别看当前材料、历史变化和留给下次的内容。
- `chronicle-mcp --chat-only` 只开放聊天工具，加 `--read-only` 可关闭本进程写入。可单独隐藏记录或撤销授权。
- `chronicle-codex` 为一次 Codex CLI 会话接入只读记忆。允许保存时使用 `--allow-save`。无需改写永久配置。
- 可选提示工具只提醒模型考虑检索，不读取或注入档案。平台的原生记忆与本项目独立。

## 先试用

下载源码，解压并进入项目目录。在 macOS 或 Linux 上使用 Python 3.11+ 和支持 JSON、FTS5 trigram 的 SQLite。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python tools/chat_demo.py
```

两个独立的 MCP 进程会使用临时库交接一条虚构记录。完整接入见源码中的 `docs/chat.zh-CN.md`。Skill 压缩包需要搭配已初始化的本地引擎或 MCP 服务。

**升级旧库**　先关闭客户端、备份档案，更新引擎与 Skill，指定原目录并运行 `chronicle init` 迁移到版本 3。默认不开放聊天权限。只有创建全新独立库时才用 `chronicle init --chat`。

## English

This release adds opt-in conversation memory with speaker-preserving capture, bounded retrieval and explicit handoffs across clients. The chat-only MCP process has a separate access scope. An optional Codex launcher applies a session override. Run the offline demo above before connecting a client.

Existing archives require `chronicle init` after backup and package upgrade. The new schema preserves old records and leaves chat access disabled until configured. The Skill ZIP contains instructions, references and a CLI bridge. It requires a working engine or MCP connection.

Tests include separate MCP processes, concurrent retry safety, scope changes, deletion, migration, Unicode excerpts and speaker separation. All test material is fictional. Storage remains local plaintext. Tool choice and consent enforcement depend on the host. There is no automatic sync with a provider's built-in memory.
