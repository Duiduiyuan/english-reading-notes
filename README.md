# 通用英语文章精读笔记 / English Reading Notes

把英文文章或截图交给 AI，生成带原文划线、语境短注和逐段中文译文的精读笔记。读原文时就能看懂值得记的搭配、短语动词和句型。

[English](#english)

## 怎么用

粘贴英文文章或上传截图，再发一句：

```text
用 english-reading-notes 精读这篇文章，选 4 号样式。
```

Codex 可用 `$english-reading-notes` 点名，Claude Code 可用 `/english-reading-notes`。一次精读会得到可直接查看的双语 PNG。你可以指定 1–7 号样式，也可以让 AI 随机选。

## 怎么安装

### 让 AI 下载并使用

把这段发给能访问 GitHub、读写文件并执行命令的 AI：

```text
请从 https://github.com/Duiduiyuan/english-reading-notes 下载完整仓库。
读取根目录的 SKILL.md，把 english-reading-notes 放到你使用的 Skills 目录。
然后用这个技能精读我发给你的文章。
```

只用一次时，可以请 AI 下载后直接按根目录的 [SKILL.md](SKILL.md) 处理当前文章。

### 手动安装

按你使用的工具选一组命令。

```bash
# Codex
mkdir -p ~/.agents/skills
git clone https://github.com/Duiduiyuan/english-reading-notes.git ~/.agents/skills/english-reading-notes

# Claude Code
mkdir -p ~/.claude/skills
git clone https://github.com/Duiduiyuan/english-reading-notes.git ~/.claude/skills/english-reading-notes
```

也可以下载 ZIP，解压后将目录命名为 `english-reading-notes`，把包含 `SKILL.md` 的整个目录放进上面对应的 Skills 目录。 [下载完整 Skill ZIP](https://github.com/Duiduiyuan/english-reading-notes/archive/refs/heads/main.zip)

[Codex 技能目录](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) · [Claude Code 技能目录](https://code.claude.com/docs/en/skills#choose-where-skills-load)

## 7 套样式

下面用同一段观鸟笔记展示七套配色。点图可放大。

| 1 号 · 米白底 / 绿字 | 2 号 · 灰绿底 / 浅粉字 |
| :---: | :---: |
| [![1 号样式，米白底绿字](examples/styles/style-1.png)](examples/styles/style-1.png) | [![2 号样式，灰绿底浅粉字](examples/styles/style-2.png)](examples/styles/style-2.png) |
| **3 号 · 深灰底 / 金黄字** | **4 号 · 暖米底 / 橙色标注** |
| [![3 号样式，深灰底金黄字](examples/styles/style-3.png)](examples/styles/style-3.png) | [![4 号样式，暖米底橙色标注](examples/styles/style-4.png)](examples/styles/style-4.png) |
| **5 号 · 白底 / 深青字 / 红色标注** | **6 号 · 白底 / 浅青字 / 玫红标注** |
| [![5 号样式，白底深青字和红色标注](examples/styles/style-5.png)](examples/styles/style-5.png) | [![6 号样式，白底浅青字和玫红标注](examples/styles/style-6.png)](examples/styles/style-6.png) |
| **7 号 · 白底 / 红字 / 蓝色标注** | |
| [![7 号样式，白底红字和蓝色标注](examples/styles/style-7.png)](examples/styles/style-7.png) | |

## English

Give your AI an English article or screenshot. You’ll get the original passage with underlined expressions, short contextual notes, and a Simplified Chinese translation for each paragraph.

To install, ask your AI to download the complete repository and load its root [SKILL.md](SKILL.md), or follow the Codex or Claude Code commands above. Say “Use english-reading-notes for this article with style 4” to get started. The gallery shows all seven styles.

<details>
<summary>本地运行依赖与字体授权 / Runtime and font licenses</summary>

渲染需要 Python 3.10+ 和 Pillow。支持执行命令的 AI 可以按 [SKILL.md](SKILL.md) 准备依赖。需要手动准备时，在仓库目录中运行对应平台的命令。

macOS / Linux

```bash
python3 -m venv ../reading-notes-venv
../reading-notes-venv/bin/python -m pip install -r requirements.txt
```

Windows PowerShell

```powershell
py -3 -m venv ..\reading-notes-venv
..\reading-notes-venv\Scripts\python.exe -m pip install -r requirements.txt
```

Outfit 和思源黑体随包提供，各自保留 SIL Open Font License 1.1 授权原文。 [字体来源与授权](assets/fonts/SOURCES.md)

</details>
