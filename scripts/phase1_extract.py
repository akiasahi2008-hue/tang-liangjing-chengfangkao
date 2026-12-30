# -*- coding: utf-8 -*-
"""Phase 1 T1-2: 抽出（坊・寺観・邸宅官署・人物・用語）とGIS対応。

方針:
- 坊は本文の見出しパターン（次南○坊・次北○坊・從南第一曰○坊 等）から抽出。
- 寺観・邸宅官署は、徐松原文の条目（句読点で区切った名称句）から抽出。
  張穆校補注は既存GIS施設名と完全一致するものだけを追加（ノイズ抑制）。
- 人物は条目「○宅」「○家廟」等の所有者名から推定抽出（要確認を含む）。
- 用語は固定語彙の出現を抽出。
- 長安分は長安志GIS（坊109・施設700）と突合し 対応／推定同定／未収録 に区分。
- 洛陽分（巻五）は唐洛陽レイヤー材料として整理（北魏GISとは直接対応させない）。
既存プロジェクトは読み取り専用。
"""
from __future__ import annotations

import json
import os
import re
from collections import Counter, OrderedDict

from opencc import OpenCC
from rapidfuzz import fuzz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHISHO = os.path.dirname(ROOT)
ROWS_PATH = os.path.join(ROOT, "原文", "行対応表.json")
OUT_DIR = os.path.join(ROOT, "解説")
CHANGAN_DATA = os.path.join(SHISHO, "長安志", "map", "data")
LUOYANG_DATA = os.path.join(SHISHO, "洛陽伽藍記", "map", "data")
CC = OpenCC("t2s")
VOLUMES = ["卷一", "卷二", "卷三", "卷四", "卷五", "校補記_程鴻詔"]
CATS = ["坊", "寺観", "邸宅官署", "人物", "用語"]


VARIANT_MAP = str.maketrans({
    "寜": "宁", "徳": "德", "臺": "台", "逹": "达", "夀": "寿", "㑹": "会", "逺": "远",
    "懐": "怀", "衞": "卫", "劔": "剑", "龍": "龙", "鳳": "凤", "觀": "观", "樓": "楼",
    "榮": "荣", "華": "华", "興": "兴", "慶": "庆", "聖": "圣", "壽": "寿", "會": "会",
    "達": "达", "遠": "远", "懷": "怀", "宮": "宫", "寧": "宁",
})


def norm(s: str) -> str:
    return CC.convert(s).translate(VARIANT_MAP)


def norm_fang(s: str) -> str:
    s = norm(s)
    return s[:-1] if s.endswith("坊") else s


def load_gis():
    fang = json.load(open(os.path.join(CHANGAN_DATA, "fang.json"), encoding="utf-8"))["fangs"]
    places = json.load(open(os.path.join(CHANGAN_DATA, "places.json"), encoding="utf-8"))["places"]
    ly = json.load(open(os.path.join(LUOYANG_DATA, "fang.json"), encoding="utf-8"))["fang"]
    return fang, places, ly


def build_matchers(fang, places):
    fang_by_norm = {norm_fang(f["name"]): f for f in fang}
    place_by_norm = {}
    for p in places:
        place_by_norm.setdefault(norm(p["name"]), p)
    return fang_by_norm, place_by_norm


FANG_ALIASES = {
    "晋昌": ("进昌", "唐坊名の別表記（晉昌／進昌）と見られる。要確認。"),
    "太宁": ("大宁", "唐坊名の異表記（太寧／大寧）と見られる。要確認。"),
    "怀贞": ("怀真", "長安志GIS側の表記「懐真坊」との異同。唐坊名は懷貞坊とされる。要確認。"),
    "廷祚": ("延祚", "OCR誤認（廷／延）と見られる。唐坊名は延祚坊。要確認。"),
    "颁政": ("颂政", "長安志GIS側の表記「頌政坊」との異同。唐坊名は頒政坊とされる。要確認。"),
}


