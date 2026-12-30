# 唐兩京城坊考 Phase 2 報告（T2-1〜T2-2）

- 実行日: 2026-12-30
- 実装: OpenCode + DeepSeek
- Issue #3 に「着手」コメント済み
- Phase 1成果物: commit・push 済み（`997ba65b5908dd00605c10bd45bd6fb4f60dc200`、TASKS.md T1-1〜T1-2 チェック更新を含む）
- Phase 2成果物: **ローカルのみ・未commit・未push（所有者指示待ち）**
- FTPアップロード: **未実施（--dry-run のみ）**。ポータル・既存プロジェクトは読み取り専用で、変更していない。

---

## T2-1. 和訳・解説ページ実装

### 生成物

- `和訳/index.html`（単一HTML、CSS/JS内蔵、**3,356,753 bytes**）
- `和訳/訳文/巻一.json`〜`校補記_程鴻詔.json`（既存のPhase 1訳文を統合）
- `解説/解説カード.json`（18枚）、`assets/ogp.png`（OGP画像）
- スクリプト: `scripts/build_cards.py`、`scripts/build_page.py`、`scripts/build_ogp.py`、`scripts/validate.py`、`scripts/ftp_upload_tangliangjing.py`
- スタイル: `assets/page.css`（既存プロジェクトと同系統の共通CSS）、`assets/custom.css`（三層区分・詩注記スタイルを追加）

### 左窓（本文）

- **全3,955行**（行ID `L0001`〜`L3955`、各 `id="L####"` が行アンカー）
- 翻訳対象 **3,945行**（現代日本語訳、未訳0）、うち訳文 **191,037字**
- 翻訳対象外 **10行**（巻一・巻五冒頭の図目録）は `翻訳対象外・原文保持のみ` と明示し、原文を表示
- 行クリック（Enter/Space対応）で原文・校注・詩注記を開閉
- **source_layer の三層区分**をデータ属性（`data-source-layer`）・色・ラベルで表示:
  - <span style="color:#1d5a2a">徐松原文</span>: 1,913行
  - <span style="color:#1f4f73">張穆校補</span>: 1,795行
  - <span style="color:#8a4a08">程鴻詔校補記</span>: 247行
- 校注 **23件**（`N001`〜`N023`）を該当行の原文下に表示
- 詩注記 **35首・110句**（`P001`〜`P035`）を検出し、句ごとに分割して該当行の原文下に表示（句の再結合検証済み）
- 巻切替（select・前後ボタン）、目次（全巻＋見出し31件）、見出しジャンプ、文字サイズ（A−／A＋・スライダー80〜140%）、表示モード（左右分割・本文のみ・解説のみ）、左右リサイザー、追従ON/OFF
- ポータルへのパンくず `← 史書ポータルへ戻る`、ヘッダー・フッター・カードから唐長安ミクロGIS／洛陽ミクロGISへリンク
- URLの `#L####` で直接行へ移動可能

### 右窓（解説カード 18枚・5カテゴリ）

- カテゴリ: 概要3枚／巻別6枚（巻一〜五＋校補記）／坊制・既存出典3枚／抽出・GIS3枚／校注・出典3枚
- 主な内容:
  - 概要・読み方・三層区分の説明
  - 巻一〜五・校補記の内容紹介と行数・訳了行・訳文字数・校注件数・詩注記件数
  - 長安の坊制（108坊＋2市）・洛陽の坊制（113坊＋3市）
  - 既存出典との重複率（長安分: 長安志17.2%・類編長安志5.3%・両京新記1.3%・洛陽伽藍記0.0%、洛陽分: 全出典0.6%以下）
  - 抽出 **2,766件**（坊252・寺観327・邸宅官署1,809・人物168・用語210）
  - 長安GIS対応: 坊108件（対応101／推定同定5／未収録2）、施設1,456件（対応594／推定同定20／未収録842）
  - 洛陽唐レイヤー材料: 坊108件・市3（南市・西市・北市）、北魏同名参考1件
  - 校注23件・詩注記35首の解説
  - 出典・底本・ライセンス（**底本未確定**、ctext畿輔叢書本を暫定作業底本、識典古籍OCR・ctext別本で対校、**既訳・愛宕元訳註『唐両京城坊攷』東洋文庫577の存在と独自翻訳**、利用条件の留保、AI翻訳を含む旨）
- 推定同定・未収録・OCR疑義は「要確認」等を明記し、確定表示していない。

---

