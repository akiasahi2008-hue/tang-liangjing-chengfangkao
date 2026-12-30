# -*- coding: utf-8 -*-
"""Phase 0: 識典古籍『唐兩京城坊考』（連筠簃叢書本 OCR）の生データを整形する。

入力: 原文/候補A_識典古籍_連筠簃叢書本/raw/sd_<chapter_id>.json
出力: 原文/候補A_識典古籍_連筠簃叢書本/
  - 巻一_原文_生.tsv  … 段落ID・生テキスト
  - 巻一_整形本文_暫定.txt … 版心混入の明白な断片のみを機械除去した暫定本文
  - 版心混入_除去記録.tsv … 除去した断片の記録（原文はrawに保持）
  - source_meta.json

注意: 文字の置換・改変は行わない。除去したのは版心・書名・葉次など
明らかに本文でないと判断できる断片のみ。完全な校勘はPhase 1前に行う。
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A_DIR = os.path.join(ROOT, "原文", "候補A_識典古籍_連筠簃叢書本")
RAW_DIR = os.path.join(A_DIR, "raw")

CHAPTERS = [
    ("巻首", "1lb2c1edy0xmn"),
    ("卷一", "1lb2cf5aele04"),
    ("卷二", "1lb2cf7yhuofz"),
    ("卷三", "1lb2cfc8coc9z"),
    ("卷四", "1lb2cfgiyp1yf"),
    ("卷五", "1lb2cfmrre6nb"),
]

# 版心・書名・葉次など、本文でないことが明らかな断片（保守的）。
NOISE_RE = re.compile(
    r"(?:"
    r"[连連莲蓮][筠荺][^\s。，：；！？]{0,5}(?:丛书|叢書)?[：。]?"
    r"|(?:灵|靈|炅|医)[后後石][杨楊][氏氏][栞乘利栗叶衰案郞邸]?[：。]?"
    r"|[灵靈]石[杨楊][氏氏][栞乘利栗叶衰案]?[：。]?"
    r"|[杨楊][氏氏][栞乘利栗叶衰案琴形]"
    r"|唐[两雨兩]京[^\s。，]{0,6}坊[^\s。，]{0,3}考[^\s。，]{0,4}卷[一二三四五][^，。]{0,4}[。：]?"
    r"|唐[两雨兩]京[^\s。，]{0,6}考[^\s。，]{0,4}卷[一二三四五][^，。]{0,4}[。：]?"
    r"|[^\s。，]{0,3}[筠荺][簃箱葭笳篍移怀灇藏管籀稼篙][^\s。，]{0,3}(?:丛书|叢書)[：。]?"
    r")"
)


def char_stats(s):
    cjk = re.findall(r"[\u3400-\u9fff\uf900-\ufaff]", s)
    return {"chars": len(s), "cjk": len(cjk)}


def main():
    meta = {
        "source": "識典古籍",
        "book_url": "https://www.shidianguji.com/book/CADAL02086802",
        "book_id": "CADAL02086802",
        "edition": "連筠簃叢書本（清道光28年/1848年刊）OCR",
        "fetched": "2026-12-30",
        "extraction": "ブラウザで各巻ページを表示し、本文段落 p.i4upjN9E の innerText を取得",
        "text_warning": "文字はすべてOCR結果。原文の表記は変更していない。整形本文は明白な版心混入のみ除去した暫定版。",
        "chapters": {},
    }
    log_rows = []
    for name, cid in CHAPTERS:
        raw_path = os.path.join(RAW_DIR, f"sd_{cid}.json")
        data = json.load(open(raw_path, encoding="utf-8"))
        paras = data["paragraphs"]
        raw_text = "\n".join(paras)
        # 1段落内の明白な版心断片のみ除去（段落の前後空白は整える）
        cleaned_paras = []
        removed_total = 0
        for i, p in enumerate(paras):
            c = NOISE_RE.sub("", p)
            c = re.sub(r"^[、，。：；\s]+", "", c)
            c = re.sub(r"[、，\s]+$", "", c)
            if c != p:
                removed_total += len(p) - len(c)
                log_rows.append((name, i, cid, p, c, p.replace(c, "", 1) if c and c in p else ""))
            if c:
                cleaned_paras.append(c)
        clean_text = "\n".join(cleaned_paras)
        # TSV（生）
        with open(os.path.join(A_DIR, f"{name}_原文_生.tsv"), "w", encoding="utf-8", newline="\n") as f:
            f.write("para_id\ttext\n")
            for i, p in enumerate(paras):
                f.write(f"{i:04d}\t{p}\n")
        # 暫定整形本文
        with open(os.path.join(A_DIR, f"{name}_整形本文_暫定.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(clean_text + "\n")
        meta["chapters"][name] = {
            "chapter_id": cid,
            "url": f"https://www.shidianguji.com/book/CADAL02086802/chapter/{cid}",
            "paragraphs": len(paras),
            "raw": char_stats(raw_text),
            "cleaned": char_stats(clean_text),
            "noise_removed_chars": removed_total,
            "noise_keyword_paragraphs_raw": sum(1 for p in paras if NOISE_RE.search(p)),
            "noise_keyword_paragraphs_cleaned": sum(1 for p in cleaned_paras if NOISE_RE.search(p)),
        }
    with open(os.path.join(A_DIR, "版心混入_除去記録.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("volume\tpara_id\tchapter_id\traw_text\tcleaned_text\n")
        for row in log_rows:
            f.write("\t".join(str(x).replace("\t", " ") for x in row[:4]) + "\n")
    json.dump(meta, open(os.path.join(A_DIR, "source_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("done", {k: (v["paragraphs"], v["raw"]["chars"], v["cleaned"]["chars"]) for k, v in meta["chapters"].items()})


if __name__ == "__main__":
    main()
