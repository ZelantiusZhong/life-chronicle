# 起居注 · Life Chronicle v0.2.0

**让 AI 做你的私人史官。**

几年前写在纸卡上的一句话，和今天的一句“我改主意了”，都值得留下。「起居注」是 Life Chronicle 的中文名，AI 担任史官，逐年编成的个人传记叫《一人之史》。

本版可以直接用九种中文篇名调用 CLI 与 MCP。按日、周、月、年读《日录》《周记》《月纪》《岁记》，按时间编《年谱》，按思路编《学思录》，按项目编《纪事本末》，按主题编《专志》，最后汇成《一人之史》。

## 试读中文样本

下载并解压本版源码，在项目根目录运行。需要 macOS 或 Linux、Python 3.11+ 和支持 FTS5 trigram 的 SQLite。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
python tools/demo.py --zh
```

演示使用独立临时库。五份虚构史料跨越 2019 至 2025 年，记录一张港口地图的来龙去脉。中文篇名只改变草稿的语言和呈现。引用保留原文。

## 安装与升级

Skill 压缩包需搭配已初始化的本地 CLI 或 MCP 服务。首次使用运行 `chronicle init`，再由本人设置读写权限。已有用户更新引擎、Skill 和 MCP 进程即可。旧数据、策略、英文参数和调用名 `life-chronicle` 保持兼容。

引擎默认本地明文存储，不会自行读取旧聊天。只授权所需类别，接入远程模型时留意宿主的数据保留策略。

## English

Life Chronicle adopts the Chinese name 起居注 (*Qǐjūzhù*). This release adds nine Chinese review titles, four calendar aliases for scheduled briefs, a Chinese archive demo and bilingual Skill instructions. For example, `{"form":"年谱"}` selects the same evidence as `{"form":"timeline"}` and renders Chinese headings and labels. The 76 local tests include language parity, citations, corrections, permissions and end-to-end calls through MCP and the Skill script.

Install the source with `python -m pip install .`. The Skill ZIP requires the installed CLI or a configured MCP server. No archive migration is needed. Plaintext local storage, lexical search, host-supplied scheduling and extractive drafts remain the boundaries of this release.
