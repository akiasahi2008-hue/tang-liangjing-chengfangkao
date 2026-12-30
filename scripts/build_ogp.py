# -*- coding: utf-8 -*-
"""T2-2: OGP / Twitter Card 用画像（assets/ogp.png、1200x630）を生成する。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "ogp.png"
W, H = 1200, 630
BG_TOP, BG_BOTTOM = (250, 246, 233), (239, 230, 205)
INK = (43, 34, 16)
GOLD = (176, 138, 46)
GOLD_DARK = (107, 80, 16)
GOLD_LIGHT = (217, 201, 158)
MUTED = (107, 88, 50)
WHITE = (255, 253, 245)


def font(path: str, size: int):
    return ImageFont.truetype(path, size)


def pick_fonts():
    win = Path(r"C:\Windows\Fonts")
    mincho_bold = next((p for p in (win / "yumindb.ttf", win / "BIZ-UDMinchoM.ttc", win / "msmincho.ttc") if p.exists()), None)
    mincho = next((p for p in (win / "yumin.ttf", win / "BIZ-UDMinchoM.ttc", win / "msmincho.ttc") if p.exists()), None)
    gothic_bold = next((p for p in (win / "YuGothB.ttc", win / "meiryob.ttc", win / "msgothic.ttc") if p.exists()), None)
    gothic = next((p for p in (win / "YuGothM.ttc", win / "meiryo.ttc", win / "msgothic.ttc") if p.exists()), None)
    if not (mincho_bold and mincho and gothic_bold and gothic):
        raise SystemExit("日本語フォントが見つかりません")
    return {
        "mincho_bold": font(str(mincho_bold), 108),
        "mincho_sub": font(str(mincho), 25),
        "gothic_label": font(str(gothic_bold), 22),
        "gothic_badge": font(str(gothic_bold), 17),
        "gothic_small": font(str(gothic), 19),
        "gothic_url": font(str(gothic), 19),
    }


def vertical_gradient(size, top, bottom):
    w, h = size
    img = Image.new("RGB", size, top)
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return img


def center_text(draw, y, text, fnt, fill):
    bbox = draw.textbbox((0, 0), text, font=fnt)
    w = bbox[2] - bbox[0]
    draw.text(((W - w) / 2 - bbox[0], y - bbox[1]), text, font=fnt, fill=fill)
    return y + (bbox[3] - bbox[1])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    tr = json.loads((ROOT / "和訳" / "唐兩京城坊考_和訳.json").read_text(encoding="utf-8"))
    st = tr["stats"]
    line_count = st["total_lines"]
    target_count = st["translated_lines"]
    chars = st["translation_chars"]
    notes = json.loads((ROOT / "原文" / "校注.json").read_text(encoding="utf-8"))["count"]
    poems = json.loads((ROOT / "解説" / "詩注記.json").read_text(encoding="utf-8"))["count"]
    assert line_count == 3955 and target_count == 3945 and notes == 23 and poems == 35
    f = pick_fonts()
    img = vertical_gradient((W, H), BG_TOP, BG_BOTTOM)
    draw = ImageDraw.Draw(img)
    draw.rectangle((22, 22, W - 22, H - 22), outline=GOLD, width=3)
    draw.rectangle((34, 34, W - 34, H - 34), outline=GOLD_LIGHT, width=1)
    y = 56
    y = center_text(draw, y, "清・徐松『唐兩京城坊考』 和訳・解説", f["gothic_label"], GOLD_DARK)
    y += 6
    draw.line((W / 2 - 190, y + 8, W / 2 + 190, y + 8), fill=GOLD_LIGHT, width=1)
    y = 104
    box = draw.textbbox((0, 0), "唐兩京城坊考", font=f["mincho_bold"])
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(((W - tw) / 2 - box[0], y - box[1]), "唐兩京城坊考", font=f["mincho_bold"], fill=INK)
    y = y + th + 24
    y = center_text(draw, y, "徐松原文・張穆校補・程鴻詔校補記を三層に区分した長安・洛陽の坊考", f["mincho_sub"], INK)
    y += 8
    y = center_text(draw, y, f"全{line_count:,}行・翻訳{target_count:,}行・訳文{chars:,}字・校注{notes}件・詩注記{poems}首", f["gothic_small"], MUTED)
    badge_rows = [
        ["左：和訳本文（行クリックで原文・校注・詩注記）", "右：解説カード18枚（概要・巻別・坊制・GIS・校注・出典）"],
        ["抽出2,766件・長安GIS 坊108／施設1,456（推定同定は要確認）", "底本未確定：ctext畿輔叢書本（暫定）／既訳・愛宕元訳註あり／独自翻訳"],
    ]
    gap, bh, pad, rows_top, row_gap = 12, 42, 11, 388, 12
    for r_i, row in enumerate(badge_rows):
        measured = []
        for label in row:
            bbox = draw.textbbox((0, 0), label, font=f["gothic_badge"])
            measured.append((bbox[2] - bbox[0], bbox[3] - bbox[1], bbox[0], bbox[1], label))
        total_w = sum(m[0] + 2 * pad for m in measured) + gap * (len(measured) - 1)
        bx = (W - total_w) / 2
        by = rows_top + r_i * (bh + row_gap)
        for bw, bh_text, offx, offy, label in measured:
            draw.rounded_rectangle((round(bx), by, round(bx + bw + 2 * pad), by + bh), radius=bh // 2, fill=WHITE, outline=GOLD_LIGHT, width=1)
            draw.text((bx + pad - offx, by + (bh - bh_text) / 2 - offy), label, font=f["gothic_badge"], fill=GOLD_DARK)
            bx += bw + 2 * pad + gap
    y = 512
    y = center_text(draw, y, "https://aki-asahi.com/hobby/史書/唐兩京城坊考/", f["gothic_url"], GOLD_DARK)
    y += 8
    center_text(draw, y, "和訳・解説：CC BY-SA 4.0／唐長安ミクロGIS・洛陽ミクロGISリンク／AI翻訳を含む", f["gothic_small"], MUTED)
    for cx, cy, dx, dy in ((48, 48, 1, 1), (W - 48, 48, -1, 1), (48, H - 48, 1, -1), (W - 48, H - 48, -1, -1)):
        draw.line((cx, cy, cx + 26 * dx, cy), fill=GOLD, width=2)
        draw.line((cx, cy, cx, cy + 26 * dy), fill=GOLD, width=2)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    print(f"OGP画像: {OUT}（{W}x{H}）")


if __name__ == "__main__":
    main()
