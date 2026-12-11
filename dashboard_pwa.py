"""Mobile-first Japanese PWA Dashboard renderer (local plain + WebCrypto AES-256-GCM mode)."""

from __future__ import annotations

import json
from typing import Any


def render_board_pwa_html(
    *,
    plain_payload: dict[str, Any] | None = None,
    encrypted_envelope: dict[str, Any] | None = None,
) -> str:
    if (plain_payload is None) == (encrypted_envelope is None):
        raise ValueError("Provide exactly one of plain_payload or encrypted_envelope.")

    mode = "plain" if plain_payload is not None else "encrypted"
    embedded_json = json.dumps(
        plain_payload if plain_payload is not None else encrypted_envelope,
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="ja" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="関西公募レーダー">
<meta name="theme-color" content="#0f766e">
<link rel="manifest" href="manifest.json">
<link rel="icon" type="image/svg+xml" href="icon.svg">
<link rel="apple-touch-icon" href="icon.svg">
<title>関西キャリア・公募レーダー</title>
<style>
:root[data-theme="light"] {{
  --bg: #f4f7f6;
  --card: #ffffff;
  --card-2: #f8fafc;
  --text: #0f172a;
  --text-soft: #334155;
  --muted: #64748b;
  --border: #e2e8f0;
  --primary: #0f766e;
  --primary-soft: #ccfbf1;
  --primary-text: #115e59;
  --amber: #b45309;
  --amber-bg: #fef3c7;
  --amber-border: #fcd34d;
  --ok: #059669;
  --ok-bg: #d1fae5;
  --danger: #be123c;
  --danger-bg: #ffe4e6;
  --shadow: 0 2px 12px rgba(15, 23, 42, 0.06);
}}
:root[data-theme="dark"] {{
  --bg: #0b1120;
  --card: #131c2e;
  --card-2: #19243a;
  --text: #f1f5f9;
  --text-soft: #cbd5e1;
  --muted: #94a3b8;
  --border: #26334d;
  --primary: #2dd4bf;
  --primary-soft: rgba(45, 212, 191, 0.14);
  --primary-text: #5eead4;
  --amber: #fbbf24;
  --amber-bg: rgba(245, 158, 11, 0.16);
  --amber-border: rgba(245, 158, 11, 0.4);
  --ok: #34d399;
  --ok-bg: rgba(16, 185, 129, 0.16);
  --danger: #fb7185;
  --danger-bg: rgba(244, 63, 94, 0.16);
  --shadow: 0 6px 22px rgba(0, 0, 0, 0.35);
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }}
body {{
  font-family: -apple-system, BlinkMacSystemFont, "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Yu Gothic UI", "Meiryo", sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.6;
  padding-bottom: calc(82px + env(safe-area-inset-bottom));
}}
a {{ color: inherit; text-decoration: none; }}
.container {{ max-width: 720px; margin: 0 auto; padding: 14px 14px 24px; }}

/* Lock Screen */
.lock-wrap {{
  min-height: 88vh; display: flex; align-items: center; justify-content: center; padding: 20px;
}}
.lock-card {{
  width: 100%; max-width: 390px; background: var(--card); border: 1px solid var(--border);
  border-radius: 18px; padding: 26px 22px; box-shadow: var(--shadow); text-align: center;
}}
.lock-icon {{
  width: 52px; height: 52px; border-radius: 14px; background: var(--primary-soft);
  color: var(--primary); display: inline-flex; align-items: center; justify-content: center;
  font-size: 1.5rem; margin-bottom: 12px;
}}
.lock-card h1 {{ font-size: 1.15rem; font-weight: 700; margin-bottom: 6px; }}
.lock-card p {{ font-size: 0.84rem; color: var(--muted); margin-bottom: 18px; }}
.lock-input {{
  width: 100%; padding: 13px 14px; font-size: 1rem; border-radius: 12px;
  border: 1.5px solid var(--border); background: var(--card-2); color: var(--text);
  margin-bottom: 12px; text-align: center; letter-spacing: 0.06em;
}}
.lock-input:focus {{ outline: none; border-color: var(--primary); }}
.btn-primary {{
  width: 100%; padding: 13px 16px; font-size: 0.96rem; font-weight: 700;
  border: none; border-radius: 12px; background: #0f766e; color: #ffffff; cursor: pointer;
}}
.btn-primary:active {{ opacity: 0.88; }}
.lock-err {{ color: var(--danger); font-size: 0.82rem; margin-top: 10px; min-height: 1.2em; }}

/* Header */
.topbar {{
  background: var(--card); border-bottom: 1px solid var(--border);
  position: sticky; top: 0; z-index: 20; padding: 12px 14px;
}}
.topbar-inner {{
  max-width: 720px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 10px;
}}
.title-box h1 {{ font-size: 1.04rem; font-weight: 800; letter-spacing: -0.01em; }}
.status-line {{ font-size: 0.74rem; color: var(--muted); display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-top: 2px; }}
.dot-ok {{ width: 8px; height: 8px; border-radius: 50%; background: var(--ok); display: inline-block; }}
.top-actions {{ display: flex; gap: 6px; align-items: center; }}
.icon-btn {{
  border: 1px solid var(--border); background: var(--card-2); color: var(--text-soft);
  border-radius: 10px; padding: 7px 10px; font-size: 0.78rem; font-weight: 600; cursor: pointer;
}}

/* Summary strip */
.kpi-grid {{
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 14px;
}}
.kpi {{
  background: var(--card); border: 1px solid var(--border); border-radius: 14px;
  padding: 10px 10px; text-align: center; box-shadow: var(--shadow);
}}
.kpi-num {{ font-size: 1.2rem; font-weight: 800; color: var(--primary); }}
.kpi-label {{ font-size: 0.71rem; color: var(--muted); margin-top: 1px; }}

/* Cards */
.section-head {{
  font-size: 0.92rem; font-weight: 800; margin: 6px 2px 10px; display: flex; align-items: center; justify-content: space-between;
}}
.card {{
  background: var(--card); border: 1px solid var(--border); border-radius: 16px;
  padding: 15px; margin-bottom: 11px; box-shadow: var(--shadow);
}}
.card.highlight {{ border-color: var(--amber-border); border-width: 1.5px; }}
.badges {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; align-items: center; }}
.badge {{
  font-size: 0.71rem; font-weight: 700; padding: 3px 9px; border-radius: 999px;
  background: var(--card-2); color: var(--text-soft); border: 1px solid var(--border);
}}
.badge.tier-s {{ background: var(--amber-bg); color: var(--amber); border-color: var(--amber-border); }}
.badge.open {{ background: var(--ok-bg); color: var(--ok); border-color: transparent; }}
.badge.new {{ background: var(--danger-bg); color: var(--danger); border-color: transparent; }}
.badge.cat {{ background: var(--primary-soft); color: var(--primary-text); border-color: transparent; }}
.card-title {{ font-size: 1rem; font-weight: 800; line-height: 1.4; margin-bottom: 4px; }}
.card-role {{ font-size: 0.85rem; font-weight: 600; color: var(--primary); margin-bottom: 8px; }}
.meta-list {{ font-size: 0.81rem; color: var(--text-soft); display: flex; flex-direction: column; gap: 4px; margin-bottom: 10px; }}
.meta-note {{
  font-size: 0.79rem; background: var(--card-2); border-radius: 10px; padding: 9px 11px;
  color: var(--text-soft); border-left: 3px solid var(--primary); margin-bottom: 10px;
}}
.card-links {{ display: flex; flex-wrap: wrap; gap: 8px; }}
.link-btn {{
  display: inline-flex; align-items: center; justify-content: center; gap: 5px;
  padding: 9px 13px; border-radius: 10px; font-size: 0.81rem; font-weight: 700;
  background: #0f766e; color: #ffffff;
}}
.link-btn.secondary {{
  background: var(--card-2); color: var(--text); border: 1px solid var(--border);
}}