## T2-2. OGP / canonical / noscript / LICENSE / validate / FTP dry-run

- **OGP/Twitter**: `og:type`・`og:title`・`og:description`・`og:url`・`og:image`（1200×630）・`og:site_name`・`og:locale`、`twitter:card=summary_large_image`・title・description・image を出力
- **canonical**: `https://aki-asahi.com/hobby/史書/唐兩京城坊考/index.html`
- **noscript**: JavaScript無効時も和訳・原文・校注・詩注記・解説カードが読める旨と、対象外10行の説明を表示
- **LICENSE**: `LICENSE` を作成。CC BY-SA 4.0、底本未確定、作業底本ctext 2136684、対校資料（識典古籍CADAL02086802・ctext 273359）、利用条件の留保、既訳（愛宕元訳註）の存在と独自翻訳を明記
- **アイコン・OGP画像**: `assets/ogp.png`（1200×630 PNG、118,381 bytes）を生成
- **validate**: `python scripts/validate.py` → **checks=164、errors=0**
  - 検証項目: 単一HTML（外部CSS/JSなし）、meta/OGP/canonical/noscript、行アンカー3,955連番、翻訳対象3,945・対象外10、source_layer件数、校注23件、詩注記35件、解説カード18枚・必須語（2,766・108・1,456・要確認・愛宕元・底本は未確定・ctext・識典古籍・CC BY-SA 4.0・独自）、操作UI、ポータル・GISリンク、行ジャンプ先実在、LICENSE、OGP画像サイズ、FTPスクリプトのホワイトリスト・dry-run・認証情報非直書き
- **ブラウザ動作確認**: ローカルファイルをブラウザで開き、コンソールエラーなし。行ジャンプ（`L1887`で巻四へ自動切替・原文/詩注記4件表示）、巻切替（巻五）、カテゴリ絞り込み（校注・出典3枚、抽出・GIS3枚）を確認

### FTP dry-run 結果（アップロードなし）

- 宛先ルート: `/public_html/hobby/史書/唐兩京城坊考`
- 対象: ホワイトリスト2件のみ
  - `index.html` ← `和訳/index.html`（3,356,753 bytes）
    - SHA-256: `54bbd4a65e3780ca4f5a37196f9b7509cb1c96f273542e80a62f261c578a262c`
  - `ogp.png` ← `assets/ogp.png`（118,381 bytes）
    - SHA-256: `5531cbd32f011f19b1a8227533352691b4c721891c962fe5b1e24a21b30d8dfa`
- 合計: 3,475,134 bytes
- FTP接続: なし（dry-run）。認証情報（環境変数）: 設定あり（値は表示していません）。

### スクリーンショット（`assets/` に保存）

- `assets/screenshot_01_全体.png` … 初期表示（左右分割・巻一・図目録の対象外表示・右窓概要/巻別カード）
- `assets/screenshot_02_行原文.png` … 行クリックで原文・校注・詩注記を表示（唐昌観の詩、巻四）
- `assets/screenshot_03_出典ライセンス.png` … 校注・出典カテゴリの出典・底本・ライセンスカード
- `assets/screenshot_04_洛陽GIS.png` … 巻五（洛陽）表示と洛陽ミクロGIS唐レイヤー材料カード

---

## 報告形式チェック

- タスク番号: T2-1、T2-2
- 変更・作成ファイル: 上記「生成物」および `PHASE2_REPORT.md`、`LICENSE`、`assets/page.css`、`assets/custom.css`、`assets/ogp.png`、`assets/screenshot_*.png`、`scripts/build_cards.py`、`scripts/build_page.py`、`scripts/build_ogp.py`、`scripts/validate.py`、`scripts/ftp_upload_tangliangjing.py`
- 件数（根拠）: 行3,955（行対応表.json）／訳了3,945・訳文191,037字（和訳JSON）／校注23件（校注.json）／詩注記35首・110句（詩注記.json）／抽出2,766件（抽出_全体.json）／解説カード18枚（解説カード.json）／validate 164 checks・0 errors
- 検証結果とエラー数: validate エラー0、ブラウザコンソールエラーなし、FTP dry-run 成功（接続なし）
- 未解決事項: 所有者によるPhase 2成果物の確認・commit/push判断、公開時テキスト利用条件の最終確認、FTP本番アップロードは所有者指示後。洛陽ミクロGISの唐レイヤー本体・受入スキーマは未確定（材料のみ公開ページに反映）。
