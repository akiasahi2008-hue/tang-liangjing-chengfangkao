# -*- coding: utf-8 -*-
"""Phase 2 T2-1: 解説カード JSON（解説/解説カード.json）を生成する。"""
from __future__ import annotations

import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "解説", "解説カード.json")


def esc(s):
    return html.escape(str(s), quote=True)


def load(rel):
    return json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))


def main():
    split = load("原文/行対応表.json")["stats"]
    trans = load("和訳/唐兩京城坊考_和訳.json")["stats"]
    notes = load("原文/校注.json")["notes"]
    poems = load("解説/詩注記.json")
    gis = load("解説/GIS対応表_長安.json")
    ly = load("解説/洛陽唐レイヤー材料.json")
    bw = load("解説/北魏参考対応.json")
    ext = load("解説/抽出_全体.json")
    ov = load("原文/phase0_overlap.json")
    sl = split["source_layers"]
    fs, ps = gis["fang_summary"], gis["place_summary"]
    cat_counts = ext["counts_by_category"]
    pv = {p["volume"]: p for p in trans["per_volume"]}
    vol_rows = {p["volume"]: p for p in split["per_volume"]}

    def stat(num, label):
        return f'<div class="stat-box"><span class="stat-num">{esc(num)}</span><span class="stat-label">{esc(label)}</span></div>'

    def grid(*items):
        return '<div class="stat-grid">' + "".join(stat(a, b) for a, b in items) + "</div>"

    def vol_card(cid, title, label, text, refs, extra=""):
        v = label
        p = vol_rows[v]
        t = pv[v]
        foot = [{"label": l, "line": lid} for l, lid in refs]
        body = f"<p>{text}</p>" + grid(
            ("{:,}".format(p["lines"]), "総行数"),
            ("{:,}".format(t["translated_lines"]), "訳了行"),
            ("{:,}".format(t["translation_chars"]), "訳文字数"),
            ("{}".format(t["notes"]), "校注"),
            ("{}".format(t["poems"] if "poems" in t else sum(1 for x in poems["poems"] if x["volume"] == v)), "詩注記"),
        )
        if extra:
            body += extra
        return {"id": cid, "category": "volume", "badge": "巻別", "title": title,
                "body_html": body, "row_range": [p["first_line_id"], p["last_line_id"]], "foot": foot}

    cards = []
    cards.append({
        "id": "overview", "category": "intro", "badge": "概要", "title": "『唐兩京城坊考』とは",
        "body_html": (
            "<p>清・徐松（1781–1848）が唐の西京（長安）と東京（洛陽）の宮殿・皇城・坊・施設・水利などを考証した書。全5巻で、巻一〜四が西京（長安）、巻五が東京（洛陽）。道光28年（1848）に靈石楊氏の連筠簃叢書として刊行され、張穆が校補を加えた。</p>"
            "<p>本ページは所有者の判断により <strong>徐松原文＋張穆校補＋程鴻詔『校補記』</strong> を範囲とし、独自の現代日本語訳と解説を付したもの。"
            "作業底本は ctext Wiki の畿輔叢書本（res=2136684）で、<strong>底本は未確定</strong>。識典古籍の連筠簃叢書本OCR（CADAL02086802）と ctext の別本（res=273359）を対校資料としている。</p>"
            + grid(("5巻＋校補記", "構成"), ("3,955行", "総行数"), ("3,945行", "翻訳対象"), ("191,037字", "訳文字数"))
        ),
        "foot": [{"label": "本文冒頭（西京）", "line": "L0008"}, {"label": "東京冒頭", "line": "L2601"}],
    })
    cards.append({
        "id": "howto", "category": "intro", "badge": "読み方", "title": "ページの読み方・行アンカー",
        "body_html": (
            "<p>左窓が和訳本文、右窓が解説カードです。本文の各行をクリック（または Enter）すると、その行の原文と校注・詩注記が開きます。"
            "行IDは <code>L0001</code>〜<code>L3955</code> で、URLの <code>#L####</code> から直接移動できます。</p>"
            "<ul><li><strong>徐松原文</strong>・<strong>張穆校補</strong>・<strong>程鴻詔校補記</strong> は色付きラベルで区別しています。</li>"
            "<li>巻頭の図目録10行は翻訳対象外（原文保持のみ）と明示しています。</li>"
            "<li>文字サイズ（A−／A＋）、表示モード（左右分割・本文のみ・解説のみ）、表示巻の切替、目次、文字列検索（ブラウザ標準）が使えます。</li>"
            "<li>右窓のカードはカテゴリで絞り込めます。本文行をクリックすると該当巻のカードへ追従します。</li></ul>"
        ),
    })
    cards.append({
        "id": "layers", "category": "intro", "badge": "三層区分", "title": "徐松原文・張穆校補・程鴻詔校補記の区別",
        "body_html": (
            "<p>本書の本文は三つの層からなります。データ上も <code>source_layer</code> を持ち、画面でも色とラベルで区別しています。</p>"
            f'<p><span class="layer-badge layer-xusong">徐松原文</span> 本文（{sl.get("徐松原文",0):,}行）。<br>'
            f'<span class="layer-badge layer-zhangmu">張穆校補</span> 底本の〈…〉内に置かれた校補注（{sl.get("張穆校補",0):,}行）。分量が大きく、全体の約8割を占める。<br>'
            f'<span class="layer-badge layer-cheng">程鴻詔校補記</span> 畿輔叢書本に付された別巻の校補記（{sl.get("程鴻詔校補記",0):,}行）。</p>'
            "<p>原文は文字を変更せず、OCRの明らかな疑義は校注に列記しました。</p>"
        ),
        "foot": [{"label": "徐松原文の例", "line": "L0008"}, {"label": "張穆校補の例", "line": "L0009"}, {"label": "程鴻詔校補記の冒頭", "line": "L3709"}],
    })

    cards.append(vol_card(
        "vol-1", "卷一 西京（宮城・皇城・大明宮・興慶宮・三苑）", "卷一",
        "巻一は西京の宮城（太極宮・西内）、皇城、大明宮（東内）、興慶宮（南内）、三苑（西内苑・東内苑・禁苑）を扱います。宮門・殿閣・官署の配置が列挙され、張穆の校補が詳細な考証を加えています。",
        [("宮城", "L0011"), ("皇城", "L0220"), ("大明宮", "L0359"), ("興慶宮", "L0549"), ("三苑", "L0602")],
    ))
    cards.append(vol_card(
        "vol-2", "卷二 西京（外郭城・朱雀門街東第一・第二街）", "卷二",
        "巻二は外郭城の規模・街坊制から始まり、朱雀門街の東側、第一街・第二街の坊と寺観・宅邸を列挙します。長安志との重複が比較的多い巻です。",
        [("外郭城", "L0713"), ("興道坊", "L0752"), ("務本坊", "L0848")],
    ))
    cards.append(vol_card(
        "vol-3", "卷三 西京（皇城東第一〜第三街）", "卷三",
        "巻三は朱雀門街東の第三街（皇城東第一街）、第四街、第五街および東市・曲江・芙蓉園などを扱います。寺観・宅邸の記事が多く、詩注記の引用も豊富です。",
        [("朱雀門街東第三街", "L1013"), ("東市", "L1477")],
    ))
    cards.append(vol_card(
        "vol-4", "卷四 西京（朱雀門街西の諸坊・渠）", "卷四",
        "巻四は長安県が領する朱雀門街西の諸坊を北から南へ列挙し、末尾に龍首渠・黄渠・永安渠・清明渠・漕渠を扱います。唐昌観玉蕊花の詩など著名な記事も含みます。",
        [("光祿坊", "L1865"), ("龍首渠", "L2575"), ("漕渠", "L2591")],
    ))
    cards.append(vol_card(
        "vol-5", "卷五 東京（洛陽：宮城・皇城・上陽宮・神都苑・外郭城・諸渠）", "卷五",
        "巻五は東京（洛陽）を扱います。宮城（紫微城）・皇城・東城・上陽宮・神都苑・外郭城の諸坊、雒渠・通津渠・運渠・漕渠・穀渠・瀘渠・洩城渠・寫口渠を記します。既存4出典との重複は実質0%で独自性が高い巻です。",
        [("東京冒頭", "L2601"), ("宮城", "L2605"), ("外郭城", "L2959"), ("定鼎門", "L2968")],
    ))
    cards.append(vol_card(
        "vol-appendix", "校補記（程鴻詔）", "校補記_程鴻詔",
        "畿輔叢書本に付された程鴻詔（字伯敷）の『唐兩京城坊考校補記』1巻。西京・東京の坊名・門名・施設名などに対する補注・校訂を列挙します。",
        [("校補記冒頭", "L3709")],
    ))

    cards.append({
        "id": "changan-fang", "category": "relation", "badge": "坊制", "title": "長安の坊制（108坊＋2市）",
        "body_html": (
            "<p>本文の記載では、朱雀門街を境に万年県が街東54坊＋東市、長安県が街西54坊＋西市を領し、<strong>あわせて108坊＋2市</strong>とされます。"
            "南北の街・東西の街で区画され、坊内の寺観・宅邸・官署が列挙されます。</p>"
            + grid(("108坊＋2市", "本文記載"), ("108件", "抽出坊"), ("101", "GIS対応"), ("5", "推定同定（要確認）"), ("2", "未収録"))
            + "<p>抽出した坊108件のうち、95件は字形正規化後に長安志GISの坊と完全一致、5件は推定同定（要確認）、2件（光祿坊・□□坊）は未収録です。"
            "推定同定・未収録は確定表示せず「要確認」として扱っています。</p>"
        ),
        "foot": [{"label": "外郭城の記載", "line": "L0713"}, {"label": "興道坊", "line": "L0752"}],
    })
    cards.append({
        "id": "luoyang-fang", "category": "relation", "badge": "坊制", "title": "洛陽の坊制（113坊＋3市）と唐レイヤー材料",
        "body_html": (
            "<p>巻五の本文には「凡坊一百十三市三」とあり、<strong>113坊＋3市</strong>（南市・西市・北市）とされます。"
            "本ページの機械抽出では<strong>108坊</strong>・市3件を唐レイヤー材料として整理しました。本文記載113坊との差5件はOCR見出しの欠損・異同とみられ、<strong>要確認</strong>です。</p>"
            "<p>洛陽ミクロGIS（既存の洛陽伽藍記マップ）は<strong>北魏</strong>の里坊45・施設180を扱うもので、時代も城域・坊制も異なります。そのため唐の坊を北魏グリッドへ直接対応させず、唐レイヤー構築用の材料として別ファイルに整理しています。北魏との同名参考対応は"
            f"{bw['count']}件のみ別記録とし、すべて「要確認」としました。</p>"
            + grid(("113坊＋3市", "本文記載"), (f"{ly['fang_count']}坊", "唐レイヤー材料"), (f"{ly['market_count']}市", "南市・西市・北市"), (f"{bw['count']}件", "北魏同名参考（要確認）"))
        ),
        "foot": [{"label": "外郭城", "line": "L2959"}, {"label": "定鼎門", "line": "L2969"}],
    })
    cards.append({
        "id": "sources-overlap", "category": "relation", "badge": "既存出典", "title": "既存出典との関係（重複率）",
        "body_html": (
            "<p>漢字のみ・OpenCC t2s・文字8-gram包含率（B1全文・校補注を含む）による計測です。「唐→出典」は唐兩京城坊考のn-gramのうち出典に存在する割合。</p>"
            "<table class=\"gis-table\"><thead><tr><th>区分</th><th>長安志</th><th>両京新記</th><th>類編長安志</th><th>洛陽伽藍記</th></tr></thead><tbody>"
            "<tr><td>長安分（巻一〜四）</td><td>17.2%</td><td>1.3%</td><td>5.3%</td><td>0.0%</td></tr>"
            "<tr><td>洛陽分（巻五）</td><td>0.2%</td><td>0.0%</td><td>0.1%</td><td>0.0%</td></tr></tbody></table>"
            "<p>長安分は<strong>長安志との重複が最大（約17%）</strong>ですが、残り約83%は非重複で、類編長安志・両京新記との重複は限定的です。"
            "洛陽分は4出典すべて0.6%以下で、北魏洛陽を扱う洛陽伽藍記との重複は実質0%です。重複する施設・坊はGIS側で出典を突き合わせ、同一同定の重複マーカーを置かない設計としています。</p>"
        ),
        "foot": [{"label": "長安分の例（巻二）", "line": "L0713"}, {"label": "洛陽分の例（巻五）", "line": "L2959"}],
    })

    cards.append({
        "id": "gis-changan", "category": "geo", "badge": "GIS", "title": "唐長安ミクロGISとの対応",
        "body_html": (
            "<p>既存の唐長安ミクロGIS（長安志プロジェクト：坊109・施設700）と突合しました。既存GISは変更せず、対応・推定同定・未収録に区分しています。</p>"
            + grid((str(fs["total"]), "坊の突合"), (str(fs["対応"]), "坊・対応"), (str(fs["推定同定"]), "坊・推定同定（要確認）"), (str(fs["未収録"]), "坊・未収録"))
            + grid((f'{ps["total"]:,}', "施設の突合"), (f'{ps["対応"]:,}', "施設・対応"), (f'{ps["推定同定"]:,}', "施設・推定同定（要確認）"), (f'{ps["未収録"]:,}', "施設・未収録"))
            + "<p>対応＝字形正規化後の完全一致、推定同定＝類似度88%以上（要確認）、未収録＝既存GISに該当なし。施設は寺観・邸宅官署の抽出項目と既存GIS施設名の出現を突合したものです。</p>"
            f'<p><a class="gis-link-btn" href="../長安志/map/index.html" target="_blank" rel="noopener" id="gis-link-card">唐長安ミクロGISを開く ↗</a></p>'
        ),
        "foot": [{"label": "巻二・外郭城", "line": "L0713"}, {"label": "興道坊", "line": "L0752"}],
    })
    cards.append({
        "id": "gis-luoyang", "category": "geo", "badge": "GIS", "title": "洛陽ミクロGIS・唐レイヤー材料",
        "body_html": (
            "<p>洛陽分（巻五）は、既存の洛陽ミクロGIS（洛陽伽藍記マップ：北魏の里坊45・施設180）とは時代が異なるため直接対応させず、<strong>唐レイヤー構築用の材料</strong>として整理しました。</p>"
            + grid((f'{ly["fang_count"]}坊', "唐レイヤー材料"), ("3市", "南市・西市・北市"), (f'{bw["count"]}件', "北魏同名参考（要確認）"))
            + "<p>坊名は本文の見出しパターンから機械抽出したもので、本文記載113坊との差5件は要確認です。北魏伽藍記GISとの同名参考対応も「要確認」として別記録にしています。</p>"
            f'<p><a class="gis-link-btn" href="../洛陽伽藍記/map/index.html" target="_blank" rel="noopener" id="gis-link-ly">洛陽ミクロGIS（北魏レイヤー・参考）を開く ↗</a></p>'
        ),
        "foot": [{"label": "巻五・外郭城", "line": "L2959"}, {"label": "定鼎門", "line": "L2969"}],
    })
    cards.append({
        "id": "extract", "category": "geo", "badge": "抽出", "title": "抽出2,766件の内訳",
        "body_html": (
            "<p>坊・寺観・邸宅官署・人物・用語の5カテゴリで抽出しました。人物は宅・家廟名からの推定を含み、抽出全体が暫定であるため校訂が必要です。</p>"
            + grid((f'{ext["total"]:,}', "合計"), (f'{cat_counts.get("坊",0)}', "坊"), (f'{cat_counts.get("寺観",0)}', "寺観"), (f'{cat_counts.get("邸宅官署",0):,}', "邸宅官署"), (f'{cat_counts.get("人物",0)}', "人物"), (f'{cat_counts.get("用語",0)}', "用語"))
            + "<p>明細は <code>解説/抽出_巻一.json</code>〜<code>抽出_校補記_程鴻詔.json</code> に巻別で保存しています。</p>"
        ),
    })
    cards.append({
        "id": "notes", "category": "source", "badge": "校注", "title": f"校注 {len(notes)}件（OCR疑義・異同）",
        "body_html": (
            f"<p>作業底本B2（ctext 2136684 畿輔叢書本）のOCR疑義・異同を<strong>{len(notes)}件</strong>、校注として列記しました。原文の表記は書き換えず、行クリックで表示される原文の下に校注を表示します。</p>"
            "<p>代表例：「官城」→「宮城」、「南印皇城」→「南即皇城」、「大府寺」→「太府寺」、「高力土宅」→「高力士宅」、「天資九年」→「天寶九載」、「洛湯宮」→「洛陽宮」、「次南□□坊」→坊名欠字 など。"
            "B2はOCRであり、底本の異同・誤認を含むため、確定表示は避け「読み・推定」「根拠」「確度」を併記しています。</p>"
            + grid((str(len(notes)), "校注件数"), ("高", "確度・高"), ("中", "確度・中"), ("低", "確度・低"))
        ),
        "foot": [{"label": "校注の例（官城）", "line": "L0012"}, {"label": "坊名欠字", "line": "L1867"}, {"label": "洛湯宮", "line": "L2606"}],
    })
    cards.append({
        "id": "poems", "category": "source", "badge": "詩注記", "title": f"詩注記 {poems['count']}首・{poems['total_phrases']}句",
        "body_html": (
            f"<p>本文・注に引用された詩のうち、5字・7字句の連続する部分を詩として検出し、<strong>{poems['count']}首・{poems['total_phrases']}句</strong>を句ごとに分割して詩注記を作成しました。原文は変更せず部分文字列を保持し、句の再結合が元の引用部分と一致することを検証しています。</p>"
            "<p>作者・題名は周辺文脈からの推定を含みます（要確認）。各詩の行をクリックすると、原文の下に詩注記（題名・句番号・句）が表示されます。</p>"
        ),
        "foot": [{"label": "唐昌観の詩（劉禹錫）", "line": "L1887"}, {"label": "玄都観の詩", "line": "L1895"}],
    })
    cards.append({
        "id": "source", "category": "source", "badge": "出典・ライセンス", "title": "出典・底本・ライセンス",
        "body_html": (
            "<h4>底本（未確定）</h4>"
            "<p><strong>作業底本：</strong>ctext Wiki『唐兩京城坊考』res=2136684（《畿輔叢書》本《唐兩京城坊攷》5巻＋程鴻詔『校補記』）。<strong>底本は未確定</strong>であり、暫定作業底本です。</p>"
            "<p><strong>対校資料：</strong>識典古籍『唐兩京城坊考』CADAL02086802（連筠簃叢書本OCR・1848年刊）、ctext Wiki res=273359（別本）。</p>"
            "<h4>既訳の存在と独自翻訳</h4>"
            "<p>本書には愛宕元訳註『唐両京城坊攷』（東洋文庫577、平凡社、1994年）という既訳があります。本ページの訳文は既訳から写さず、<strong>独自に翻訳</strong>したものです。既訳の存在はここに明記します。</p>"
            "<h4>翻訳・解説のライセンス</h4>"
            "<p>本プロジェクトで新たに作成した和訳・解説・解説カード・ページデザイン・OGP画像は <a href=\"https://creativecommons.org/licenses/by-sa/4.0/\" target=\"_blank\" rel=\"noopener\">CC BY-SA 4.0</a> で提供します（詳細は <code>LICENSE</code>）。</p>"
            "<h4>利用条件の留保</h4>"
            "<p>ctext は引用時のリンク付記と自動大量取得の禁止を表示し、識典古籍は無断転載・商業利用・爬取等に制限があります。公開時の利用範囲は所有者の最終確認を要します（<code>原文/利用条件記録.md</code>）。原文の表記は変更せず、OCR疑義・異同は校注に列記しています。</p>"
            "<p>本ページの和訳・解説にはAIによる翻訳を含みます。正確な内容は原文を参照してください。</p>"
        ),
    })

    out = {
        "title": "唐兩京城坊考 和訳・解説 解説カード",
        "categories": [
            {"key": "intro", "label": "概要", "css": "cat-intro"},
            {"key": "volume", "label": "巻別", "css": "cat-volume"},
            {"key": "relation", "label": "坊制・既存出典", "css": "cat-relation"},
            {"key": "geo", "label": "抽出・GIS", "css": "cat-geo"},
            {"key": "source", "label": "校注・出典", "css": "cat-source"},
        ],
        "banner": {
            "badge": "清・徐松『唐兩京城坊考』",
            "title": "長安と洛陽の都城を考証した清代の名著を、三層区分で読む",
            "desc": "徐松原文・張穆校補・程鴻詔校補記を色とラベルで区別。左窓は行クリックで原文・校注・詩注記を表示し、右窓は巻別・坊制・既存出典・GIS・校注の解説カードです。",
        },
        "cards": cards,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("cards", len(cards))


if __name__ == "__main__":
    main()
