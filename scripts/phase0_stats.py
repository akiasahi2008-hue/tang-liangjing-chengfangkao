# -*- coding: utf-8 -*-
"""Phase 0: 底本候補の規模・ノイズ・校補注の統計を再計算し、原文/phase0_metrics.json に出力する。"""
import json
import os
import re

from phase0_build_source import A_DIR, NOISE_RE, ROOT

B1_DIR = os.path.join(ROOT, "原文", "候補B_ctext_273359")
B2_DIR = os.path.join(ROOT, "原文", "候補B_ctext_2136684_畿輔叢書本")

VOLS = ["卷一", "卷二", "卷三", "卷四", "卷五"]


def cjk_count(s):
    return len(re.findall(r"[\u3400-\u9fff\uf900-\ufaff]", s))


def bracket_split(s):
    """2136684の〈…〉を校補注とみなして本文と注に分ける。"""
    main, notes = [], []
    depth = 0
    for ch in s:
        if ch == "〈":
            depth += 1
            notes.append(ch)
            continue
        if ch == "〉":
            if depth > 0:
                notes.append(ch)
            depth = max(0, depth - 1)
            continue
        (notes if depth > 0 else main).append(ch)
    return "".join(main), "".join(notes)


def main():
    ameta = json.load(open(os.path.join(A_DIR, "source_meta.json"), encoding="utf-8"))
    out = {"A_shidianguji_OCR": {"chapters": {}, "totals": {}}, "B1_ctext_273359": {}, "B2_ctext_2136684": {}}

    tot = {"paragraphs": 0, "raw_chars": 0, "raw_cjk": 0, "cleaned_chars": 0, "cleaned_cjk": 0,
           "noise_removed_chars": 0, "noise_paragraphs": 0, "noise_paragraph_chars": 0}
    for v in ["巻首"] + VOLS:
        m = ameta["chapters"][v]
        data = json.load(open(os.path.join(A_DIR, "raw", f"sd_{m['chapter_id']}.json"), encoding="utf-8"))
        paras = data["paragraphs"]
        nparas = [p for p in paras if NOISE_RE.search(p)]
        rec = dict(m)
        rec["noise_paragraph_chars"] = sum(len(p) for p in nparas)
        out["A_shidianguji_OCR"]["chapters"][v] = rec
        if v != "巻首":
            tot["paragraphs"] += m["paragraphs"]
            tot["raw_chars"] += m["raw"]["chars"]
            tot["raw_cjk"] += m["raw"]["cjk"]
            tot["cleaned_chars"] += m["cleaned"]["chars"]
            tot["cleaned_cjk"] += m["cleaned"]["cjk"]
            tot["noise_removed_chars"] += m["noise_removed_chars"]
            tot["noise_paragraphs"] += len(nparas)
            tot["noise_paragraph_chars"] += sum(len(p) for p in nparas)
    out["A_shidianguji_OCR"]["totals"] = tot

    for key, d in [("B1_ctext_273359", B1_DIR), ("B2_ctext_2136684", B2_DIR)]:
        meta = json.load(open(os.path.join(d, "source_meta.json"), encoding="utf-8"))
        out[key]["edition"] = meta["edition"]
        out[key]["url"] = meta["url"]
        out[key]["chapters"] = {}
        t = {"paragraphs": 0, "chars": 0, "cjk": 0}
        for name, ch in meta["chapters"].items():
            s = open(os.path.join(d, f"{name}.txt"), encoding="utf-8").read()
            rec = {"paragraphs": ch["paragraphs"], "chars": len(s), "cjk": cjk_count(s)}
            if key == "B2_ctext_2136684":
                main_t, notes_t = bracket_split(s)
                rec["main_cjk"] = cjk_count(main_t)
                rec["notes_cjk"] = cjk_count(notes_t)
            out[key]["chapters"][name] = rec
            t["paragraphs"] += rec["paragraphs"]
            t["chars"] += rec["chars"]
            t["cjk"] += rec["cjk"]
            if "main_cjk" in rec:
                t["main_cjk"] = t.get("main_cjk", 0) + rec["main_cjk"]
                t["notes_cjk"] = t.get("notes_cjk", 0) + rec["notes_cjk"]
        out[key]["totals"] = t

    # 巻一〜四（長安分）と巻五（洛陽分）の内訳
    ca = out["A_shidianguji_OCR"]["chapters"]
    out["A_shidianguji_OCR"]["breakdown"] = {}
    for label, vs in [("長安分(卷一〜四)", ["卷一", "卷二", "卷三", "卷四"]), ("洛陽分(卷五)", ["卷五"])]:
        out["A_shidianguji_OCR"]["breakdown"][label] = {
            "paragraphs": sum(ca[v]["paragraphs"] for v in vs),
            "raw_chars": sum(ca[v]["raw"]["chars"] for v in vs),
            "raw_cjk": sum(ca[v]["raw"]["cjk"] for v in vs),
            "cleaned_chars": sum(ca[v]["cleaned"]["chars"] for v in vs),
        }

    out["C_LiJianchao"] = {
        "title": "増訂唐両京城坊考（増订唐两京城坊考）",
        "author": "清・徐松撰、李健超増訂",
        "publisher": "三秦出版社",
        "edition_1996": {"year": 1996, "pages": 438, "isbn": "7-80546-874-5"},
        "edition_2006": {"year": 2006, "pages": 503, "isbn": "978-7-80736-047-6", "note": "修訂版・簡体字"},
        "public_etext": "確認できず（正規の電子テキストなし。図書館蔵書・印刷本のみ）",
        "copyright_note": "現代の校訂・増補を含む著作物。利用には権利者の許諾が必要。底本には採用していない。",
        "sources": [
            "CiNii Books BA79716735 / BA33818362",
            "北京大学医学図書館 OPAC 等の所蔵目録",
        ],
    }

    json.dump(out, open(os.path.join(ROOT, "原文", "phase0_metrics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(out["A_shidianguji_OCR"]["totals"], ensure_ascii=False))
    print(json.dumps(out["A_shidianguji_OCR"]["breakdown"], ensure_ascii=False))
    print(json.dumps(out["B1_ctext_273359"]["totals"], ensure_ascii=False))
    print(json.dumps(out["B2_ctext_2136684"]["totals"], ensure_ascii=False))


if __name__ == "__main__":
    main()
