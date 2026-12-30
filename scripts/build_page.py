# -*- coding: utf-8 -*-
"""Phase 2 T2-1: 和訳/index.html（唐兩京城坊考 和訳・解説ページ）を生成する。"""
from __future__ import annotations

import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "和訳" / "index.html"

SITE_BASE = "https://aki-asahi.com/hobby/史書/唐兩京城坊考/"
CANONICAL = SITE_BASE + "index.html"
OGP_IMAGE = SITE_BASE + "assets/ogp.png"
PORTAL = "../史書.html"
GIS_CHANGAN = "../長安志/map/index.html"
GIS_LUOYANG = "../洛陽伽藍記/map/index.html"

VOLUMES = ["卷一", "卷二", "卷三", "卷四", "卷五", "校補記_程鴻詔"]
VOL_DISPLAY = {"校補記_程鴻詔": "校補記（程鴻詔）"}
LAYER_LABEL = {"徐松原文": "徐松原文", "張穆校補": "張穆校補", "程鴻詔校補記": "程鴻詔校補記"}
LAYER_CLASS = {"徐松原文": "layer-xusong", "張穆校補": "layer-zhangmu", "程鴻詔校補記": "layer-cheng"}
EXCLUDED_LABEL = {"map": "巻頭の図目録（原文保持のみ）"}


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def line_to_idx(lid: str) -> int:
    return int(lid[1:]) - 1


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def wrap_translation(text: str) -> str:
    out = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "〔":
            j = text.find("〕", i + 1)
            if j != -1:
                inner = text[i:j + 1]
                cls = "mama-note" if "原文ママ" in inner else "ocr-supp"
                title = "原文ママ（OCR原文のまま）" if cls == "mama-note" else "訳者によるOCR補読・推定"
                out.append(f'<span class="{cls}" title="{title}">{html.escape(inner, quote=False)}</span>')
                i = j + 1
                continue
        elif ch == "（":
            j = text.find("）", i + 1)
            if j != -1:
                inner = text[i:j + 1]
                out.append(f'<span class="tr-gloss" title="訳者による補足">{html.escape(inner, quote=False)}</span>')
                i = j + 1
                continue
        out.append(html.escape(ch, quote=False))
        i += 1
    return "".join(out)


def load_data() -> dict:
    d = {}
    split = load_json(ROOT / "原文" / "行対応表.json")
    tr = load_json(ROOT / "和訳" / "唐兩京城坊考_和訳.json")
    tr_map = {r["line_id"]: r for r in tr["rows"]}
    notes = load_json(ROOT / "原文" / "校注.json")["notes"]
    notes_by_line = {}
    for n in notes:
        notes_by_line.setdefault(n["line_id"], []).append(n)
    poems = load_json(ROOT / "解説" / "詩注記.json")["poems"]
    poems_by_line = {}
    for p in poems:
        poems_by_line.setdefault(p["line_id"], []).append(p)

    rows = []
    for r in split["rows"]:
        t = tr_map.get(r["line_id"])
        rows.append({
            "line_id": r["line_id"], "volume": r["volume"], "volume_label": r["volume"],
            "para_no": r["para_no"], "kind": r["kind"], "scope": r["scope"],
            "source_layer": r["source_layer"], "original": r["text"],
            "translation": t["translation"] if t else None,
        })
    d["rows"] = rows
    d["split"] = split
    d["tr"] = tr
    d["notes"] = notes
    d["notes_by_line"] = notes_by_line
    d["poems"] = poems
    d["poems_by_line"] = poems_by_line
    d["cards"] = load_json(ROOT / "解説" / "解説カード.json")
    d["page_css"] = (ROOT / "assets" / "page.css").read_text(encoding="utf-8")
    d["custom_css"] = (ROOT / "assets" / "custom.css").read_text(encoding="utf-8")
    d["section_starts"] = [(r["line_id"], r["translation"] or r["original"]) for r in rows if r["kind"] == "h2"]
    return d


def note_html(n: dict) -> str:
    conf = f'（確度: {esc(n.get("confidence", ""))}）' if n.get("confidence") else ""
    return (
        f'<div class="note-line" id="note-{esc(n["id"])}" data-note-id="{esc(n["id"])}">'
        f'<span class="note-id">校注 {esc(n["id"])}</span>'
        f'<span class="note-type">{esc(n.get("type", ""))}</span>'
        f'<span class="note-reading">読み: {esc(n.get("reading", ""))}</span>'
        f'<br><span class="note-basis">根拠: {esc(n.get("basis", ""))} {conf}</span>'
        f'<br><span class="note-basis">訳注: {esc(n.get("translation_note", ""))}</span>'
        '</div>'
    )


