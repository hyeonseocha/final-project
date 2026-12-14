"""Lunch Brief 영어 발표 슬라이드(PowerPoint 16:9 가로)를 만든다.

선택 도구입니다 — 앱 실행에는 필요 없고, 발표자료를 다시 만들 때만 씁니다.

    pip install python-pptx          (venv 에 넣어도 되고, 임시 폴더에 설치해도 됩니다)
    python tools/build_slides_en.py

결과: docs/presentation_en.pptx (13.333 × 7.5 in = 33.87 × 19.05 cm, 5장)
PDF 가 필요하면 PowerPoint 에서 `다른 이름으로 저장 → PDF` 또는
    $ppt = New-Object -ComObject PowerPoint.Application ... $pres.SaveAs($path, 32)
"""

import sys
from pathlib import Path

try:
    from PIL import Image  # noqa: F401  (python-pptx 가 함께 설치)
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Inches, Pt
except ImportError:
    sys.exit("python-pptx 가 필요합니다:  pip install python-pptx")

REPO = Path(__file__).resolve().parents[1]
SHOTS = REPO / "docs" / "screenshots"
OUT = REPO / "docs" / "presentation_en.pptx"

ACCENT = RGBColor(0xB0, 0x1A, 0x2E)
INK = RGBColor(0x12, 0x21, 0x2B)
MUTED = RGBColor(0x5B, 0x6B, 0x76)
LINE = RGBColor(0xE3, 0xE8, 0xEE)
SOFT = RGBColor(0xFB, 0xFB, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Segoe UI"
NO_GRID = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"

prs = Presentation()
prs.slide_width = Inches(13.333)   # PowerPoint widescreen (landscape)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def runs_of(paragraph, parts, size, bold=False, color=INK, font=FONT):
    """parts: str 또는 [(text, color, bold|None), ...]"""
    if isinstance(parts, str):
        parts = [(parts, color, bold)]
    for text, col, b in parts:
        run = paragraph.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.name = font
        run.font.bold = bold if b is None else b
        run.font.color.rgb = col


def textbox(slide, x, y, w, h, parts, size, bold=False, color=INK,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.15,
            space_after=0, font=FONT, line_gap=0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    if isinstance(parts, str):
        parts = [(parts, color, bold)]
    # "\n" 은 run 안에서 줄바꿈이 아니라 문단 분리로 처리해야 PowerPoint 가 그대로 읽는다
    lines = [[]]
    for text, col, b in parts:
        for k, chunk in enumerate(str(text).split("\n")):
            if k:
                lines.append([])
            if chunk:
                lines[-1].append((chunk, col, b))
    lines = [ln for ln in lines if ln]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        if line_gap and i < len(lines) - 1:
            p.space_after = Pt(line_gap)
        runs_of(p, line, size, bold, color, font)
    return box


def round_box(slide, x, y, w, h, fill=WHITE, line=LINE):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.adjustments[0] = 0.055
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line
    shape.line.width = Pt(1)
    shape.shadow.inherit = False
    return shape


def new_slide(index, total):
    slide = prs.slides.add_slide(BLANK)
    textbox(slide, 0.75, 7.02, 4.0, 0.25, "Lunch Brief · 2-minute pitch", 9.5, color=MUTED)
    textbox(slide, 10.6, 7.02, 2.0, 0.25, f"{index} / {total}", 9.5,
            color=MUTED, align=PP_ALIGN.RIGHT)
    bar_w = 13.333 * index / total
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(7.44),
                                 Inches(bar_w), Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()
    bar.shadow.inherit = False
    return slide


# ---------------------------------------------------------------- S1 표지
s = new_slide(1, 5)
textbox(s, 0.95, 1.05, 8.0, 0.3,
        "LUNCH BRIEF  ·  A 10-MINUTE LUNCH BREAK", 12, bold=True, color=ACCENT)
textbox(s, 0.9, 1.42, 9.0, 1.0,
        [("Lunch", INK, True), (" Brief", ACCENT, True)], 54, spacing=1.0)
textbox(s, 0.95, 2.6, 11.2, 1.7,
        [("It doesn't stop at a summary —\n", INK, True),
         ("you read it, quiz it, and watch it add up.", ACCENT, True)],
        28, spacing=1.25, line_gap=6)
textbox(s, 0.95, 4.55, 11.2, 0.9,
        [("5 money stories + 5 term quizzes, in a 10-minute lunch break.\n", MUTED, None),
         ("Streamlit · Naver News Search API · Gemini · Dec 14, 2026", MUTED, None)],
        13.5, spacing=1.3, line_gap=12)

# ------------------------------------------------- S2 문제 + 동기 장치 3개
s = new_slide(2, 5)
textbox(s, 0.75, 0.6, 11.83, 0.7,
        [("A summary alone is ", INK, True),
         ("no different from any other app.", ACCENT, True)], 27, spacing=1.05)
textbox(s, 0.75, 1.42, 11.5, 0.6,
        "You read it once, nothing sticks, and yesterday's story shows up again."
        "  So I added three devices that create motivation.", 14, color=MUTED)

cards = [
    ("1", "A reason to OPEN",
     "Pick from 12 keywords, skip stories you've already read, "
     "and hide topics with a thumbs-down.",
     "\"Only what I care about shows up.\""),
    ("2", "A reason to CHECK",
     "Every card ends with a 3-choice quiz on a term from that card, "
     "graded right after you read it.",
     "\"Did what I just read actually stick?\""),
    ("3", "A reason to COME BACK",
     "Term accuracy and a day streak sit at the bottom of the screen.",
     "\"I don't want to break the streak.\""),
]
x0, gap, cw, cy, ch = 0.75, 0.245, 3.78, 2.25, 2.95
for i, (num, head, body, quote) in enumerate(cards):
    x = x0 + i * (cw + gap)
    round_box(s, x, cy, cw, ch)
    textbox(s, x + 0.34, cy + 0.3, 0.9, 0.3, num, 13, bold=True, color=ACCENT)
    textbox(s, x + 0.34, cy + 0.66, cw - 0.68, 0.4, head, 15, bold=True)
    textbox(s, x + 0.34, cy + 1.16, cw - 0.68, 1.0, body, 11.5, color=MUTED, spacing=1.35)
    textbox(s, x + 0.34, cy + 2.28, cw - 0.68, 0.4, quote, 11.5, bold=True, spacing=1.25)

textbox(s, 0.75, 5.55, 11.6, 0.6,
        "We never use full article text — only titles and short descriptions go to the LLM,"
        " plus up to 3 original article links.", 10.5, color=MUTED, spacing=1.3)


# ------------------------------------ S3 써보고 고친 기록 8건 + 숫자 3개
def set_table_style(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    for el in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(el)
    el = tblPr.makeelement(qn("a:tableStyleId"), {})
    el.text = NO_GRID
    tblPr.append(el)


s = new_slide(3, 5)
textbox(s, 0.75, 0.5, 11.83, 0.7,
        [("Fixed by actually using it — ", INK, True),
         ("6 in round 1, 2 in round 2", ACCENT, True)], 26, spacing=1.05)

rows = [
    ("1", "No news at all", "Misread Naver key (401)  →  fixed .env"),
    ("2", "LLM returned 400", "DeepSeek-only param  →  sent separately"),
    ("3", "6 links on one card", "Hard cap of 3 + stricter prompt"),
    ("4", "Some days had 0 cards", "Retry + model fallback (503)"),
    ("5", "Second run failed", "Non-JSON reply  →  one re-request"),
    ("6", "0 cards after lunch", "Window end  →  up to \"now\""),
    ("7", "\"Which is NOT\" + memorized numbers", "Positive phrasing, meaning first"),
    ("8", "Couldn't tell if cards were opened", "Metric  →  quiz submissions"),
]
tx, ty, tw = 0.75, 1.42, 8.35
col_w = [0.55, 3.85, 3.95]
tbl = s.shapes.add_table(9, 3, Inches(tx), Inches(ty), Inches(tw),
                         Inches(0.38 + 8 * 0.45)).table
set_table_style(tbl)
for i, w in enumerate(col_w):
    tbl.columns[i].width = Inches(w)
tbl.rows[0].height = Inches(0.38)
for r in range(1, 9):
    tbl.rows[r].height = Inches(0.45)

headers = ["#", "What went wrong", "How I fixed it"]
for c, head in enumerate(headers):
    cell = tbl.cell(0, c)
    cell.fill.solid()
    cell.fill.fore_color.rgb = WHITE
    cell.margin_left = cell.margin_right = Inches(0.08)
    cell.margin_top = cell.margin_bottom = Inches(0.02)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = cell.text_frame.paragraphs[0]
    runs_of(p, head.upper() if c == 0 else head, 9.5, True, ACCENT)

for r, (num, wrong, fix) in enumerate(rows, start=1):
    for c, text in enumerate((num, wrong, fix)):
        cell = tbl.cell(r, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = SOFT if r % 2 else WHITE
        cell.margin_left = cell.margin_right = Inches(0.08)
        cell.margin_top = cell.margin_bottom = Inches(0.03)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.line_spacing = 1.15
        if c == 0:
            runs_of(p, num, 10, True, MUTED)
        elif c == 1:
            runs_of(p, text, 10.5, False, INK)
        else:
            runs_of(p, text, 10.5, False, MUTED)

stats = [
    ("683  →  4", "articles in  →  cards out\n(collect 6s, select 9.8s)"),
    ("Quiz  5 / 5", "5 cards  →  5 three-choice quizzes"),
    ("Day 1  ·  100%", "day streak  ·  term accuracy"),
]
sx, sw = 9.45, 3.13
for i, (value, label) in enumerate(stats):
    y = 1.42 + i * 1.32
    round_box(s, sx, y, sw, 1.14, fill=WHITE)
    textbox(s, sx + 0.26, y + 0.2, sw - 0.5, 0.4, value, 20, bold=True, color=ACCENT)
    textbox(s, sx + 0.26, y + 0.66, sw - 0.5, 0.4, label, 9.5, color=MUTED,
            spacing=1.25, line_gap=2)

textbox(s, 0.75, 5.72, 11.6, 0.7,
        "Round 1 = while using the first version  ·  Round 2 = while using quizzes (D4·D5)"
        "  →  every commit is checked before it lands (py_compile + Streamlit AppTest).",
        10, color=MUTED, spacing=1.35)

# ---------------------------------------------------------------- S4 마무리
s = new_slide(4, 5)
textbox(s, 0.95, 2.15, 11.2, 0.8, "A summary gets boring in three days.", 30, bold=True)
textbox(s, 0.95, 3.08, 11.2, 1.4,
        [("When vocabulary accumulates, ", INK, True),
         ("you have a reason\nto come back every day.", ACCENT, True)], 23, spacing=1.3, line_gap=4)
textbox(s, 0.95, 4.75, 11.2, 0.8,
        "Next: expand to 2 friends  →  track return rate and accuracy over a month  ·  "
        "re-ask the terms you missed the next day", 12, color=MUTED, spacing=1.4)

# ------------------------------------- S5 부록(시연 실패 대비 실제 화면)
s = new_slide(5, 5)
textbox(s, 0.75, 0.55, 11.83, 0.7,
        [("Appendix — ", INK, True), ("if the live demo fails, show this", ACCENT, True)],
        26, spacing=1.05)
img_h, gap = 4.4, 0.55
caps = [
    ("From 683 articles  →  4 cards",
     "(summary 3 lines · terms · why it matters · 3 links)"),
    ("Graded  →  correct answer 0.25%, plus explanation",
     "Bottom bar: day streak 1 · accuracy 100% (1/1)"),
]
img_w = img_h * 1300 / 1100
left0 = (13.333 - (img_w * 2 + gap)) / 2
for i, name in enumerate(("02_cards.png", "04_quiz_graded.png")):
    x = left0 + i * (img_w + gap)
    pic = s.shapes.add_picture(str(SHOTS / name), Inches(x), Inches(1.5),
                               width=Inches(img_w))
    pic.line.color.rgb = LINE
    pic.line.width = Pt(1)
    textbox(s, x, 6.12, img_w, 0.35, caps[i][0], 11, bold=True, color=INK, spacing=1.15)
    textbox(s, x, 6.45, img_w, 0.35, caps[i][1], 9.5, color=MUTED, spacing=1.15)

prs.core_properties.title = "Lunch Brief — 2-minute pitch (EN)"
prs.core_properties.subject = "A summary is not a differentiator: three motivation devices"
prs.core_properties.author = "Lunch Brief"

prs.save(OUT)
print(f"saved: {OUT}")
print(f"slides={len(prs.slides._sldIdLst)}  size_kb={OUT.stat().st_size / 1024:.1f}  "
      f"canvas={prs.slide_width.inches:.3f}x{prs.slide_height.inches:.3f} in")