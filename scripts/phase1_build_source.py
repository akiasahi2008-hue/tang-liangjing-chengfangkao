# -*- coding: utf-8 -*-
"""Phase 1 T1-1: 作業底本B2（ctext 2136684 畿輔叢書本）から整形原文を組み立てる。

- 文字・句読点・〈〉・OCR誤字は一切変更しない。
- 5巻＋校補記をこの順に連結する（間に改行を1つ入れるだけ）。
- 底本は未確定。B2を作業底本とし、A・B1を対校資料とする。
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B2 = os.path.join(ROOT, "原文", "候補B_ctext_2136684_畿輔叢書本")
OUT = os.path.join(ROOT, "原文", "唐兩京城坊考_整形原文.txt")
META = os.path.join(ROOT, "原文", "phase1_source_meta.json")

VOLUMES = ["卷一", "卷二", "卷三", "卷四", "卷五", "校補記_程鴻詔"]


def main():
    texts = []
    meta = {
        "base_text": "候補B2 ctext Wiki res=2136684（《畿輔叢書》本《唐兩京城坊攷》＋程鴻詔校補記）",
        "base_status": "底本未確定（暫定作業底本）",
        "collation": ["候補A 識典古籍 CADAL02086802（連筠簃叢書本OCR）", "候補B1 ctext Wiki res=273359"],
        "note": "文字は変更しない。〈…〉はB2では張穆校補注、校補記内では程鴻詔の補注。",
        "volumes": [],
    }
    for v in VOLUMES:
        p = os.path.join(B2, v + ".txt")
        t = open(p, encoding="utf-8").read().replace("\r\n", "\n")
        if not t.endswith("\n"):
            t += "\n"
        texts.append(t)
        meta["volumes"].append({"id": v, "chars": len(t.replace("\n", "")), "lines": len([x for x in t.split("\n") if x.strip()]), "path": f"原文/候補B_ctext_2136684_畿輔叢書本/{v}.txt"})
    full = "".join(texts)
    open(OUT, "w", encoding="utf-8", newline="\n").write(full)
    meta["chars_without_newlines"] = len(full.replace("\n", ""))
    meta["lines"] = sum(v["lines"] for v in meta["volumes"])
    json.dump(meta, open(META, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("整形原文:", OUT, "lines", meta["lines"], "chars", meta["chars_without_newlines"])


if __name__ == "__main__":
    main()
