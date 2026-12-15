# 起居注 · 跨会话记忆

你可以说“上次我们定的是什么颜色？”或“接着上次留给我的那件事聊”。接入后，AI 可以按需查同一个本地库。**只有你选中的片段才应被写入。** 聊天工具没有读取其他应用聊天记录的接口，也不能编辑平台自带的记忆。

[返回首页](../README.zh-CN.md) · [English integration guide](chat.md) · [Skill 调用规则](../skills/life-chronicle/references/chat.md)

## 先用一分钟验证

下载本版源码，在项目目录中运行。需要 macOS 或 Linux、Python 3.11+、支持 JSON 和 FTS5 trigram 的 SQLite。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python tools/chat_demo.py
```

流程完全在临时目录中进行。第一个 MCP 进程保存一条虚构记录并退出，第二个进程以只读模式找回它。两行显示相同编号即代表接续成功。无需模型账号，演示不注册服务，不接触你的档案。

## 方式一 · 只在这次 Codex CLI 会话里用

如果已有起居注档案且想共用，先看下方升级说明。新用户可选一个**尚不存在**的库目录，在已激活的虚拟环境中执行。

```sh
export CHRONICLE_HOME="$HOME/.local/share/life-chronicle-chat"
chronicle init --chat
chronicle doctor
chronicle-codex --check
chronicle-codex --allow-save
```

- 前两行选定位置并创建独立库。只需初始化一次，路径已存在会拒绝覆盖。新库只允许读写 `chat` 分类。普通的 `chronicle init` 仍然默认只读、关闭聊天功能。
- `doctor` 检查能否打开档案以及哪些聊天工具生效，不输出私有内容。预期看到 `recall`、`remember`。
- `--check` 用 Codex CLI 解析本次的 MCP 配置，不发起模型对话。可加 `--allow-save` 验证写入模式。
- `chronicle-codex --allow-save` 启动真实 Codex CLI，使用当前登录账号。它只为本进程传入 [MCP 配置](https://developers.openai.com/codex/mcp/)，不改写全局配置。宿主原有的网络、记忆和日志设置仍然适用。
- 日后在新终端中，重新激活同一虚拟环境并设置相同的 `CHRONICLE_HOME`，运行 `chronicle-codex` 即可只读访问。需要保存的会话再加 `--allow-save`。普通启动的其他会话不会继承这个临时 MCP 配置。

**第一场对话**　“请把这句原话记到灯影项目的路线设计主题，留给下次：先标出长椅，再走一遍河边的小路。”确认收到保存编号后，退出会话。

**第二场对话**　重新运行 `chronicle-codex`。问“起居注，上次特意留下的下一步是什么？请给我出处。”看到先前的内容与相同编号，即可确认两个会话接到了同一库。

## 方式二 · 接到支持 stdio 的 AI 客户端

用 `command -v chronicle-mcp` 找到绝对路径。以下客户端配置为只读。根据宿主格式调整，并替换两个绝对路径。要在库策略允许时保存，移除 `--read-only`，保留 `--chat-only`。

```json
{
  "mcpServers": {
    "life_chronicle": {
      "command": "/absolute/path/to/.venv/bin/chronicle-mcp",
      "args": ["--chat-only", "--read-only"],
      "env": {"CHRONICLE_HOME": "/absolute/path/to/your-chat-archive"}
    }
  }
}
```

可以同时安装 [Skill 文件夹](../skills/life-chronicle)。Skill 说明何时查、怎样答，MCP 提供实际操作。仅有 Skill 压缩包时还需要本地 CLI 或已连接的服务。支持隐式选择的模型可自行判断何时调用；没有触发时，直接点名 `$life-chronicle` 或要求调用 `recall`。

**ChatGPT 等云端宿主**　上传技能文件不会让云端直接访问电脑上的 SQLite。支持自定义 MCP 的 ChatGPT 工作区可按 [Secure MCP Tunnel 官方指南](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) 另行配置专属 stdio 连接。先检查工作区权限、访问成员和数据流。一次只连接一个人的库，拒绝多人共享该服务。连接会将所选工具结果发送至宿主。本项目不创建隧道，不提供公网端点，也没有验证你的云端账号。平台[原生记忆](https://help.openai.com/en/articles/8590148-memory-faq)独立管理，删除一方的数据不会自动删除另一方的副本。

## 让对话自然接上

| 你可以说 | 预期行为 |
| --- | --- |
| “我上次说过什么写作偏好？” | 用 1 至 3 个短词或准确主题检索，先核对再回答 |
| “我们继续上次的事。” | 只找最近一条明确留给下次的内容。没有就请你补充主题 |
| “现在我改用短句，帮我记下这个变化。” | 原话单独存档。前后关系只作为提议，等本人确认 |
| “以前我也这么说吗？” | 用历史模式比较新旧说法。AI 的解释单独标注 |
| “这次不要用记忆，也不要保存。” | Skill 应跳过读写。若需要强制隔离，禁用服务并限制宿主对库目录的访问 |

可选的 `chronicle-cue` 适用于支持 [UserPromptSubmit](https://developers.openai.com/codex/hooks/) 的 Codex 宿主。它只在本地判断少量中英文提示语，返回固定提醒；不打开档案，不回显提示词，不把不可信原文放入开发者指令。详见[示例](chat.md#optional-codex-cue)。是否调用工具由客户端与模型决定，无法保证每句话都触发。

## 升级旧库与撤回授权

1. 停止旧进程，备份关闭后的目录，安装新版源码并更新 Skill。选择原有的 `CHRONICLE_HOME`，执行 **`chronicle init`** 迁移到版本 3。旧策略的聊天权限保持关闭。不要对旧库执行 `init --chat`。
2. 由本人在本地编辑该库的 `policy.json`。保留其他设置。只读查询既有项目时，将 `project` 同时放入 `read` 和 `chat_read`。开启聊天保存则将 `chat` 加入 `read`、`write`、`chat_read`，并设置 `"chat_write": true`。身心记录依旧需要独立授权。
3. 隐藏某条记忆，将保存回执中的完整 ID 加入 `chat_hidden_ids`。移除后可恢复。隐藏仅作用于聊天工具。要彻底删除库内记录，使用[所有者删除流程](privacy.md#selective-portability-and-erasure)。聊天接口没有删除权限。
4. 设置 `"chat_write": false` 可关闭聊天写入。设置 `"chat_read": []` 禁用两项聊天操作。每次调用重读策略，客户端可能需要重启刷新工具列表。撤回不会清除已发给宿主的文字。

`--chat-only` 和 `--read-only` 只约束这一个 MCP 进程。若 AI 同时有文件、终端或完整档案工具权限，它可能绕过本进程限制。对严格隔离的场景，请分开系统账号和数据目录，并只向宿主提供受限 MCP 接口。数据库为本地明文，未经授权不要保存敏感信息。
