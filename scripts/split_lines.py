# -*- coding: utf-8 -*-
"""Phase 1 T1-1: 作業底本B2の行分割。

方針:
- 原文の文字は一切変更しない。行を分割するだけ。
- 巻一〜五: 本文（徐松原文）と〈…〉内（張穆校補）を分割し、source_layer を付与。
- 校補記: 全行を程鴻詔校補記レイヤーとして保持（〈補：…〉等も同じレイヤー）。
- 180字を超える断片は句読点で追加分割（文字は増減しない）。
- 行IDは L0001 形式の連番。再結合（改行除去）で整形原文と一致することを検証する。
- 地図目録行（巻一冒頭の「西京外郭城圖」等、巻五冒頭の「東都外郭城圖」等）は
  kind=map, scope=exclude（翻訳対象外）。
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "原文" / "唐兩京城坊考_整形原文.txt"
B2 = ROOT / "原文" / "候補B_ctext_2136684_畿輔叢書本"
OUT_JSON = ROOT / "原文" / "行対応表.json"
OUT_CSV = ROOT / "原文" / "行対応表.csv"
OUT_TXT = ROOT / "原文" / "唐兩京城坊考_行分割.txt"
OUT_STATS = ROOT / "原文" / "行分割統計.json"

VOLUMES = ["卷一", "卷二", "卷三", "卷四", "卷五", "校補記_程鴻詔"]
MAP_LINES = {
    "卷一": {"西京外郭城圖", "西京三苑圖", "西京宮城圖", "西京皇城圖", "西京大明宮圖", "西京興慶宮圖"},
    "卷五": {"東都外郭城圖", "東都苑圖", "東都宮城皇城圖", "東都上陽宮圖"},
}
MAX_LEN = 180
LAYER_MAIN = "徐松原文"
LAYER_NOTE = "張穆校補"
LAYER_APPENDIX = "程鴻詔校補記"


def split_long(text: str, max_len: int = MAX_LEN) -> list[str]:
    if len(text) <= max_len:
        return [text]
    out = []
    rest = text
    while len(rest) > max_len:
        head = rest[:max_len]
        cut = -1
        for mark in "。！？":
            k = head.rfind(mark)
            if k >= max_len // 3:
                cut = max(cut, k + 1)
        if cut < 0:
            for mark in "；":
                k = head.rfind(mark)
                if k >= max_len // 3:
                    cut = max(cut, k + 1)
        if cut < 0:
            for mark in "，":
                k = head.rfind(mark)
                if k >= max_len // 3:
                    cut = max(cut, k + 1)
        if cut < 0:
            cut = max_len
        out.append(rest[:cut])
        rest = rest[cut:]
    if rest:
        out.append(rest)
    return out


def bracket_segments(line: str, volume: str) -> list[tuple[str, str]]:
    """(source_layer, text) の配列。文字は保持（〈〉も含む）。"""
    if volume == "校補記_程鴻詔":
        return [(LAYER_APPENDIX, line)]
    segs: list[tuple[str, str]] = []
    buf: list[str] = []
    layer = LAYER_MAIN

    def flush():
        nonlocal buf
        if buf:
            segs.append((layer, "".join(buf)))
            buf = []

    for ch in line:
        if ch == "〈":
            flush()
            layer = LAYER_NOTE
            buf.append(ch)
        elif ch == "〉":
            buf.append(ch)
            if layer == LAYER_NOTE:
                flush()
                layer = LAYER_MAIN
        else:
            buf.append(ch)
    flush()
    return segs


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    rows: list[dict] = []
    n = 0
    source_lines_all: list[str] = []
    for volume in VOLUMES:
        path = B2 / f"{volume}.txt"
        raw_lines = path.read_text(encoding="utf-8").splitlines()
        source_lines_all.extend(raw_lines)
        para_no = 0
        for raw_line in raw_lines:
            line = raw_line.strip()
            if not line:
                continue
            para_no += 1
            is_map = volume in MAP_LINES and line in MAP_LINES[volume]
            if is_map:
                n += 1
                rows.append({
                    "line_id": f"L{n:04d}", "volume": volume, "para_no": para_no,
                    "kind": "map", "scope": "exclude", "source_layer": LAYER_MAIN if volume != "校補記_程鴻詔" else LAYER_APPENDIX,
                    "text": line, "split_basis": "巻頭の図目録行（翻訳対象外・原文保持）",
                })
                continue
            segs = bracket_segments(line, volume)
            # 単純な見出し行（○西京、△宮城 等）
            is_heading = (len(segs) == 1 and segs[0][0] == LAYER_MAIN and (line.startswith("○") or line.startswith("△"))
                          and (volume != "校補記_程鴻詔" or len(line) <= 12))
            for si, (layer, seg) in enumerate(segs):
                # 区切り記号のみの微小断片はそのまま1行（文字保持のため）
                pieces = [seg] if is_heading else split_long(seg)
                for pi, piece in enumerate(pieces):
                    n += 1
                    if is_heading:
                        kind, scope = "h2", "translate"
                        basis = "見出し行（○/△）"
                    elif len(segs) == 1 and len(piece) == len(seg):
                        kind, scope = "prose", "translate"
                        basis = "段落（B2の1行＝1段落）"
                    elif layer == LAYER_NOTE:
                        kind, scope = "prose", "translate"
                        basis = "〈…〉内の張穆校補注（B2表記）" if volume != "校補記_程鴻詔" else "校補記の注記"
                    else:
                        kind, scope = "prose", "translate"
                        basis = "徐松原文（〈…〉外）" if volume != "校補記_程鴻詔" else "程鴻詔校補記の本文"
                    if len(pieces) > 1:
                        basis += f"／長文を句読点で追加分割({pi + 1}/{len(pieces)})"
                    if len(segs) > 1:
                        basis += f"／元行内断片({si + 1}/{len(segs)})"
                    rows.append({
                        "line_id": f"L{n:04d}", "volume": volume, "para_no": para_no,
                        "kind": kind, "scope": scope, "source_layer": layer,
                        "text": piece, "split_basis": basis,
                    })

    # 再結合検証（改行を除く）
    joined = "".join(r["text"] for r in rows)
    original = "".join(source_lines_all)
    if joined != original:
        # 差分位置を提示
        for i, (a, b) in enumerate(zip(joined, original)):
            if a != b:
                raise SystemExit(f"復元照合エラー: pos={i} joined={joined[i:i+40]!r} original={original[i:i+40]!r}")
        raise SystemExit(f"復元照合エラー: 長さ joined={len(joined)} original={len(original)}")
    if [r["line_id"] for r in rows] != [f"L{i:04d}" for i in range(1, len(rows) + 1)]:
        raise SystemExit("line_id が連番ではない")

    OUT_TXT.write_text("\n".join(r["text"] for r in rows) + "\n", encoding="utf-8", newline="\n")
    fields = ["line_id", "volume", "para_no", "kind", "scope", "source_layer", "text", "split_basis"]
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    kinds = Counter(r["kind"] for r in rows)
    scopes = Counter(r["scope"] for r in rows)
    layers = Counter(r["source_layer"] for r in rows)
    per_volume = []
    for v in VOLUMES:
        vr = [r for r in rows if r["volume"] == v]
        per_volume.append({
            "volume": v,
            "first_line_id": vr[0]["line_id"],
            "last_line_id": vr[-1]["line_id"],
            "lines": len(vr),
            "translate_lines": sum(1 for r in vr if r["scope"] == "translate"),
            "exclude_lines": sum(1 for r in vr if r["scope"] == "exclude"),
            "source_layers": dict(Counter(r["source_layer"] for r in vr)),
            "translate_original_chars": sum(len(r["text"]) for r in vr if r["scope"] == "translate"),
        })
    stats = {
        "total_lines": len(rows),
        "kinds": dict(kinds),
        "scopes": dict(scopes),
        "source_layers": dict(layers),
        "translate_lines": scopes.get("translate", 0),
        "exclude_lines": scopes.get("exclude", 0),
        "per_volume": per_volume,
        "policy": "B2（畿輔叢書本）を暫定作業底本とし、文字は変更しない。巻一〜五は〈…〉の内外で徐松原文／張穆校補に分割。校補記は全行を程鴻詔校補記とする。180字超は句読点で追加分割。",
        "rejoin_verified": True,
        "rejoin_chars": len(original),
    }
    OUT_STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    OUT_JSON.write_text(json.dumps({"stats": stats, "rows": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: stats[k] for k in ("total_lines", "kinds", "scopes", "source_layers", "rejoin_chars")}, ensure_ascii=False))
    for pv in per_volume:
        print(pv["volume"], pv["first_line_id"], "-", pv["last_line_id"], "lines", pv["lines"], "translate", pv["translate_lines"], "exclude", pv["exclude_lines"], pv["source_layers"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
