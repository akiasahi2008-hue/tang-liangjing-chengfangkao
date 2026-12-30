# -*- coding: utf-8 -*-
"""Phase 0 (T0-3): 唐兩京城坊考と既存出典4書の文字n-gram重複率を算出する。

手法: 漢字のみを抽出し、OpenCC t2s で簡体字に統一して n-gram 集合の包含率を計算。
  包含率(唐→出典) = |n-grams(唐) ∩ n-grams(出典)| / |n-grams(唐)|
  包含率(出典→唐) = |n-grams(唐) ∩ n-grams(出典)| / |n-grams(出典)|
n=8 を主指標とし、n=4,6,10 も併記する。
"""
import json
import os
import re

from opencc import OpenCC

CC = OpenCC("t2s")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHISHO = os.path.dirname(ROOT)
B1_DIR = os.path.join(ROOT, "原文", "候補B_ctext_273359")
B2_DIR = os.path.join(ROOT, "原文", "候補B_ctext_2136684_畿輔叢書本")
VOLS = ["卷一", "卷二", "卷三", "卷四", "卷五"]


def han(s):
    return "".join(re.findall(r"[\u3400-\u9fff\uf900-\ufaff]", CC.convert(s)))


def ngrams(s, n):
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def containment(a, b, n):
    A = ngrams(a, n)
    B = ngrams(b, n)
    inter = len(A & B)
    return (inter / len(A) if A else 0.0, inter / len(B) if B else 0.0, inter)


def load_sources():
    return {
        "長安志": han("\n".join(open(os.path.join(SHISHO, "長安志", "原文", f"巻{i}.txt"), encoding="utf-8").read() for i in range(1, 21))),
        "両京新記": han(open(os.path.join(SHISHO, "両京新記", "原文", "兩京新記.txt"), encoding="utf-8").read()),
        "類編長安志": han(open(os.path.join(SHISHO, "類編長安志", "原文", "類編長安志.txt"), encoding="utf-8").read()),
        "洛陽伽藍記": han("\n".join(open(os.path.join(SHISHO, "洛陽伽藍記", "原文", f"巻{i}.txt"), encoding="utf-8").read() for i in range(1, 6))),
    }


def main():
    sources = load_sources()
    b1 = {v: han(open(os.path.join(B1_DIR, v + ".txt"), encoding="utf-8").read()) for v in VOLS}
    # B2 本文のみ（〈〉内の校補注を除く）
    b2_main = {}
    for v in VOLS:
        s = open(os.path.join(B2_DIR, v + ".txt"), encoding="utf-8").read()
        out, depth = [], 0
        for ch in s:
            if ch == "〈":
                depth += 1
                continue
            if ch == "〉":
                depth = max(0, depth - 1)
                continue
            if depth == 0:
                out.append(ch)
        lines = []
        for line in "".join(out).split("\n"):
            line = line.strip()
            if not line or line.startswith(("○", "△")):
                continue
            if len(line) < 12 and "圖" in line:
                continue
            lines.append(line)
        b2_main[v] = han("\n".join(lines))

    result = {
        "method": "漢字のみ・OpenCC t2s・文字n-gram包含率。既存出典は各プロジェクトの原文ファイル（読み取り専用）。",
        "n_primary": 8,
        "source_lengths_cjk": {k: len(v) for k, v in sources.items()},
        "tang_texts": {
            "B1_full": {"lengths_cjk": {v: len(b1[v]) for v in VOLS}},
            "B2_main_only": {"lengths_cjk": {v: len(b2_main[v]) for v in VOLS}},
        },
        "overlap": {},
    }
    texts = {
        "B1_full": {
            "全体": "".join(b1[v] for v in VOLS),
            "長安分(卷一〜四)": "".join(b1[v] for v in VOLS[:4]),
            "洛陽分(卷五)": b1["卷五"],
        },
        "B2_main_only": {
            "全体": "".join(b2_main[v] for v in VOLS),
            "長安分(卷一〜四)": "".join(b2_main[v] for v in VOLS[:4]),
            "洛陽分(卷五)": b2_main["卷五"],
        },
    }
    for key, parts in texts.items():
        result["overlap"][key] = {}
        for n in (4, 6, 8, 10):
            result["overlap"][key][str(n)] = {}
            for part, t in parts.items():
                result["overlap"][key][str(n)][part] = {}
                for sn, sv in sources.items():
                    ca, cb, inter = containment(t, sv, n)
                    result["overlap"][key][str(n)][part][sn] = {
                        "tang_covered": round(ca, 4),
                        "source_covered": round(cb, 4),
                        "shared_ngrams": inter,
                    }
    # 巻別（B1 full, n=8）
    result["per_volume_B1_n8"] = {}
    for v in VOLS:
        result["per_volume_B1_n8"][v] = {}
        for sn, sv in sources.items():
            ca, cb, inter = containment(b1[v], sv, 8)
            result["per_volume_B1_n8"][v][sn] = {"tang_covered": round(ca, 4), "source_covered": round(cb, 4), "shared_ngrams": inter}

    json.dump(result, open(os.path.join(ROOT, "原文", "phase0_overlap.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for key in ("B1_full", "B2_main_only"):
        print("===", key, "n=8")
        for part in ("全体", "長安分(卷一〜四)", "洛陽分(卷五)"):
            row = result["overlap"][key]["8"][part]
            print(part, " | ".join(f"{sn}: 唐→{d['tang_covered']:.1%}/出典→{d['source_covered']:.1%}" for sn, d in row.items()))
    print("=== per volume B1 n=8")
    for v, row in result["per_volume_B1_n8"].items():
        print(v, " | ".join(f"{sn} {d['tang_covered']:.1%}" for sn, d in row.items()))


if __name__ == "__main__":
    main()
