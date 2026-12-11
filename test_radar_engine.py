"""Unit test suite for radar_engine (filtering, delta detection, PDF HEAD fingerprint, AES-256-GCM)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cryptography.exceptions import InvalidTag
from crypto_aes import decrypt_payload_envelope, encrypt_payload_for_webcrypto
from dashboard_pwa import render_board_pwa_html
from radar_engine import (
    classify_link,
    compute_source_fingerprint,
    extract_inline_schedule_digest,
    extract_relevant_links,
)


class TestRadarEngine(unittest.TestCase):
    def test_classify_link_accepts_target_roles(self) -> None:
        self.assertTrue(classify_link("2026年度 経験者通年枠採用試験（総合事務）", "https://example.jp/ke/index.html"))
        self.assertTrue(classify_link("専任事務職員（キャリア採用）募集要項", "https://example.ac.jp/youkou.pdf"))
        self.assertTrue(classify_link("社会人経験者採用選考のご案内", "https://example.lg.jp/saiyo.html"))

    def test_classify_link_rejects_excluded_noise(self) -> None:
        self.assertFalse(classify_link("令和9年度採用 西宮市職員採用試験（事務C）", "https://nishi.or.jp/c.html"))
        self.assertFalse(classify_link("障害者を対象とした会計年度任用職員【事務】", "https://example.lg.jp/d.html"))
        self.assertFalse(classify_link("技術職（土木・建築・電気）職員募集", "https://example.lg.jp/tech.html"))
        self.assertFalse(classify_link("看護学部 教授・准教授（教員公募）", "https://example.ac.jp/prof.html"))
        self.assertFalse(classify_link("店舗スタッフ アルバイト募集", "https://example.co.jp/part.html"))
        self.assertFalse(classify_link("国際学部", "https://www.kindai.ac.jp/undergraduate/international/"))
        self.assertFalse(classify_link("学長選考について", "https://www.kobe-u.ac.jp/selection/"))
        self.assertFalse(classify_link("病院長候補者選考", "https://www.upc-osaka.ac.jp/selection-hosp"))
        self.assertFalse(classify_link("新卒：キャリアプラン・キャリアパス", "https://www.otit.go.jp/saiyou/new-career.html"))

    def test_extract_relevant_links_ignores_cosmetic_footer_changes(self) -> None:
        html_v1 = """
        <html><body>
          <a href="/saiyo/keikensha.pdf">経験者採用（事務職）募集要項PDF</a>
          <a href="/saiyo/doboku.pdf">技術職（土木）募集要項</a>
          <footer>アクセスカウンター: 10234 / 更新日: 2026-12-11</footer>
        </body></html>
        """
        html_v2 = """
        <html><body>
          <a href="/saiyo/keikensha.pdf">経験者採用（事務職）募集要項PDF</a>
          <a href="/saiyo/doboku.pdf">技術職（土木）募集要項</a>
          <footer>アクセスカウンター: 99999 / 更新日: 2026-12-15</footer>
        </body></html>
        """
        links1 = extract_relevant_links(html_v1, "https://www.example.ac.jp/recruit/")
        links2 = extract_relevant_links(html_v2, "https://www.example.ac.jp/recruit/")
        self.assertEqual(len(links1), 1)
        self.assertEqual(links1[0]["url"], "https://www.example.ac.jp/saiyo/keikensha.pdf")
        self.assertEqual(compute_source_fingerprint(links1), compute_source_fingerprint(links2))

    def test_pdf_overwrite_changes_fingerprint(self) -> None:
        l1 = [{"url": "https://x.jp/youkou.pdf", "label": "事務職員募集要項", "pdf_sig": "etag1|len100"}]
        l2 = [{"url": "https://x.jp/youkou.pdf", "label": "事務職員募集要項", "pdf_sig": "etag2|len250"}]
        self.assertNotEqual(compute_source_fingerprint(l1), compute_source_fingerprint(l2))

    def test_aes_256_gcm_roundtrip_and_wrong_passcode_rejection(self) -> None:
        sample = {"generated_at_jst": "2026-12-11 19:00 JST", "meta": {"board_title_jp": "テスト"}, "sources": []}
        env = encrypt_payload_for_webcrypto(sample, "kansai2027")
        self.assertEqual(env["alg"], "AES-256-GCM")
        recovered = decrypt_payload_envelope(env, "kansai2027")
        self.assertEqual(recovered["meta"]["board_title_jp"], "テスト")
        with self.assertRaises(InvalidTag):
            decrypt_payload_envelope(env, "wrongpass")

    def test_encrypted_html_contains_zero_plaintext_data(self) -> None:
        secret_org = "超機密テスト大学法人"
        sample = {
            "generated_at_jst": "2026-12-11",
            "meta": {"board_title_jp": "関西レーダー"},
            "priority_windows": [{"org": secret_org}],
            "sources": [],
            "quick_portals": [],
        }
        env = encrypt_payload_for_webcrypto(sample, "osaka7788")
        html_doc = render_board_pwa_html(encrypted_envelope=env)
        self.assertNotIn(secret_org, html_doc)
        self.assertIn('const MODE = "encrypted";', html_doc)


    def test_inline_schedule_digest_detects_text_only_recruitment_updates(self) -> None:
        h1 = "<html><body><main><p>受付期間：2026年9月1日〜9月30日（受付終了）</p><footer>更新日: 2026-12-01</footer></main></body></html>"
        h2 = "<html><body><main><p>受付期間：2026年9月1日〜9月30日（受付終了）</p><footer>更新日: 2026-12-11</footer></main></body></html>"
        h3 = "<html><body><main><p>受付期間：2027年1月10日〜1月31日（募集中）</p><footer>更新日: 2026-12-11</footer></main></body></html>"
        d1 = extract_inline_schedule_digest(h1)
        d2 = extract_inline_schedule_digest(h2)
        d3 = extract_inline_schedule_digest(h3)
        self.assertEqual(d1, d2)
        self.assertNotEqual(d1, d3)


if __name__ == "__main__":
    unittest.main()
