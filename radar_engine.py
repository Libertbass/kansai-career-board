"""Kansai High-Value Public & University Career Radar Engine (Deterministic HTML+PDF HEAD monitor)."""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import html
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from crypto_aes import encrypt_payload_for_webcrypto
from dashboard_pwa import render_board_pwa_html

JST = datetime.timezone(datetime.timedelta(hours=9))
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
}

RECRUIT_ANCHORS = (
    "採用",
    "募集",
    "試験",
    "要項",
    "案内",
    "求人",
    "公募",
    "職員",
    "通年枠",
    "選考",
)

POSITIVE_KEYWORDS = (
    "事務",
    "総合職",
    "一般職",
    "専門職",
    "コーディネーター",
    "社会人",
    "経験者",
    "既卒",
    "キャリア採用",
    "中途",
    "専任",
    "常勤",
    "通年",
    "募集要項",
    "試験案内",
    "受験案内",
    "選考採用",
    "採用試験",
    "職員募集",
    "職員採用",
)

EXCLUDE_KEYWORDS = (
    "障害者",
    "障がい者",
    "障害のある方",
    "事務c",
    "事務ｃ",
    "技術系",
    "技術職員",
    "技官",
    "土木",
    "建築",
    "電気",
    "機械",
    "造園",
    "化学",
    "農業",
    "獣医",
    "保健師",
    "保育士",
    "看護師",
    "看護職",
    "助産師",
    "薬剤師",
    "歯科",
    "栄養",
    "調理",
    "技能職",
    "清掃",
    "警備",
    "消防",
    "教員公募",
    "教員採用",
    "教授",
    "准教授",
    "助教",
    "非常勤講師",
    "会計年度任用職員",
    "パート有期",
    "アルバイト",
    "パート",
    "高校卒",
    "高卒程度",
    "学長選考",
    "病院長",
    "国際学部",
    "国際交流・留学",
    "国際化施策",
    "留学生・研究者宿舎",
    "新卒：",
    "新卒採用",
    "新卒入職",
    "インターンシップ",
    "キャリアプラン",
    "選考結果発表",
    "合格者を発表",
)

NAV_NOISE = (
    "トップページ",
    "ホーム",
    "お問い合わせ",
    "サイトマップ",
    "プライバシー",
    "個人情報",
    "アクセス",
    "本文へ",
    "ページ上部",
)


def decode_http_bytes(raw: bytes, content_type: str = "") -> str:
    m = re.search(r"charset=([\w\-]+)", content_type or "", re.I)
    candidates = ([m.group(1)] if m else []) + ["utf-8", "cp932", "shift_jis", "euc_jp"]
    for enc in candidates:
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="replace")


def classify_link(label: str, href: str) -> bool:
    """Returns True if link is relevant to administrative/mid-career roles and free of excluded categories."""
    clean = re.sub(r"\s+", " ", label).strip()
    if len(clean) < 3 or len(clean) > 140:
        return False
    low_href = href.lower().strip()
    if low_href.startswith(("javascript:", "mailto:", "tel:", "#")):
        return False
    if any(seg in low_href for seg in ("/voice/", "/interview/", "gijutsu", "/technical/")):
        return False
    if any(n == clean or clean.startswith(n + " ") for n in NAV_NOISE):
        return False

    norm = clean.lower()
    if any(ex in norm for ex in EXCLUDE_KEYWORDS):
        return False

    is_pdf = ".pdf" in low_href
    url_is_recruit = any(
        u in low_href for u in ("recruit", "saiyo", "saiyou", "employ", "bosyu", "shokuin", "jinji", "keikensha")
    )
    has_anchor = any(a in norm for a in RECRUIT_ANCHORS) or url_is_recruit
    if not has_anchor:
        return False

    has_pos = any(pk.lower() in norm for pk in POSITIVE_KEYWORDS)
    if has_pos:
        return True
    if is_pdf and any(k in norm for k in ("要項", "案内", "募集", "採用", "試験")):
        return True
    return False