def poem_html(p: dict) -> str:
    author = f'（{esc(p["author"])}）' if p.get("author") else ""
    phrases = "　".join(f'{ph["no"]}. {esc(ph["text"])}{esc(ph.get("punct", ""))}' for ph in p["phrases"])
    conf = "・要確認" if p.get("confidence") == "低" else ""
    return (
        f'<div class="poem-note" id="poem-{esc(p["id"])}" data-poem-id="{esc(p["id"])}">'
        f'<span class="poem-id">詩注記 {esc(p["id"])}</span>'
        f'<span class="poem-title">{esc(p["title"])}{author}</span>'
        f'<span class="poem-conf">{esc(conf)}</span>'
        f'<br><span class="poem-phrases">{phrases}</span>'
        f'<br><span class="poem-basis">根拠: 5字・7字句の連続から検出（{esc(p["line_id"])}）。作者・題名は推定を含む{sys_note(conf)}。</span>'
        '</div>'
    )


def sys_note(conf):
    return "（要確認）" if conf else "（要確認）"


def render_volume_block(vol: str, rows: list[dict], data: dict) -> str:
    parts = [f'<section class="volume-block" data-volume="{esc(vol)}" id="vol-{VOLUMES.index(vol)+1}">']
    sec_starts = {lid: label for lid, label in data["section_starts"]}
    for r in rows:
        lid = r["line_id"]
        idx = line_to_idx(lid)
        kind, scope, layer = r["kind"], r["scope"], r["source_layer"]
        lcls = LAYER_CLASS.get(layer, "layer-xusong")
        classes = ["t-row", lcls]
        if kind == "h2":
            classes += ["is-heading", "is-section-title", "is-volume-title"]
        elif scope == "exclude":
            classes += ["is-excluded"]
        else:
            classes += ["is-prose"]
        attrs = [
            f'id="{lid}"', f'class="{" ".join(classes)}"', f'data-row-idx="{idx}"',
            f'data-line-id="{lid}"', f'data-kind="{kind}"', f'data-scope="{scope}"',
            f'data-source-layer="{esc(layer)}"', f'data-volume="{esc(vol)}"',
        ]
        badge = f'<span class="layer-badge {lcls}" title="出典層: {esc(layer)}">{esc(LAYER_LABEL.get(layer, layer))}</span>'
        if scope == "translate":
            trans_html = wrap_translation(r["translation"] or "")
            orig_html = html.escape(r["original"], quote=False)
            notes_html = "".join(note_html(n) for n in data["notes_by_line"].get(lid, []))
            poems_html = "".join(poem_html(p) for p in data["poems_by_line"].get(lid, []))
            parts.append(
                f'<div {" ".join(attrs)}>'
                f'<p class="translation-line" tabindex="0" role="button" aria-expanded="false">{badge} {trans_html}</p>'
                f'<div class="original-inline"><span class="orig-label">原文</span>{badge} '
                f'<span class="orig-text">{orig_html}</span>{notes_html}{poems_html}</div>'
                '</div>'
            )
        else:
            reason = EXCLUDED_LABEL.get(kind, "翻訳対象外（原文保持のみ）")
            parts.append(
                f'<div {" ".join(attrs)}>'
                '<div class="excluded-head"><span class="excluded-badge">翻訳対象外・原文保持のみ</span>'
                f'<span class="excluded-reason">{esc(reason)}</span></div>'
                f'<div class="original-inline is-open"><span class="orig-label">原文</span>{badge} '
                f'<span class="orig-text">{html.escape(r["original"], quote=False)}</span></div>'
                '</div>'
            )
    parts.append("</section>")
    return "\n".join(parts)


def build_toc(data: dict) -> str:
    rows_by_vol = {}
    for r in data["rows"]:
        rows_by_vol.setdefault(r["volume"], []).append(r)
    sec_by_vol = {}
    for lid, label in data["section_starts"]:
        vol = next(r["volume"] for r in data["rows"] if r["line_id"] == lid)
        sec_by_vol.setdefault(vol, []).append((lid, label))
    line_count = len(data["rows"])
    total_target = sum(1 for r in data["rows"] if r["scope"] == "translate")
    parts = [
        '<details class="toc-details" id="toc" open>',
        f'<summary>目次（全{len(VOLUMES)}巻・全{line_count:,}行／翻訳対象{total_target:,}行）</summary>',
        '<div class="toc-inner"><ol class="toc-chapters">',
    ]
    for vol in VOLUMES:
        vr = rows_by_vol[vol]
        first, last = vr[0]["line_id"], vr[-1]["line_id"]
        label = VOL_DISPLAY.get(vol, vol)
        parts.append("<li><div class=\"toc-chapter-row\">")
        parts.append(f'<a class="toc-chapter-link" href="#{first}" data-jump-line="{first}">{esc(label)}</a>')
        parts.append(f'<span class="toc-count">{len(vr)}行（{first}–{last}）</span></div>')
        secs = sec_by_vol.get(vol, [])
        if secs:
            parts.append('<div class="toc-section-row"><span class="toc-sub-label">見出し</span><span class="toc-subs">')
            for lid, slabel in secs:
                parts.append(f'<a href="#{lid}" data-jump-line="{lid}">{esc(slabel.replace("○", "").replace("△", ""))}</a>')
            parts.append("</span></div>")
        parts.append("</li>")
    parts.append("</ol></div></details>")
    return "\n".join(parts)