/* Filter pills */
.pills {{ display: flex; gap: 6px; overflow-x: auto; padding-bottom: 8px; margin-bottom: 8px; }}
.pill {{
  white-space: nowrap; padding: 6px 12px; border-radius: 999px; font-size: 0.78rem; font-weight: 700;
  border: 1px solid var(--border); background: var(--card); color: var(--text-soft); cursor: pointer;
}}
.pill.active {{ background: #0f766e; color: #ffffff; border-color: #0f766e; }}

/* Extracted sublinks */
.sublinks {{ display: flex; flex-direction: column; gap: 6px; margin: 8px 0 10px; }}
.sublink {{
  display: block; padding: 8px 10px; border-radius: 10px; background: var(--card-2);
  border: 1px solid var(--border); font-size: 0.8rem; font-weight: 600; color: var(--text);
}}
.sublink small {{ color: var(--primary); font-weight: 700; margin-right: 5px; }}

/* 7 Rules Checker */
.check-item {{
  display: flex; align-items: flex-start; gap: 10px; padding: 11px 12px;
  background: var(--card); border: 1px solid var(--border); border-radius: 12px; margin-bottom: 8px; cursor: pointer;
}}
.check-item input {{ width: 20px; height: 20px; margin-top: 2px; accent-color: #0f766e; flex-shrink: 0; }}
.check-item strong {{ font-size: 0.86rem; display: block; }}
.check-item span {{ font-size: 0.76rem; color: var(--muted); display: block; margin-top: 2px; }}
.verdict-box {{
  padding: 14px; border-radius: 14px; font-size: 0.86rem; font-weight: 700; margin-top: 12px; text-align: center;
}}
.verdict-ok {{ background: var(--ok-bg); color: var(--ok); }}
.verdict-ng {{ background: var(--danger-bg); color: var(--danger); }}

/* Bottom Tab Bar */
.tabbar {{
  position: fixed; bottom: 0; left: 0; right: 0; z-index: 30;
  background: var(--card); border-top: 1px solid var(--border);
  padding: 6px 8px calc(6px + env(safe-area-inset-bottom));
}}
.tabbar-inner {{
  max-width: 720px; margin: 0 auto; display: grid; grid-template-columns: repeat(4, 1fr); gap: 4px;
}}
.tab-btn {{
  border: none; background: transparent; color: var(--muted); padding: 6px 4px;
  border-radius: 10px; font-size: 0.7rem; font-weight: 700; cursor: pointer;
  display: flex; flex-direction: column; align-items: center; gap: 2px;
}}
.tab-btn .ico {{ font-size: 1.15rem; line-height: 1.1; }}
.tab-btn.active {{ color: var(--primary); background: var(--primary-soft); }}
.hidden {{ display: none !important; }}
.toast {{
  position: fixed; bottom: 86px; left: 50%; transform: translateX(-50%);
  background: #0f172a; color: #fff; padding: 9px 16px; border-radius: 999px;
  font-size: 0.8rem; font-weight: 700; z-index: 50; box-shadow: var(--shadow);
}}
</style>
</head>
<body>

<div id="lockScreen" class="lock-wrap hidden">
  <div class="lock-card">
    <div class="lock-icon">🔑</div>
    <h1>関西キャリア・公募レーダー</h1>
    <p>パスコードを入力してください<br>（初回のみ・このスマホに自動保存されます）</p>
    <form id="unlockForm">
      <input id="passInput" type="password" class="lock-input" placeholder="パスコード" autocomplete="current-password" required>
      <button type="submit" class="btn-primary">ロックを解除して開く</button>
      <div id="lockErr" class="lock-err"></div>
    </form>
  </div>
</div>

<div id="appShell" class="hidden">
  <header class="topbar">
    <div class="topbar-inner">
      <div class="title-box">
        <h1 id="boardTitle">関西キャリア・公募レーダー</h1>
        <div class="status-line">
          <span class="dot-ok" id="healthDot"></span>
          <span id="lastScanText">読み込み中...</span>
        </div>
      </div>
      <div class="top-actions">
        <button class="icon-btn" id="copyLineBtn" title="LINE用にコピー">📋 共有コピー</button>
        <button class="icon-btn" id="themeBtn" title="表示切替">🌙</button>
      </div>
    </div>
  </header>

  <main class="container">
    <!-- TAB 1: PRIORITY WINDOWS -->
    <section id="tab-priority">
      <div class="kpi-grid" id="kpiGrid"></div>
      <div class="section-head">
        <span>🎯 本命スケジュール・直近の公募</span>
      </div>
      <div id="priorityList"></div>
    </section>

    <!-- TAB 2: AUTO-MONITORED 24 SOURCES -->
    <section id="tab-sources" class="hidden">
      <div class="section-head">
        <span id="sourcesHeadTitle">🔔 公式採用ページ自動巡回</span>
      </div>
      <div class="pills" id="catPills"></div>
      <div id="sourcesList"></div>
    </section>

    <!-- TAB 3: QUICK PORTALS -->
    <section id="tab-portals" class="hidden">
      <div class="section-head">
        <span>⚡ ワンタップ厳選リンク＆企業裏取り</span>
      </div>
      <div id="portalsList"></div>
    </section>

    <!-- TAB 4: 7 RULES CHECKER -->
    <section id="tab-rules" class="hidden">
      <div class="section-head">
        <span>🛡️ 妥協ゼロ「7つの事前フィルター」診断</span>
        <button class="icon-btn" id="resetRulesBtn">リセット</button>
      </div>
      <p style="font-size:0.8rem;color:var(--muted);margin-bottom:10px;">
        気になる求人を見つけたとき、下の7項目をタップしてチェックすると応募すべきか10秒で判定できます。
      </p>
      <div id="rulesList"></div>
      <div id="rulesVerdict" class="verdict-box verdict-ok"></div>
      <div id="lockFooter" style="text-align:center;margin-top:22px;"></div>
    </section>
  </main>

  <nav class="tabbar">
    <div class="tabbar-inner">
      <button class="tab-btn active" data-tab="priority"><span class="ico">🎯</span><span>本命日程</span></button>
      <button class="tab-btn" data-tab="sources"><span class="ico">🔔</span><span id="tabSourcesLabel">自動巡回</span></button>
      <button class="tab-btn" data-tab="portals"><span class="ico">⚡</span><span>厳選検索</span></button>
      <button class="tab-btn" data-tab="rules"><span class="ico">🛡️</span><span>7基準診断</span></button>
    </div>
  </nav>
</div>

<div id="toast" class="toast hidden">コピーしました</div>

<script>
const MODE = "{mode}";
const EMBEDDED = {embedded_json};
const STORAGE_PASS_KEY = "kcr_saved_passcode_v1";
const STORAGE_THEME_KEY = "kcr_theme_v1";

const SEVEN_RULES = [
  ["初日から「正職員・正社員・正規公務員」", "中小企業の契約社員スタートは除外（※大手の専任登用実績明記・400万級常勤嘱託のみ例外）"],
  ["満額モデル年収 400万〜420万円以上が確実", "基本給と賞与実績が明記され、固定残業代（総支給ごまかし）がないこと"],
  ["交通費全額支給・片道60分以内・転居転勤なし", "定期代の自腹持ち出しや、数か月の東京研修・遠方転勤がないこと"],
  ["業務範囲が明確（営業・店舗・電話メインなし）", "新規開拓営業、ノルマ、店舗販売兼務、トラブル電話相談メインでないこと"],
  ["年間休日120日以上・残業月10〜15h以内", "土日祝休み（または明確な公休120日超）でプライベートと学習時間を守れること"],
  ["自治体・大学・公的機関・大手優良法人", "評価や昇給が不透明なワンマン同族の中小零細企業でないこと"],
  ["応募前に労働条件がすべて書面で公開済", "口頭誘いや曖昧な条件提示ではなく、募集要項が明確であること"]
];

let DATA = null;
let currentCat = "すべて";

function b64ToBytes(b64) {{
  const bin = atob(b64);
  const arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  return arr;
}}

async function decryptEnvelope(env, passcode) {{
  const enc = new TextEncoder();
  const keyMaterial = await crypto.subtle.importKey("raw", enc.encode(passcode), "PBKDF2", false, ["deriveKey"]);
  const key = await crypto.subtle.deriveKey(
    {{ name: "PBKDF2", salt: b64ToBytes(env.salt), iterations: env.iter, hash: "SHA-256" }},
    keyMaterial,
    {{ name: "AES-GCM", length: 256 }},
    false,
    ["decrypt"]
  );
  const plainBuf = await crypto.subtle.decrypt(
    {{ name: "AES-GCM", iv: b64ToBytes(env.iv) }},
    key,
    b64ToBytes(env.ct)
  );
  return JSON.parse(new TextDecoder().decode(plainBuf));
}}

function daysDiffFromToday(isoDate) {{
  if (!isoDate) return null;
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const [y, m, d] = isoDate.split("-").map(Number);
  const target = new Date(y, m - 1, d);
  return Math.round((target - today) / 86400000);
}}

function esc(s) {{
  return String(s ?? "").replace(/[&<>"']/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c]));
}}

function showToast(msg) {{
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  setTimeout(() => t.classList.add("hidden"), 2200);
}}

function renderAll() {{
  document.getElementById("lockScreen").classList.add("hidden");
  document.getElementById("appShell").classList.remove("hidden");
  document.getElementById("boardTitle").textContent = DATA.meta.board_title_jp;

  const okCount = DATA.sources.filter(s => s.ok).length;
  const totalCount = DATA.sources.length;
  document.getElementById("sourcesHeadTitle").textContent = `🔔 公式採用ページ自動巡回（${{totalCount}}機関）`;
  const changedCount = DATA.sources.filter(s => s.has_changes).length;
  const hitLinksCount = DATA.sources.reduce((acc, s) => acc + (s.matched_links ? s.matched_links.length : 0), 0);

  const dot = document.getElementById("healthDot");
  dot.style.background = okCount === totalCount ? "var(--ok)" : "var(--amber)";
  document.getElementById("lastScanText").textContent =
    `最終更新: ${{DATA.generated_at_jst}} ｜ 監視 ${{okCount}}/${{totalCount}} 正常`;

  if (changedCount > 0) {{
    document.getElementById("tabSourcesLabel").textContent = `自動巡回(${{changedCount}}新着)`;
  }} else {{
    document.getElementById("tabSourcesLabel").textContent = `自動巡回(${{totalCount}})`;
  }}

  // KPIs
  document.getElementById("kpiGrid").innerHTML = `
    <div class="kpi"><div class="kpi-num">${{totalCount}}機関</div><div class="kpi-label">公式HP自動監視</div></div>
    <div class="kpi"><div class="kpi-num">${{changedCount}}件</div><div class="kpi-label">前回からの更新検知</div></div>
    <div class="kpi"><div class="kpi-num">${{hitLinksCount}}件</div><div class="kpi-label">事務・経験者関連リンク</div></div>
  `;

  // Priority windows
  const pHtml = DATA.priority_windows.map(w => {{
    const dOpen = daysDiffFromToday(w.open_date);
    const dClose = daysDiffFromToday(w.close_date);
    let timingBadge = "";
    let isHighlight = false;
    if (w.status_override_jp) {{
      timingBadge = `<span class="badge">${{esc(w.status_override_jp)}}</span>`;
    }} else if (dOpen !== null && dOpen > 0) {{
      timingBadge = `<span class="badge open">受付開始まで あと${{dOpen}}日（${{esc(w.open_date)}}〜）</span>`;
      if (dOpen <= 30) isHighlight = true;
    }} else if (dClose !== null && dClose >= 0) {{
      timingBadge = `<span class="badge new">受付中！締切まで あと${{dClose}}日（〜${{esc(w.close_date)}}）</span>`;
      isHighlight = true;
    }} else {{
      timingBadge = `<span class="badge">次回公募監視中</span>`;
    }}

    const simBtn = w.sim_url
      ? `<a class="link-btn secondary" href="${{esc(w.sim_url)}}" target="_blank" rel="noopener">💴 公式給与シミュレーター・特設HP</a>`
      : "";

    return `
      <article class="card ${{isHighlight ? 'highlight' : ''}}">
        <div class="badges">
          <span class="badge tier-s">優先度 ${{esc(w.tier)}}</span>
          ${{timingBadge}}
        </div>
        <div class="card-title">${{esc(w.org)}}</div>
        <div class="card-role">${{esc(w.role)}}</div>
        <div class="meta-list">
          <div>🚃 <strong>通勤目安：</strong>${{esc(w.commute_jp)}}</div>
          <div>💰 <strong>給与目安：</strong>${{esc(w.salary_jp)}}</div>
          <div>📝 <strong>選考形式：</strong>${{esc(w.exam_jp)}}</div>
          <div>📅 <strong>採用時期：</strong>${{esc(w.entry_timing_jp)}}</div>
        </div>
        <div class="meta-note">${{esc(w.notes_jp)}}</div>
        <div class="card-links">
          <a class="link-btn" href="${{esc(w.url)}}" target="_blank" rel="noopener">公式募集ページを開く ↗</a>
          ${{simBtn}}
        </div>
      </article>
    `;
  }}).join("");
  document.getElementById("priorityList").innerHTML = pHtml;

  renderCategoryPills();
  renderSourcesList();
  renderPortals();
  renderRulesChecker();
}}

function renderCategoryPills() {{
  const cats = ["すべて", "更新・新着あり", "大学職員", "自治体・官公庁", "準公的・国際"];
  document.getElementById("catPills").innerHTML = cats.map(c => `
    <button class="pill ${{currentCat === c ? 'active' : ''}}" data-cat="${{esc(c)}}">${{esc(c)}}</button>
  `).join("");
  document.querySelectorAll("#catPills .pill").forEach(btn => {{
    btn.addEventListener("click", () => {{
      currentCat = btn.dataset.cat;
      renderCategoryPills();
      renderSourcesList();
    }});
  }});
}}

function renderSourcesList() {{
  let list = DATA.sources.slice();
  if (currentCat === "更新・新着あり") {{
    list = list.filter(s => s.has_changes || (s.new_links && s.new_links.length > 0));
  }} else if (currentCat !== "すべて") {{
    list = list.filter(s => s.category === currentCat);
  }}
  // Sort: changed first, then with matched links
  list.sort((a, b) => (Number(b.has_changes) - Number(a.has_changes)) || ((b.matched_links?.length || 0) - (a.matched_links?.length || 0)));

  if (list.length === 0) {{
    document.getElementById("sourcesList").innerHTML = `
      <div class="card" style="text-align:center;color:var(--muted);">該当する新着変更はまだありません（すべて正常に監視中です）。</div>
    `;
    return;
  }}

  document.getElementById("sourcesList").innerHTML = list.map(s => {{
    const statusBadge = s.ok
      ? `<span class="badge open">🟢 監視正常</span>`
      : `<span class="badge new">⚠️ 要手動確認 (${{esc(s.error || '接続エラー')}})</span>`;
    const changeBadge = s.has_changes ? `<span class="badge new">🆕 前回からページ更新あり</span>` : "";
    const links = (s.matched_links || []).slice(0, 6);
    const linksHtml = links.length > 0
      ? `<div class="sublinks">` + links.map(l => `
          <a class="sublink" href="${{esc(l.url)}}" target="_blank" rel="noopener">
            <small>${{l.is_new ? '🆕' : (l.is_pdf ? '📄PDF' : '🔗')}}</small>${{esc(l.label)}}
          </a>`).join("") + `</div>`
      : `<div style="font-size:0.78rem;color:var(--muted);margin:6px 0 10px;">現在トップに事務・経験者向けの個別リンク表示なし（定期公募待機中）</div>`;

    return `
      <article class="card ${{s.has_changes ? 'highlight' : ''}}">
        <div class="badges">
          <span class="badge cat">${{esc(s.category)}}</span>
          ${{statusBadge}}
          ${{changeBadge}}
        </div>
        <div class="card-title">${{esc(s.name)}}</div>
        <div class="meta-list" style="margin-top:4px;">
          <div>🚃 通勤目安：${{esc(s.commute)}} ｜ 💰 目安：${{esc(s.salary_band)}}</div>
        </div>
        ${{linksHtml}}
        <div class="card-links">
          <a class="link-btn secondary" href="${{esc(s.url)}}" target="_blank" rel="noopener">公式採用ページを確認 ↗</a>
        </div>
      </article>
    `;
  }}).join("");
}}

function renderPortals() {{
  document.getElementById("portalsList").innerHTML = DATA.quick_portals.map(p => `
    <article class="card">
      <div class="badges"><span class="badge cat">${{esc(p.badge)}}</span></div>
      <div class="card-title">${{esc(p.name)}}</div>
      <p style="font-size:0.81rem;color:var(--text-soft);margin:4px 0 11px;">${{esc(p.desc)}}</p>
      <div class="card-links">
        <a class="link-btn" href="${{esc(p.url)}}" target="_blank" rel="noopener">サイトを開く ↗</a>
      </div>
    </article>
  `).join("");
}}

function renderRulesChecker() {{
  const box = document.getElementById("rulesList");
  box.innerHTML = SEVEN_RULES.map((r, idx) => `
    <label class="check-item">
      <input type="checkbox" class="rule-cb" data-idx="${{idx}}" checked>
      <div>
        <strong>${{idx + 1}}. ${{esc(r[0])}}</strong>
        <span>${{esc(r[1])}}</span>
      </div>
    </label>
  `).join("");

  const updateVerdict = () => {{
    const cbs = [...document.querySelectorAll(".rule-cb")];
    const failed = cbs.filter(c => !c.checked).length;
    const v = document.getElementById("rulesVerdict");
    if (failed === 0) {{
      v.className = "verdict-box verdict-ok";
      v.textContent = "✅ 7基準すべてクリア！安心して応募・検討できる優良案件です。";
    }} else {{
      v.className = "verdict-box verdict-ng";
      v.textContent = `⚠️ ${{failed}}項目が基準未達です。妥協して応募すると後悔する可能性が高いため、見送り推奨です。`;
    }}
  }};
  document.querySelectorAll(".rule-cb").forEach(c => c.addEventListener("change", updateVerdict));
  document.getElementById("resetRulesBtn").onclick = () => {{
    document.querySelectorAll(".rule-cb").forEach(c => c.checked = true);
    updateVerdict();
  }};
  updateVerdict();

  if (MODE === "encrypted") {{
    document.getElementById("lockFooter").innerHTML =
      `<button class="icon-btn" id="forgetPassBtn">🔒 この端末の保存パスコードを消去してロック</button>`;
    document.getElementById("forgetPassBtn").onclick = () => {{
      localStorage.removeItem(STORAGE_PASS_KEY);
      location.reload();
    }};
  }}
}}

// Tabs
document.querySelectorAll(".tab-btn").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    const target = btn.dataset.tab;
    ["priority", "sources", "portals", "rules"].forEach(id => {{
      document.getElementById("tab-" + id).classList.toggle("hidden", id !== target);
    }});
    window.scrollTo({{ top: 0, behavior: "smooth" }});
  }});
}});

