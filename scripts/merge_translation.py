# -*- coding: utf-8 -*-
"""Phase 1 T1-1: 和訳/訳文/*.json（line_id -> 訳文）を 行対応表 と統合する。"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROWS_PATH = ROOT / "原文" / "行対応表.json"
NOTES_PATH = ROOT / "原文" / "校注.json"
TRANS_DIR = ROOT / "和訳" / "訳文"
OUT_JSON = ROOT / "和訳" / "唐兩京城坊考_和訳.json"
OUT_TXT = ROOT / "和訳" / "唐兩京城坊考_和訳.txt"
OUT_MD = ROOT / "和訳" / "唐兩京城坊考_和訳.md"
OUT_STATS = ROOT / "和訳" / "訳文統計.json"

VOLUMES = ["卷一", "卷二", "卷三", "卷四", "卷五", "校補記_程鴻詔"]
VOL_LABEL = {"校補記_程鴻詔": "校補記（程鴻詔）"}


def load_translations() -> dict[str, str]:
    out: dict[str, str] = {}
    for f in sorted(TRANS_DIR.glob("*.json")):
        if f.name.startswith("_"):
            continue
        data = json.loads(f.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise RuntimeError(f"JSONオブジェクトでない: {f.name}")
        for k, v in data.items():
            if k in out:
                raise RuntimeError(f"重複した line_id: {k} ({f.name})")
            if not isinstance(v, str) or not v.strip():
                raise RuntimeError(f"空の訳文: {k} ({f.name})")
            if "\n" in v or "\r" in v:
                raise RuntimeError(f"改行を含む訳文: {k} ({f.name})")
            out[k] = v
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    split = json.loads(ROWS_PATH.read_text(encoding="utf-8"))
    rows = split["rows"]
    notes = json.loads(NOTES_PATH.read_text(encoding="utf-8"))["notes"]
    trans = load_translations()

    by_id = {r["line_id"]: r for r in rows}
    unknown = [k for k in trans if k not in by_id]
    if unknown:
        raise RuntimeError(f"行対応表にない line_id: {unknown[:5]}")
    bad_scope = [k for k in trans if by_id[k]["scope"] != "translate"]
    if bad_scope:
        raise RuntimeError(f"翻訳対象外の行に訳文がある: {bad_scope[:5]}")

    notes_by_line: dict[str, list[str]] = {}
    for n in notes:
        notes_by_line.setdefault(n["line_id"], []).append(n["id"])

    out_rows = []
    for r in rows:
        tr = trans.get(r["line_id"])
        if tr is None:
            continue
        out_rows.append({
            "line_id": r["line_id"], "volume": r["volume"], "para_no": r["para_no"],
            "kind": r["kind"], "source_layer": r["source_layer"],
            "original": r["text"], "translation": tr,
            "notes": notes_by_line.get(r["line_id"], []),
        })

    per_volume = []
    for v in VOLUMES:
        vr = [r for r in rows if r["volume"] == v]
        target = [r for r in vr if r["scope"] == "translate"]
        done = [r for r in out_rows if r["volume"] == v]
        missing = [r["line_id"] for r in target if r["line_id"] not in trans]
        per_volume.append({
            "volume": v,
            "label": VOL_LABEL.get(v, v),
            "first_line_id": vr[0]["line_id"],
            "last_line_id": vr[-1]["line_id"],
            "lines_total": len(vr),
            "translate_target_lines": len(target),
            "translated_lines": len(done),
            "missing_lines": len(missing),
            "missing_sample": missing[:10],
            "excluded_lines": sum(1 for r in vr if r["scope"] == "exclude"),
            "complete": len(missing) == 0,
            "original_chars": sum(len(r["text"]) for r in target),
            "translation_chars": sum(len(x["translation"]) for x in done),
            "source_layers": dict(Counter(r["source_layer"] for r in vr)),
            "notes": sum(1 for n in notes if n["volume"] == v),
        })
    stats = {
        "total_lines": len(rows),
        "translate_target_lines": sum(1 for r in rows if r["scope"] == "translate"),
        "translated_lines": len(out_rows),
        "missing_lines": sum(1 for r in rows if r["scope"] == "translate" and r["line_id"] not in trans),
        "translation_chars": sum(len(x["translation"]) for x in out_rows),
        "original_chars": sum(len(r["text"]) for r in rows if r["scope"] == "translate"),
        "per_volume": per_volume,
    }
    obj = {
        "title": "唐兩京城坊考 和訳（Phase 1）",
        "source": "作業底本: ctext Wiki res=2136684（畿輔叢書本）／底本未確定。対校: 識典古籍 CADAL02086802、ctext res=273359。",
        "note": "独自翻訳。既訳（愛宕元訳註『唐両京城坊攷』東洋文庫577、1994年）は参照・転載していない。",
        "stats": stats,
        "rows": out_rows,
    }
    OUT_JSON.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    OUT_STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    with OUT_TXT.open("w", encoding="utf-8", newline="\n") as f:
        for x in out_rows:
            f.write(f"[{x['line_id']}] ({x['volume']}／{x['source_layer']}) {x['translation']}\n")
    with OUT_MD.open("w", encoding="utf-8", newline="\n") as f:
        f.write("# 唐兩京城坊考 和訳（Phase 1）\n\n")
        f.write("作業底本: ctext Wiki res=2136684（畿輔叢書本）。底本未確定。独自翻訳。\n\n")
        last_v = None
        for x in out_rows:
            if x["volume"] != last_v:
                last_v = x["volume"]
                f.write(f"\n## {VOL_LABEL.get(last_v, last_v)}\n\n")
            f.write(f"**{x['line_id']}**〔{x['source_layer']}〕 {x['translation']}  \n")
            f.write(f"<sub>原文: {x['original']}</sub>\n\n")
    print(json.dumps({k: stats[k] for k in ("total_lines", "translate_target_lines", "translated_lines", "missing_lines", "translation_chars")}, ensure_ascii=False))
    for pv in per_volume:
        print(pv["volume"], pv["translated_lines"], "/", pv["translate_target_lines"], "chars", pv["translation_chars"], "complete", pv["complete"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
