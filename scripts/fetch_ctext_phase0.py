# -*- coding: utf-8 -*-
"""Phase 0: ctext Wiki の対校用テキスト2種を取得して 原文/ に保存する。

取得先:
  res=273359  『唐兩京城坊考』（底本表示なし・5巻）
  res=2136684  《畿輔叢書》本《唐兩京城坊攷》5巻＋校補記（黟程鴻詔伯敷）
注意: ctext の本文はCC BY-SA等の条件・アクセス制限があり得る。再配布・公開時は要確認。
本スクリプトはPhase 0の対校資料化作業用。
"""
import json
import os
import re
import time

import requests
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "原文")
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}

SETS = {
    "候補B_ctext_273359": {
        "res": "273359",
        "edition": "唐兩京城坊考（底本表示なし）",
        "chapters": [("卷一", 397803), ("卷二", 671906), ("卷三", 761911), ("卷四", 58944), ("卷五", 296920)],
    },
    "候補B_ctext_2136684_畿輔叢書本": {
        "res": "2136684",
        "edition": "《畿輔叢書》本《唐兩京城坊攷》＋校補記（黟程鴻詔伯敷）",
        "chapters": [("卷一", 7553049), ("卷二", 4217898), ("卷三", 4075980), ("卷四", 5893599), ("卷五", 598794), ("校補記_程鴻詔", 7024281)],
    },
}


def fetch(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    r.encoding = "utf-8"
    return r.text


def main():
    for dirname, cfg in SETS.items():
        d = os.path.join(BASE, dirname)
        os.makedirs(d, exist_ok=True)
        meta = {
            "source": "Chinese Text Project Wiki",
            "url": f"https://ctext.org/wiki.pl?if=gb&res={cfg['res']}",
            "fetched": "2026-12-30",
            "edition": cfg["edition"],
            "chapters": {},
        }
        for name, ch in cfg["chapters"]:
            html = fetch(f"https://ctext.org/wiki.pl?if=gb&chapter={ch}")
            s = BeautifulSoup(html, "html.parser")
            lines, nsec, npara = [], 0, 0
            for tr in s.select("tr.result"):
                h = tr.find("h3")
                if h:
                    lines.append("## " + h.get_text("", strip=True))
                    nsec += 1
                    continue
                tds = tr.find_all("td", class_="ctext")
                if len(tds) >= 2:
                    t = tds[-1].get_text("", strip=True)
                    if t:
                        lines.append(t)
                        npara += 1
            txt = "\n".join(lines) + "\n"
            open(os.path.join(d, f"{name}.txt"), "w", encoding="utf-8", newline="\n").write(txt)
            meta["chapters"][name] = {
                "chapter_id": ch,
                "url": f"https://ctext.org/wiki.pl?if=gb&chapter={ch}",
                "sections": nsec,
                "paragraphs": npara,
                "chars": len(txt),
                "cjk": len(re.findall(r"[\u3400-\u9fff\uf900-\ufaff]", txt)),
            }
            time.sleep(0.5)
        json.dump(meta, open(os.path.join(d, "source_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(dirname, "done")


if __name__ == "__main__":
    main()