def build_select_options(data: dict) -> str:
    rows_by_vol = {}
    for r in data["rows"]:
        rows_by_vol.setdefault(r["volume"], []).append(r)
    opts = ['<option value="">巻・見出しへ移動…</option>', '<optgroup label="巻">']
    for vol in VOLUMES:
        vr = rows_by_vol[vol]
        opts.append(f'<option value="{vr[0]["line_id"]}" data-target-volume="{esc(vol)}">{esc(VOL_DISPLAY.get(vol, vol))}（{len(vr)}行）</option>')
    opts.append("</optgroup>")
    sec_by_vol = {}
    for lid, label in data["section_starts"]:
        vol = next(r["volume"] for r in data["rows"] if r["line_id"] == lid)
        sec_by_vol.setdefault(vol, []).append((lid, label))
    for vol in VOLUMES:
        if vol in sec_by_vol:
            opts.append(f'<optgroup label="{esc(VOL_DISPLAY.get(vol, vol))} の見出し">')
            for lid, label in sec_by_vol[vol]:
                opts.append(f'<option value="{lid}" data-target-volume="{esc(vol)}">{esc(label.replace("○", "").replace("△", ""))}（{lid}）</option>')
            opts.append("</optgroup>")
    return "\n".join(opts)


def build_volume_nav(data: dict) -> str:
    rows_by_vol = {}
    for r in data["rows"]:
        rows_by_vol.setdefault(r["volume"], []).append(r)
    opts = []
    for vol in VOLUMES:
        vr = rows_by_vol[vol]
        opts.append(f'<option value="{esc(vol)}">{esc(VOL_DISPLAY.get(vol, vol))}（全{len(vr)}行）</option>')
    return (
        '<div class="volume-nav" id="volume-nav"><label for="volume-select">表示巻</label>'
        '<select id="volume-select" aria-label="表示する巻を選択">' + "".join(opts) + '</select>'
        '<button type="button" id="volume-prev">← 前の巻</button>'
        '<button type="button" id="volume-next">次の巻 →</button>'
        '<span class="volume-status" id="volume-status"></span></div>'
    )


def render_cards(data: dict) -> str:
    cards_doc = data["cards"]
    cat_meta = {c["key"]: c for c in cards_doc["categories"]}
    parts = []
    for c in cards_doc["cards"]:
        cat = c["category"]
        css = cat_meta.get(cat, {}).get("css", "cat-intro")
        attrs = [f'class="comm-card"', f'data-cat="{esc(cat)}"', f'data-card-id="{esc(c["id"])}"', f'id="card-{esc(c["id"])}"']
        if c.get("row_range"):
            a, b = line_to_idx(c["row_range"][0]), line_to_idx(c["row_range"][1])
            attrs.append(f'data-row-range="{a}-{b}"')
        foot = ""
        if c.get("foot"):
            btns = "".join(f'<button type="button" class="jump-text-btn" data-jump-line="{esc(f["line"])}">{esc(f["label"])} ↗</button>' for f in c["foot"] if f.get("line"))
            foot = f'<div class="comm-card-foot">{btns}</div>'
        parts.append(
            f'<section {" ".join(attrs)}><div class="comm-card-head"><span class="comm-cat-badge {css}">{esc(c.get("badge", ""))}</span>'
            f'<h3 class="comm-card-title">{esc(c["title"])}</h3></div><div class="comm-card-body">{c.get("body_html", "")}</div>{foot}</section>'
        )
    return "\n".join(parts)