def extract_relevant_links(html_text: str, base_url: str) -> list[dict[str, Any]]:
    """Extracts deduplicated, filtered recruitment links from raw HTML."""
    # Remove script/style blocks first
    stripped = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_text, flags=re.I | re.S)
    matches = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', stripped, flags=re.I | re.S)
    seen_urls: set[str] = set()
    results: list[dict[str, Any]] = []

    for raw_href, raw_inner in matches:
        # Fallback to alt/title if inner is an image
        inner_txt = re.sub(r"<[^>]+>", " ", raw_inner)
        inner_txt = html.unescape(re.sub(r"\s+", " ", inner_txt)).strip()
        if not inner_txt:
            alt_m = re.search(r'alt=["\']([^"\']+)["\']', raw_inner, re.I)
            if alt_m:
                inner_txt = html.unescape(alt_m.group(1)).strip()

        full_url = urllib.parse.urljoin(base_url, html.unescape(raw_href.strip()))
        # Strip URL fragment for deduplication
        full_url_no_frag = full_url.split("#")[0]
        if not full_url_no_frag.startswith(("http://", "https://")):
            continue
        if full_url_no_frag in seen_urls:
            continue
        if not classify_link(inner_txt, full_url_no_frag):
            continue

        seen_urls.add(full_url_no_frag)
        priority_hit = any(
            k in inner_txt for k in ("経験者", "社会人", "中途", "キャリア採用", "専任", "通年", "募集要項", "試験案内")
        )
        results.append(
            {
                "label": inner_txt[:110],
                "url": full_url_no_frag,
                "is_pdf": ".pdf" in full_url_no_frag.lower(),
                "priority": priority_hit,
                "pdf_sig": "",
            }
        )
    results.sort(key=lambda x: (not x["priority"], not x["is_pdf"]))
    return results


