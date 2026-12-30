# -*- coding: utf-8 -*-
"""Phase 1 検証スクリプト。"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHISHO = ROOT.parent
GIS_DIR = SHISHO / "長安志" / "map" / "data"
LY_DIR = SHISHO / "洛陽伽藍記" / "map" / "data"
VOLUMES = ["卷一", "卷二", "卷三", "卷四", "卷五", "校補記_程鴻詔"]
LAYERS = {"徐松原文", "張穆校補", "程鴻詔校補記"}

errors: list[str] = []
checks = 0


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        errors.append(msg)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    # 1. 行対応表
    src = (ROOT / "原文" / "唐兩京城坊考_整形原文.txt").read_text(encoding="utf-8")
    split = json.loads((ROOT / "原文" / "行対応表.json").read_text(encoding="utf-8"))
    rows = split["rows"]
    ids = [r["line_id"] for r in rows]
    check(len(rows) == 3955, f"行数が3955でない: {len(rows)}")
    check(ids == [f"L{i:04d}" for i in range(1, len(rows) + 1)], "line_idがL0001..の連番でない")
    check("".join(r["text"] for r in rows) == "".join(src.splitlines()), "行対応表の再結合が整形原文と不一致")
    check(set(r["source_layer"] for r in rows) == LAYERS, "source_layerに想定外の値")
    for r in rows:
        check(r["source_layer"] in LAYERS, f"{r['line_id']} source_layer不正")
        if r["volume"] == "校補記_程鴻詔":
            check(r["source_layer"] == "程鴻詔校補記", f"{r['line_id']} 校補記のlayer不正")
        else:
            check(r["source_layer"] in ("徐松原文", "張穆校補"), f"{r['line_id']} 巻一〜五のlayer不正")
    check(split["stats"]["total_lines"] == len(rows) and split["stats"]["rejoin_verified"] is True, "行分割統計の不一致")
    kinds = Counter(r["kind"] for r in rows)
    scopes = Counter(r["scope"] for r in rows)
    check(dict(scopes) == {"translate": 3945, "exclude": 10}, f"scope件数不一致: {dict(scopes)}")
    row_by_id = {r["line_id"]: r for r in rows}

    # 2. 和訳
    tr = json.loads((ROOT / "和訳" / "唐兩京城坊考_和訳.json").read_text(encoding="utf-8"))
    trows = tr["rows"]
    tids = [x["line_id"] for x in trows]
    check(len(tids) == len(set(tids)), "和訳に重複line_id")
    check(all(t in row_by_id for t in tids), "和訳に未知のline_id")
    check(all(row_by_id[t]["scope"] == "translate" for t in tids), "翻訳対象外の行に訳文")
    kana = re.compile(r"[\u3040-\u30ff]")
    for x in trows:
        r = row_by_id[x["line_id"]]
        check(x["original"] == r["text"], f"{x['line_id']} 原文不一致")
        check(x["volume"] == r["volume"] and x["source_layer"] == r["source_layer"], f"{x['line_id']} 巻・layer不一致")
        check(bool(x["translation"].strip()), f"{x['line_id']} 空訳")
        check("\n" not in x["translation"] and "\r" not in x["translation"], f"{x['line_id']} 訳文に改行")
        if r["kind"] != "h2" and len(r["text"]) >= 6:
            # 固有名詞の列挙など、漢字のみの訳が妥当な行もある。極端に短い場合のみ未訳とみなす。
            if not kana.search(x["translation"]):
                check(len(x["translation"]) >= 0.35 * len(r["text"]), f"{x['line_id']} 訳文に仮名がなく極端に短い（未翻訳の可能性）")
        check(len(x["translation"]) >= 0.2 * len(r["text"]) or len(r["text"]) < 10, f"{x['line_id']} 訳文が原文に対して極端に短い")
    check(len(trows) == 3945, f"訳了行が3945でない: {len(trows)}")
    pv = {p["volume"]: p for p in tr["stats"]["per_volume"]}
    for v in VOLUMES:
        check(pv[v]["complete"] and pv[v]["missing_lines"] == 0, f"{v} が未完了: missing={pv[v]['missing_lines']}")
        check(pv[v]["translated_lines"] == pv[v]["translate_target_lines"], f"{v} 訳了行数不一致")
    check(sum(p["translated_lines"] for p in pv.values()) == len(trows), "巻別訳了行合計不一致")

    # 3. 校注
    notes = json.loads((ROOT / "原文" / "校注.json").read_text(encoding="utf-8"))["notes"]
    nids = [n["id"] for n in notes]
    check(len(nids) == len(set(nids)), "校注ID重複")
    for n in notes:
        check(n["line_id"] in row_by_id, f"校注{n['id']} line_id不在")
        check(n["original"] in row_by_id[n["line_id"]]["text"], f"校注{n['id']} originalが行原文にない")
        check(bool(n["reading"]) and bool(n["basis"]) and bool(n["translation_note"]), f"校注{n['id']} 項目欠落")
        check(n["confidence"] in ("高", "中", "低"), f"校注{n['id']} 確度不正")
    check(len(notes) >= 20, f"校注件数が少なすぎる: {len(notes)}")

    # 4. 抽出
    total_items = 0
    extract_counts = {}
    for v in VOLUMES:
        p = ROOT / "解説" / f"抽出_{v}.json"
        check(p.exists(), f"抽出ファイルなし: {p.name}")
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        check(d["total"] == len(d["items"]), f"{v} total不一致")
        check(sum(d["counts"].values()) == d["total"], f"{v} counts合計不一致")
        check(dict(Counter(x["category"] for x in d["items"])) == {k: c for k, c in d["counts"].items() if c}, f"{v} category件数不一致")
        for it in d["items"]:
            check(it["volume"] == v, f"{v} item volume不一致")
            check(bool(it["refs"]), f"{v} item refs空")
            for rid in it["refs"]:
                check(rid in row_by_id, f"{v} item refs不在 {rid}")
        total_items += d["total"]
        extract_counts[v] = d["counts"]
    ej = json.loads((ROOT / "解説" / "抽出_全体.json").read_text(encoding="utf-8"))
    check(ej["total"] == total_items, "抽出全体 total不一致")
    check(sum(ej["counts_by_category"].values()) == total_items, "抽出全体 category合計不一致")

    # 5. GIS対応
    cf = json.loads((GIS_DIR / "fang.json").read_text(encoding="utf-8"))["fangs"]
    cp = json.loads((GIS_DIR / "places.json").read_text(encoding="utf-8"))["places"]
    cf_ids = {x.get("id") for x in cf}
    cp_ids = {x.get("id") for x in cp}
    g = json.loads((ROOT / "解説" / "GIS対応表_長安.json").read_text(encoding="utf-8"))
    for key, valid in (("fang_matches", cf_ids), ("place_matches", cp_ids)):
        rows_g = g[key]
        for x in rows_g:
            if x["status"] in ("対応", "推定同定"):
                check(x["gis_id"] in valid, f"{key} {x['name']} gis_id不在 {x['gis_id']}")
            else:
                check(x["status"] == "未収録" and x["gis_id"] is None, f"{key} {x['name']} 未収録の扱い不正")
        c = Counter(x["status"] for x in rows_g)
        summ = g["fang_summary"] if key == "fang_matches" else g["place_summary"]
        check(summ["total"] == len(rows_g) and summ["対応"] == c.get("対応", 0) and summ["推定同定"] == c.get("推定同定", 0) and summ["未収録"] == c.get("未収録", 0), f"{key} summary不一致")
    # 既存GISの件数確認（読み取りのみ）
    check(len(cf) == 109 and len(cp) == 700, f"長安GIS件数が想定と異なる: {len(cf)},{len(cp)}")

    # 6. 洛陽・北魏
    ly = json.loads((ROOT / "解説" / "洛陽唐レイヤー材料.json").read_text(encoding="utf-8"))
    check(ly["fang_count"] == len(ly["fangs"]) == len(ly["fang_names"]), "洛陽材料 fang_count不一致")
    check(ly["market_count"] == 3 == len(ly["markets"]), "洛陽材料 市が3でない")
    check({m["name"] for m in ly["markets"]} == {"南市", "西市", "北市"}, "洛陽材料 市名が不正")
    for f in ly["fangs"]:
        for rid in f["refs"]:
            check(rid in row_by_id and row_by_id[rid]["volume"] == "卷五", f"洛陽材料 ref不正 {rid}")
    lyr = json.loads((LY_DIR / "fang.json").read_text(encoding="utf-8"))
    lf = lyr.get("fang") or lyr.get("fangs")
    check(len(lf) == 45, f"洛陽伽藍記里坊が45でない: {len(lf)}")
    lf_ids = {x.get("id") for x in lf}
    bw = json.loads((ROOT / "解説" / "北魏参考対応.json").read_text(encoding="utf-8"))
    for x in bw["same_name_candidates"]:
        check(x["beiwei_id"] in lf_ids, "北魏参考対応 id不在")
        check(x["confidence"] == "低" and "要確認" in x["note"], "北魏参考対応に要確認がない")
    check(bw["count"] == len(bw["same_name_candidates"]), "北魏参考対応 count不一致")

    # 7. 詩注記
    po = json.loads((ROOT / "解説" / "詩注記.json").read_text(encoding="utf-8"))
    check(po["count"] == len(po["poems"]) and po["count"] > 0, "詩注記 count不正")
    for p in po["poems"]:
        check(p["line_id"] in row_by_id, f"詩{p['id']} line_id不在")
        rebuilt = "".join(ph["text"] + ph["punct"] for ph in p["phrases"])
        check(rebuilt == p["block"], f"詩{p['id']} 句の再結合不一致")
        check(p["block"] in row_by_id[p["line_id"]]["text"], f"詩{p['id']} blockが行原文にない")
        check(len(p["phrases"]) == p["phrase_count"] >= 2, f"詩{p['id']} 句数不正")

    # 8. 利用条件記録
    check((ROOT / "原文" / "利用条件記録.md").exists(), "利用条件記録.mdなし")

    print(f"checks={checks} errors={len(errors)}")
    for e in errors[:50]:
        print("ERROR:", e)
    if errors:
        print(f"... 他 {max(0, len(errors) - 50)} 件")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