def gis_match_fang(name, fang_by_norm):
    raw = name if name.endswith("坊") else name + "坊"
    n = norm_fang(raw)
    if n in fang_by_norm:
        f = fang_by_norm[n]
        return {"id": f.get("id"), "name": f["name"], "status": "対応", "confidence": "高", "note": "坊名の字形正規化後に完全一致"}
    if n in FANG_ALIASES and FANG_ALIASES[n][0] in fang_by_norm:
        f = fang_by_norm[FANG_ALIASES[n][0]]
        return {"id": f.get("id"), "name": f["name"], "status": "推定同定", "confidence": "中", "note": FANG_ALIASES[n][1]}
    best = None
    for k, f in fang_by_norm.items():
        if abs(len(k) - len(n)) > 1:
            continue
        sc = fuzz.ratio(k, n)
        if best is None or sc > best[0]:
            best = (sc, f)
    if best and best[0] >= 88:
        f = best[1]
        return {"id": f.get("id"), "name": f["name"], "status": "推定同定", "confidence": "中",
                "note": f"要確認: 文字列類似度{best[0]:.0f}%。OCR異同の可能性あり"}
    return {"id": None, "name": None, "status": "未収録", "confidence": "低", "note": "長安志GISの坊109件に該当なし"}


def gis_match_place(name, place_by_norm):
    n = norm(name)
    if n in place_by_norm:
        p = place_by_norm[n]
        return {"id": p.get("id"), "name": p["name"], "status": "対応", "confidence": "高", "note": "施設名の字形正規化後に完全一致"}
    best = None
    for k, p in place_by_norm.items():
        if abs(len(k) - len(n)) > 1:
            continue
        sc = fuzz.ratio(k, n)
        if best is None or sc > best[0]:
            best = (sc, p)
    if best and best[0] >= 88:
        p = best[1]
        return {"id": p.get("id"), "name": p["name"], "status": "推定同定", "confidence": "中",
                "note": f"要確認: 文字列類似度{best[0]:.0f}%。OCR異同・別表記の可能性あり"}
    return {"id": None, "name": None, "status": "未収録", "confidence": "低", "note": "長安志GISの施設700件に該当なし"}