def probe_pdf_head(url: str, ctx: ssl.SSLContext, timeout: int = 5) -> str:
    """Fetches ETag / Last-Modified / Content-Length via HEAD so overwritten PDFs trigger updates."""
    try:
        req = urllib.request.Request(url, method="HEAD", headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            etag = resp.headers.get("ETag", "")
            lm = resp.headers.get("Last-Modified", "")
            cl = resp.headers.get("Content-Length", "")
            return f"{etag}|{lm}|{cl}"
    except Exception:
        return ""


def extract_inline_schedule_digest(html_text: str) -> str:
    """Captures inline recruitment schedule/requirement sentences for pages without separate PDF links."""
    stripped = re.sub(r"<(script|style|footer|nav)[^>]*>.*?</\1>", " ", html_text, flags=re.I | re.S)
    text = html.unescape(re.sub(r"<[^>]+>", "\n", stripped))
    keep: list[str] = []
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if len(line) < 6 or len(line) > 180:
            continue
        if any(n in line for n in ("更新日", "アクセス", "Copyright", "ページ番号", "閲覧補助")):
            continue
        if any(k in line for k in ("受付期間", "応募期間", "申込期間", "募集期間", "締切", "募集要項", "試験案内", "採用予定")):
            keep.append(line)
    return hashlib.sha256("\n".join(keep[:30]).encode("utf-8")).hexdigest()[:16]


def compute_source_fingerprint(links: list[dict[str, Any]], inline_digest: str = "") -> str:
    canonical = sorted(f"{l['url']}::{l['label']}::{l.get('pdf_sig', '')}" for l in links)
    if inline_digest:
        canonical.append(f"__INLINE__::{inline_digest}")
    return hashlib.sha256("\n".join(canonical).encode("utf-8")).hexdigest()[:20]


def fetch_one_source(src: dict[str, Any], prev_state: dict[str, Any], timeout: int = 14) -> dict[str, Any]:
    ctx = ssl.create_default_context()
    sid = src["id"]
    url = src["url"]
    out = dict(src)
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            status = resp.status
            raw = resp.read()
            txt = decode_http_bytes(raw, resp.headers.get("Content-Type", ""))
            final_url = resp.geturl()

        if status != 200:
            out.update({"ok": False, "error": f"HTTP {status}", "matched_links": [], "has_changes": False})
            return out

        canary = src.get("canary", "")
        if canary and canary not in txt:
            out.update(
                {
                    "ok": False,
                    "error": f"カナリア不一致 ({canary})",
                    "matched_links": [],
                    "has_changes": False,
                }
            )
            return out

        links = extract_relevant_links(txt, final_url)
        pdf_checked = 0
        for lk in links:
            if lk["is_pdf"] and pdf_checked < 4:
                lk["pdf_sig"] = probe_pdf_head(lk["url"], ctx)
                pdf_checked += 1

        inline_dig = extract_inline_schedule_digest(txt)
        fp = compute_source_fingerprint(links, inline_dig)
        prev_entry = prev_state.get("sources", {}).get(sid)
        prev_urls = set(prev_entry.get("seen_urls", [])) if prev_entry else set()
        prev_pdfs = prev_entry.get("pdf_sigs", {}) if prev_entry else {}
        prev_inline = prev_entry.get("inline_digest", "") if prev_entry else ""

        new_links = []
        for lk in links:
            is_new = False
            if prev_entry is not None:
                if lk["url"] not in prev_urls:
                    is_new = True
                elif lk["is_pdf"] and lk["pdf_sig"] and prev_pdfs.get(lk["url"]) not in ("", lk["pdf_sig"]):
                    is_new = True
            lk["is_new"] = is_new
            if is_new:
                new_links.append(lk)

        inline_changed = bool(prev_entry is not None and prev_inline and prev_inline != inline_dig)
        has_changes = bool(
            prev_entry is not None and (prev_entry.get("fingerprint") != fp) and (len(new_links) > 0 or inline_changed)
        )
        out.update(
            {
                "ok": True,
                "error": "",
                "final_url": final_url,
                "matched_links": links[:12],
                "new_links": new_links,
                "has_changes": has_changes,
                "fingerprint": fp,
                "inline_digest": inline_dig,
                "pdf_sigs": {lk["url"]: lk["pdf_sig"] for lk in links if lk["is_pdf"] and lk["pdf_sig"]},
                "seen_urls": [lk["url"] for lk in links],
            }
        )
        return out
    except Exception as exc:
        out.update({"ok": False, "error": str(exc)[:80], "matched_links": [], "has_changes": False})
        return out


def render_summary_markdown(payload: dict[str, Any]) -> str:
    ok_n = sum(1 for s in payload["sources"] if s["ok"])
    tot_n = len(payload["sources"])
    changed = [s for s in payload["sources"] if s.get("has_changes")]
    failed = [s for s in payload["sources"] if not s["ok"]]

    lines = [
        "# Kansai Career Radar Report",
        "",
        f"- **Último barrido:** `{payload['generated_at_jst']}`",
        f"- **Salud de fuentes oficiales:** **`{ok_n}/{tot_n}` OK**",
        f"- **Instituciones con novedades detectadas:** **`{len(changed)}`**",
        "",
        "## 1. Ventana Prioritaria Inmediata",
        "- **`神戸市 経験者通年枠（総合事務・Dターム）`**: inscripción **`2027-01-01 (vie) → 2027-01-15 (vie)`** (`SPI3 + ES`, ~4,5–5,3 M ¥ con `前歴換算`, incorporación oct 2027 / abr 2028).",
        "",
        "## 2. Novedades Detectadas en Este Barrido",
    ]
    if not changed:
        lines.append("- Sin cambios nuevos respecto al estado anterior guardado (`0` deltas nuevos).")
    else:
        for s in changed:
            lines.append(f"- **🆕 {s['name']}** ({s['category']} · {s['commute']})")
            for nl in s.get("new_links", [])[:5]:
                lines.append(f"  - [{nl['label']}]({nl['url']})")

    if failed:
        lines.extend(["", "## 3. Alertas de Salud (Fuentes a revisar manualmente)"])
        for f in failed:
            lines.append(f"- ⚠️ **{f['name']}**: `{f.get('error')}` — {f['url']}")

    lines.extend(["", "## 4. Enlaces Relevantes Activos Hoy por Institución"])
    for s in payload["sources"]:
        m = s.get("matched_links", [])
        if m:
            lines.append(f"- **{s['name']}** (`{len(m)}` enlaces): {m[0]['label']} → {m[0]['url']}")
    return "\n".join(lines) + "\n"


def write_pwa_assets(web_dir: Path, encrypted_html: str) -> None:
    web_dir.mkdir(parents=True, exist_ok=True)
    (web_dir / "index.html").write_text(encrypted_html, encoding="utf-8")
    (web_dir / ".nojekyll").write_text("", encoding="utf-8")
    manifest = {
        "name": "関西キャリア・公募レーダー",
        "short_name": "公募レーダー",
        "start_url": "./",
        "display": "standalone",
        "background_color": "#f4f7f6",
        "theme_color": "#0f766e",
        "icons": [{"src": "icon.svg", "sizes": "any", "type": "image/svg+xml"}],
    }
    (web_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">'
        '<rect width="128" height="128" rx="28" fill="#0f766e"/>'
        '<circle cx="64" cy="64" r="38" fill="none" stroke="#ccfbf1" stroke-width="6"/>'
        '<circle cx="64" cy="64" r="20" fill="none" stroke="#5eead4" stroke-width="5"/>'
        '<circle cx="64" cy="64" r="7" fill="#ffffff"/>'
        '<line x1="64" y1="64" x2="92" y2="36" stroke="#fbbf24" stroke-width="6" stroke-linecap="round"/>'
        "</svg>"
    )
    (web_dir / "icon.svg").write_text(svg, encoding="utf-8")


def maybe_notify_windows(title: str, msg: str) -> None:
    if sys.platform != "win32":
        return
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null;"
        "$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
        f"$t.GetElementsByTagName('text').Item(0).AppendChild($t.CreateTextNode('{title}')) | Out-Null;"
        f"$t.GetElementsByTagName('text').Item(1).AppendChild($t.CreateTextNode('{msg}')) | Out-Null;"
        "$n = [Windows.UI.Notifications.ToastNotification]::new($t);"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('PowerShell').Show($n);"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], timeout=6, capture_output=True)
    except Exception:
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description="Kansai Career Radar Engine")
    ap.add_argument("--base-dir", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--commit-state", action="store_true")
    ap.add_argument("--web-out", default="", help="Output folder for AES-256-GCM encrypted mobile PWA")
    ap.add_argument("--passcode", default=os.environ.get("RADAR_PASSCODE", ""))
    ap.add_argument("--notify", action="store_true")
    args = ap.parse_args()

    base = Path(args.base_dir)
    cfg = json.loads((base / "sources.json").read_text(encoding="utf-8"))
    state_path = base / "state.json"
    prev_state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(fetch_one_source, s, prev_state) for s in cfg["sources"]]
        results = [f.result() for f in futures]

    # Preserve original ordering in sources.json
    order = {s["id"]: i for i, s in enumerate(cfg["sources"])}
    results.sort(key=lambda x: order.get(x["id"], 999))

    now_jst = datetime.datetime.now(JST).strftime("%Y-%m-%d %H:%M JST")
    payload = {
        "generated_at_jst": now_jst,
        "meta": cfg["meta"],
        "priority_windows": cfg["priority_windows"],
        "sources": results,
        "quick_portals": cfg["quick_portals"],
    }

    reports_dir = base / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    plain_html = render_board_pwa_html(plain_payload=payload)
    (reports_dir / "PANEL_BOARD.html").write_text(plain_html, encoding="utf-8")
    (reports_dir / "SUMMARY.md").write_text(render_summary_markdown(payload), encoding="utf-8")

    if args.web_out:
        if not args.passcode:
            raise SystemExit("ERROR: --web-out requires --passcode or RADAR_PASSCODE env var.")
        env = encrypt_payload_for_webcrypto(payload, args.passcode)
        enc_html = render_board_pwa_html(encrypted_envelope=env)
        write_pwa_assets(Path(args.web_out), enc_html)

    if args.commit_state:
        new_state = {
            "updated_at_jst": now_jst,
            "sources": {
                r["id"]: {
                    "fingerprint": r.get("fingerprint", ""),
                    "inline_digest": r.get("inline_digest", ""),
                    "seen_urls": r.get("seen_urls", []),
                    "pdf_sigs": r.get("pdf_sigs", {}),
                }
                for r in results
                if r.get("ok")
            },
        }
        state_path.write_text(json.dumps(new_state, ensure_ascii=False, indent=2), encoding="utf-8")

    ok_n = sum(1 for r in results if r["ok"])
    chg_n = sum(1 for r in results if r.get("has_changes"))
    print(f"OK: {ok_n}/{len(results)} fuentes sanas | {chg_n} con novedades | {now_jst}")

    if args.notify and chg_n > 0:
        maybe_notify_windows("Kansai Public Career Radar", f"{chg_n} instituciones con novedades detectadas.")

    return 0 if ok_n >= len(results) - 2 else 1


if __name__ == "__main__":
    raise SystemExit(main())
