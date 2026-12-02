#!/usr/bin/env python3
"""Сборка PDF справки «Dante stats monitor — начало работы» тем же способом, что и руководство DC2:
Markdown → HTML (pandoc) → PDF (headless Chrome) → колонтитулы, оглавление с номерами страниц, закладки (PyMuPDF).

Запуск из любой папки:  python3 tools/build_stats_monitor_pdf.py
Нужны: pandoc, Google Chrome, пакеты pymupdf и pillow.

Картинки, которых ещё нет на диске (например, `![TODO: ...](images/stats_monitor/todo_*.png)`),
заменяются заметной заглушкой с текстом подписи: файл-заглушка создаётся по указанному пути.
Чтобы вставить настоящий скриншот, положите его по тому же пути и уберите «TODO:» из подписи.
"""
import os, re, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_manual_pdf as base  # noqa: E402
import pymupdf as fitz  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = base.ROOT
MD = ROOT / "Руководство_Dante_stats_monitor.md"
OUT = ROOT / "dist" / "Руководство_Dante_stats_monitor.pdf"
COVER_IMG = "images/stats_monitor/scoreboard_race.png"

base.FOOTER_TEXT = "Программа Dante stats monitor · Начало работы"
base.CSS += """
img[src*="stats_monitor/"] { width: 100%; max-width: 175mm; border: 1px solid #d5dde6; }
/* узкие кадры (карточка, графики, диалоги) — не растягивать на всю страницу */
img[src*="stats_monitor/device_card"], img[src*="stats_monitor/charts"],
img[src*="stats_monitor/diagnostics"] { width: 95mm; }
img[src*="stats_monitor/simulation"], img[src*="stats_monitor/race_setup"],
img[src*="stats_monitor/athlete_card"] { width: 90mm; }
img[src*="stats_monitor/dc2_"] { width: 58mm; }
.cover img { width: 160mm; }
"""

FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"


def make_placeholder(path: Path, caption: str):
    """Рамка 1600×640 с пунктиром и текстом подписи: сразу видно, что скриншота нет."""
    w, h = 1600, 640
    im = Image.new("RGB", (w, h), (246, 241, 228))
    d = ImageDraw.Draw(im)
    for x in range(20, w - 20, 40):
        d.line([(x, 20), (x + 20, 20)], fill=(200, 120, 0), width=6)
        d.line([(x, h - 20), (x + 20, h - 20)], fill=(200, 120, 0), width=6)
    for y in range(20, h - 20, 40):
        d.line([(20, y), (20, y + 20)], fill=(200, 120, 0), width=6)
        d.line([(w - 20, y), (w - 20, y + 20)], fill=(200, 120, 0), width=6)
    big = ImageFont.truetype(FONT, 72)
    small = ImageFont.truetype(FONT, 40)
    d.text((w / 2, h / 2 - 90), "СКРИНШОТ НЕ ГОТОВ", font=big, fill=(170, 90, 0), anchor="mm")
    # перенос подписи по словам
    words, lines, cur = caption.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if d.textlength(t, font=small) > w - 200:
            lines.append(cur)
            cur = wd
        else:
            cur = t
    lines.append(cur)
    for i, ln in enumerate(lines):
        d.text((w / 2, h / 2 + 20 + i * 56), ln, font=small, fill=(60, 60, 60), anchor="mm")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def ensure_images(md: str):
    for alt, src in re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", md):
        p = ROOT / src
        if not p.exists():
            make_placeholder(p, alt)
            print("заглушка:", src)


def preprocess(md: str):
    _, body, headings = base.preprocess(md)
    m_doc = re.search(r"Версия документа:\s*(.+)", md)
    m_app = re.search(r"Версия программы[^:]*:\s*(.+)", md)
    cover = f"""<div class="cover">
<div class="brand">Гребные тренажёры Dante</div>
<h1>Программа<br>Dante stats monitor</h1>
<div class="sub">Начало работы</div>
<img src="{COVER_IMG}" alt="">
<div class="ver">Версия документа {m_doc.group(1).strip() if m_doc else ''}<br>Версия программы {m_app.group(1).strip() if m_app else ''}</div>
</div>
"""
    return cover, body, headings


def main():
    md = MD.read_text()
    ensure_images(md)
    if not (ROOT / COVER_IMG).exists():
        make_placeholder(ROOT / COVER_IMG, "Главное окно")
    cover, body, headings = preprocess(md)
    with tempfile.TemporaryDirectory() as td:
        wd = Path(td)
        os.symlink(ROOT / "images", wd / "images")
        pages = {}
        for _ in range(3):
            pdf = base.render(cover, base.toc_html(headings, pages), body, wd)
            new = base.heading_pages(pdf, headings)
            if new == pages:
                break
            pages = new
        missing = [t for _, t, h in headings if h not in pages]
        if missing:
            print("не найдены страницы:", missing, file=sys.stderr)
        base.finish(pdf, headings, pages, OUT)
    doc = fitz.open(OUT)
    doc.set_metadata({"title": "Dante stats monitor — начало работы", "author": "Dante",
                      "subject": "Программа для гребных тренажёров Dante DC2"})
    tmp = OUT.with_suffix(".tmp.pdf")
    doc.save(tmp, garbage=3, deflate=True)
    n = len(doc)
    doc.close()
    tmp.replace(OUT)
    print(OUT, round(OUT.stat().st_size / 1e6, 2), "MB,", n, "стр.")


if __name__ == "__main__":
    main()
