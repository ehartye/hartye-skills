"""Localhost HTTP web board mirroring Antigravity swarm_board (Overview, Board, Members, Graph, Raw)."""

from __future__ import annotations

import json
import mimetypes
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from . import LockTimeoutError, UsageError
from .board import (
    MAX_FRAME_BYTES,
    board_dir,
    build_snapshot,
    channel_of,
    control_of,
    member_view,
)
from .store import is_contained_path, read_json_file

_FRAME_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

_NARRATOR_BOOTSTRAP_JS = r"""(() => {
  const parentWin = window.parent;
  const send = (msg) => { try { parentWin.postMessage(msg, '*'); } catch {} };
  let data = null, meta = null, reported = false, started = false;
  try {
    const el = document.getElementById('narrator-data');
    const p = JSON.parse(el ? el.textContent : 'null');
    data = p?.view ?? null;
    meta = p?.meta ?? null;
  } catch {}
  const subs = [];
  function reportError(err) {
    if (reported) return;
    reported = true;
    send({ type: 'ERROR', message: String((err && (err.stack || err.message)) || err || 'error').slice(0, 500) });
  }
  function height() {
    const d = document.documentElement;
    return Math.ceil(Math.max(d ? d.scrollHeight : 0, document.body ? document.body.scrollHeight : 0));
  }
  function rendered() { send({ type: 'RENDERED', as_of_seq: Number(data?.as_of_seq) || 0, height: height() }); }
  function call(fn) { try { fn(data, meta); } catch (e) { reportError(e); } }
  function deliver() { for (const fn of subs) call(fn); rendered(); }
  function applyTheme(msg) {
    const tokens = msg && typeof msg.tokens === 'object' ? msg.tokens : {};
    const root = document.documentElement;
    for (const [k, v] of Object.entries(tokens)) {
      if (/^--[a-z0-9-]{1,40}$/.test(k) && typeof v === 'string') root.style.setProperty(k, v);
    }
    if (msg?.scheme === 'dark' || msg?.scheme === 'light') {
      root.style.colorScheme = msg.scheme;
      root.dataset.theme = msg.scheme;
    }
  }
  window.narrator = Object.freeze({
    get data() { return data; },
    get meta() { return meta; },
    onData(fn) { if (typeof fn !== 'function') return; subs.push(fn); if (started && data) { call(fn); rendered(); } },
    navigate(action) { if (action && typeof action === 'object') send({ type: 'NAVIGATE', action: { type: String(action.type || ''), target: action.target } }); },
    feedback(id) { send({ type: 'FEEDBACK_INTENT', target_id: String(id || '') }); },
  });
  window.addEventListener('message', (e) => {
    if (e.source !== parentWin) return;
    const msg = e.data;
    if (!msg || typeof msg !== 'object') return;
    if (msg.type === 'DATA_UPDATE') { data = msg.view ?? null; meta = msg.meta ?? null; deliver(); }
    else if (msg.type === 'THEME') applyTheme(msg);
  });
  window.addEventListener('error', (e) => reportError(e.error || e.message));
  window.addEventListener('unhandledrejection', (e) => reportError(e.reason));
  let hoverId = '', btn = null;
  function ensureBtn() {
    if (btn && btn.isConnected) return btn;
    if (!btn) {
      btn = document.createElement('button');
      btn.type = 'button';
      btn.textContent = 'Feedback';
      btn.style.cssText = 'position:absolute;z-index:99999;display:none;padding:2px 6px;border-radius:4px;border:1px solid #ccc;background:#fff;color:#222;font-size:11px;cursor:pointer';
      btn.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); if (hoverId) send({ type: 'FEEDBACK_INTENT', target_id: hoverId }); });
    }
    document.body.appendChild(btn);
    return btn;
  }
  document.addEventListener('mouseover', (e) => {
    if (btn && e.target === btn) return;
    const el = e.target instanceof Element ? e.target.closest('[data-narrator-id]') : null;
    if (!el) { if (btn) btn.style.display = 'none'; hoverId = ''; return; }
    const b = ensureBtn();
    hoverId = el.getAttribute('data-narrator-id') || '';
    const r = el.getBoundingClientRect();
    b.style.top = (window.scrollY + r.top + 4) + 'px';
    b.style.left = (window.scrollX + Math.max(0, r.right - 64)) + 'px';
    b.style.display = 'block';
  });
  function start() { started = true; send({ type: 'READY' }); deliver(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();"""

_INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="frame-src 'none'; child-src 'none'">
<title>Herd Board</title>
<style>
:root {
  --bg: #f7f7f8; --card: #ffffff; --fg: #1d1f21; --fg2: #3d4348; --muted: #5d676f; --faint: #9da5ab;
  --border: rgba(0,0,0,0.09); --fill: rgba(29,31,33,0.06); --primary: #007acc; --ok: #63984f; --warn: #bca136; --err: #cb3d3d;
  --font: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #16181c; --card: #1f2228; --fg: #eceef2; --fg2: #c9cdd4; --muted: #8b949e; --faint: #636c76;
    --border: rgba(255,255,255,0.1); --fill: rgba(255,255,255,0.08); --ok: #7aae66; --warn: #cab43e;
  }
}
* { box-sizing: border-box; }
body { margin: 0; font-family: var(--font); font-size: 14px; line-height: 1.5; color: var(--fg); background: var(--bg); }
.hidden { display: none !important; }
button, input, select { font: inherit; color: inherit; }
button { cursor: pointer; }
.header { position: sticky; top: 0; z-index: 10; background: var(--bg); border-bottom: 1px solid var(--border); padding: 12px max(16px, calc((100% - 820px)/2)) 0; }
.header-row { display: flex; align-items: center; gap: 12px; }
.title { flex: 1; margin: 0; font-size: 15px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.live { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: var(--muted); }
.dot { width: 7px; height: 7px; border-radius: 50%; background: var(--ok); }
.live.stale .dot { background: var(--warn); }
.tabs { display: flex; gap: 20px; margin-top: 6px; overflow-x: auto; }
.tab { position: relative; border: 0; background: none; padding: 6px 0 8px; color: var(--muted); font-size: 13px; font-weight: 500; display: inline-flex; gap: 6px; align-items: center; }
.tab.active { color: var(--fg); }
.tab.active::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 2px; background: var(--fg); }
.tab-count { font-size: 11px; color: var(--muted); }
.tab-badge { background: var(--primary); color: #fff; border-radius: 999px; font-size: 10px; padding: 0 6px; }
.main { padding: 14px max(16px, calc((100% - 820px)/2)) 40px; }
.tab-body { display: none; }
.tab-body.active { display: block; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 12px 14px; margin-bottom: 12px; }
.ov-status { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--muted); margin-bottom: 10px; flex-wrap: wrap; }
.badge { padding: 1px 7px; border-radius: 999px; background: var(--fill); font-size: 11px; font-weight: 500; }
.badge.paused { color: var(--err); }
.badge.stale { color: var(--warn); }
.ov-label { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--muted); margin-bottom: 8px; }
.spacer { flex: 1; }
.btn { border: 1px solid var(--border); background: var(--card); border-radius: 6px; padding: 4px 10px; font-size: 12px; }
.btn:hover { background: var(--fill); }
.btn.on { background: var(--fg); color: var(--bg); }
.ov-iframe { width: 100%; border: 1px solid var(--border); border-radius: 8px; min-height: 160px; background: var(--card); }
.sys-item { border-left: 3px solid var(--err); padding: 8px 12px; background: var(--fill); border-radius: 6px; margin-bottom: 8px; font-size: 13px; }
.thread-hdr { display: flex; align-items: center; justify-content: space-between; gap: 8px; width: 100%; border: 0; background: none; text-align: left; padding: 0; font-weight: 600; }
.ws-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 5px 0; border-top: 1px solid var(--border); font-size: 13px; }
.pill { display: inline-block; padding: 1px 6px; border-radius: 4px; background: var(--fill); font-size: 11px; font-family: var(--mono); }
.seq-ref { border: 0; background: var(--fill); color: var(--primary); font-family: var(--mono); font-size: 12px; padding: 1px 5px; border-radius: 4px; }
.mention { padding: 0 3px; border-radius: 4px; background: var(--fill); font-weight: 500; }
.toolbar { position: sticky; top: 82px; z-index: 8; background: var(--bg); padding: 6px 0 10px; }
.toolbar-row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 8px; }
.search { flex: 1; min-width: 180px; padding: 6px 10px; border: 1px solid var(--border); border-radius: 6px; background: var(--card); }
.chips { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 6px; }
.chip { border: 1px solid var(--border); background: var(--card); border-radius: 999px; padding: 2px 9px; font-size: 12px; }
.chip.dim { opacity: 0.45; }
.chip.on { background: var(--fg); color: var(--bg); }
.msg { padding: 10px 12px; border-bottom: 1px solid var(--border); background: var(--card); }
.msg.target { outline: 2px solid var(--primary); }
.msg-head { display: flex; justify-content: space-between; font-size: 12px; color: var(--muted); margin-bottom: 4px; gap: 8px; }
.msg-author { font-weight: 600; color: var(--fg); }
.msg-body.clamped { display: -webkit-box; -webkit-line-clamp: 5; -webkit-box-orient: vertical; overflow: hidden; }
.msg-body.open { display: block; }
.divider { text-align: center; font-size: 11px; color: var(--primary); font-weight: 600; margin: 8px 0; border-bottom: 1px solid var(--primary); line-height: 0.1em; }
.divider span { background: var(--bg); padding: 0 8px; }
.reel-stage { position: relative; overflow: hidden; border-radius: 6px; border: 1px solid var(--border); background: #0001; min-height: 180px; }
.reel-stage img { display: block; width: 100%; max-height: 360px; object-fit: contain; }
.reel-now { position: relative; }
.reel-cur { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
.graph-wrap { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 10px; overflow-x: auto; }
.raw { font-family: var(--mono); font-size: 12px; white-space: pre-wrap; word-break: break-word; background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 12px; }
.toast { position: fixed; bottom: 16px; right: 16px; background: var(--fg); color: var(--bg); padding: 8px 12px; border-radius: 6px; font-size: 12px; z-index: 50; }
</style>
</head>
<body>
<header class="header">
  <div class="header-row">
    <h1 id="swarm-title" class="title" data-testid="swarm-title">Board</h1>
    <span id="live" class="live" data-testid="swarm-live"><span class="dot"></span><span id="live-label">Live</span></span>
  </div>
  <nav class="tabs" role="tablist" data-testid="swarm-tabs">
    <button type="button" id="tabbtn-overview" class="tab hidden" data-tab="overview" data-testid="swarm-tab-overview">Overview<span id="tab-badge-overview" class="tab-badge hidden"></span></button>
    <button type="button" id="tabbtn-feed" class="tab active" data-tab="feed" data-testid="swarm-tab-feed">Board<span id="tab-count-feed" class="tab-count"></span></button>
    <button type="button" id="tabbtn-members" class="tab" data-tab="members" data-testid="swarm-tab-members">Members<span id="tab-count-members" class="tab-count"></span></button>
    <button type="button" id="tabbtn-graph" class="tab" data-tab="graph" data-testid="swarm-tab-graph">Graph</button>
    <button type="button" id="tabbtn-raw" class="tab" data-tab="raw" data-testid="swarm-tab-raw">Raw</button>
  </nav>
</header>
<main class="main">
  <section id="tab-overview" class="tab-body" data-testid="swarm-overview">
    <div id="ov-status" class="ov-status" data-testid="swarm-overview-status"></div>
    <div id="ov-system" data-testid="swarm-overview-system"></div>
    <div id="ov-notice" class="card hidden" data-testid="swarm-overview-notice"></div>
    <div id="ov-label" class="ov-label hidden">
      <span id="ov-label-text">overview</span><span class="spacer"></span>
      <button type="button" id="ov-mode" class="btn" data-testid="swarm-overview-mode">Narrator's page</button>
    </div>
    <div id="ov-frame" class="hidden" data-testid="swarm-overview-frame"></div>
    <div id="ov-plain" data-testid="swarm-overview-plain"></div>
    <div id="ov-footer" class="card hidden" data-testid="swarm-overview-footer"><span id="ov-ack"></span></div>
  </section>
  <section id="tab-feed" class="tab-body active" data-testid="swarm-board">
    <div class="toolbar">
      <div class="toolbar-row">
        <input id="f-search" class="search" type="search" placeholder="Search posts..." data-testid="swarm-search">
        <select id="f-agent" class="btn"><option value="">From anyone</option></select>
        <select id="f-mention" class="btn"><option value="">To anyone</option></select>
        <label style="font-size:12px"><input type="checkbox" id="f-autoscroll" checked> Follow</label>
      </div>
      <div id="channel-tabs" class="chips hidden" data-testid="swarm-channel-tabs"></div>
      <div id="agents" class="chips" data-testid="swarm-agents"></div>
    </div>
    <div id="feed" data-testid="swarm-feed"></div>
  </section>
  <section id="tab-members" class="tab-body"><div id="members" data-testid="swarm-members"></div></section>
  <section id="tab-graph" class="tab-body">
    <div class="toolbar-row card">
      <button type="button" id="replay-start" class="btn">|&lt;</button>
      <button type="button" id="replay-back" class="btn">&lt;</button>
      <button type="button" id="replay-play" class="btn" data-testid="swarm-replay-play">Play</button>
      <button type="button" id="replay-fwd" class="btn">&gt;</button>
      <input type="range" id="replay-slider" min="0" max="0" value="0" style="flex:1">
      <button type="button" id="replay-live" class="btn on">Live</button>
      <label style="font-size:12px"><input type="checkbox" id="g-hide-inactive" data-testid="swarm-graph-hide-inactive"> Hide inactive</label>
      <label style="font-size:12px"><input type="checkbox" id="g-all"> Expand @all</label>
    </div>
    <div class="graph-wrap"><svg id="graph" width="760" height="320" data-testid="swarm-graph"></svg></div>
    <div id="replay-caption" class="card hidden" style="margin-top:10px"></div>
  </section>
  <section id="tab-raw" class="tab-body">
    <div class="toolbar-row">
      <button type="button" class="btn raw-btn on" data-raw="members">members.json</button>
      <button type="button" class="btn raw-btn" data-raw="board">board.jsonl</button>
      <button type="button" class="btn raw-btn" data-raw="view">view.json</button>
      <span class="spacer"></span>
      <button type="button" id="raw-copy" class="btn" data-testid="swarm-raw-copy">Copy</button>
    </div>
    <div id="raw-meta" style="font-size:12px;color:var(--muted);margin-bottom:6px"></div>
    <pre id="raw" class="raw" data-testid="swarm-raw"></pre>
  </section>
</main>
<div id="toast" class="toast hidden" data-testid="swarm-toast"></div>
<script>
(() => {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const FRAME_CSP = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src 'none'; frame-src 'none'; object-src 'none'; form-action 'none'; base-uri 'none'";
  const BOOTSTRAP = __BOOTSTRAP_JSON__;
  const state = { etag: '', snap: null, tab: 'feed', tabChosen: false, channel: '', hiddenAgents: new Set(), expanded: new Set(), rawKind: 'members', plain: true, feedLimit: 200, reelIdx: null, reelCmp: false, reelSwipe: 50, replayIdx: null, playing: false, timer: null, frameEl: null, frameKey: '', frameReady: false, frameFailed: null, frameWatch: 0 };
  const params = new URLSearchParams(location.search);
  if (params.get('narrator') === 'frame') state.plain = false;
  function toast(msg) { const t = $('toast'); t.textContent = msg; t.classList.remove('hidden'); setTimeout(() => t.classList.add('hidden'), 3000); }
  function selectTab(tab, byUser = false) {
    if (byUser) state.tabChosen = true;
    state.tab = tab;
    document.querySelectorAll('.tab').forEach((b) => b.classList.toggle('active', b.dataset.tab === tab));
    document.querySelectorAll('.tab-body').forEach((s) => s.classList.toggle('active', s.id === 'tab-' + tab));
    render();
  }
  document.querySelectorAll('.tab').forEach((b) => b.addEventListener('click', () => selectTab(b.dataset.tab, true)));
  function renderText(txt) {
    let h = esc(txt);
    h = h.replace(/(^|[^\w-])@([a-zA-Z0-9_-]+)/g, '$1<span class="mention">@$2</span>');
    h = h.replace(/(^|[^\w&#/-])#([1-9]\d{0,8})\b/g, '$1<button type="button" class="seq-ref" data-seq-ref="$2">#$2</button>');
    return h.replace(/\n/g, '<br>');
  }
  function goToPost(seq) {
    selectTab('feed', true);
    const el = $('feed').querySelector('[data-seq="' + seq + '"]');
    if (el) { el.scrollIntoView({ block: 'center' }); el.classList.add('target'); setTimeout(() => el.classList.remove('target'), 1800); }
    else toast('Post #' + seq + ' not in loaded window');
  }
  function renderOverview() {
    const s = state.snap; if (!s) return;
    const v = s.view?.json, plan = s.plan;
    const hasOv = Boolean(s.builtinOverview || s.view?.exists || plan);
    $('tabbtn-overview').classList.toggle('hidden', !hasOv);
    if (!hasOv) return;
    const n = s.narrator;
    $('ov-status').innerHTML = n
      ? `<span>@${esc(n.name)}</span><span class="badge ${esc(s.narratorState)}">${esc(s.narratorState)}</span><span>read #${n.last_read_seq}</span>`
      : '<span>Built-in Overview</span>';
    const sys = s.systemAttention || [];
    $('ov-system').innerHTML = sys.map((it) => `<div class="sys-item"><b>system:</b> ${esc(it.text)}</div>`).join('');
    if (s.view?.jsonError) { $('ov-notice').textContent = 'view.json error: ' + s.view.jsonError; $('ov-notice').classList.remove('hidden'); }
    else $('ov-notice').classList.add('hidden');
    const canFrame = Boolean(v && s.view?.html && !state.frameFailed);
    $('ov-label').classList.toggle('hidden', !v);
    $('ov-mode').classList.toggle('hidden', !s.view?.html);
    $('ov-mode').textContent = (state.plain || !canFrame) ? "Narrator's page" : 'Plain view';
    if (v && s.view?.html && !state.plain && !state.frameFailed) {
      $('ov-frame').classList.remove('hidden'); $('ov-plain').classList.add('hidden');
      syncFrame(s, v);
    } else {
      teardownFrame();
      $('ov-frame').classList.add('hidden'); $('ov-plain').classList.remove('hidden');
      renderPlainOverview(s, v, plan);
    }
    const ack = v?.feedback_ack;
    $('ov-footer').classList.toggle('hidden', !ack);
    if (ack) $('ov-ack').innerHTML = 'Feedback ack: ' + esc(ack.text || '');
  }
  function renderPlainOverview(s, v, plan) {
    const src = v || plan || {};
    let html = '';
    if (src.goal?.title) html += `<div class="card"><b>${esc(src.goal.title)}</b><div style="color:var(--muted)">${esc(src.goal.line || '')}</div></div>`;
    else if (src.headline) html += `<div class="card"><b>${esc(src.headline)}</b></div>`;
    if (Array.isArray(src.attention) && src.attention.length) {
      html += '<div class="card"><b>Attention</b>' + src.attention.map((a) => `<div class="ws-row"><span><span class="pill">${esc(a.kind)}</span> ${esc(a.title)}</span><span>${esc(a.why || '')}</span></div>`).join('') + '</div>';
    }
    const ws = Array.isArray(src.workstreams) ? src.workstreams : [];
    const threads = Array.isArray(src.threads) ? src.threads : [];
    if (threads.length) {
      const wsMap = new Map(ws.map((w) => [w.id, w]));
      html += threads.map((t) => {
        const items = (t.workstreams || t.tasks || []).map((id) => wsMap.get(id) || { title: (plan?.tasks && plan.tasks[id]) || id, state: 'active' });
        return `<div class="card"><div class="thread-hdr"><span>${esc(t.title)}</span><span class="pill">${items.length}</span></div><div style="color:var(--muted);font-size:12px">${esc(t.goal || t.now || '')}</div>` +
          items.map((w) => `<div class="ws-row"><span>${esc(w.title)}</span><span class="pill">${esc(w.state || '')}</span></div>`).join('') + '</div>';
      }).join('');
    } else if (ws.length) {
      html += '<div class="card"><b>Workstreams</b>' + ws.map((w) => `<div class="ws-row"><span>${esc(w.title)}</span><span class="pill">${esc(w.state)}</span></div>`).join('') + '</div>';
    }
    const frames = (v?.reel?.frames?.length ? v.reel.frames : s.frames) || [];
    if (frames.length) {
      const idx = state.reelIdx == null ? frames.length - 1 : Math.max(0, Math.min(state.reelIdx, frames.length - 1));
      const cur = frames[idx], latest = frames[frames.length - 1];
      const srcUrl = (f) => `/api/frame?path=${encodeURIComponent(f.path)}&seq=${Number(f.seq) || 0}`;
      html += `<div class="card" id="reel-card"><div class="toolbar-row"><b>Progress Reel</b><span class="spacer"></span><button type="button" id="reel-cmp" class="btn">${state.reelCmp ? 'Hide compare' : 'Compare with now'}</button></div>` +
        `<div class="reel-stage"><img class="reel-now" src="${esc(srcUrl(latest))}" alt=""><img class="reel-cur" src="${esc(srcUrl(cur))}" style="clip-path:${state.reelCmp ? `inset(0 ${100 - state.reelSwipe}% 0 0)` : 'none'}" alt="${esc(cur.caption || '')}"></div>` +
        `<div style="font-size:12px;margin-top:6px">${esc(cur.caption || '')} (${idx + 1}/${frames.length})</div>` +
        `<input type="range" id="reel-scrub" min="0" max="${frames.length - 1}" value="${idx}" style="width:100%">` +
        (state.reelCmp ? `<input type="range" id="reel-swipe" min="0" max="100" value="${state.reelSwipe}" style="width:100%">` : '') +
        `</div>`;
    }
    $('ov-plain').innerHTML = html || '<div class="card">No overview data yet.</div>';
    const scrub = $('reel-scrub'); if (scrub) scrub.oninput = () => { state.reelIdx = Number(scrub.value); renderPlainOverview(s, v, plan); };
    const cmp = $('reel-cmp'); if (cmp) cmp.onclick = () => { state.reelCmp = !state.reelCmp; renderPlainOverview(s, v, plan); };
    const sw = $('reel-swipe'); if (sw) sw.oninput = () => { state.reelSwipe = Number(sw.value); renderPlainOverview(s, v, plan); };
  }
  function teardownFrame() { clearTimeout(state.frameWatch); if (state.frameEl) state.frameEl.remove(); state.frameEl = null; state.frameKey = ''; state.frameReady = false; }
  function syncFrame(s, v) {
    if (state.frameEl && state.frameKey === s.view.htmlKey) {
      if (state.frameReady) state.frameEl.contentWindow?.postMessage({ type: 'DATA_UPDATE', view: v, meta: { head: s.head, members: s.members } }, '*');
      return;
    }
    teardownFrame();
    const f = document.createElement('iframe');
    f.setAttribute('sandbox', 'allow-scripts');
    f.setAttribute('referrerpolicy', 'no-referrer');
    f.className = 'ov-iframe';
    const payloadJson = JSON.stringify({ view: v, meta: { head: s.head, members: s.members } }).replace(/</g, '\\u003c');
    const boot = BOOTSTRAP.replace(/<\/(script)/gi, '<\\/$1');
    f.srcdoc = `<!DOCTYPE html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="${FRAME_CSP}"><script type="application/json" id="narrator-data">${payloadJson}</scr` + `ipt><script>${boot}</scr` + `ipt></head>${s.view.html}`;
    state.frameEl = f; state.frameKey = s.view.htmlKey; state.frameReady = false;
    state.frameWatch = setTimeout(() => { state.frameFailed = 'timeout'; renderOverview(); }, 3000);
    $('ov-frame').replaceChildren(f);
  }
  window.addEventListener('message', (e) => {
    if (!state.frameEl || e.source !== state.frameEl.contentWindow) return;
    const d = e.data; if (!d || typeof d !== 'object') return;
    if (d.type === 'READY') { clearTimeout(state.frameWatch); state.frameReady = true; }
    else if (d.type === 'RENDERED') { clearTimeout(state.frameWatch); if (Number(d.height) > 0) state.frameEl.style.height = Math.min(20000, Math.max(160, Number(d.height))) + 'px'; }
    else if (d.type === 'ERROR') { state.frameFailed = d.message || 'error'; renderOverview(); }
    else if (d.type === 'NAVIGATE' && d.action?.type === 'board_post') goToPost(Number(d.action.target));
    else if (d.type === 'FEEDBACK_INTENT') toast('Feedback target: ' + String(d.target_id || ''));
  });
  $('ov-mode').addEventListener('click', () => { state.plain = !state.plain; state.frameFailed = null; renderOverview(); });
  function renderBoard() {
    const s = state.snap; if (!s) return;
    $('tab-count-feed').textContent = s.head ? String(s.head) : '';
    const chans = s.channels || [];
    $('channel-tabs').classList.toggle('hidden', !chans.length);
    if (chans.length) {
      const names = ['', 'main', ...chans.map((c) => c.name)];
      $('channel-tabs').innerHTML = names.map((c) => `<button type="button" class="chip ${state.channel === c ? 'on' : ''}" data-ch="${esc(c)}">${c ? '#' + esc(c) : 'All'}</button>`).join('');
    }
    $('agents').innerHTML = s.members.map((m) => `<button type="button" class="chip ${state.hiddenAgents.has(m.name) ? 'dim' : ''}" data-ag="${esc(m.name)}">@${esc(m.name)} (${m.posts})</button>`).join('');
    const fromVal = $('f-agent').value, toVal = $('f-mention').value;
    $('f-agent').innerHTML = '<option value="">From anyone</option>' + s.members.map((m) => `<option value="${esc(m.name)}">From ${esc(m.name)}</option>`).join('');
    $('f-agent').value = fromVal;
    $('f-mention').innerHTML = '<option value="">To anyone</option><option value="@all">To @all</option>' + s.members.map((m) => `<option value="${esc(m.name)}">To ${esc(m.name)}</option>`).join('');
    $('f-mention').value = toVal;
    const q = $('f-search').value.trim().toLowerCase();
    const msgs = (s.messages || []).filter((m) => {
      if (state.channel && (m.channel || 'main') !== state.channel) return false;
      if (state.hiddenAgents.has(m.agent)) return false;
      if (fromVal && m.agent !== fromVal) return false;
      if (toVal === '@all' && !m.all) return false;
      if (toVal && toVal !== '@all' && !(m.all || (m.mentions || []).includes(toVal) || (m.via_channel || []).includes(toVal))) return false;
      if (q && !(m.agent + '\n' + m.text).toLowerCase().includes(q)) return false;
      return true;
    });
    const firstUnread = Number(s.firstUnreadSeq || 0);
    const slice = msgs.slice(-state.feedLimit);
    let html = msgs.length > slice.length ? `<button type="button" id="load-more-msgs" class="btn" style="width:100%;margin-bottom:8px">Show earlier (${msgs.length - slice.length} hidden)</button>` : '';
    let shownDivider = false;
    for (const m of slice) {
      if (firstUnread && !shownDivider && m.seq >= firstUnread) { shownDivider = true; html += '<div class="divider" data-testid="swarm-unread-divider"><span>New</span></div>'; }
      const chTag = m.channel && m.channel !== 'main' ? ` <span class="pill">#${esc(m.channel)}</span>` : '';
      const open = state.expanded.has(m.seq);
      const long = String(m.text || '').length > 280 || String(m.text || '').split('\n').length > 5;
      html += `<article class="msg" data-seq="${m.seq}" data-testid="swarm-message"><div class="msg-head"><span><span class="msg-author">@${esc(m.agent)}</span>${chTag}</span><span>#${m.seq} &middot; ${esc(m.time)}</span></div><div class="msg-body ${open ? 'open' : (long ? 'clamped' : '')}">${renderText(m.text)}</div>` +
        (long ? `<button type="button" class="btn msg-more" data-more="${m.seq}" style="margin-top:4px">${open ? 'Show less' : 'Show more'}</button>` : '') + '</article>';
    }
    $('feed').innerHTML = html || '<div class="card">No matching posts.</div>';
    if ($('f-autoscroll').checked && state.tab === 'feed') window.scrollTo(0, document.body.scrollHeight);
  }
  function renderMembers() {
    const s = state.snap; if (!s) return;
    $('tab-count-members').textContent = String(s.members.filter((m) => !m.roleWorker && !m.killed).length);
    $('members').innerHTML = s.members.map((m) => `<div class="card" data-testid="swarm-member-row"><div class="msg-head"><span><b>@${esc(m.name)}</b> <span class="pill">${esc(m.role)}</span> <span class="pill">${esc(m.status)}</span></span><span>${m.posts} posts &middot; unread ${m.unread}</span></div><div style="font-size:12px;color:var(--muted)">ws: ${esc(m.workspace_mode || 'inherit')} ${esc(m.workspace || '')} ${m.channels ? '| ' + esc(m.channels.join(', ')) : ''}</div></div>`).join('');
  }
  function renderGraph() {
    const s = state.snap; if (!s) return;
    const all = (s.messages || []).filter((m) => !m.control);
    const total = all.length;
    const upto = state.replayIdx == null ? total : Math.min(state.replayIdx, total);
    $('replay-slider').max = String(total);
    $('replay-slider').value = String(upto);
    $('replay-live').classList.toggle('on', state.replayIdx == null);
    const hideInactive = $('g-hide-inactive').checked, expandAll = $('g-all').checked;
    const active = new Set(['coordinator']), edges = new Map();
    for (let i = 0; i < upto; i++) {
      const m = all[i]; active.add(m.agent);
      const targets = new Set(m.mentions || []);
      if (expandAll && m.all) for (const mem of s.members) if (!mem.roleWorker) targets.add(mem.name);
      for (const t of targets) {
        if (t === m.agent) continue;
        active.add(t);
        const k = m.agent + '>' + t;
        edges.set(k, (edges.get(k) || 0) + 1);
      }
    }
    const nodes = s.members.filter((m) => !m.roleWorker && (!hideInactive || (!m.killed && active.has(m.name))));
    const W = 760, H = 320, cx = W / 2, cy = H / 2, rx = 250, ry = 110;
    const pos = new Map();
    nodes.forEach((m, i) => { const a = -Math.PI / 2 + (2 * Math.PI * i) / Math.max(1, nodes.length); pos.set(m.name, { x: cx + rx * Math.cos(a), y: cy + ry * Math.sin(a) }); });
    let svg = '<defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M1 1 L9 5 L1 9 z" fill="currentColor"/></marker></defs>';
    for (const [k, cnt] of edges.entries()) {
      const [a, b] = k.split('>'), p1 = pos.get(a), p2 = pos.get(b);
      if (!p1 || !p2) continue;
      svg += `<line x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}" stroke="currentColor" stroke-opacity="0.35" stroke-width="${Math.min(4, 1 + cnt)}" marker-end="url(#arr)"/>`;
    }
    for (const m of nodes) {
      const p = pos.get(m.name);
      svg += `<g transform="translate(${p.x},${p.y})"><rect x="-54" y="-13" width="108" height="26" rx="13" fill="var(--card)" stroke="currentColor" stroke-opacity="0.3"/><text text-anchor="middle" y="4" font-size="11" fill="currentColor">@${esc(m.name)}</text></g>`;
    }
    $('graph').innerHTML = svg;
    const cur = state.replayIdx != null && upto > 0 ? all[upto - 1] : null;
    $('replay-caption').classList.toggle('hidden', !cur);
    if (cur) $('replay-caption').innerHTML = `<b>#${cur.seq} @${esc(cur.agent)}:</b> ${renderText(cur.text)}`;
  }
  async function renderRaw() {
    const res = await fetch('/api/swarm/raw');
    const data = await res.json();
    const raw = data.raw || {};
    const txt = raw[state.rawKind] || '';
    $('raw-meta').textContent = `${state.rawKind} (${txt.length} bytes)`;
    $('raw').textContent = txt || '(empty)';
  }
  function render() {
    if (!state.snap) return;
    $('swarm-title').textContent = state.snap.title || state.snap.id;
    renderOverview();
    renderBoard();
    renderMembers();
    if (state.tab === 'graph') renderGraph();
    if (state.tab === 'raw') renderRaw();
  }
  async function poll() {
    try {
      const q = new URLSearchParams({ etag: state.etag, omitRaw: '1' });
      const res = await fetch('/api/swarm?' + q);
      if (!res.ok) throw new Error(res.status === 503 ? 'busy' : 'http ' + res.status);
      const r = await res.json();
      $('live').classList.remove('stale'); $('live-label').textContent = 'Live';
      if (!r.unchanged) {
        state.etag = r.etag || '';
        state.snap = r;
        if (!state.tabChosen && (r.builtinOverview || r.view?.exists || r.plan)) selectTab('overview', false);
        else render();
      }
    } catch (e) {
      $('live').classList.add('stale');
      $('live-label').textContent = e && e.message === 'busy' ? 'Board busy, retrying' : 'Reconnecting';
    }
    setTimeout(poll, 1500);
  }
  $('feed').addEventListener('click', (e) => {
    const ref = e.target.closest('[data-seq-ref]'); if (ref) return goToPost(Number(ref.dataset.seqRef));
    const more = e.target.closest('[data-more]');
    if (more) { const seq = Number(more.dataset.more); if (state.expanded.has(seq)) state.expanded.delete(seq); else state.expanded.add(seq); renderBoard(); }
    if (e.target.id === 'load-more-msgs') { state.feedLimit += 200; renderBoard(); }
  });
  $('channel-tabs').addEventListener('click', (e) => { const b = e.target.closest('[data-ch]'); if (b) { state.channel = b.dataset.ch; renderBoard(); } });
  $('agents').addEventListener('click', (e) => { const b = e.target.closest('[data-ag]'); if (b) { const n = b.dataset.ag; if (state.hiddenAgents.has(n)) state.hiddenAgents.delete(n); else state.hiddenAgents.add(n); renderBoard(); } });
  ['f-search', 'f-agent', 'f-mention'].forEach((id) => $(id).addEventListener('input', renderBoard));
  $('g-hide-inactive').addEventListener('input', renderGraph);
  $('g-all').addEventListener('input', renderGraph);
  $('replay-start').addEventListener('click', () => { state.replayIdx = 0; renderGraph(); });
  $('replay-back').addEventListener('click', () => { const tot = (state.snap?.messages || []).filter((m) => !m.control).length; state.replayIdx = Math.max(0, (state.replayIdx ?? tot) - 1); renderGraph(); });
  $('replay-fwd').addEventListener('click', () => { const tot = (state.snap?.messages || []).filter((m) => !m.control).length; state.replayIdx = Math.min(tot, (state.replayIdx ?? tot) + 1); renderGraph(); });
  $('replay-live').addEventListener('click', () => { state.playing = false; clearInterval(state.timer); state.replayIdx = null; $('replay-play').textContent = 'Play'; renderGraph(); });
  $('replay-slider').addEventListener('input', (e) => { state.replayIdx = Number(e.target.value); renderGraph(); });
  $('replay-play').addEventListener('click', () => {
    state.playing = !state.playing; $('replay-play').textContent = state.playing ? 'Pause' : 'Play';
    clearInterval(state.timer);
    if (state.playing) {
      if (state.replayIdx == null) state.replayIdx = 0;
      state.timer = setInterval(() => {
        const tot = (state.snap?.messages || []).filter((m) => !m.control).length;
        if (state.replayIdx >= tot) { state.playing = false; clearInterval(state.timer); $('replay-play').textContent = 'Play'; }
        else { state.replayIdx++; renderGraph(); }
      }, 900);
    }
  });
  document.querySelectorAll('.raw-btn').forEach((b) => b.addEventListener('click', () => {
    state.rawKind = b.dataset.raw;
    document.querySelectorAll('.raw-btn').forEach((x) => x.classList.toggle('on', x === b));
    renderRaw();
  }));
  $('raw-copy').addEventListener('click', async () => { try { await navigator.clipboard.writeText($('raw').textContent); toast('Copied'); } catch { toast('Copy failed'); } });
  poll();
})();
</script>
</body>
</html>
"""


def _index_html() -> bytes:
    html = _INDEX_HTML.replace("__BOOTSTRAP_JSON__", json.dumps(_NARRATOR_BOOTSTRAP_JS))
    return html.encode("utf-8")


def _positive_int(raw: str | None) -> int:
    if not raw:
        return 0
    try:
        n = int(raw)
        return n if n > 0 else 0
    except ValueError:
        return 0


def _read_raw_files(state_dir: Path, board_id: str) -> dict[str, str]:
    bdir = board_dir(state_dir, board_id)
    out: dict[str, str] = {"members": "", "board": "", "view": ""}
    for key, fname in (("members", "members.json"), ("board", "board.jsonl"), ("view", "view.json")):
        p = bdir / fname
        if p.is_file():
            try:
                out[key] = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                pass
    return out


def _api_swarm(
    state_dir: Path, board_id: str, query: dict[str, list[str]], lock_timeout: float = 10.0
) -> dict[str, Any]:
    snap = build_snapshot(state_dir, board_id=board_id, lock_timeout=lock_timeout)
    member = (query.get("member") or [""])[0] or None
    etag = snap["etag"]
    req_etag = (query.get("etag") or [""])[0]
    if req_etag and req_etag == etag:
        return {"id": board_id, "swarm": board_id, "member": member, "unchanged": True, "etag": etag}

    omit_raw = (query.get("omitRaw") or [""])[0] in {"1", "true"}
    tail_count = _positive_int((query.get("tail") or [""])[0])
    msgs = snap["messages"]

    extra: dict[str, Any] = {}
    if member:
        mem_obj = next((m for m in snap["members"] if m["name"] == member), None)
        if mem_obj:
            if snap.get("channels"):
                raw_roster = read_json_file(board_dir(state_dir, board_id) / "members.json", {})
                stored_ch = (raw_roster.get("members", {}).get(member, {}) or {}).get("channels")
                vis = member_view(member, mem_obj["role"], stored_ch, msgs, snap["channels"])["visible"]
                extra["unseen"] = [m["seq"] for i, m in enumerate(msgs) if not vis[i]]
            cursor = mem_obj.get("last_read_seq", 0)
            unseen_set = set(extra.get("unseen", []))
            first_unread = next(
                (
                    m["seq"]
                    for m in msgs
                    if not m.get("control") and m["seq"] > cursor and m.get("agent") != member and m["seq"] not in unseen_set
                ),
                0,
            )
            if first_unread:
                extra["firstUnreadSeq"] = first_unread

    # Delta or tail slicing
    since_str = (query.get("since") or [""])[0]
    known_str = (query.get("known") or [""])[0]
    rk = (query.get("rosterKey") or [""])[0]
    if since_str and known_str and rk == snap["rosterKey"]:
        try:
            since = int(since_str)
            known = int(known_str)
        except ValueError:
            since, known = -1, -1
        if since >= 0 and known >= 0 and (
            (known == 0 and since == 0 and len(msgs) == 0)
            or (0 < known <= len(msgs) and msgs[known - 1]["seq"] == since)
        ):
            append_tail = msgs[known:]
            if not any(m.get("control") for m in append_tail):
                snap["messages"] = append_tail
                snap["delta"] = True
                snap["since"] = since
                if not omit_raw:
                    snap["raw"] = _read_raw_files(state_dir, board_id)
                snap.update(extra)
                return snap

    if tail_count > 0 and len(msgs) > tail_count:
        offset = len(msgs) - tail_count
        snap["messages"] = msgs[offset:]
        snap["messagesOffset"] = offset
        snap["totalMessages"] = len(msgs)
        snap["nonControlCount"] = sum(1 for m in msgs if not m.get("control"))

    if not omit_raw:
        snap["raw"] = _read_raw_files(state_dir, board_id)
    snap.update(extra)
    return snap


def _api_messages(
    state_dir: Path, board_id: str, query: dict[str, list[str]], lock_timeout: float = 10.0
) -> dict[str, Any]:
    snap = build_snapshot(state_dir, board_id=board_id, lock_timeout=lock_timeout)
    msgs = snap["messages"]
    rk = (query.get("rosterKey") or [""])[0]
    before = _positive_int((query.get("before") or [""])[0])
    before_seq = _positive_int((query.get("beforeSeq") or [""])[0])
    limit = _positive_int((query.get("limit") or [""])[0])
    from_seq = _positive_int((query.get("fromSeq") or [""])[0])

    if not rk or rk != snap["rosterKey"] or before <= 0 or before >= len(msgs) or msgs[before]["seq"] != before_seq:
        return {"stale": True, "rosterKey": snap["rosterKey"]}

    start = 0
    if from_seq > 0:
        idx = next((i for i, m in enumerate(msgs) if m["seq"] == from_seq), -1)
        if idx < 0 or idx >= before:
            return {"notFound": True, "rosterKey": snap["rosterKey"]}
        step = limit if limit > 0 else 200
        start = max(0, before - ((before - idx + step - 1) // step) * step)
    elif limit > 0:
        start = max(0, before - limit)
    return {
        "id": board_id,
        "swarm": board_id,
        "rosterKey": snap["rosterKey"],
        "offset": start,
        "before": before,
        "totalMessages": len(msgs),
        "messages": msgs[start:before],
    }


def _api_frame(
    state_dir: Path, board_id: str, query: dict[str, list[str]], lock_timeout: float = 10.0
) -> tuple[int, str, bytes]:
    target = (query.get("path") or [""])[0]
    if not target:
        return HTTPStatus.NOT_FOUND, "text/plain", b"not found"
    snap = build_snapshot(state_dir, board_id=board_id, lock_timeout=lock_timeout)
    view_frames = ((snap.get("view") or {}).get("json") or {}).get("reel", {}).get("frames") or []
    posted_frames = snap.get("frames") or []
    listed = any(isinstance(f, dict) and f.get("path") == target for f in view_frames) or (
        not view_frames and any(f.get("path") == target for f in posted_frames)
    )
    if not listed:
        return HTTPStatus.NOT_FOUND, "text/plain", b"not found"

    ext = Path(target).suffix.lower()
    mime = _FRAME_MIME.get(ext) or mimetypes.guess_type(target)[0]
    if ext not in _FRAME_MIME or not mime:
        return HTTPStatus.NOT_FOUND, "text/plain", b"not found"

    bdir = board_dir(state_dir, board_id)
    allowed_roots = [bdir.resolve(), state_dir.resolve(), Path.cwd().resolve()]
    for m in snap.get("members", []):
        if m.get("workspace"):
            wp = Path(m["workspace"])
            if wp.exists():
                allowed_roots.append(wp.resolve())

    real = is_contained_path(target, allowed_roots, strict=True, require_abs=True)
    if real is None or not real.is_file():
        return HTTPStatus.NOT_FOUND, "text/plain", b"not found"
    try:
        if real.stat().st_size > MAX_FRAME_BYTES:
            return HTTPStatus.NOT_FOUND, "text/plain", b"not found"
        return HTTPStatus.OK, mime, real.read_bytes()
    except OSError:
        return HTTPStatus.NOT_FOUND, "text/plain", b"not found"


def make_handler(state_dir: Path, board_id: str, lock_timeout: float = 10.0) -> type[BaseHTTPRequestHandler]:
    index_bytes = _index_html()

    class BoardHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send(self, code: int, content_type: str, body: bytes, cache: str | None = None) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            if cache:
                self.send_header("Cache-Control", cache)
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, obj: Any, code: int = HTTPStatus.OK) -> None:
            self._send(code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query, keep_blank_values=True)
            try:
                if path == "/" or path == "/index.html":
                    self._send(HTTPStatus.OK, "text/html; charset=utf-8", index_bytes)
                elif path == "/api/swarm":
                    self._send_json(_api_swarm(state_dir, board_id, query, lock_timeout))
                elif path == "/api/swarm/messages":
                    self._send_json(_api_messages(state_dir, board_id, query, lock_timeout))
                elif path == "/api/swarm/raw":
                    self._send_json({"id": board_id, "swarm": board_id, "raw": _read_raw_files(state_dir, board_id)})
                elif path == "/api/frame":
                    code, mime, data = _api_frame(state_dir, board_id, query, lock_timeout)
                    self._send(code, mime, data, cache="private, max-age=3600" if code == 200 else None)
                else:
                    self._send(HTTPStatus.NOT_FOUND, "text/plain", b"not found")
            except LockTimeoutError as exc:
                # Another command holds the board lock; the page polls again.
                self._send_json({"error": str(exc), "busy": True}, code=HTTPStatus.SERVICE_UNAVAILABLE)
            except UsageError as exc:
                self._send_json({"error": str(exc)}, code=HTTPStatus.NOT_FOUND)
            except Exception as exc:
                self._send_json({"error": str(exc)}, code=HTTPStatus.INTERNAL_SERVER_ERROR)

    return BoardHandler


def start_server(
    state_dir: Path,
    *,
    board_id: str,
    host: str = "127.0.0.1",
    port: int = 0,
    lock_timeout: float = 10.0,
) -> tuple[ThreadingHTTPServer, str]:
    # Validate board exists before binding
    build_snapshot(state_dir, board_id=board_id, lock_timeout=lock_timeout)
    handler = make_handler(state_dir, board_id, lock_timeout)
    server = ThreadingHTTPServer((host, port), handler)
    actual_host, actual_port = server.server_address[:2]
    url = f"http://{actual_host}:{actual_port}/"
    return server, url


def serve_board(
    state_dir: Path,
    *,
    board_id: str,
    host: str = "127.0.0.1",
    port: int = 0,
    open_browser: bool = False,
    lock_timeout: float = 10.0,
) -> dict[str, Any]:
    server, url = start_server(state_dir, board_id=board_id, host=host, port=port, lock_timeout=lock_timeout)
    if open_browser:
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
    print(f"Serving board {board_id} at {url}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return {"ok": True, "id": board_id, "url": url}
