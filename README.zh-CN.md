# 起居注 · Life Chronicle

<a href="docs/qijuzhu-cover.png"><img align="right" width="210" src="docs/qijuzhu-cover.png" alt="起居注封面，书页展开为山河，一叶红舟随水而下"></a>

**让 AI 做你的私人史官。**

[English](README.md) · [接到 AI 聊天](docs/chat.zh-CN.md) · [九种篇名与样章](docs/names.zh-CN.md) · [安装与接口](docs/guide.md) · [隐私说明](docs/privacy.md)

你还记得，自己是从哪一天开始改变主意的吗？

也许几年前，你在聊天里说过一句很笃定的话。后来读了一本书，做过几次尝试，有一天又说，“我改主意了。”

**起居注**是一款开源 Agent Skill，配有本地记忆引擎和可选的 MCP 服务。你指定要留下的那句话，AI 替你保存原文。日后再问，它可以把两次说法放在一起，附上日期和出处。至于是哪本书让你改变了想法，证据不足就留白。

<br clear="right">

## 新开一场聊天，接着上次说

> 第一次　“请记住这句，留给下次：先标出长椅，再走一遍河边的小路。”
>
> 下一次　“上次说好先做什么？把当时的原话也给我。”

连接同一档案后，AI 可以找回上次留下的原话和编号。需要查过去的决定时，可以按项目或主题取一小段证据。只有明确留给下次的片段才会成为续谈内容。没有留下就不猜。

[一分钟离线演示、Codex 会话启动与其他客户端接入](docs/chat.zh-CN.md) · [已有档案升级](docs/chat.zh-CN.md#升级旧库与撤回授权)

## 给自己留一部史记

> “把我刚才关于换条路线的那句话记入起居注，保留原话。”
>
> “从前我也这么想吗？帮我查查旧说。”
>
> “把这几年的读书笔记和决定编成一篇《学思录》。我的话照录，你的看法另写按语。”

随手记下的是**史料**。AI 协助整理，担任你的**史官**。日子长了，便有了编写**《一人之史》**的材料。

| 想怎样读 | 可选篇名 |
| --- | --- |
| 回看一段日子 | 日录 · 周记 · 月纪 · 岁记 |
| 把岁月铺开，看观念怎样变化 | 年谱 · 学思录 |
| 看一件事的始末，或追一个跨年的主题 | 纪事本末 · 专志 |
| 汇编个人传记 | 一人之史 |

[读一篇虚构样章《两枚黄铜夹》](docs/names.zh-CN.md#sample) · [查看 Skill 操作凡例](skills/life-chronicle/references/qijuzhu.md)

## 先试读，再决定收录什么

下载仓库源码，在项目根目录运行。需要 macOS 或 Linux、Python 3.11 以上版本，以及支持 JSON 和 FTS5 trigram 的 SQLite。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python tools/chat_demo.py
python tools/demo.py --zh
```

第一项演示在两个独立 MCP 进程间接续一句话。第二项在临时库里打开五份 2019 至 2025 年的虚构史料，生成《纪事本末》。演示结束即清理临时库。安装需要下载依赖，档案引擎可离线运行。

## 选择接入方式

**日常聊天**　按[聊天指南](docs/chat.zh-CN.md)选择独立库或已有档案。使用 `chronicle-mcp --chat-only` 限制聊天接口。Codex CLI 可以用 `chronicle-codex` 只为本次会话提供只读查询，需要保存时加 `--allow-save`。模型自行选择是否调用工具。平台自带记忆独立管理。

**完整档案**　以下设置适合还需要修订、关联、编传等功能的用户。普通初始化不启用专用聊天权限。


1. **建库**　运行 `chronicle init`。默认目录为 `~/.local/share/life-chronicle`。如需自选位置，先将 `CHRONICLE_HOME` 设为 Git 仓库外、仅自己可访问的目录。
2. **授权**　新库默认只读。由本人编辑库内的 `policy.json`。例如，只让 AI 读写随想，可将 `read` 和 `write` 都设为 `["thought"]`。身心记录另需独立授权。
3. **接入**　将 [Skill 目录](skills/life-chronicle) 整体装入兼容的宿主。Codex 用户可放到 `~/.agents/skills/life-chronicle`，确保宿主能在 PATH 中找到 `chronicle`。也可以为 MCP 客户端配置 `chronicle-mcp` 的绝对路径，使用标准输入输出通信。详见[接入示例](docs/guide.md)。

Skill 压缩包只含技能说明、脚本与示例。需要配合已初始化的 CLI 或 MCP 服务。旧版用户升级时，请同时更新引擎和 Skill。

### 用命令行写入第一条虚构记录

```sh
echo '{"category":"thought","original":"地图也可以标出休息的地方。","author":"阿砚","source":"纸卡七","event":"2023-09-12","kind":"opinion","tags":["路线设计"]}' | chronicle record
echo '{"topic":"路线设计","budget":1000}' | chronicle context
echo '{"form":"专志","topic":"路线设计"}' | chronicle review
```

用 `chronicle review --schema` 查看九种篇名。关键词用 `q`，标签用 `topic`，人物别名用 `person`。真实内容请从可信程序经标准输入传入，避免留在终端历史中。引擎给出有出处的草稿，AI 可以据此编写和润色。未经要求不自动保存成稿。

## 哪些事由你决定

- 收录当前对话需要授权。起居注看不到宿主没有提供的旧聊天，也不会自行监听。周期回顾依赖宿主调度，提醒默认关闭。
- 原文、整理稿、AI 按语和后续校订分开保存。可选择导出和删除。删除会清理库内修订、进度、关联和索引，无法召回外部副本。
- 本地数据库为明文。引擎不上传档案。宿主可能将检索结果发送给模型服务商，拥有同一系统账户文件权限的程序可以绕过工具策略。请先阅读[隐私边界](docs/privacy.md)。

[架构图](README.md#how-the-archive-works) · [设计调研](docs/design.md) · [版本说明](docs/release.md) · [MIT 许可证](LICENSE)

开发者可安装 `python -m pip install '.[test]'` 后运行 `python -m pytest -q`。只提交独立虚构的测试数据。提交前安装 Gitleaks，并运行 `git config core.hooksPath .githooks`。
