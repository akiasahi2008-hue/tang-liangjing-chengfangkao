# -*- coding: utf-8 -*-
"""Phase 2 T2-2: 和訳/index.html・LICENSE・OGP・FTPスクリプトの検証。"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "和訳" / "index.html"
LICENSE = ROOT / "LICENSE"
OGP = ROOT / "assets" / "ogp.png"
CANONICAL = "https://aki-asahi.com/hobby/史書/唐兩京城坊考/index.html"
VOLUMES = ["卷一", "卷二", "卷三", "卷四", "卷五", "校補記_程鴻詔"]

errors = []
checks = 0


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        errors.append(msg)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    check(HTML_PATH.exists(), "和訳/index.html がありません")
    if not HTML_PATH.exists():
        print("checks=1 errors=1")
        print("ERROR: 和訳/index.html がありません")
        return 1
    raw = HTML_PATH.read_text(encoding="utf-8")
    soup = BeautifulSoup(raw, "html.parser")

    # --- T2-2 head / OGP / canonical / noscript ---
    check(soup.html.get("lang") == "ja", "html langがjaでない")
    title = soup.title.get_text(strip=True) if soup.title else ""
    check("唐兩京城坊考" in title and "和訳" in title, "title不正")
    desc = soup.find("meta", attrs={"name": "description"})
    check(desc is not None and len(desc.get("content", "")) > 80, "description不足")
    check(soup.find("link", rel="canonical") is not None and soup.find("link", rel="canonical").get("href") == CANONICAL, "canonical不正")
    for prop in ("og:type", "og:title", "og:description", "og:url", "og:image", "og:site_name", "og:locale"):
        check(soup.find("meta", attrs={"property": prop}) is not None, f"{prop}なし")
    check(soup.find("meta", attrs={"property": "og:url"}).get("content") == CANONICAL, "og:url不正")
    check(soup.find("meta", attrs={"property": "og:image"}).get("content") == CANONICAL.replace("index.html", "assets/ogp.png"), "og:image不正")
    for name in ("twitter:card", "twitter:title", "twitter:description", "twitter:image"):
        check(soup.find("meta", attrs={"name": name}) is not None, f"{name}なし")
    check(soup.find("meta", attrs={"name": "license"}) is not None, "meta licenseなし")
    noscript = soup.find("noscript")
    check(noscript is not None and "JavaScript" in noscript.get_text(), "noscriptなし")
    check(len(soup.find_all("script", src=True)) == 0, "外部script srcあり（単一HTMLでない）")
    check(len(soup.find_all("link", rel="stylesheet")) == 0, "外部stylesheetあり（単一HTMLでない）")

    # --- T2-1 左窓: 行・層・除外行 ---
    rows = soup.select(".t-row")
    ids = [r.get("id") for r in rows]
    check(len(rows) == 3955, f"t-rowが3955行でない: {len(rows)}")
    check(ids == [f"L{i:04d}" for i in range(1, 3956)], "行アンカーL0001..L3955が連番でない")
    check(all(r.get("data-line-id") == r.get("id") for r in rows), "data-line-idとidが不一致")
    vols = Counter(r.get("data-volume") for r in rows)
    check(all(v in VOLUMES for v in vols), "行のdata-volumeが不正")
    layers = Counter(r.get("data-source-layer") for r in rows)
    check(layers == {"徐松原文": 1913, "張穆校補": 1795, "程鴻詔校補記": 247}, f"source_layer件数不一致: {dict(layers)}")
    check(all(r.select_one(".layer-badge") is not None for r in rows), "layer-badgeのない行がある")
    excluded = [r for r in rows if r.get("data-scope") == "exclude"]
    check(len(excluded) == 10, f"対象外行が10でない: {len(excluded)}")
    check(all("is-excluded" in (r.get("class") or []) for r in excluded), "対象外行のclass不正")
    check(all("翻訳対象外" in r.get_text() and "原文保持のみ" in r.get_text() for r in excluded), "対象外行の明示なし")
    translated = [r for r in rows if r.get("data-scope") == "translate"]
    check(len(translated) == 3945, f"翻訳対象行が3945でない: {len(translated)}")
    check(all(r.select_one(".translation-line") is not None and r.select_one(".translation-line").get_text(strip=True) for r in translated), "訳文のない行がある")
    check(all(r.select_one(".original-inline") is not None for r in rows), "原文表示要素のない行がある")
    # 原文照合（行対応表の原文がHTML内にある）
    split = json.loads((ROOT / "原文" / "行対応表.json").read_text(encoding="utf-8"))["rows"]
    row_by_id = {r["line_id"]: r for r in split}
    for lid in ("L0001", "L0008", "L0009", "L3709", "L3955"):
        el = soup.find(id=lid)
        check(el is not None and row_by_id[lid]["text"] in el.get_text(), f"{lid} の原文がHTMLにない")
    check(soup.select_one("#L0001") is not None and "data-line-id" in soup.select_one("#L0001").attrs, "アンカー#L0001なし")

    # --- 校注・詩注記 ---
    note_els = soup.select(".note-line")
    check(len(note_els) == 23, f"校注要素が23件でない: {len(note_els)}")
    check({n.get("data-note-id") for n in note_els} == {f"N{i:03d}" for i in range(1, 24)}, "校注IDがN001..N023でない")
    poem_els = soup.select(".poem-note")
    check(len(poem_els) == 35, f"詩注記要素が35件でない: {len(poem_els)}")
    check({p.get("data-poem-id") for p in poem_els} == {f"P{i:03d}" for i in range(1, 36)}, "詩注記IDがP001..P035でない")

    # --- 右窓: 解説カード ---
    cards = soup.select(".comm-card")
    check(len(cards) == 18, f"解説カードが18枚でない: {len(cards)}")
    card_ids = {c.get("id") for c in cards}
    check("card-source" in card_ids, "出典カード #card-source なし")
    cats = Counter(c.get("data-cat") for c in cards)
    check(set(cats) == {"intro", "volume", "relation", "geo", "source"}, f"カードカテゴリ不正: {dict(cats)}")
    body_text = soup.select_one("#pane-right").get_text(" ", strip=True)
    for needle in ("2,766", "108", "1,456", "長安志", "洛陽", "要確認", "推定同定", "愛宕元", "底本は未確定", "ctext", "識典古籍", "CC BY-SA 4.0", "独自"):
        check(needle in body_text, f"解説カードに必須語なし: {needle}")
    check("35首" in body_text and "110句" in body_text, "詩注記件数の記載なし")
    check("23件" in body_text, "校注件数の記載なし")

    # --- 操作・ナビゲーション ---
    check(soup.select_one("#volume-select") is not None and len(soup.select("#volume-select option")) == 6, "巻切替select不正")
    check(soup.select_one("#volume-prev") is not None and soup.select_one("#volume-next") is not None, "巻前後ボタンなし")
    check(len(soup.select("#year-jump-select option[data-target-volume]")) >= 6, "巻・見出しジャンプのoptionなし")
    check(len(soup.select("#year-jump-select option")) > 6, "目次見出しオプションなし")
    check(soup.select_one("#toc") is not None, "目次#tocなし")
    check(soup.select_one("#novel-font-range") is not None and soup.select_one("#novel-font-minus") is not None and soup.select_one("#novel-font-plus") is not None, "文字サイズUIなし")
    modes = {b.get("data-mode") for b in soup.select("[data-mode]")}
    check(modes == {"left", "split", "right"}, f"表示モード切替不正: {modes}")
    check(soup.select_one("#btn-sync-toggle") is not None and soup.select_one("#comm-filter-count") is not None, "追従/絞り込みUIなし")
    check(soup.select_one("#year-jump-select") is not None, "巻・見出しジャンプselectなし")

    # --- ポータル・GISリンク ---
    portal = soup.select_one("#portal-back-link")
    check(portal is not None and "史書.html" in portal.get("href", ""), "ポータルへのパンくずなし")
    hrefs = [a.get("href", "") for a in soup.find_all("a")]
    check(any("長安志/map/index.html" in h for h in hrefs), "唐長安ミクロGISリンクなし")
    check(any("洛陽伽藍記/map/index.html" in h for h in hrefs), "洛陽ミクロGISリンクなし")
    check(soup.select_one("#gis-link") is not None and soup.select_one("#gis-link-ly") is not None, "ヘッダーGISリンクIDなし")
    # 行ジャンプ先の実在
    tids = set(ids)
    for a in soup.select("[data-jump-line]"):
        check(a.get("data-jump-line") in tids, f"data-jump-lineの参照先不在: {a.get('data-jump-line')}")

    # --- LICENSE / OGP / FTP ---
    check(LICENSE.exists(), "LICENSEなし")
    lic = LICENSE.read_text(encoding="utf-8") if LICENSE.exists() else ""
    for needle in ("CC BY-SA 4.0", "底本は未確定", "ctext", "識典古籍", "愛宕元", "独自", "利用条件"):
        check(needle in lic, f"LICENSEに必須語なし: {needle}")
    check(OGP.exists(), "assets/ogp.pngなし")
    if OGP.exists():
        with Image.open(OGP) as im:
            check(im.size == (1200, 630) and im.format == "PNG", f"OGP画像が1200x630 PNGでない: {im.size} {im.format}")
    ftp_script = ROOT / "scripts" / "ftp_upload_tangliangjing.py"
    check(ftp_script.exists(), "FTPスクリプトなし")
    fsrc = ftp_script.read_text(encoding="utf-8") if ftp_script.exists() else ""
    check("/public_html/hobby/史書/唐兩京城坊考" in fsrc, "FTP宛先が不正")
    check("--dry-run" in fsrc and "WHITELIST" in fsrc, "FTPホワイトリスト/dry-runなし")
    check("FTP_PASS" in fsrc and not re.search(r"FTP_PASS\s*=\s*['\"][^'\"]+['\"]", fsrc), "FTP認証情報の直書きあり")

    print(f"checks={checks} errors={len(errors)}")
    for e in errors[:50]:
        print("ERROR:", e)
    if errors:
        print(f"... 他 {max(0, len(errors) - 50)} 件")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