FANG_HEADER_RE = re.compile(r"(?:次南|次北|次東|次西|其西|街東|街西|從北第[一二三四五六七八九十]+|從南第[一二三四五六七八九十]+曰?)([\u4e00-\u9fff□]{1,4}坊)")
# 条目抽出用（徐松原文の名称句）
ENTRY_SUFFIX = "寺|觀|祠|廟|庵|塔|戒壇|宅|第|家廟|山池院|院|省|監|衛|率府|府|門|殿|樓|亭|橋|渠|池|園|倉|庫|署|局|臺|壇|閣|堂|驛"
ENTRY_RE = re.compile(rf"^([\u4e00-\u9fff]{{2,14}}(?:{ENTRY_SUFFIX}))$")
TEMPLE_SUFFIX = ("寺", "觀", "祠", "廟", "庵", "塔", "戒壇")
STOP_PREFIX = ("其", "此", "本", "故", "舊", "新", "有", "無", "為", "於", "與", "及", "等", "諸", "所", "改", "賜", "入", "出", "自", "在", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "右", "左", "東", "西", "南", "北", "上", "下", "前", "後", "內", "外", "從", "由", "經", "過", "抵", "近", "臨", "對", "隔", "當", "直", "按", "唐", "隋", "漢", "魏", "晉", "宋", "齊", "梁", "陳", "周", "今", "時", "人", "家", "官", "私", "民", "旅", "客", "每", "各", "又", "亦", "仍", "或")
GENERIC = {"寺院", "寺內", "寺中", "寺西", "寺東", "寺南", "寺北", "寺門", "寺前", "寺後", "寺側", "寺塔", "宅內", "宅中", "宅南", "宅北", "宅東", "宅西", "宅門", "私第", "甲第", "宅第", "官舍", "私宅", "本宅", "舊宅", "新宅", "此宅", "其宅", "一宅", "甲宅", "大宅", "小宅", "家宅", "官宅", "公宅", "人宅", "民宅", "住宅", "旅館", "旅舍", "客舍", "庭院", "後院", "前院", "東院", "西院", "南院", "北院", "內院", "別院", "小院", "大院", "官署", "官舍", "南門", "北門", "東門", "西門", "正門", "城門", "坊門", "重門", "外門", "內門", "一門", "二門", "三門", "四門", "中門", "前門", "後門", "大門", "小門", "旁門", "側門", "門外", "門內", "門前", "門上", "門下", "宮門", "殿門"}
TITLE_STRIP = ["尚書左僕射", "尚書右僕射", "尚書", "左僕射", "右僕射", "中書令", "中書侍郎", "侍中", "侍郎", "太子太師", "太子太傅", "太子太保", "太子少師", "太子少傅", "太子少保", "太子賓客", "太師", "太傅", "太保", "司徒", "司空", "節度使", "觀察使", "刺史", "京兆尹", "御史中丞", "御史大夫", "御史", "將軍", "大將軍", "公主", "郡主", "縣主", "皇后", "貴妃", "王", "公", "侯", "伯", "子", "男", "國子祭酒", "國子司業", "秘書監", "少府監", "將作監", "太常卿", "太常少卿", "太府卿", "光祿卿", "檢校", "同中書門下平章事", "平章事", "前", "贈", "檢校司空", "檢校尚書", "員外郎", "郎中", "員外", "校書郎"]
TERMS = ["坊", "里", "市", "街", "宮城", "皇城", "外郭城", "西京", "東京", "東都", "西內", "東內", "南內",
         "太極宮", "大明宮", "興慶宮", "紫微城", "東市", "西市", "南市", "北市", "朱雀門街", "承天門街",
         "定鼎門街", "洛水", "雒水", "漕渠", "通津渠", "運渠", "谷渠", "穀渠", "瀍渠", "泄城渠",
         "永安渠", "清明渠", "黃渠", "龍首渠", "廣通渠", "夾城", "芙蓉園", "曲江池", "十六宅",
         "進奏院", "邸店", "旅館", "佛寺", "道觀", "尼寺", "女冠觀", "家廟", "官署", "官舍", "私第",
         "甲第", "山池", "園林", "倉", "庫", "驛", "橋", "渠", "池", "園"]

# GIS施設名の表記ゆれ（原文→GIS側の表記に寄せるための別名）
PLACE_ALIASES = {
    "鳳皇門": "鳳凰門",
    "玄都觀": "玄都觀",
}


def clean_entry_name(raw: str) -> str:
    """「西南隅，法界尼寺」→「法界尼寺」等。"""
    x = raw.strip("，。、；： ")
    # 位置修飾語を除去
    x = re.sub(r"^(?:西南隅|東南隅|西北隅|東北隅|南門之東|南門之西|北門之東|北門之西|東門之北|西門之北|西門之南|東門之南|十字街[東西南北之]*|橫街之北|橫街之南|街北|街南|街東|街西|坊南|坊北|坊東|坊西|坊內|坊中|半以東|半以西|半以南|半以北|其西|其東|其南|其北|次東|次西|次南|次北)[，、]?", "", x)
    return x.strip("，。、；： ")


def extract_entry_clauses(text: str) -> list[str]:
    out = []
    for sent in re.split(r"[。；]", text):
        for part in re.split(r"[，、]", sent):
            p = part.strip("〈〉「」『』《》 \u3000：:")
            if not p:
                continue
            p = clean_entry_name(p)
            if 2 <= len(p) <= 14 and ENTRY_RE.match(p) and p not in GENERIC:
                out.append(p)
    return out


