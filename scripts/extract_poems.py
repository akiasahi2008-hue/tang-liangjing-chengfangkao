# -*- coding: utf-8 -*-
"""Phase 1: 詩句の検出と句ごとの分割、詩注記の作成。

本文・注の引用詩のうち、5字または7字の句が連続する部分（4句以上、または詩・歌・銘等の
標識直後の2句以上）を詩として検出し、句ごとに分割して 解説/詩注記.json に記録する。
原文の文字は変更しない（詩句分割は原文部分文字列のまま）。
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS = os.path.join(ROOT, "原文", "行対応表.json")
OUT = os.path.join(ROOT, "解説", "詩注記.json")
OUT_SPLIT = os.path.join(ROOT, "原文", "詩句分割.json")

CLAUSE_RE = re.compile(r"[^，。；：？！]+[，。；：？！]?")
HAN_RE = re.compile(r"[\u4e00-\u9fff]")
POEM_MARK = re.compile(r"(?:詩|歌|銘|贊|頌|詞|賦|篇|吟|誄|戲詠|嘲|口號|絕句|律詩|古詩|樂府|曲)")
# 機械検出で混入した散文断片（目視確認済み）を除外
EXCLUDE_PREFIXES = (
    "巷東東橫門", "岸傍古垂楊甚多", "後為林甫宅", "昕鞭馬疾驅", "過將軍韋青所居",
    "長安三月十五日", "「主司安邑住", "覺水人深壁", "僥忽患寒熱", "改為興福寺",
    "第四間曇柯迦羅", "又北觀文殿", "桓溫入雒陽", "後為別七年", "蘇踐言左相",
    "安史未亂前", "臨池奏新曲", "樂天罷吳郡", "又劉禹錫〈鶴嘆詩〉",
)


def han_len(s):
    return len(HAN_RE.findall(s))


def main():
    rows = json.load(open(ROWS, encoding="utf-8"))["rows"]
    poems = []
    n = 0
    for r in rows:
        if r["scope"] != "translate" or r["kind"] == "h2":
            continue
        t = r["text"]
        items = []
        for m in CLAUSE_RE.finditer(t):
            c = m.group(0)
            core = c.rstrip("，。；：？！")
            items.append((m.start(), m.end(), c, han_len(core)))
        i = 0
        while i < len(items):
            if items[i][3] in (5, 7) and items[i][3] > 0:
                j = i
                while j < len(items) and items[j][3] in (5, 7):
                    j += 1
                cnt = j - i
                start, end = items[i][0], items[j - 1][1]
                prev = t[max(0, start - 32):start]
                block = t[start:end]
                has_mark = bool(POEM_MARK.search(prev)) or bool(POEM_MARK.search(prev[-12:]))
                if (cnt >= 4 or (cnt >= 2 and has_mark)) and 8 <= len(block) <= 500:
                    # 明らかな散文断片を除外（句内に「曰」「按」等が多い場合）
                    prose_stop = re.search(r"[曰按謂者也矣焉此其等則而耳哉乎云之]", block)
                    if not prose_stop and not re.search(r"《[^》]*》", block) and not block.startswith(EXCLUDE_PREFIXES):
                        n += 1
                        # 句ごとに分割（句読点を punct として保持）
                        phrases = []
                        for k in range(i, j):
                            c = items[k][2]
                            core = c.rstrip("，。；：？！")
                            punct = c[len(core):]
                            phrases.append({"no": len(phrases) + 1, "text": core, "punct": punct, "han": han_len(core)})
                        # 再結合検証
                        if "".join(p["text"] + p["punct"] for p in phrases) != block:
                            raise SystemExit(f"詩句再結合不一致 line={r['line_id']}")
                        # タイトル・作者の手がかり
                        title = ""
                        mt = re.search(r"《([^》]{1,24})》", prev)
                        if mt:
                            title = mt.group(1)
                        author = ""
                        if mt:
                            pre = prev[:mt.start()]
                            ma = re.search(r"([\u4e00-\u9fff]{2,4})$", pre)
                            if ma:
                                author = ma.group(1)
                        if not title:
                            mp = re.search(r"([^。；，]{1,18})[：曰云]$", prev)
                            if mp:
                                title = mp.group(1)
                        # 直前の引用符・括弧の開始を除外
                        title = title.strip("「『〈《：: ")
                        poems.append({
                            "id": f"P{n:03d}",
                            "volume": r["volume"],
                            "line_id": r["line_id"],
                            "source_layer": r["source_layer"],
                            "title": title or "引用詩",
                            "author": author,
                            "before": prev[-40:],
                            "block": block,
                            "phrases": phrases,
                            "phrase_count": len(phrases),
                            "confidence": "中" if cnt >= 4 else "低",
                            "note": "5字・7字句の連続から機械検出。作者・題名は周辺文脈からの推定を含む（要確認）。",
                        })
                i = j
            else:
                i += 1
    out = {
        "title": "唐兩京城坊考 詩注記（Phase 1）",
        "method": "5字または7字の句が連続する部分を詩として検出し、句ごとに分割。原文は変更せず部分文字列を保持。",
        "count": len(poems),
        "total_phrases": sum(p["phrase_count"] for p in poems),
        "note": "韻文・詩の全件を網羅したものではなく、機械検出による候補。Phase 2 で校訂・追加を行う。",
        "poems": poems,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    split = {"title": "詩句分割（行ID参照）", "count": len(poems), "items": [{"poem_id": p["id"], "line_id": p["line_id"], "phrases": p["phrases"]} for p in poems]}
    json.dump(split, open(OUT_SPLIT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    from collections import Counter
    print("poems", len(poems), "phrases", out["total_phrases"], "per volume", dict(Counter(p["volume"] for p in poems)))


if __name__ == "__main__":
    main()
