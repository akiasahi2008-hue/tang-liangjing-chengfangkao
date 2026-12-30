# 唐兩京城坊考 和訳・解説プロジェクト

清・徐松『唐兩京城坊考』（全5巻。巻一〜四＝西京・長安、巻五＝東京・洛陽）の和訳・解説ページ作成プロジェクトです。

- 公開予定URL: https://aki-asahi.com/hobby/史書/唐兩京城坊考/index.html
- リポジトリ: https://github.com/akiasahi2008-hue/tang-liangjing-chengfangkao
- 運用: `AGENTS.md`（役割・絶対ルール・報告形式）、`DESIGN.md`（設計）、`TASKS.md`（工程）

## 重要な注記

- **既訳の存在**: 愛宕元訳註『唐両京城坊攷』（東洋文庫577、平凡社、1994年）が既に刊行されています。本プロジェクトの訳文は既訳から写さず、独自に翻訳します。ページ上にも既訳の存在を明記します。
- **原文表記**: 原文の表記は書き換えません。OCR疑義・異同は校注に列記します。
- **推定同定**: 推定同定を確定のように表示せず、「要確認」「と見られる」等を明記します。
- **認証情報**: 認証情報はファイル・Issue・ログに書きません。FTP認証は環境変数 `FTP_HOST` / `FTP_USER` / `FTP_PASS` のみを使用します。
- **読み取り専用**: ポータル（`../史書.html`）と既存プロジェクト（長安志・洛陽伽藍記ほか）は読み取り専用です。
- **公開承認**: FTPアップロード・commit/pushは所有者（Rikuo）の指示後のみ行います。Phase 0成果物は現時点で未commit・未pushです。

## フォルダ構成

```
唐兩京城坊考/
├─ AGENTS.md / DESIGN.md / TASKS.md   運用・設計・工程
├─ README.md                          本ファイル
├─ PHASE0_REPORT.md                   Phase 0 調査報告（T0-1〜T0-3）
├─ 原文/                              底本候補・対校資料・整形原文
│  ├─ 候補A_識典古籍_連筠簃叢書本/     識典古籍 OCR（連筠簃叢書本）の生データ・暫定整形本文
│  ├─ 候補B_ctext_273359/             ctext Wiki 対校用（5巻）
│  ├─ 候補B_ctext_2136684_畿輔叢書本/   ctext Wiki 対校用（畿輔叢書本＋程鴻詔校補記）
│  ├─ phase0_metrics.json             規模・ノイズ統計
│  └─ phase0_overlap.json             既存出典との重複率
├─ 和訳/                              Phase 1 以降の訳文（現在は空）
├─ 解説/                              Phase 1 以降の解説（現在は空）
├─ scripts/                           Phase 0 取得・整形・統計スクリプト
└─ assets/                            画像等（現在は空）
```

## Phase 0 / Phase 1 の状態

- Phase 0（T0-1〜T0-3）: 完了・commit/push 済み（`089df7a4446119005546bcd3fc83795ab8d73d29`）。詳細は `PHASE0_REPORT.md`。
- Phase 1（T1-1〜T1-2）: 完了・commit/push 済み（`997ba65b5908dd00605c10bd45bd6fb4f60dc200`）。詳細は `PHASE1_REPORT.md`。
- Phase 2（T2-1〜T2-2）: **実装・validate・FTP dry-run まで完了（成果物は未commit・未push）**。詳細は `PHASE2_REPORT.md`。ページは `和訳/index.html`、スクリーンショットは `assets/screenshot_*.png`。
- 底本は未確定。候補A（識典古籍OCR）・候補B1（ctext 273359）を対校資料とする。
- FTP本番アップロード・Phase 2成果物のcommit/pushは所有者指示待ち。

## Phase 1 の主なファイル

```
原文/
├─ 唐兩京城坊考_整形原文.txt / 行対応表.json / 行対応表.csv
├─ 校注.json / 校注_OCR疑義.md / 利用条件記録.md / 詩句分割.json
和訳/
├─ 訳文/巻一.json〜校補記_程鴻詔.json
├─ 唐兩京城坊考_和訳.json / .txt / .md / 訳文統計.json
解説/
├─ 抽出_巻一.json〜抽出_校補記_程鴻詔.json / 抽出_全体.json
├─ GIS対応表_長安.json / 洛陽唐レイヤー材料.json / 北魏参考対応.json
└─ 詩注記.json
```

## スクリプト

```powershell
# Phase 0
python scripts/phase0_build_source.py   # 候補Aの生TSV・暫定整形本文・除去記録を生成
python scripts/phase0_stats.py          # 規模・ノイズ・校補注統計 -> 原文/phase0_metrics.json
python scripts/phase0_overlap.py        # 既存出典との重複率 -> 原文/phase0_overlap.json
python scripts/fetch_ctext_phase0.py    # ctext対校テキストの再取得（任意）

# Phase 1
python scripts/phase1_build_source.py   # B2から整形原文を生成
python scripts/split_lines.py           # 行分割 -> 原文/行対応表.json
python scripts/extract_notes.py         # 校注候補 -> 原文/校注.json
python scripts/extract_poems.py         # 詩注記・詩句分割
python scripts/phase1_extract.py        # 抽出・GIS対応・洛陽材料
python scripts/merge_translation.py     # 和訳JSON統合
python scripts/validate_phase1.py       # Phase 1 検証
python scripts/phase1_report.py         # PHASE1_REPORT.md 生成
```

依存: Python 3.12、`requests`、`beautifulsoup4`、`opencc`、`rapidfuzz`。