def person_from_stall(stall: str) -> str | None:
    """「益州溫仁縣令任晃宅」→「任晃」のような所有者名を推定。"""
    if not stall.endswith("宅") and not stall.endswith("家廟"):
        return None
    base = stall[:-1] if stall.endswith("宅") else stall[:-2]
    base = base.strip("，。、；： ")
    # 末尾の官職・封号を除去して人名らしき末尾を取る
    changed = True
    while changed:
        changed = False
        for t in TITLE_STRIP:
            if t and base.endswith(t):
                base = base[:-len(t)]
                changed = True
    # 位置語・一般語の除去
    base = re.sub(r"^(?:西南隅|東南隅|西北隅|東北隅|南門之東|南門之西|北門之東|北門之西|東門之北|西門之北|東門之南|十字街[東西南北之]*|橫街之北|橫街之南|街北|街南|街東|街西|坊南|坊北|坊東|坊西|半以東|半以西|半以南|半以北|本|故|舊|新|其|此|唐|隋|漢|有|為|於|在|居|賜|捨|置|立|廢|移|改|名|曰|云|稱|今|時|人|家|官|私|民|每|各|又|亦|仍|或|及|與|等|諸|所|自|入|出|由|從|經|過|抵|近|臨|對|隔|當|直)+", "", base)
    if 2 <= len(base) <= 4 and not any(ch in base for ch in "之其此本故舊新有無為於與及等諸所改賜入出自然在居置立廢移捨營修建造作而以則皆各每或又亦仍今時人家先後前內外上下"):
        return base
    return None


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = json.load(open(ROWS_PATH, encoding="utf-8"))["rows"]
    by_vol = {v: [r for r in rows if r["volume"] == v and r["scope"] == "translate"] for v in VOLUMES}
    fang, places, ly_fang = load_gis()
    fang_by_norm, place_by_norm = build_matchers(fang, places)
    # GIS施設名の簡体字→元データ
    place_names = [(norm(p["name"]), p) for p in places if len(p["name"]) >= 2]

    all_items = []
    per_volume_stats = {}

    for v in VOLUMES:
        items = OrderedDict()
        region_changan = v in ("卷一", "卷二", "卷三", "卷四", "校補記_程鴻詔")

        def add(cat, name, r, context=None, gis=None, note=""):
            key = (cat, norm(name) if cat != "坊" else norm_fang(name))
            if key not in items:
                items[key] = {
                    "id": None, "category": cat, "name": name, "reading": "",
                    "description": (context or r["text"])[:140],
                    "refs": [r["line_id"]], "source_layers": sorted({r["source_layer"]}),
                    "gis": gis, "note": note,
                }
            else:
                it = items[key]
                if r["line_id"] not in it["refs"]:
                    it["refs"].append(r["line_id"])
                if r["source_layer"] not in it["source_layers"]:
                    it["source_layers"].append(r["source_layer"])

        # 1) 坊（厳密な見出しパターン）
        for r in by_vol[v]:
            for m in FANG_HEADER_RE.finditer(r["text"]):
                nm = m.group(1)
                if not nm.endswith("坊") or any(ch in nm for ch in "一二三四五六七八九十百千第"):
                    continue
                g = gis_match_fang(nm, fang_by_norm) if region_changan and v != "校補記_程鴻詔" else None
                add("坊", nm, r, gis=g)
            # 校補記の坊見出し「興道〈補：…〉」等
            if v == "校補記_程鴻詔":
                for m in re.finditer(r"(?:^|〉)([\u4e00-\u9fff]{2})〈(?:補|校)", r["text"]):
                    nm = m.group(1)
                    if nm not in ("西京", "東京", "長安", "萬年", "河南", "洛陽"):
                        g = gis_match_fang(nm + "坊", fang_by_norm)
                        add("坊", nm + "坊", r, gis=g, note="校補記の坊名見出し（坊字は補った）")

        # 2) 徐松原文（校補記は全文）の条目から寺観・邸宅官署・人物を抽出
        for r in by_vol[v]:
            if r["source_layer"] != "徐松原文" and v != "校補記_程鴻詔":
                continue
            for stall in extract_entry_clauses(r["text"]):
                if stall.endswith(TEMPLE_SUFFIX):
                    g = gis_match_place(stall, place_by_norm) if region_changan and v != "校補記_程鴻詔" else None
                    add("寺観", stall, r, gis=g)
                else:
                    g = gis_match_place(stall, place_by_norm) if region_changan and v != "校補記_程鴻詔" else None
                    add("邸宅官署", stall, r, gis=g)
                pn = person_from_stall(stall)
                if pn:
                    add("人物", pn, r, note="条目の宅・家廟名から抽出（推定を含む）")

        # 3) 長安GIS施設名と完全一致する言及を全行（注含む）から追加
        if region_changan and v != "校補記_程鴻詔":
            for r in by_vol[v]:
                nt = norm(r["text"])
                for pn_norm, p in place_names:
                    if pn_norm in nt:
                        cat = "寺観" if p.get("kind") in ("寺", "観", "祠", "廟", "尼寺", "道観") else "邸宅官署"
                        g = {"id": p.get("id"), "name": p["name"], "status": "対応", "confidence": "高", "note": "既存GIS施設名と完全一致（注を含む言及）"}
                        add(cat, p["name"], r, gis=g, note="GIS施設名の出現")

        # 4) 用語
        for r in by_vol[v]:
            for term in TERMS:
                if term in r["text"]:
                    add("用語", term, r)

        # ID付与・保存
        cat_counts = Counter()
        out_items = []
        for i, it in enumerate(items.values(), 1):
            it["id"] = f"E{i:04d}"
            it["volume"] = v
            cat_counts[it["category"]] += 1
            out_items.append(it)
        obj = {
            "title": f"唐兩京城坊考 抽出（{v}）",
            "volume": v,
            "total": len(out_items),
            "counts": {c: cat_counts.get(c, 0) for c in CATS},
            "items": out_items,
            "note": "作業底本B2の暫定抽出。寺観・邸宅官署は徐松原文の条目と既存GIS施設名の出現から抽出。人物は宅・家廟名からの推定を含む。GISは対応／推定同定（要確認）／未収録に区分。",
        }
        json.dump(obj, open(os.path.join(OUT_DIR, f"抽出_{v}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        per_volume_stats[v] = {"total": len(out_items), "counts": obj["counts"]}
        all_items.extend(out_items)
        print(v, "total", len(out_items), obj["counts"])

    combined = {
        "title": "唐兩京城坊考 抽出（全体）",
        "total": len(all_items),
        "counts_by_volume": per_volume_stats,
        "counts_by_category": dict(Counter(x["category"] for x in all_items)),
        "per_volume_files": [f"解説/抽出_{v}.json" for v in VOLUMES],
        "note": "全体の明細は巻別ファイルに分割。ここでは件数サマリのみ。",
    }
    json.dump(combined, open(os.path.join(OUT_DIR, "抽出_全体.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # 長安GIS対応表（巻一〜四のみ）
    def summarize(rs):
        c = Counter(x["status"] for x in rs)
        return {"total": len(rs), "対応": c.get("対応", 0), "推定同定": c.get("推定同定", 0), "未収録": c.get("未収録", 0)}
    fang_all = [it for it in all_items if it["category"] == "坊" and it["volume"] in ("卷一", "卷二", "卷三", "卷四") and it["gis"]]
    place_all = [it for it in all_items if it["category"] in ("寺観", "邸宅官署") and it["volume"] in ("卷一", "卷二", "卷三", "卷四") and it["gis"]]
    def gis_row(it, with_cat=False):
        g = it["gis"]
        d = {"volume": it["volume"], "name": it["name"], "refs": it["refs"]}
        if with_cat:
            d["category"] = it["category"]
        d.update({"gis_id": g.get("id"), "gis_name": g.get("name"), "status": g.get("status"),
                  "confidence": g.get("confidence"), "note": g.get("note")})
        return d
    fang_rows = [gis_row(it) for it in fang_all]
    place_rows = [gis_row(it, with_cat=True) for it in place_all]
    gis_out = {
        "title": "唐兩京城坊考 → 唐長安ミクロGIS 対応表（長安分・巻一〜四）",
        "target_gis": "../../長安志/map/data/（fang.json 109坊・places.json 700施設）",
        "note": "対応＝字形正規化後の完全一致、推定同定＝類似度88%以上（要確認）、未収録＝既存GISに該当なし。既存プロジェクトは変更しない。",
        "fang_summary": summarize(fang_rows),
        "place_summary": summarize(place_rows),
        "fang_matches": fang_rows,
        "place_matches": place_rows,
    }
    json.dump(gis_out, open(os.path.join(OUT_DIR, "GIS対応表_長安.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("GIS changan fang", gis_out["fang_summary"], "place", gis_out["place_summary"])

    # 洛陽唐レイヤー材料（巻五）
    ly_fang_items = [it for it in all_items if it["category"] == "坊" and it["volume"] == "卷五"]
    market_items = []
    vol5rows = by_vol["卷五"]
    for market in ("南市", "西市", "北市"):
        refs = [r["line_id"] for r in vol5rows if market in r["text"]]
        if refs:
            market_items.append({"name": market, "refs": refs, "note": "唐洛陽の市。北魏伽藍記GISとは時代が異なるため直接対応させない。"})
    east_refs = [r["line_id"] for r in vol5rows if "東市" in r["text"]]
    ly_out = {
        "title": "洛陽ミクロGIS 唐レイヤー材料（巻五・東京）",
        "status": "材料整理のみ（唐洛陽レイヤーは未構築。北魏洛陽とは別座標系で構築する）",
        "source_volume": "卷五",
        "fang_count": len(ly_fang_items),
        "fang_names": [it["name"] for it in ly_fang_items],
        "markets": market_items,
        "market_count": len(market_items),
        "east_market_note": {"refs": east_refs, "note": "「東市」は本文に言及があるが、唐以隋東市為南市故不置東市として唐洛陽の三市には数えない。"},
        "fangs": [{"name": it["name"], "refs": it["refs"], "description": it["description"]} for it in ly_fang_items],
        "note": "本文記載は「坊一百十三・市三」。OCR見出しの機械抽出のため件数は暫定。坊名の異同・欠損は要確認。",
    }
    json.dump(ly_out, open(os.path.join(OUT_DIR, "洛陽唐レイヤー材料.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("Luoyang fangs", len(ly_fang_items), "markets", [m["name"] for m in market_items])

    ly_by_norm = {norm(x["name"].replace("里", "")): x for x in ly_fang}
    refs = []
    for it in ly_fang_items:
        base = norm_fang(it["name"])
        if base in ly_by_norm:
            x = ly_by_norm[base]
            refs.append({"tang_name": it["name"], "beiwei_name": x["name"], "beiwei_id": x.get("id"),
                         "relation": "参考対応（同名）", "confidence": "低",
                         "note": "要確認: 唐洛陽と北魏洛陽は時代・城域・坊制が異なる。同名でも同一位置・同一範囲とは限らない。"})
    ref_out = {
        "title": "唐洛陽坊 → 洛陽伽藍記（北魏）里坊 参考対応",
        "note": "北魏伽藍記GIS（里坊45・施設180）とは直接対応させず、参考対応として別記録。全て要確認。",
        "same_name_candidates": refs,
        "count": len(refs),
    }
    json.dump(ref_out, open(os.path.join(OUT_DIR, "北魏参考対応.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("Beiwei refs", len(refs))


if __name__ == "__main__":
    main()
