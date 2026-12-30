#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""唐兩京城坊考 和訳・解説ページ FTPアップロードスクリプト（ホワイトリスト方式）。

- 宛先: /public_html/hobby/史書/唐兩京城坊考
- 公開対象: 和訳/index.html（→ index.html）と assets/ogp.png（→ assets/ogp.png）のみ。
  原文・和訳JSON・解説JSON・スクリプトはアップロードしない。
- --dry-run: FTPへ接続せず、対象・サイズ・SHA-256・宛先のみ表示。
- 認証情報は環境変数 FTP_HOST / FTP_USER / FTP_PASS / FTP_PORT のみ使用。値は表示しない。
使い方:
  python scripts/ftp_upload_tangliangjing.py --dry-run
"""
from __future__ import annotations

import hashlib
import os
import sys
from ftplib import FTP
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REMOTE_ROOT = "/public_html/hobby/史書/唐兩京城坊考"
WHITELIST = [
    ("index.html", "和訳/index.html", "index.html"),
    ("ogp.png", "assets/ogp.png", "assets/ogp.png"),
]
DEFAULT_TARGETS = ["index.html", "ogp.png"]


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_targets(names):
    allowed = {n: (l, r) for n, l, r in WHITELIST}
    wanted = names or DEFAULT_TARGETS
    out = []
    for name in wanted:
        key = name.replace("\\", "/")
        if key not in allowed:
            raise ValueError(f"公開ホワイトリストにないファイルです: {name}")
        local_rel, remote_rel = allowed[key]
        local_abs = (ROOT / local_rel).resolve()
        if ROOT not in local_abs.parents:
            raise ValueError(f"ローカルパスが作業フォルダ外です: {local_rel}")
        out.append((key, local_abs, REMOTE_ROOT + "/" + remote_rel))
    return out


def print_targets(targets, dry_run):
    print("=== 唐兩京城坊考 和訳・解説ページ FTPアップロード ===" + ("（--dry-run: 接続しません）" if dry_run else ""))
    print(f"宛先ルート: {REMOTE_ROOT}")
    print(f"対象ファイル数: {len(targets)}（ホワイトリスト {len(WHITELIST)} 件中）")
    ok = True
    total = 0
    for name, local_abs, remote_path in targets:
        if not local_abs.is_file():
            print(f"  [NG] {name}: ローカルファイルがありません: {local_abs}")
            ok = False
            continue
        size = local_abs.stat().st_size
        total += size
        print(f"  [OK] {name}")
        print(f"       ローカル: {local_abs.relative_to(ROOT).as_posix()} ({size:,} bytes)")
        print(f"       宛先    : {remote_path}")
        print(f"       SHA-256 : {sha256_of(local_abs)}")
    print(f"  合計サイズ: {total:,} bytes")
    return ok


def get_ftp():
    host, user, pw = os.environ.get("FTP_HOST"), os.environ.get("FTP_USER"), os.environ.get("FTP_PASS")
    port = int(os.environ.get("FTP_PORT", "21"))
    if not host or not user or not pw:
        raise ValueError("FTP認証情報が環境変数 (FTP_HOST/FTP_USER/FTP_PASS) にありません。")
    ftp = FTP()
    ftp.connect(host, port, timeout=30)
    ftp.login(user, pw)
    ftp.encoding = "utf-8"
    return ftp


def ensure_remote_dir(ftp: FTP, full_path: str):
    ftp.cwd("/")
    for part in full_path.strip("/").split("/"):
        try:
            ftp.cwd(part)
        except Exception:
            ftp.mkd(part)
            ftp.cwd(part)


def upload_file(ftp: FTP, local_abs: Path, remote_path: str):
    import io
    rdir, name = remote_path.rsplit("/", 1)
    ensure_remote_dir(ftp, rdir)
    size = local_abs.stat().st_size
    local_sha = sha256_of(local_abs)
    with open(local_abs, "rb") as f:
        ftp.storbinary(f"STOR {name}", f)
    try:
        rsize = ftp.size(remote_path)
    except Exception:
        rsize = None
    # リモート内容を取得して SHA-256 を照合
    buf = io.BytesIO()
    try:
        ftp.retrbinary(f"RETR {name}", buf.write)
        remote_sha = hashlib.sha256(buf.getvalue()).hexdigest()
    except Exception:
        remote_sha = None
    size_ok = (rsize == size)
    sha_ok = (remote_sha == local_sha)
    status = (
        f"SIZE {'一致' if size_ok else '不一致'} (local={size}, remote={rsize}) / "
        f"SHA-256 {'一致' if sha_ok else '不一致'} (local={local_sha}, remote={remote_sha})"
    )
    return size, status, size_ok and sha_ok


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    dry_run = "--dry-run" in args
    names = [a for a in args if not a.startswith("--")]
    unknown = [a for a in args if a.startswith("--") and a != "--dry-run"]
    if unknown:
        print(f"エラー: 不明なオプションです: {unknown}", file=sys.stderr)
        return 2
    try:
        targets = resolve_targets(names)
    except ValueError as e:
        print(f"エラー: {e}", file=sys.stderr)
        return 2
    if not print_targets(targets, dry_run):
        print("エラー: 対象ファイルが揃っていないため中止します。", file=sys.stderr)
        return 1
    if dry_run:
        ready = all(os.environ.get(k) for k in ("FTP_HOST", "FTP_USER", "FTP_PASS"))
        print("FTP接続: なし（dry-run）")
        print(f"認証情報（環境変数）: {'設定あり' if ready else '未設定'}（値は表示しません）")
        print("dry-run 完了: 実際のアップロードは行っていません。")
        return 0
    print("\nFTPサーバーに接続中...")
    try:
        ftp = get_ftp()
    except Exception as e:
        print(f"接続失敗: {type(e).__name__}", file=sys.stderr)
        return 1
    failures = 0
    try:
        for _name, local_abs, remote_path in targets:
            try:
                size, status, ok = upload_file(ftp, local_abs, remote_path)
                print(f"  アップロード完了: {remote_path} ({size:,} bytes) / 検証: {status}")
                if not ok:
                    failures += 1
            except Exception as e:
                failures += 1
                print(f"  [NG] {remote_path}: {type(e).__name__}", file=sys.stderr)
    finally:
        try:
            ftp.quit()
        except Exception:
            pass
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