// Theme
function applyTheme(t) {{
  document.documentElement.setAttribute("data-theme", t);
  document.getElementById("themeBtn").textContent = t === "dark" ? "☀️" : "🌙";
}}
const savedTheme = localStorage.getItem(STORAGE_THEME_KEY) || "light";
applyTheme(savedTheme);
document.getElementById("themeBtn").addEventListener("click", () => {{
  const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
  localStorage.setItem(STORAGE_THEME_KEY, next);
  applyTheme(next);
}});

// Copy summary for LINE
document.getElementById("copyLineBtn").addEventListener("click", async () => {{
  if (!DATA) return;
  const changed = DATA.sources.filter(s => s.has_changes);
  const lines = [
    `【関西キャリア・公募レーダー】`,
    `最終チェック: ${{DATA.generated_at_jst}}（監視${{DATA.sources.length}}機関）`,
    changed.length > 0
      ? `🆕 更新検知: ` + changed.map(s => s.name).join(" / ")
      : `🟢 前回からの新規変更なし（全機関正常監視中）`,
    `🎯 直近の最優先: 神戸市 経験者通年枠（Dターム）受付 2027/01/01(金)〜01/15(金)`
  ];
  try {{
    await navigator.clipboard.writeText(lines.join("\\n"));
    showToast("📋 LINE共有用メモをコピーしました");
  }} catch {{
    showToast("コピーできませんでした");
  }}
}});

// Boot
(async function init() {{
  if (MODE === "plain") {{
    DATA = EMBEDDED;
    renderAll();
    return;
  }}
  const saved = localStorage.getItem(STORAGE_PASS_KEY);
  if (saved) {{
    try {{
      DATA = await decryptEnvelope(EMBEDDED, saved);
      renderAll();
      return;
    }} catch {{
      localStorage.removeItem(STORAGE_PASS_KEY);
    }}
  }}
  document.getElementById("lockScreen").classList.remove("hidden");
  document.getElementById("unlockForm").addEventListener("submit", async (e) => {{
    e.preventDefault();
    const pass = document.getElementById("passInput").value.trim();
    const errBox = document.getElementById("lockErr");
    errBox.textContent = "";
    try {{
      DATA = await decryptEnvelope(EMBEDDED, pass);
      localStorage.setItem(STORAGE_PASS_KEY, pass);
      renderAll();
    }} catch {{
      errBox.textContent = "パスコードが正しくありません";
    }}
  }});
}})();
</script>
</body>
</html>
"""
