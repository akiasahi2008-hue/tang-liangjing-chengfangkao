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

## Phase 0 の状態

- T0-1（フォルダ構成・README・.gitignore）: 完了（ローカルのみ、未commit）
- T0-2（底本候補の確認・整形原文）: 調査・暫定整形・統計を完了。**底本採用と範囲（張穆校補を含むか）は所有者判断待ち**。
- T0-3（既存出典との重複率・地図連携設計案）: 完了（`PHASE0_REPORT.md` 参照）。
- Phase 1（行分割・全訳・抽出）には未着手。

## スクリプト

```powershell
python scripts/phase0_build_source.py   # 候補Aの生TSV・暫定整形本文・除去記録を生成
python scripts/phase0_stats.py          # 規模・ノイズ・校補注統計 -> 原文/phase0_metrics.json
python scripts/phase0_overlap.py        # 既存出典との重複率 -> 原文/phase0_overlap.json
python scripts/fetch_ctext_phase0.py    # ctext対校テキストの再取得（任意）
```

依存: Python 3.12、`requests`、`beautifulsoup4`、`opencc`。
