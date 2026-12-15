# Life Chronicle · 人生纪事

[English](README.md) · [操作手册](docs/guide.md) · [隐私边界](docs/privacy.md) · [设计与调研](docs/design.md)

一套供 AI 代理使用的本地记忆库和持续生长的个人传记工具。

“我什么时候不再把最快路线当作地图的唯一标准？那本地图集影响了我吗？”在虚构的 Lantern 档案里，2019 年的笔记与 2023 年的决定能证明观点发生了变化。2020 年的读书笔记提到长椅，但它与新决定之间的因果关系仍然只是一项提议。

## 先看一个完整例子

在项目根目录运行。需要 macOS 或 Linux、Python 3.11 以上版本，以及支持 JSON 与 FTS5 trigram 的 SQLite。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python tools/demo.py
```

演示会在独立临时目录中建立 2019 至 2025 年的五条虚构档案，生成引用原文的主题纪事，完成后删除临时库。安装会下载依赖，运行引擎无需联网。

## 开始使用

运行 `chronicle init`。私有数据默认放在 `~/.local/share/life-chronicle`。也可在初始化前设置 `CHRONICLE_HOME`，选择 Git 仓库以外、仅自己的账号可访问的目录。已有档案升级前请先离线备份，再运行同一命令迁移。

默认只读。请由本人编辑该目录里的 `policy.json`，把 `"write": []` 改成 `"write": ["thought"]`，并按需缩小 `read`。以下为虚构示例。真实内容请通过安全的标准输入传入，避免留在终端历史中。

```sh
echo '{"category":"thought","original":"地图也可以标出休息的地方。","author":"Rook","source":"纸卡七","event":"2023-09-12","kind":"opinion","tags":["路线设计"]}' | chronicle record
echo '{"topic":"路线设计","budget":1000}' | chronicle context
echo '{"form":"thematic","topic":"路线设计"}' | chronicle review
```

用 `chronicle record --schema` 查看字段。关键词用 `q`，标签用 `topic`，人物别名用 `person`。原文、编辑稿、AI 分析、修订历史分别保存。确认更正需由本人操作。过去的观点保留原貌，可用新记录和有方向的关联注明变化。

## 接入 AI

将 [Skill 目录](skills/life-chronicle) 整体复制到宿主的技能目录。Codex 可使用 `~/.agents/skills/life-chronicle`，确保宿主能在 PATH 中找到 `chronicle`。也可以在 MCP 客户端配置 `chronicle-mcp` 的绝对路径，使用标准输入输出通信。两种方式共用同一套策略和档案。详见[配置示例](docs/guide.md)。

可以说“用 $life-chronicle 追踪我关于路线设计的观点。每个转折引用一条原话，区分已确认的变化和可能的影响。”

引擎按日期生成带引用的日记、周报、月纪、年度回顾、时间线、思想史、项目史、主题传记和完整传记草稿。代理可据此润色和修改。没有证据的时间段保留空白。提醒默认关闭，自动归档和周期回顾需要宿主提供事件或调度。

## 隐私和开发

数据库为明文。没有隐藏遥测或自动上传。身心记录需要单独授权。删除会清理库内修订、进度、关联和检索索引，无法召回外部副本。拥有同一系统账户文件权限的程序可以绕过工具策略。接入远程模型前请查看[安全说明](docs/privacy.md)。

[架构图](README.md#how-the-archive-works) · [版本说明](docs/release.md) · [MIT 许可证](LICENSE)

运行 `python -m pip install '.[test]'` 后执行 `python -m pytest -q`。只使用独立虚构的数据。提交前安装 Gitleaks 并运行 `git config core.hooksPath .githooks`。