MAIN_JS = r"""
(function() {
  function init() {
    var body = document.body;
    var VOLS = Array.prototype.slice.call(document.querySelectorAll('.volume-block'));
    var VOL_LABELS = VOLS.map(function(b) { return b.getAttribute('data-volume'); });
    var volSelect = document.getElementById('volume-select');
    var volPrev = document.getElementById('volume-prev');
    var volNext = document.getElementById('volume-next');
    var volStatus = document.getElementById('volume-status');
    var currentVol = null;

    function rowsInVol(vol) {
      var b = VOLS.find(function(x) { return x.getAttribute('data-volume') === vol; });
      return b ? b.querySelectorAll('.t-row').length : 0;
    }
    function showVolume(vol, opts) {
      opts = opts || {};
      if (VOL_LABELS.indexOf(vol) === -1) vol = VOL_LABELS[0];
      currentVol = vol;
      body.classList.add('is-volume-mode');
      VOLS.forEach(function(b) { b.classList.toggle('is-active', b.getAttribute('data-volume') === vol); });
      if (volSelect) volSelect.value = vol;
      if (volStatus) volStatus.textContent = '表示中: ' + vol + '（全' + rowsInVol(vol) + '行）';
      try { localStorage.setItem('tljVolume', vol); } catch (e) {}
      if (!opts.noScroll) {
        var active = VOLS.find(function(x) { return x.getAttribute('data-volume') === vol; });
        if (active) active.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
      if (!opts.noHash) {
        var active = VOLS.find(function(x) { return x.getAttribute('data-volume') === vol; });
        if (active) { var first = active.querySelector('.t-row'); if (first) { try { history.replaceState(null, '', '#' + first.getAttribute('data-line-id')); } catch (e) {} } }
      }
    }
    function volOfRow(el) { var block = el && el.closest ? el.closest('.volume-block') : null; return block ? block.getAttribute('data-volume') : null; }
    function revealRow(el, smooth) {
      if (!el) return;
      var vol = volOfRow(el);
      if (vol && vol !== currentVol) showVolume(vol, { noScroll: true, noHash: true });
      el.scrollIntoView({ behavior: smooth === false ? 'auto' : 'smooth', block: 'center' });
    }
    function jumpToLine(lid) {
      if (!lid) return;
      var el = document.getElementById(lid);
      if (!el) return;
      if (el.classList.contains('t-row')) {
        revealRow(el, true);
        document.querySelectorAll('.t-row.is-jump-highlight').forEach(function(x) { x.classList.remove('is-jump-highlight'); });
        void el.offsetWidth; el.classList.add('is-jump-highlight');
        setTimeout(function() { el.classList.remove('is-jump-highlight'); }, 2200);
        try { history.replaceState(null, '', '#' + lid); } catch (e) {}
      }
    }
    if (volSelect) volSelect.addEventListener('change', function() { showVolume(volSelect.value, {}); });
    if (volPrev) volPrev.addEventListener('click', function() { var i = VOL_LABELS.indexOf(currentVol); if (i > 0) showVolume(VOL_LABELS[i - 1], {}); });
    if (volNext) volNext.addEventListener('click', function() { var i = VOL_LABELS.indexOf(currentVol); if (i >= 0 && i < VOL_LABELS.length - 1) showVolume(VOL_LABELS[i + 1], {}); });

    var initialHash = (window.location.hash || '').replace('#', '');
    var initialSaved = null;
    try { initialSaved = localStorage.getItem('tljVolume'); } catch (e) {}
    if (initialHash && document.getElementById(initialHash) && document.getElementById(initialHash).classList.contains('t-row')) {
      var target = document.getElementById(initialHash);
      showVolume(volOfRow(target), { noScroll: true, noHash: true });
      revealRow(target, false);
    } else {
      var startVol = (initialSaved && VOL_LABELS.indexOf(initialSaved) !== -1) ? initialSaved : VOL_LABELS[0];
      showVolume(startVol, { noScroll: true });
    }
    window.addEventListener('hashchange', function() {
      var lid = (window.location.hash || '').replace('#', '');
      if (lid && document.getElementById(lid)) jumpToLine(lid);
    });

    var rows = Array.prototype.slice.call(document.querySelectorAll('.t-row'));
    rows.forEach(function(row) {
      var p = row.querySelector('.translation-line');
      var box = row.querySelector('.original-inline');
      if (!p || !box) return;
      p.addEventListener('click', function(e) {
        if (e.target && e.target.closest && e.target.closest('a, button')) return;
        var open = box.classList.contains('is-open');
        document.querySelectorAll('.original-inline.is-open').forEach(function(x) { if (!x.closest('.is-excluded')) x.classList.remove('is-open'); });
        document.querySelectorAll('.translation-line.is-active').forEach(function(x) { x.classList.remove('is-active'); x.setAttribute('aria-expanded', 'false'); });
        if (!open) { box.classList.add('is-open'); p.classList.add('is-active'); p.setAttribute('aria-expanded', 'true'); }
      });
      p.addEventListener('keydown', function(e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); p.click(); } });
    });

    var range = document.getElementById('novel-font-range');
    var minus = document.getElementById('novel-font-minus');
    var plus = document.getElementById('novel-font-plus');
    if (range && minus && plus) {
      var FONT_KEY = 'tljHtmlFontPct';
      var MIN = 80, MAX = 140, STEP = 5;
      var applyFont = function(pct) {
        pct = Math.round(pct / STEP) * STEP; if (pct < MIN) pct = MIN; if (pct > MAX) pct = MAX;
        range.value = String(pct); document.documentElement.style.fontSize = pct + '%';
        try { localStorage.setItem(FONT_KEY, String(pct)); } catch (e) {}
      };
      var savedFont = parseInt(localStorage.getItem(FONT_KEY), 10);
      applyFont((!isNaN(savedFont) && savedFont >= MIN && savedFont <= MAX) ? savedFont : 100);
      range.addEventListener('input', function() { applyFont(parseInt(range.value, 10)); });
      minus.addEventListener('click', function() { applyFont(parseInt(range.value, 10) - STEP); });
      plus.addEventListener('click', function() { applyFont(parseInt(range.value, 10) + STEP); });
    }

    var modeBtns = document.querySelectorAll('[data-mode]');
    var paneLeft = document.getElementById('pane-left');
    var paneRight = document.getElementById('pane-right');
    var paneLeftBody = paneLeft ? paneLeft.querySelector('.pane-body') : null;
    var paneRightBody = paneRight ? paneRight.querySelector('.pane-body') : null;
    var resizer = document.getElementById('split-resizer');
    var workspace = document.querySelector('.split-workspace');
    var syncBtn = document.getElementById('btn-sync-toggle');
    var jumpSelect = document.getElementById('year-jump-select');
    var MODE_KEY = 'tljViewMode';
    var currentMode = 'split';
    var syncEnabled = true;
    function setViewMode(mode) {
      if (mode !== 'left' && mode !== 'split' && mode !== 'right') mode = 'split';
      currentMode = mode;
      body.classList.remove('mode-left', 'mode-split', 'mode-right');
      body.classList.add('mode-' + mode);
      modeBtns.forEach(function(btn) { var m = btn.getAttribute('data-mode'); var active = (m === mode); btn.classList.toggle('is-active', active); btn.setAttribute('aria-pressed', active ? 'true' : 'false'); });
      try { localStorage.setItem(MODE_KEY, mode); } catch (e) {}
    }
    modeBtns.forEach(function(btn) { btn.addEventListener('click', function() { setViewMode(btn.getAttribute('data-mode')); }); });
    document.querySelectorAll('[data-set-mode]').forEach(function(btn) { btn.addEventListener('click', function() { setViewMode(btn.getAttribute('data-set-mode')); }); });
    try { var savedMode = localStorage.getItem(MODE_KEY); setViewMode((savedMode === 'left' || savedMode === 'split' || savedMode === 'right') ? savedMode : 'split'); } catch (e) { setViewMode('split'); }

    if (resizer && paneLeft && workspace) {
      var dragging = false;
      resizer.addEventListener('mousedown', function(e) { if (currentMode !== 'split') return; dragging = true; resizer.classList.add('is-dragging'); e.preventDefault(); });
      document.addEventListener('mousemove', function(e) {
        if (!dragging) return;
        var rect = workspace.getBoundingClientRect(); if (rect.width <= 0) return;
        var pct = ((e.clientX - rect.left) / rect.width) * 100; if (pct < 25) pct = 25; if (pct > 75) pct = 75;
        paneLeft.style.flex = '0 0 ' + pct.toFixed(2) + '%';
      });
      document.addEventListener('mouseup', function() { if (!dragging) return; dragging = false; resizer.classList.remove('is-dragging'); });
      resizer.addEventListener('dblclick', function() { paneLeft.style.flex = '0 0 50%'; });
    }
    if (syncBtn) {
      syncBtn.addEventListener('click', function() {
        syncEnabled = !syncEnabled; syncBtn.classList.toggle('is-on', syncEnabled); syncBtn.setAttribute('aria-pressed', syncEnabled ? 'true' : 'false');
        syncBtn.textContent = syncEnabled ? '追従ON' : '追従OFF';
      });
    }

    var filterBtns = Array.prototype.slice.call(document.querySelectorAll('.comm-filter-btn'));
    var cards = Array.prototype.slice.call(document.querySelectorAll('.comm-card'));
    var countEl = document.getElementById('comm-filter-count');
    var totalCards = cards.length;
    var activeFilter = 'all';
    var catCounts = {};
    cards.forEach(function(c) { var cat = c.getAttribute('data-cat') || 'other'; catCounts[cat] = (catCounts[cat] || 0) + 1; });
    filterBtns.forEach(function(btn) {
      var f = btn.getAttribute('data-filter'); var baseLabel = btn.getAttribute('data-label') || btn.textContent; btn.setAttribute('data-label', baseLabel);
      var n = (f === 'all') ? totalCards : (catCounts[f] || 0); btn.textContent = baseLabel + ' (' + n + ')';
    });
    function applyFilter(cat) {
      activeFilter = cat; var visible = 0;
      cards.forEach(function(card) { var match = (cat === 'all') || (card.getAttribute('data-cat') === cat); card.classList.toggle('is-hidden', !match); if (match) visible += 1; });
      filterBtns.forEach(function(btn) { btn.classList.toggle('is-active', btn.getAttribute('data-filter') === cat); });
      if (countEl) { var suffix = (activeFilter === 'all') ? '' : '（' + (catCounts[cat] || 0) + '件を表示）'; countEl.textContent = '表示: ' + visible + ' / 全 ' + totalCards + ' 枚' + suffix; }
    }
    filterBtns.forEach(function(btn) { btn.addEventListener('click', function() { applyFilter(btn.getAttribute('data-filter') || 'all'); }); });
    applyFilter('all');

    document.addEventListener('click', function(e) {
      var lineBtn = e.target && e.target.closest ? e.target.closest('[data-jump-line]') : null;
      if (lineBtn) { e.preventDefault(); jumpToLine(lineBtn.getAttribute('data-jump-line')); return; }
      var jumpBtn = e.target && e.target.closest ? e.target.closest('[data-jump-row]') : null;
      if (jumpBtn) { e.preventDefault(); var el = document.getElementById(jumpBtn.getAttribute('data-jump-row')); if (el) revealRow(el, true); }
    });
    if (jumpSelect) jumpSelect.addEventListener('change', function() { var v = jumpSelect.value; if (v !== '') { jumpToLine(v); jumpSelect.selectedIndex = 0; } });

    if (paneLeftBody) {
      paneLeftBody.addEventListener('click', function(e) {
        if (!syncEnabled || currentMode !== 'split') return;
        var rowEl = e.target && e.target.closest ? e.target.closest('.t-row') : null;
        if (!rowEl) return;
        var idx = parseInt(rowEl.getAttribute('data-row-idx'), 10); if (isNaN(idx)) return;
        var matched = null;
        for (var i = 0; i < cards.length; i++) {
          var rng = cards[i].getAttribute('data-row-range'); if (!rng) continue;
          var parts = rng.split('-'); if (parts.length !== 2) continue;
          var s = parseInt(parts[0], 10), en = parseInt(parts[1], 10);
          if (!isNaN(s) && !isNaN(en) && idx >= s && idx <= en) { matched = cards[i]; break; }
        }
        if (matched) {
          if (matched.classList.contains('is-hidden') && activeFilter !== 'all') applyFilter('all');
          cards.forEach(function(c) { c.classList.remove('is-synced'); });
          matched.classList.add('is-synced');
          if (paneRightBody) matched.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
      });
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
"""

