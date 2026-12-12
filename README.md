# 通用英语文章精读笔记 / English Reading Notes

[English](#english)

将英文文章文本或图片制作成 A4 双语精读笔记。每段附中文翻译，在原文下标注值得学习的固定搭配、短语动词、固定句式和生词。支持 1—7 号配色。

语言识别、翻译和选词由支持 Skills 的 AI 工具完成；Python 脚本负责精确排版和 PNG 导出，不能单独识别文章图片或自动生成翻译。

## 示例 / Example

<img src="examples/preview.png" width="680" alt="原创观鸟文章的 A4 双语精读笔记，使用 4 号配色">

## 文件与运行条件

- `SKILL.md`：完整任务规则、配色和分析 JSON 格式。
- `scripts/render_bec.py`：渲染脚本。
- `assets/fonts/`：Outfit、思源黑体 Light、各自授权原文及来源说明。
- `requirements.txt`：已验证的 Pillow 版本。
- `examples/example.json`：可直接渲染的原创示例。
- `agents/openai.yaml`：Skill 展示信息。

需要 Python 3.10+。字体随包提供，无需安装到系统；脚本通过自身位置寻找字体，移动整个文件夹后仍可使用。依赖安装完成后，渲染脚本无需联网。

## 安装依赖与试运行

下载或解压后，在此文件夹内打开终端。以下命令将环境和输出放到相邻目录，保持 Skill 文件夹干净。

macOS / Linux：

```bash
python3 -m venv ../reading-notes-venv
../reading-notes-venv/bin/python -m pip install -r requirements.txt
../reading-notes-venv/bin/python scripts/render_bec.py examples/example.json --output-dir ../reading-notes-example --style 4
```

Windows PowerShell（已安装 Python Launcher）：

```powershell
py -3 -m venv ..\reading-notes-venv
..\reading-notes-venv\Scripts\python.exe -m pip install -r requirements.txt
..\reading-notes-venv\Scripts\python.exe scripts/render_bec.py examples/example.json --output-dir ..\reading-notes-example --style 4
```

示例输出为 `reading-notes-example/reading-notes-example-01.png`，尺寸为 `2480 × 3508 px`，写入 300 DPI 元数据；打印时选择 A4、实际大小或 100%。将输入路径换为自己的分析 JSON、输出目录换为文章名称即可。指定样式使用 `--style 1` 至 `--style 7`。省略 `--style` 会从全部 7 套配色中随机选择一次。

## 打印排版

使用毫米和磅定义 A4 实际排版：四边页边距至少 12 毫米；英文 15 磅、行距 27 磅；注释 9 磅；译文 9 磅、行距 13 磅。译文保留完整内容，排完后留 8 磅再接下一段英文；全文下划线上缘与各自英文行的基线保持固定距离，默认约 3.37 磅。多行文本非末行两端对齐，末行左对齐。

表格保留行列结构，单元格内英文下接译文，边框跟随译文色、英文保持正文色；样式 3 译文及表格边框使用 `#939393`。分析 JSON 中用 `table` 表示逐行单元格，每个单元格包含 `text`、`translation`；小标题可加 `keep_with_next: true`。完整格式和间距见 `SKILL.md`。

## 在 AI 工具中使用

将整个 `english-reading-notes` 文件夹安装到所用工具的 Skills 目录，保留相对目录结构。然后提供英文文本或文章图片，例如：

> 使用 `$english-reading-notes` 精读这篇城市观鸟文章，选用 4 号配色，输出名称为“城市观鸟”。

不要只上传 `SKILL.md`，脚本、字体和依赖清单也需要一并提供。

## 字体授权

两款字体各自采用 SIL Open Font License 1.1，版权声明和完整条款随包附于 `assets/fonts/`。来源、版本及文件校验值见 [SOURCES.md](assets/fonts/SOURCES.md)。再发布时保留字体及对应授权文件。

字体授权仅覆盖字体文件，不替 Skill 说明和渲染脚本指定许可。

## English

Turn an English article or screenshot into printable A4 reading notes. Each paragraph has a Simplified Chinese translation. Underlined expressions receive short explanations that fit their context.

Copy the entire `english-reading-notes` directory into your AI tool’s Skills directory. Provide the article text or screenshot and invoke `$english-reading-notes`. For example, “Use `$english-reading-notes` for this article with style 4.”

The AI tool transcribes the source, translates it, and selects annotations. The Python renderer lays out the resulting JSON. Python 3.10+ and Pillow are required to render the bundled example using the macOS, Linux, or Windows commands above. The output is a 2480 × 3508 PNG at 300 DPI. Choose `--style 1` through `--style 7` to set the palette.

The bundled fonts are distributed under their respective SIL Open Font License 1.1 terms. The copyright notices and license texts are included with the fonts. [Outfit license](assets/fonts/Outfit-OFL.txt) · [Source Han Sans SC license](assets/fonts/SourceHanSansSC-OFL.txt)
