#!/usr/bin/env python3
"""Render model-prepared BEC bilingual paragraphs as annotated A4 PNGs."""

import argparse
import json
import random
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont


WIDTH, HEIGHT = 2480, 3508
DPI, SUPERSAMPLE = 300, 2
SCALE = DPI / 72
FACTOR = SCALE * SUPERSAMPLE
# One output pixel protects the 12mm minimum margin from ink bearings.
MIN_MARGIN = 12 / 25.4 * 72
MARGIN = MIN_MARGIN + 1 / SCALE
AVAILABLE = WIDTH / SCALE - 2 * MARGIN
PALETTES = {
    "1": ("#FFFFF0", "#75B26B", "#C2E0A4", "#52734D"),
    "2": ("#999B84", "#EFD9D1", "#CFA495", "#F4EEED"),
    "3": ("#222831", "#FFD369", "#939393", "#EEEEEE"),
    "4": ("#EFE8DD", "#303841", "#76ABAE", "#FF5722"),
    "5": ("#FFFFFF", "#17444D", "#939393", "#FF0000"),
    "6": ("#FFFFFF", "#3EC1D3", "#939393", "#FF165D"),
    "7": ("#FFFFFF", "#E70404", "#939393", "#2338D7"),
}


def find_font(explicit, chinese=False):
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_file():
            raise ValueError(f"Font file does not exist: {path}")
        return path
    names = (
        ("SourceHanSansSC-Light.otf", "SourceHanSansSC-Light-2.otf")
        if chinese else ("Outfit-VariableFont_wght.ttf", "Outfit-Light.ttf")
    )
    for root in (Path(__file__).resolve().parents[1] / "assets/fonts",
                 Path.home() / "Library/Fonts", Path("/Library/Fonts")):
        for name in names:
            if (root / name).is_file():
                return root / name
    try:
        result = subprocess.run(
            ["fc-list", "--format", "%{file}\t%{family}\t%{style}\n"],
            check=True, capture_output=True, text=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        result = None
    if result:
        for row in result.stdout.splitlines():
            file, family, style = row.split("\t", 2)
            family_ok = (
                "Source Han Sans SC" in family or "思源黑体" in family
                if chinese else "Outfit" in family
            )
            if family_ok and "Light" in style.split(","):
                return Path(file)
    name = "Source Han Sans SC Light" if chinese else "Outfit Light"
    flag = "--chinese-font" if chinese else "--english-font"
    raise ValueError(f"Missing {name}. Install it or provide its file using {flag}.")


def load_font(path, size, chinese=False):
    font = ImageFont.truetype(str(path), round(size * FACTOR))
    family, style = font.getname()
    expected = ("Source Han Sans SC", "思源黑体") if chinese else ("Outfit",)
    if not any(name in family for name in expected):
        raise ValueError(f"Wrong font family: {family}")
    try:
        axes = font.get_variation_axes()
    except OSError:
        axes = []
    if axes:
        values = [axis["default"] for axis in axes]
        for i, axis in enumerate(axes):
            if axis["name"] == b"Weight":
                values[i] = 300
                break
        else:
            raise ValueError(f"Cannot select Light weight for {path}")
        font.set_variation_by_axes(values)
    elif "light" not in style.lower() or "extralight" in style.lower():
        raise ValueError(f"Expected Light weight, got {style}: {path}")
    return font


def measure(text, font):
    return font.getlength(text) / FACTOR


def wrap_english(text, font, width):
    words = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    lines = []
    start, end = words[0]
    for a, b in words[1:]:
        if measure(text[start:b], font) > width:
            lines.append((start, end))
            start = a
        end = b
    lines.append((start, end))
    if any(measure(text[a:b], font) > width for a, b in lines):
        raise ValueError("An English word exceeds its available width.")
    if " ".join(text[a:b] for a, b in lines) != text:
        raise ValueError("English changed during wrapping.")
    return lines


def wrap_chinese(text, font, width=None):
    if width is None:
        width = AVAILABLE - measure("中文", font)
    lines, line = [], ""
    for char in text:
        if line and measure(line + char, font) > width:
            carry = ""
            if char in "，。！？；：、）》】”’…" or line[-1] in "（《【“‘":
                carry, line = line[-1], line[:-1]
            if line:
                lines.append(line)
            line = carry
        line += char
    if line:
        lines.append(line)
    if any(measure(line, font) > width for line in lines):
        raise ValueError("Translation exceeds its available width.")
    if "".join(lines) != text:
        raise ValueError("Translation changed during wrapping.")
    return lines


def prepare_paragraph(row, number, english, chinese):
    if "table" in row:
        rows = row["table"]
        if not rows or not rows[0] or any(len(r) != len(rows[0]) for r in rows):
            raise ValueError(f"Table {number}: use nonempty rows with equal cell counts.")
        cells = []
        for r in rows:
            prepared = []
            for cell in r:
                text = " ".join(cell["text"].split())
                translation = " ".join(cell["translation"].split())
                if not text or not translation:
                    raise ValueError(f"Table {number}: English and translation are required.")
                prepared.append({"text": text, "translation": translation})
            cells.append(prepared)
        return {"number": number, "table": cells}
    text = " ".join(row["text"].split())
    translation = " ".join(row["translation"].split())
    if not text or not translation:
        raise ValueError(f"Paragraph {number}: English and translation are required.")
    if re.search(r"[\u3400-\u9fff]", text):
        raise ValueError(f"Paragraph {number}: remove supplied Chinese from source English.")
    notes = []
    for entry in row.get("notes", []):
        phrase, note = entry["phrase"], entry["note"]
        start = text.find(phrase)
        if not phrase or start < 0 or not note or "\n" in note:
            raise ValueError(f"Paragraph {number}: invalid note {entry!r}")
        end = start + len(phrase)
        if any(start < n[1] and end > n[0] for n in notes):
            raise ValueError(f"Paragraph {number}: overlapping annotated phrases.")
        notes.append((start, end, note))
    return {"number": number, "text": text,
            "lines": wrap_english(text, english, AVAILABLE),
            "translation": wrap_chinese(translation, chinese), "notes": notes,
            "keep_with_next": row.get("keep_with_next", False)}


def text_height(text, font):
    box = font.getbbox(text, anchor="lt")
    return (box[3] - box[1]) / FACTOR


def text_operation(text, x, y, font, color, label, width=None, justify=False, english=False):
    gaps = text.count(" ") if english else len(text) - 1
    extra = (width - measure(text, font)) / gaps if justify and gaps > 0 else 0
    positions = [x + measure(text[:i], font) + extra * (text[:i].count(" ") if english else i)
                 for i in range(len(text) + 1)]
    return {"text": text, "x": x, "y": y, "font": font, "color": color,
            "label": label, "positions": positions, "extra": extra, "english": english}


def line_operation(x1, y1, x2, y2, color, label):
    return {"line": (x1, y1, x2, y2), "color": color, "width": 0.4, "label": label}


def layout_paragraph(para, english, note_font, translation_font, colors):
    _, english_color, chinese_color, note_color = colors
    operations = []
    text, number = para["text"], para["number"]
    # The 0.4pt stroke starts 0.25pt below the reference descender.
    underline_offset = english.getbbox("g", anchor="ls")[3] / FACTOR + 0.25 + 0.2
    for i, (a, b) in enumerate(para["lines"]):
        y = i * 27
        op = text_operation(text[a:b], 0, y, english, english_color,
                            f"paragraph {number} English line {i + 1}", AVAILABLE,
                            i < len(para["lines"]) - 1, english=True)
        operations.append(op)
        bottom = y + text_height(text[a:b], english)
        baseline = y - english.getbbox(text[a:b], anchor="ls")[1] / FACTOR
        underline_y = baseline + underline_offset
        for start, end, note in para["notes"]:
            lo, hi = max(a, start), min(b, end)
            if lo >= hi:
                continue
            left, right = op["positions"][lo - a], op["positions"][hi - a]
            label = f"paragraph {number} note {text[start:end]!r}"
            operations.append(line_operation(left, underline_y, right, underline_y,
                                             note_color, label + " underline"))
            bottom = max(bottom, underline_y + 0.2)
            if end <= b:
                note_x = left if start < a else (left + right - measure(note, note_font)) / 2
                note_y = underline_y + 0.2 + 1.5
                operations.append(text_operation(note, note_x, note_y, note_font, note_color, label))
                bottom = max(bottom, note_y + text_height(note, note_font))
        if i < len(para["lines"]) - 1 and bottom > (i + 1) * 27 - 1:
            raise ValueError(f"Paragraph {number}: notes exceed the 27pt English line spacing. "
                             "Shorten the note or select fewer annotations.")
    translation_y = bottom + 4
    indent = measure("中文", translation_font)
    for i, line in enumerate(para["translation"]):
        y = translation_y + i * 13
        operations.append(text_operation(line, indent, y, translation_font, chinese_color,
                          f"paragraph {number} translation line {i + 1}", AVAILABLE - indent,
                          i < len(para["translation"]) - 1))
        bottom = y + text_height(line, translation_font)
    return {"number": number, "operations": operations, "height": bottom,
            "keep_with_next": para["keep_with_next"]}


def layout_table(para, english, translation_font, colors):
    _, english_color, chinese_color, _ = colors
    rows, operations = para["table"], []
    # Derive column widths from the original English, reserving 2pt on each side.
    natural = [max(measure(row[i]["text"], english) for row in rows) + 4
               for i in range(len(rows[0]))]
    widths = [w * AVAILABLE / sum(natural) for w in natural]
    edges = [0]
    for width in widths:
        edges.append(edges[-1] + width)
    top = 0
    for row_index, row in enumerate(rows):
        row_operations, row_height = [], 27
        for col, cell in enumerate(row):
            left, right = edges[col], edges[col + 1]
            width = right - left - 4
            english_lines = wrap_english(cell["text"], english, width)
            translated = wrap_chinese(cell["translation"], translation_font, width)
            for i, (a, b) in enumerate(english_lines):
                text = cell["text"][a:b]
                y = top + 1 + i * 27
                x = left + 2 if len(english_lines) > 1 else (left + right - measure(text, english)) / 2
                row_operations.append(text_operation(text, x, y, english, english_color,
                    f"table {para['number']} row {row_index + 1} English {col + 1}",
                    width, i < len(english_lines) - 1, english=True))
                english_bottom = y + text_height(text, english)
            translation_y = english_bottom + 1.5
            for i, text in enumerate(translated):
                y = translation_y + i * 13
                x = left + 2 if len(translated) > 1 else (left + right - measure(text, translation_font)) / 2
                row_operations.append(text_operation(text, x, y, translation_font, chinese_color,
                    f"table {para['number']} row {row_index + 1} translation {col + 1}",
                    width, i < len(translated) - 1))
                row_height = max(row_height, y + text_height(text, translation_font) - top + 1)
        operations.extend(row_operations)
        operations.append(line_operation(0, top, AVAILABLE, top, chinese_color, "table border"))
        top += row_height
    operations.append(line_operation(0, top, AVAILABLE, top, chinese_color, "table border"))
    for x in edges:
        operations.append(line_operation(x, 0, x, top, chinese_color, "table border"))
    return {"number": para["number"], "operations": operations, "height": top,
            "keep_with_next": False}


def paginate(blocks):
    pages, page, y = [], [], MARGIN
    bottom = HEIGHT / SCALE - MARGIN
    for i, block in enumerate(blocks):
        required = block["height"]
        if block["keep_with_next"] and i + 1 < len(blocks):
            required += 8 + blocks[i + 1]["height"]
            if required > bottom - MARGIN:
                raise ValueError(f"Block {block['number']}: heading and next block cannot fit one page.")
        if page and y + required > bottom:
            pages.append(page)
            page, y = [], MARGIN
        if y + block["height"] > bottom:
            raise ValueError(f"Block {block['number']}: exceeds one full page; cannot split it.")
        page.append((block, y))
        y += block["height"] + 8
    if page:
        pages.append(page)
    return pages


def operation_geometry(op, offset):
    """Return positioned glyph runs and ink boxes in supersampled output pixels."""
    if "line" in op:
        x1, y1, x2, y2 = op["line"]
        half = op["width"] / 2
        box = ((min(x1, x2) + MARGIN - half) * FACTOR,
               (min(y1, y2) + offset - half) * FACTOR,
               (max(x1, x2) + MARGIN + half) * FACTOR,
               (max(y1, y2) + offset + half) * FACTOR)
        return [], [box]
    text, font = op["text"], op["font"]
    y = round((op["y"] + offset) * FACTOR)
    baseline = y - font.getbbox(text, anchor="ls")[1]
    # Word-level boxes avoid treating empty space below unrelated descenders as ink.
    if op["english"]:
        fragments = [(m.group(), op["positions"][m.start()]) for m in re.finditer(r"\S+", text)]
    elif op["extra"] > 0:
        fragments = [(char, op["positions"][i]) for i, char in enumerate(text)]
    else:
        fragments = [(text, op["x"])]
    runs = [(value, (round((x + MARGIN) * FACTOR), baseline)) for value, x in fragments]
    boxes = [font.getbbox(value, anchor="ls") for value, _ in runs]
    boxes = [(b[0] + pos[0], b[1] + pos[1], b[2] + pos[0], b[3] + pos[1])
             for b, (_, pos) in zip(boxes, runs)]
    if not op["english"]:
        boxes = [(min(b[0] for b in boxes), min(b[1] for b in boxes),
                  max(b[2] for b in boxes), max(b[3] for b in boxes))]
    return runs, boxes


def ink_overlaps(op, offset, other, other_offset, region):
    """Resolve bounding-box intersections using actual glyph/line pixels."""
    left, top, right, bottom = region
    origin = (int(left * FACTOR) - 1, int(top * FACTOR) - 1)
    size = (max(1, int((right - left) * FACTOR) + 3),
            max(1, int((bottom - top) * FACTOR) + 3))
    masks = []
    for item, y in ((op, offset), (other, other_offset)):
        mask = Image.new("L", size)
        draw = ImageDraw.Draw(mask)
        if "line" in item:
            x1, y1, x2, y2 = item["line"]
            xy = [(round((x1 + MARGIN) * FACTOR) - origin[0], round((y1 + y) * FACTOR) - origin[1]),
                  (round((x2 + MARGIN) * FACTOR) - origin[0], round((y2 + y) * FACTOR) - origin[1])]
            draw.line(xy, fill=255, width=round(item["width"] * FACTOR))
        else:
            runs, _ = operation_geometry(item, y)
            for value, pos in runs:
                draw.text((pos[0] - origin[0], pos[1] - origin[1]), value,
                          font=item["font"], fill=255, anchor="ls")
        masks.append(mask)
    return ImageChops.multiply(*masks).getbbox() is not None


def render(paragraphs, english, chinese, translation_font, style, output_dir):
    colors = PALETTES[style]
    blocks = [layout_table(p, english, translation_font, colors) if "table" in p
              else layout_paragraph(p, english, chinese, translation_font, colors) for p in paragraphs]
    pages = paginate(blocks)
    images, reports = [], []
    for page_number, page in enumerate(pages, 1):
        im = Image.new("RGB", (WIDTH * SUPERSAMPLE, HEIGHT * SUPERSAMPLE), colors[0])
        draw, occupied = ImageDraw.Draw(im), []
        for block, y in page:
            for op in block["operations"]:
                runs, boxes = operation_geometry(op, y)
                for box in boxes:
                    left, top, right, bottom = (v / FACTOR for v in box)
                    if (left < MIN_MARGIN or top < MIN_MARGIN or right > WIDTH / SCALE - MIN_MARGIN
                            or bottom > HEIGHT / SCALE - MIN_MARGIN):
                        raise ValueError(f"Page {page_number}, {op['label']}: exceeds 12mm margins.")
                    for a, b, c, d, label, other, other_y in occupied:
                        if left < c and right > a and top < d and bottom > b:
                            # Borders intersect at cell corners by design.
                            if op["label"] == label == "table border":
                                continue
                            region = (max(left, a), max(top, b), min(right, c), min(bottom, d))
                            if other is op or not ink_overlaps(op, y, other, other_y, region):
                                continue
                            raise ValueError(f"Page {page_number}: {op['label']} overlaps {label}. "
                                             "Shorten the note or select fewer annotations.")
                    occupied.append((left, top, right, bottom, op["label"], op, y))
                if "line" in op:
                    x1, y1, x2, y2 = op["line"]
                    xy = [(round((x1 + MARGIN) * FACTOR), round((y1 + y) * FACTOR)),
                          (round((x2 + MARGIN) * FACTOR), round((y2 + y) * FACTOR))]
                    draw.line(xy, fill=op["color"], width=round(op["width"] * FACTOR))
                else:
                    for value, pos in runs:
                        draw.text(pos, value, font=op["font"], fill=op["color"], anchor="ls")
        path = output_dir / f"{output_dir.name}-{page_number:02}.png"
        images.append((im.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS), path))
        reports.append({"path": str(path), "paragraphs": [p["number"] for p, _ in page]})
    # Validate all pages before writing any images.
    output_dir.mkdir(parents=True, exist_ok=True)
    for im, path in images:
        im.save(path, dpi=(DPI, DPI), optimize=True)
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON containing paragraphs and optional tables")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--style", choices=PALETTES)
    parser.add_argument("--english-font")
    parser.add_argument("--chinese-font")
    args = parser.parse_args()
    style = args.style if args.style is not None else random.choice(list(PALETTES))
    print(json.dumps({"style": style}, ensure_ascii=False), flush=True)
    try:
        english = load_font(find_font(args.english_font), 15)
        chinese = load_font(find_font(args.chinese_font, chinese=True), 9, chinese=True)
        translation_font = load_font(find_font(args.chinese_font, chinese=True), 9, chinese=True)
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if not data["paragraphs"]:
            raise ValueError("At least one paragraph or table is required.")
        paragraphs = [prepare_paragraph(p, i, english, translation_font)
                      for i, p in enumerate(data["paragraphs"], 1)]
        pages = render(paragraphs, english, chinese, translation_font, style, args.output_dir.resolve())
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(1, f"Style {style}: {error}\n")
    print(json.dumps({"style": style, "size": [WIDTH, HEIGHT], "dpi": DPI,
                      "paragraph_count": len(paragraphs), "pages": pages}, ensure_ascii=False))


if __name__ == "__main__":
    main()