DUAL_LINK_JS = r"""
(function() {
  try {
    if (decodeURIComponent(window.location.pathname).indexOf('/和訳/') !== -1) {
      var map = {
        'portal-back-link': '../../史書.html',
        'gis-link': '../../長安志/map/index.html',
        'gis-link-card': '../../長安志/map/index.html',
        'gis-link-bottom': '../../長安志/map/index.html',
        'gis-link-ly': '../../洛陽伽藍記/map/index.html',
        'gis-link-ly-bottom': '../../洛陽伽藍記/map/index.html'
      };
      Object.keys(map).forEach(function(id) {
        var el = document.getElementById(id);
        if (el) el.setAttribute('href', map[id]);
      });
    }
  } catch (e) {}
})();
"""


def build_html(data: dict) -> str:
    rows = data["rows"]
    assert len(rows) == 3955, len(rows)
    cards_doc = data["cards"]
    total_cards = len(cards_doc["cards"])
    line_count = len(rows)
    translate_count = sum(1 for r in rows if r["scope"] == "translate")
    exclude_count = line_count - translate_count
    specific_chars = data["tr"]["stats"]["translation_chars"]
    notes_count = len(data["notes"])
    poems_count = len(data["poems"])
    rows_by_vol = {}
    for r in rows:
        rows_by_vol.setdefault(r["volume"], []).append(r)
    vol_html = "\n".join(render_volume_block(vol, rows_by_vol[vol], data) for vol in VOLUMES)
    toc_html = build_toc(data)
    select_opts = build_select_options(data)
    volume_nav = build_volume_nav(data)
    cards_html = render_cards(data)
    filter_btns = ['<button type="button" class="comm-filter-btn is-active" data-filter="all">すべて</button>']
    for c in cards_doc["categories"]:
        filter_btns.append(f'<button type="button" class="comm-filter-btn" data-filter="{esc(c["key"])}">{esc(c["label"])}</button>')
    filter_html = "\n".join(filter_btns)
    banner = cards_doc["banner"]
    banner_html = (
        '<div class="comm-intro-banner">'
        f'<div class="comm-intro-banner-badge">{esc(banner["badge"])}</div>'
        f'<h2 class="comm-intro-banner-title">{esc(banner["title"])}</h2>'
        f'<p class="comm-intro-banner-desc">{esc(banner["desc"])}</p>'
        '<div class="banner-legend">'
        '<span class="legend-item"><span class="layer-badge layer-xusong">徐松原文</span>本文</span>'
        '<span class="legend-item"><span class="layer-badge layer-zhangmu">張穆校補</span>校補注</span>'
        '<span class="legend-item"><span class="layer-badge layer-cheng">程鴻詔校補記</span>別巻の校補記</span>'
        '<span class="legend-item"><span class="ev-badge ev-infer">要確認</span>推定同定・異同</span>'
        '</div></div>'
    )
    title = "唐兩京城坊考 和訳・解説（清・徐松／道光28年・1848年）"
    desc = (
        "清・徐松『唐兩京城坊考』（全5巻＋程鴻詔校補記）の現代日本語訳と解説。"
        f"徐松原文・張穆校補・程鴻詔校補記を区別し、原文1行＝和訳1行で全3,955行・翻訳対象3,945行・訳文{specific_chars:,}字・校注{notes_count}件・詩注記{poems_count}首を収録。"
        "作業底本はctext畿輔叢書本（底本未確定）。既訳（愛宕元訳註）は参照せず独自翻訳。"
    )
    css = data["page_css"] + "\n/* === 唐兩京城坊考 追加スタイル === */\n" + data["custom_css"]
    assert "</style" not in css.lower()
    head = f"""<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(desc)}">
    <meta name="license" content="CC BY-SA 4.0（和訳・解説。原文: ctext畿輔叢書本・暫定作業底本・底本未確定）">
    <link rel="canonical" href="{CANONICAL}">
    <meta property="og:type" content="article">
    <meta property="og:title" content="{esc(title)}">
    <meta property="og:description" content="{esc(desc)}">
    <meta property="og:url" content="{CANONICAL}">
    <meta property="og:image" content="{OGP_IMAGE}">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta property="og:site_name" content="史書 和訳・解説">
    <meta property="og:locale" content="ja_JP">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{esc(title)}">
    <meta name="twitter:description" content="{esc(desc)}">
    <meta name="twitter:image" content="{OGP_IMAGE}">
    <style>
{css}
    </style>
</head>
<body class="has-commentary mode-split">
<noscript>
    <style>
        .original-inline {{ display: block !important; }}
        .comm-filter-bar {{ display: none; }}
        .toc-details {{ display: none; }}
        .volume-nav {{ display: none; }}
    </style>
    <div class="noscript-banner">JavaScriptを無効にしています。和訳本文・原文・校注・詩注記・解説カードはすべてHTMLに含まれており読めます。原文は各行の下に常時表示されます。行クリックでの開閉・文字サイズ調整・表示モード切替・巻切替はご利用いただけません。翻訳対象外10行（巻頭の図目録）は原文保持のみです。</div>
</noscript>
    <header class="app-header">
        <div class="header-main">
            <div class="header-title-block">
                <div class="header-kicker">清・徐松『唐兩京城坊考』 和訳・解説</div>
                <div class="header-title-row">
                    <h1 class="header-book-title">唐兩京城坊考 和訳・解説</h1>
                    <span class="header-period-badge">清（道光28年・1848年）長安・洛陽の坊考</span>
                </div>
            </div>
            <div class="view-mode-group" role="group" aria-label="表示レイアウト切替">
                <button type="button" id="btn-mode-left" class="view-mode-btn" data-mode="left" aria-pressed="false" title="左ページ（本文）だけを表示"><span>本文のみ</span></button>
                <button type="button" id="btn-mode-split" class="view-mode-btn is-active" data-mode="split" aria-pressed="true" title="左右分割（本文と解説を並べて表示）"><span>左右分割</span></button>
                <button type="button" id="btn-mode-right" class="view-mode-btn" data-mode="right" aria-pressed="false" title="右ページ（解説ページ）だけを表示"><span>解説のみ</span></button>
            </div>
        </div>
        <div class="header-sub">
            <div class="breadcrumb"><a id="portal-back-link" href="{PORTAL}">← 史書ポータルへ戻る</a> ｜ <a href="#toc">目次</a> ｜ <a id="gis-link" href="{GIS_CHANGAN}" target="_blank" rel="noopener">唐長安ミクロGIS ↗</a> ｜ <a id="gis-link-ly" href="{GIS_LUOYANG}" target="_blank" rel="noopener">洛陽ミクロGIS ↗</a> ｜ <a href="#card-source">出典・ライセンス</a></div>
            <div aria-label="文字サイズ" class="header-font-tools" role="toolbar">
                <span class="font-toolbar-label">文字サイズ</span>
                <button aria-label="文字を小さく" id="novel-font-minus" type="button">A−</button>
                <input aria-label="文字サイズのスライダー" id="novel-font-range" max="140" min="80" step="5" type="range" value="100"/>
                <button aria-label="文字を大きく" id="novel-font-plus" type="button">A＋</button>
            </div>
        </div>
    </header>
    <main class="split-workspace">
        <section id="pane-left" class="split-pane pane-left" aria-label="本文（和訳）">
            <div class="pane-header">
                <span class="pane-title">本文（和訳・行クリックで原文表示）</span>
                <div class="pane-controls">
                    <select id="year-jump-select" class="pane-select" aria-label="巻・見出しへ移動">{select_opts}</select>
                    <button type="button" class="pane-mini-btn only-in-split" data-set-mode="left" title="本文だけを大きく表示">本文のみ</button>
                    <button type="button" class="pane-mini-btn only-in-single" data-set-mode="split" title="左右分割に戻す">左右分割に戻す</button>
                </div>
            </div>
            <div class="pane-body">
                <div class="container-inner">
                    <div class="work-header">
                        <p class="work-kicker">清・徐松 撰／清・張穆 校補／程鴻詔 校補記／道光28年（1848）刊</p>
                        <h1>唐兩京城坊考</h1>
                        <h2 class="chapter-title">長安・洛陽の都城考証——原文1行＝和訳1行（全{line_count:,}行・翻訳対象{translate_count:,}行・対象外{exclude_count}行）</h2>
                        {volume_nav}
                        {toc_html}
                        <div class="display-legend">
                            <div class="legend-row">
                                <span class="legend-item"><span class="layer-badge layer-xusong">徐松原文</span>本文</span>
                                <span class="legend-item"><span class="layer-badge layer-zhangmu">張穆校補</span>校補注</span>
                                <span class="legend-item"><span class="layer-badge layer-cheng">程鴻詔校補記</span>別巻の校補記</span>
                                <span class="legend-item"><span class="note-id">校注</span>＝{notes_count}件（行クリックで原文下に表示）</span>
                                <span class="legend-item"><span class="poem-id">詩注記</span>＝{poems_count}首（句ごとに分割）</span>
                                <span class="legend-item"><span class="excluded-badge">翻訳対象外</span>＝巻頭の図目録10行は原文保持のみ</span>
                            </div>
                            <div>行をクリックすると原文と校注・詩注記が開きます。巻は「表示巻」で切り替え、URLの <code>#L####</code> で各行へ直接移動できます。地図対応は右の解説カードおよびヘッダーのリンクから。</div>
                        </div>
                    </div>
{vol_html}
                    <div class="nav-bottom"><a href="#toc">↑ 目次へ</a><a id="gis-link-bottom" href="{GIS_CHANGAN}" target="_blank" rel="noopener">唐長安ミクロGISへ ↗</a><a id="gis-link-ly-bottom" href="{GIS_LUOYANG}" target="_blank" rel="noopener">洛陽ミクロGISへ ↗</a><a href="#card-source">出典・ライセンス</a></div>
                    <div class="footer">※ 本資料はAIによる翻訳を含みます。正確な内容については原文をご参照ください。<br>
出典：作業底本は ctext Wiki『唐兩京城坊考』res=2136684（《畿輔叢書》本＋程鴻詔校補記、<strong>底本未確定</strong>）。対校：識典古籍 CADAL02086802（連筠簃叢書本OCR）、ctext res=273359。既訳：愛宕元訳註『唐両京城坊攷』東洋文庫577（1994年）が存在しますが、本ページの訳文は独自翻訳です。利用条件は <code>原文/利用条件記録.md</code> を参照。詳細は右の解説「<a href="#card-source">出典・底本・ライセンス</a>」をご覧ください。</div>
                </div>
            </div>
        </section>
        <div id="split-resizer" class="split-resizer" role="separator" aria-orientation="vertical" aria-label="左右パネルの幅を調整" title="ドラッグで幅を調整（ダブルクリックで50:50に戻す）"></div>
        <section id="pane-right" class="split-pane pane-right" aria-label="解説">
            <div class="pane-header">
                <span class="pane-title">解説（概要・巻別・坊制・既存出典・GIS・校注・出典）</span>
                <div class="pane-controls">
                    <button type="button" id="btn-sync-toggle" class="pane-mini-btn is-on" aria-pressed="true" title="本文の行をクリックしたときに該当する解説へ自動スクロール">追従ON</button>
                    <button type="button" class="pane-mini-btn only-in-split" data-set-mode="right" title="解説だけを大きく表示">解説のみ</button>
                    <button type="button" class="pane-mini-btn only-in-single" data-set-mode="split" title="左右分割に戻す">左右分割に戻す</button>
                    <button type="button" class="pane-mini-btn" data-set-mode="left" title="本文のみ表示に戻す">× 本文のみに戻す</button>
                </div>
            </div>
            <div class="comm-filter-bar" role="region" aria-label="解説カテゴリ絞り込み">
                <div class="comm-filter-pills">{filter_html}</div>
                <div id="comm-filter-count" class="comm-filter-count">表示: {total_cards} / 全 {total_cards} 枚</div>
            </div>
            <div class="pane-body">
                <div class="commentary-inner">
{banner_html}
{cards_html}
                </div>
            </div>
        </section>
    </main>
    <script>
{MAIN_JS}
    </script>
    <script>
{DUAL_LINK_JS}
    </script>
</body>
</html>
"""
    return head


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    data = load_data()
    html_text = build_html(data)
    OUT.write_text(html_text, encoding="utf-8", newline="\n")
    print(f"生成: {OUT}（{len(html_text):,} 文字）")
    print(f"行: {len(data['rows'])}（翻訳対象 {sum(1 for r in data['rows'] if r['scope']=='translate')} / 対象外 {sum(1 for r in data['rows'] if r['scope']=='exclude')}）")
    print(f"巻: {len(VOLUMES)} / 見出し: {len(data['section_starts'])} / 校注: {len(data['notes'])}件 / 詩: {len(data['poems'])}首 / 解説カード: {len(data['cards']['cards'])}枚")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
