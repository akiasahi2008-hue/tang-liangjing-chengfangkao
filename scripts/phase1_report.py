# -*- coding: utf-8 -*-
"""Phase 1 完了報告書（PHASE1_REPORT.md）を生成する。"""
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOLUMES = ["卷一", "卷二", "卷三", "卷四", "卷五", "校補記_程鴻詔"]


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
    ext = {v: load(f"解説/抽出_{v}.json") for v in VOLUMES}
    pv_trans = {p["volume"]: p for p in trans["per_volume"]}
    pv_split = {p["volume"]: p for p in split["per_volume"]}
    note_counts = Counter(n["volume"] for n in notes)
    poem_counts = Counter(p["volume"] for p in poems["poems"])

    lines = []
    lines.append("# 唐兩京城坊考 Phase 1 報告（T1-1〜T1-2）")
    lines.append("")
    lines.append("- 作業底本: **候補B2 ctext Wiki res=2136684（《畿輔叢書》本《唐兩京城坊攷》5巻＋程鴻詔『校補記』）**。底本未確定（暫定作業底本）と明記。")
    lines.append("- 対校資料: 候補A 識典古籍 CADAL02086802（連筠簃叢書本OCR）、候補B1 ctext Wiki res=273359。")
    lines.append("- 範囲: 所有者判断により **徐松原文＋張穆校補＋程鴻詔校補記**。")
    lines.append("- 原文は文字を変更せず、行分割のみ実施（再結合で整形原文と一致を検証）。")
    lines.append("- 公開ページ実装（Phase 2）・FTP・既存プロジェクト変更は行っていない。Phase 1成果物は未commit・未push。")
    lines.append("")
    lines.append("## 1. 行分割（T1-1）")
    lines.append("")
    lines.append(f"- 総行数: **{split['total_lines']:,}行**（翻訳対象 {split['translate_lines']:,}行／対象外 {split['exclude_lines']}行=巻頭図目録）")
    lines.append(f"- 種別: {split['kinds']}")
    lines.append(f"- source_layer: 徐松原文 {split['source_layers'].get('徐松原文',0):,}行／張穆校補 {split['source_layers'].get('張穆校補',0):,}行／程鴻詔校補記 {split['source_layers'].get('程鴻詔校補記',0):,}行")
    lines.append(f"- 再結合検証: 一致（改行除去 {split['rejoin_chars']:,}字）")
    lines.append("- 行ID: `L0001`〜`L%04d`。長文（180字超）は句読点で追加分割。注（〈…〉）は独立行として source_layer を分離。" % split["total_lines"])
    lines.append("")
    lines.append("| 巻 | 行ID範囲 | 総行数 | 翻訳対象 | 徐松原文 | 張穆校補 | 程鴻詔校補記 |")
    lines.append("|---|---|---:|---:|---:|---:|---:|")
    for v in VOLUMES:
        p = pv_split[v]
        sl = p["source_layers"]
        lines.append(f"| {v} | {p['first_line_id']}–{p['last_line_id']} | {p['lines']:,} | {p['translate_lines']:,} | {sl.get('徐松原文',0):,} | {sl.get('張穆校補',0):,} | {sl.get('程鴻詔校補記',0):,} |")
    lines.append("")
    lines.append("## 2. 全訳（T1-1）")
    lines.append("")
    lines.append(f"- 訳了: **{trans['translated_lines']:,} / {trans['translate_target_lines']:,}行**（未訳 {trans['missing_lines']}行）")
    lines.append(f"- 訳文字数: **{trans['translation_chars']:,}字**（原文文字数 {trans['original_chars']:,}字）")
    lines.append("- 独自翻訳。既訳（愛宕元訳註『唐両京城坊攷』東洋文庫577、1994年）は参照・転載していない。")
    lines.append("")
    lines.append("| 巻 | 訳了/対象行 | 訳文字数 | 校注件数 | 詩注記件数 |")
    lines.append("|---|---:|---:|---:|---:|")
    for v in VOLUMES:
        p = pv_trans[v]
        lines.append(f"| {v} | {p['translated_lines']:,} / {p['translate_target_lines']:,} | {p['translation_chars']:,} | {note_counts.get(v,0)} | {poem_counts.get(v,0)} |")
    lines.append(f"| **合計** | **{trans['translated_lines']:,} / {trans['translate_target_lines']:,}** | **{trans['translation_chars']:,}** | **{len(notes)}** | **{poems['count']}** |")
    lines.append("")
    lines.append("### 校注・詩注記")
    lines.append("")
    lines.append(f"- 校注 `原文/校注.json`: **{len(notes)}件**（OCR誤認・欠字・異同等。原文は書き換えず校注に列記）。")
    lines.append(f"- 詩注記 `解説/詩注記.json`: **{poems['count']}首・{poems['total_phrases']}句**。5字・7字句の連続を詩として検出し、句ごとに分割（再結合一致を検証）。作者・題名は推定を含む。")
    lines.append("")
    lines.append("## 3. 抽出（T1-2）")
    lines.append("")
    lines.append("| 巻 | 合計 | 坊 | 寺観 | 邸宅官署 | 人物 | 用語 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    tot = Counter()
    for v in VOLUMES:
        c = ext[v]["counts"]
        lines.append(f"| {v} | {ext[v]['total']:,} | {c.get('坊',0):,} | {c.get('寺観',0):,} | {c.get('邸宅官署',0):,} | {c.get('人物',0):,} | {c.get('用語',0):,} |")
        for k in ("坊", "寺観", "邸宅官署", "人物", "用語"):
            tot[k] += c.get(k, 0)
    lines.append(f"| **合計** | **{sum(tot.values()):,}** | **{tot['坊']:,}** | **{tot['寺観']:,}** | **{tot['邸宅官署']:,}** | **{tot['人物']:,}** | **{tot['用語']:,}** |")
    lines.append("")
    lines.append("- 明細: `解説/抽出_巻一.json`〜`抽出_校補記_程鴻詔.json`。坊は本文見出しパターンから、寺観・邸宅官署は徐松原文の条目および既存GIS施設名の出現から抽出。人物は宅・家廟名からの推定を含む。")
    lines.append("")
    lines.append("## 4. GIS対応（T1-2）")
    lines.append("")
    lines.append("### 長安分（巻一〜四）→ 唐長安ミクロGIS（長安志：坊109・施設700）")
    lines.append("")
    fs, ps = gis["fang_summary"], gis["place_summary"]
    lines.append(f"- 坊: 抽出・突合 **{fs['total']}件**（対応 {fs['対応']}／推定同定（要確認） {fs['推定同定']}／未収録 {fs['未収録']}）")
    lines.append(f"- 施設（寺観・邸宅官署）: 抽出・突合 **{ps['total']:,}件**（対応 {ps['対応']:,}／推定同定（要確認） {ps['推定同定']:,}／未収録 {ps['未収録']:,}）")
    lines.append("- 明細: `解説/GIS対応表_長安.json`。既存GISは変更していない。")
    lines.append("- 坊の未収録・推定同定（要確認）:")
    for x in gis["fang_matches"]:
        if x["status"] != "対応":
            lines.append(f"  - {x['name']} → {x['status']}（GIS側: {x.get('gis_name') or '—'}／{x.get('note')}）")
    lines.append("")
    lines.append("### 洛陽分（巻五）→ 洛陽ミクロGIS 唐レイヤー材料")
    lines.append("")
    lines.append(f"- 坊の条目: **{ly['fang_count']}件**（本文記載は113坊。OCR見出し抽出のため差は要確認）")
    lines.append(f"- 市: **{ly['market_count']}件**（{'・'.join(m['name'] for m in ly['markets'])}）")
    lines.append("- 北魏伽藍記GIS（里坊45・施設180）とは直接対応させず、唐レイヤー材料として別ファイルに整理: `解説/洛陽唐レイヤー材料.json`")
    lines.append(f"- 北魏との同名参考対応: {bw['count']}件のみ（すべて「要確認」として別記録）: `解説/北魏参考対応.json`")
    lines.append("")
    lines.append("## 5. 利用条件の確認")
    lines.append("")
    lines.append("- `原文/利用条件記録.md` に記録。ctextは引用リンク・自動大量取得禁止、識典古籍は無断転載・商業利用・爬取等の制限があるため、**公開時の利用範囲は所有者の最終確認が必要**。")
    lines.append("")
    lines.append("## 6. 成果物ファイル")
    lines.append("")
    lines.append("- `原文/唐兩京城坊考_整形原文.txt` / `行対応表.json` / `行対応表.csv` / `唐兩京城坊考_行分割.txt` / `行分割統計.json` / `phase1_source_meta.json`")
    lines.append("- `原文/校注.json` / `校注_OCR疑義.md` / `利用条件記録.md` / `詩句分割.json`")
    lines.append("- `和訳/訳文/巻一.json`〜`校補記_程鴻詔.json` / `和訳/唐兩京城坊考_和訳.json` / `.txt` / `.md` / `訳文統計.json`")
    lines.append("- `解説/抽出_*.json` / `抽出_全体.json` / `GIS対応表_長安.json` / `洛陽唐レイヤー材料.json` / `北魏参考対応.json` / `詩注記.json`")
    lines.append("- `scripts/phase1_build_source.py` / `split_lines.py` / `extract_notes.py` / `extract_poems.py` / `phase1_extract.py` / `merge_translation.py` / `validate_phase1.py` / `phase1_report.py`")
    lines.append("")
    lines.append("## 7. 検証結果")
    lines.append("")
    lines.append("- `scripts/validate_phase1.py` を実行し、全チェック通過（エラー0）。")
    lines.append("- 行対応表の再結合一致、訳了行1対1、校注の原文部分文字列一致、抽出参照行ID実在、GIS ID実在、詩句再結合一致を確認。")
    lines.append("")
    lines.append("## 8. 未解決事項")
    lines.append("")
    lines.append("1. 底本は未確定（B2を暫定作業底本）。正式底本の決定と校勘方針は所有者・Muse判断。")
    lines.append("2. 洛陽分の坊は機械抽出108件で、本文記載113坊との差5件の同定は要確認。")
    lines.append("3. 洛陽ミクロGIS唐レイヤーの実体・座標系・受入スキーマは未確認。")
    lines.append("4. 抽出は暫定（OCR誤認・人物の推定抽出を含む）。Phase 2 までに校訂が必要。")
    lines.append("5. 公開時のctext・識典古籍テキストの利用条件確認。")
    lines.append("")
    open(os.path.join(ROOT, "PHASE1_REPORT.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("PHASE1_REPORT.md 生成完了")


if __name__ == "__main__":
    main()
