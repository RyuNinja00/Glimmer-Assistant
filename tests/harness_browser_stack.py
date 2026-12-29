"""Offline unit and integration tests for Priorities 1-4 in the browser image and research stack.

Runs with standard Python 3.12+ and Pillow (no Chromium, mcp, lxml, or live network required).
Verifies:
- Priority 1: lazy-source fallback grouping, transparent placeholder detection and recovery,
  repeated bytes, valid small icon, explicit pixel inspection, and all-placeholder shortfalls.
- Priority 2: separated candidate/attempted/attached/duplicate/placeholder/unsupported/failed/
  visually_verified counts, independent text vs image status, explicit SVG unsupported_format,
  and full 26-candidate desktop retest reproduction.
- Priority 3: metadata label paging (0 image bytes transferred), cross-call deduplication across
  batches, page-order change detection, intentional repeats (fresh start_image=0 & allow_duplicates),
  and byte/request tracking.
- Priority 4: synthetic redirect chains (valid, missing Location 307, cross-site, root, unsafe, loop),
  robots.txt policy lookup errors distinct from page/image denials, Chromium phase error propagation,
  and research_tools.discover() partial recovery (2 empty queries + 1 useful) and full exhaustion.
"""
import io
import json
from pathlib import Path
import sys
import time
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "outputs/Glimmer-Studio"
sys.path[:0] = [str(STUDIO), str(ROOT / "tests")]


def _install_offline_stubs():
    if "lxml" not in sys.modules:
        try:
            import lxml  # noqa: F401
        except ImportError:
            lxml_mod = ModuleType("lxml")
            lxml_mod.html = SimpleNamespace()
            lxml_mod.etree = SimpleNamespace()
            sys.modules["lxml"] = lxml_mod
            sys.modules["lxml.html"] = lxml_mod.html
            sys.modules["lxml.etree"] = lxml_mod.etree
    if "ddgs" not in sys.modules:
        ddgs_mod = ModuleType("ddgs")
        ddgs_mod.DDGS = object
        sys.modules["ddgs"] = ddgs_mod
    from harness_v2 import load_workshop_with_stub
    w, r = load_workshop_with_stub()
    mcp_types = sys.modules["mcp.types"]
    if not hasattr(mcp_types, "ImageContent"):
        mcp_types.ImageContent = lambda **kw: SimpleNamespace(**kw)
    if not hasattr(mcp_types, "TextContent"):
        mcp_types.TextContent = lambda **kw: SimpleNamespace(**kw)
    import browser_reader as br
    return w, r, br


def make_png(size, color, mode="RGB"):
    buf = io.BytesIO()
    Image.new(mode, size, color).save(buf, "PNG")
    return buf.getvalue()


def fake_render_payload(images, lines=None, comments=None, links=None, title="Gallery"):
    return {
        "first": {"title": title, "lead": " ".join(lines or []), "dialogs": ""},
        "last": {"title": title, "lead": " ".join(lines or []), "dialogs": ""},
        "dialog": "",
        "expanded": 0,
        "assets": 0,
        "blocked": 0,
        "alerts_dismissed": 0,
        "lines": lines or [],
        "links": links or [],
        "comments": comments or [],
        "images": images,
    }


URL = "https://example.com/gallery"
CDN = "https://media.example.org"


class BrowserStackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w, cls.r, cls.br = _install_offline_stubs()

    def test_page_connection_scope_and_cleanup(self):
        r = self.r
        deadline = time.monotonic()+90
        with patch.object(r, "resolve", return_value="93.184.216.34") as dns, \
             patch.object(r.urllib3, "HTTPSConnectionPool", autospec=True) as factory:
            # Distinct mocks let us check that a bad response cannot poison a later one.
            from unittest.mock import MagicMock
            def create(*args, **kwargs):
                pool = MagicMock()
                response = pool.urlopen.return_value
                response.status = 200
                response.headers = {"Content-Type": "text/plain"}
                response.stream.return_value = [b"book"]
                return pool
            factory.side_effect = create
            self.assertIsNone(r._PAGE_POOLS.get())
            with self.assertRaisesRegex(RuntimeError, "render failed"):
                with r.page_connections():
                    self.assertEqual(r.raw(URL, deadline)[2], b"book")
                    first = next(iter(r._PAGE_POOLS.get().values()))
                    r.raw(URL+"?p=2", deadline)
                    self.assertEqual((dns.call_count, factory.call_count, first.urlopen.call_count), (2, 1, 2))
                    self.assertEqual(factory.call_args.args[0], dns.return_value)
                    tls = factory.call_args.kwargs
                    self.assertEqual((tls["cert_reqs"], tls["server_hostname"], tls["assert_hostname"]),
                                     ("CERT_REQUIRED", "example.com", "example.com"))
                    self.assertFalse(first.urlopen.call_args.kwargs["redirect"])
                    self.assertFalse(first.urlopen.call_args.kwargs["retries"])
                    # The same IP with a different hostname must use a separate pool.
                    r.raw(CDN, deadline)
                    dns.return_value = "93.184.216.35"
                    r.raw(URL, deadline)
                    self.assertEqual(factory.call_count, 3)
                    # A page-local pool never bypasses a failed address check.
                    dns.side_effect = ValueError("Only public destinations")
                    with self.assertRaisesRegex(ValueError, "Only public"):
                        r.raw(URL, deadline)
                    dns.side_effect = None
                    current = r._PAGE_POOLS.get()[("example.com", dns.return_value)]
                    with self.assertRaisesRegex(ValueError, "size limit"):
                        r.raw(URL, deadline, 2)
                    current.close.assert_called_once()
                    r.raw(URL, deadline)
                    self.assertEqual(factory.call_count, 4)
                    pools = list(r._PAGE_POOLS.get().values())
                    raise RuntimeError("render failed")
            self.assertIsNone(r._PAGE_POOLS.get())
            for pool in pools:
                pool.close.assert_called_once()
            with r.page_connections():
                r.raw(URL, deadline)
            r.raw(URL, deadline)
            r.raw(URL, deadline)
            self.assertEqual(factory.call_count, 7)

    def setUp(self):
        self.br.reset_traversal_state()
        self.r.ROBOTS.clear()
        self.r.SCHEDULE.clear()
        self.blank_png = make_png((1, 1), (0, 0, 0, 0), mode="RGBA")
        self.icon_png = make_png((16, 16), (120, 40, 200), mode="RGB")
        self.red_png = make_png((90, 60), (220, 30, 30))
        self.blue_png = make_png((90, 60), (30, 90, 220))
        self.green_png = make_png((90, 60), (30, 180, 70))
        self.gold_png = make_png((90, 60), (220, 180, 20))

    def _mock_transport(self, files, robots=b"User-agent: *\nAllow: /"):
        history = []

        def raw(url, deadline, limit=self.r.LIMIT, asset_types=()):
            history.append(url)
            path = urlsplit(url).path
            if path == "/robots.txt":
                if isinstance(robots, tuple):
                    return robots
                return 200, "text/plain", robots, ""
            entry = files[path]
            if callable(entry):
                return entry(url)
            if isinstance(entry, tuple):
                return entry
            return 200, "image/png", entry, ""

        return raw, history

    def test_priority1_lazy_fallback_placeholders_icons_and_explicit_pixel(self):
        files = {
            "/real1.png": self.red_png,
            "/real2.png": self.blue_png,
            "/real3.png": self.green_png,
            "/copy1.png": self.red_png,
            "/blank.png": self.blank_png,
            "/icon16.png": self.icon_png,
        }
        raw, history = self._mock_transport(files)
        # Element 0: primary=real1, fallback=blank -> blank must NEVER be fetched
        # Element 1: primary=blank, fallback=real2 -> detects placeholder, recovers via fallback!
        # Element 2: standalone blank -> skipped, batch keeps filling!
        # Element 3: duplicate bytes of real1 -> skipped as duplicate!
        # Element 4: valid 16x16 small icon -> accepted!
        images = [
            {"url": f"{CDN}/real1.png", "fallbacks": [f"{CDN}/blank.png"], "label": "LazyGood", "kind": "image", "size": 5400, "order": 0},
            {"url": f"{CDN}/blank.png", "fallbacks": [f"{CDN}/real2.png"], "label": "FallbackReal", "kind": "image", "size": 5400, "order": 1},
            {"url": f"{CDN}/blank.png", "fallbacks": [], "label": "StandaloneBlank", "kind": "image", "size": 5400, "order": 2},
            {"url": f"{CDN}/copy1.png", "fallbacks": [], "label": "DupOfReal1", "kind": "image", "size": 5400, "order": 3},
            {"url": f"{CDN}/icon16.png", "fallbacks": [], "label": "SmallBadge", "kind": "image", "size": 256, "order": 4},
        ]
        # Note: Element 2 shares primary URL /blank.png with Element 1, so give Element 2 its own URL /blank2.png
        files["/blank2.png"] = self.blank_png
        images[2]["url"] = f"{CDN}/blank2.png"

        with patch.object(self.br, "render", return_value=fake_render_payload(images)), \
             patch.object(self.r, "raw", side_effect=raw), patch.object(self.r, "pace"):
            blocks = self.br.previews(self.w, URL, "", 3)
            meta = json.loads(blocks[0].text)
            self.assertEqual(meta["status"], "images_attached")
            self.assertEqual(meta["text_status"], "no_readable_content")
            self.assertEqual(meta["attached_count"], 3)
            self.assertEqual(len(blocks) - 1, 3)
            self.assertEqual(meta["shortfall"], 0)
            self.assertEqual(meta["placeholder_skipped_count"], 2)  # Element 1 primary + Element 2 standalone
            self.assertEqual(meta["duplicate_count"], 1)
            self.assertEqual([a["label"] for a in meta["attachments"]], ["LazyGood", "FallbackReal", "SmallBadge"])
            self.assertTrue(meta["attachments"][1]["used_fallback"])
            self.assertEqual(meta["visually_verified_count"], 0)

        # Explicit request for a transparent pixel AND direct blank URL both succeed.
        only_blanks = [
            {"url": f"{CDN}/blank.png", "fallbacks": [], "label": "Pixel 1", "kind": "image", "size": 1, "order": 0},
            {"url": f"{CDN}/blank2.png", "fallbacks": [], "label": "Pixel 2", "kind": "image", "size": 1, "order": 1},
        ]
        with patch.object(self.br, "render", return_value=fake_render_payload(only_blanks)), \
             patch.object(self.r, "raw", side_effect=raw), patch.object(self.r, "pace"):
            px = json.loads(self.br.previews(self.w, URL, "transparent pixel", 1)[0].text)
            self.assertEqual(px["attached_count"], 1)
            self.assertEqual(px["placeholder_skipped_count"], 0)

            shortfall = json.loads(self.br.previews(self.w, URL, "photos", 3)[0].text)
            self.assertEqual(shortfall["status"], "no_images_attached")
            self.assertEqual(shortfall["attached_count"], 0)
            self.assertEqual(shortfall["placeholder_skipped_count"], 2)
            self.assertEqual(shortfall["shortfall"], 3)
            self.assertTrue(shortfall["exhausted"])

        with patch.object(self.r, "raw", side_effect=raw), patch.object(self.r, "pace"):
            direct = json.loads(self.br.previews(self.w, f"{CDN}/blank.png", "", 1)[0].text)
            self.assertEqual(direct["attached_count"], 1)
            self.assertEqual(direct["text_status"], "direct_image")

    def test_priority2_26_candidate_desktop_retest_and_svg_reporting(self):
        files = {"/blank.png": self.blank_png, "/svg_disguised": (200, "image/svg+xml", b"<svg/>", "")}
        images = []
        for i in range(21):
            files[f"/photo{i}.png"] = make_png((80, 60), ((i * 11) % 255, (i * 37) % 255, (i * 71) % 255))
            images.append({"url": f"{CDN}/photo{i}.png", "fallbacks": [], "label": f"Photo {i}", "kind": "image", "size": 4800, "order": i})
        images.append({"url": f"{CDN}/blank.png", "fallbacks": [], "label": "BlankSlot", "kind": "image", "size": 4800, "order": 21})
        for i in range(3):
            images.append({"url": f"{CDN}/icon{i}.svg", "fallbacks": [], "label": f"Vector {i}", "kind": "image", "size": 4800, "order": 22 + i})
        # 26th candidate: SVG served via Content-Type without .svg extension
        images.append({"url": f"{CDN}/svg_disguised", "fallbacks": [], "label": "VectorMime", "kind": "image", "size": 4800, "order": 25})

        raw, history = self._mock_transport(files)
        with patch.object(self.br, "render", return_value=fake_render_payload(images)), \
             patch.object(self.r, "raw", side_effect=raw), patch.object(self.r, "pace"):
            offset = 0
            totals = dict(attached=0, placeholder=0, unsupported=0, failed=0, examined=0)
            batches = []
            for _ in range(10):
                meta = json.loads(self.br.previews(self.w, URL, "", 4, start_image=offset)[0].text)
                batches.append(meta)
                self.assertEqual(meta["candidates_total"], 26)
                self.assertEqual(meta["visually_verified_count"], 0)
                self.assertEqual(meta["text_status"], "no_readable_content")
                totals["attached"] += meta["attached_count"]
                totals["placeholder"] += meta["placeholder_skipped_count"]
                totals["unsupported"] += meta["unsupported_format_count"]
                totals["failed"] += meta["failed_count"]
                totals["examined"] += meta["candidates_examined"]
                if meta["exhausted"]:
                    self.assertNotIn("next_image", meta)
                    break
                offset = meta["next_image"]
            self.assertEqual(totals, dict(attached=21, placeholder=1, unsupported=4, failed=0, examined=26))
            # .svg URLs were rejected BEFORE any network fetch!
            self.assertFalse(any(u.endswith(".svg") for u in history))
            # Final batch explicitly reported the SVG omissions
            last_reasons = [o["reason"] for o in batches[-1]["omissions"]]
            self.assertTrue(any("SVG" in r for r in last_reasons))

    def test_priority3_metadata_paging_cross_call_dedup_order_change_and_repeat(self):
        # 1. Titles-only metadata paging across 30 labels transfers 0 image bytes.
        many_images = [
            {"url": f"{CDN}/img{i}.png", "fallbacks": [], "label": f"Catalog Title {i:02d}", "kind": "image", "size": 4000, "order": i}
            for i in range(30)
        ]
        with patch.object(self.br, "render", return_value=fake_render_payload(many_images, lines=["Catalog intro text here."])), \
             patch.object(self.br, "checked_image", side_effect=AssertionError("Metadata read must not fetch images")):
            page1 = json.loads(self.br.browse(self.w, url=URL))
            self.assertEqual(page1["image_labels_total"], 30)
            self.assertEqual(len(page1["image_labels_in_page_order"]), 24)
            self.assertEqual(page1["next_label_offset"], 24)
            page2 = json.loads(self.br.browse(self.w, url=URL, start_image=page1["next_label_offset"]))
            self.assertEqual(len(page2["image_labels_in_page_order"]), 6)
            self.assertEqual(page2["image_labels_in_page_order"][0], "Catalog Title 24")
            self.assertNotIn("next_label_offset", page2)

        # 2. Cross-call duplicate suppression across batches + page-order change + deliberate repeat.
        files = {
            "/a.png": self.red_png,
            "/a_copy.png": self.red_png,  # identical bytes at different URL!
            "/b.png": self.blue_png,
            "/c.png": self.green_png,
        }
        raw, _ = self._mock_transport(files)
        order_v1 = [
            {"url": f"{CDN}/a.png", "fallbacks": [], "label": "Alpha", "kind": "image", "size": 4000, "order": 0},
            {"url": f"{CDN}/a_copy.png", "fallbacks": [], "label": "AlphaCopy", "kind": "image", "size": 4000, "order": 1},
            {"url": f"{CDN}/b.png", "fallbacks": [], "label": "Beta", "kind": "image", "size": 4000, "order": 2},
            {"url": f"{CDN}/c.png", "fallbacks": [], "label": "Gamma", "kind": "image", "size": 4000, "order": 3},
        ]
        with patch.object(self.r, "raw", side_effect=raw), patch.object(self.r, "pace"):
            with patch.object(self.br, "render", return_value=fake_render_payload(order_v1)):
                b1 = json.loads(self.br.previews(self.w, URL, "parts", 1, start_image=0)[0].text)
                self.assertEqual(b1["attachments"][0]["label"], "Alpha")
                self.assertEqual(b1["bytes_downloaded"], len(self.red_png))
                self.assertEqual(b1["network_requests"], 1)

                # Batch 2 encounters AlphaCopy (same bytes as Alpha from call 1!) -> skips & returns Beta!
                b2 = json.loads(self.br.previews(self.w, URL, "parts", 1, start_image=b1["next_image"])[0].text)
                self.assertEqual(b2["attachments"][0]["label"], "Beta")
                self.assertEqual(b2["duplicate_count"], 1)
                self.assertEqual(b2["omissions"][0]["reason"], "duplicate_across_calls")

                # Deliberate repeat mid-traversal with allow_duplicates=True returns AlphaCopy!
                rep = json.loads(self.br.previews(self.w, URL, "parts", 1, start_image=1, allow_duplicates=True)[0].text)
                self.assertEqual(rep["attachments"][0]["label"], "AlphaCopy")
                self.assertEqual(rep["duplicate_count"], 0)

            # Page order shifts dynamically before batch 3 -> flags page_order_changed and still skips seen Alpha!
            order_v2 = [
                {"url": f"{CDN}/c.png", "fallbacks": [], "label": "Gamma", "kind": "image", "size": 4000, "order": 0},
                {"url": f"{CDN}/b.png", "fallbacks": [], "label": "Beta", "kind": "image", "size": 4000, "order": 1},
                {"url": f"{CDN}/a.png", "fallbacks": [], "label": "Alpha", "kind": "image", "size": 4000, "order": 2},
                {"url": f"{CDN}/c.png", "fallbacks": [], "label": "Gamma2", "kind": "image", "size": 4000, "order": 3},
            ]
            with patch.object(self.br, "render", return_value=fake_render_payload(order_v2)):
                b3 = json.loads(self.br.previews(self.w, URL, "parts", 1, start_image=2)[0].text)
                self.assertTrue(b3["page_order_changed"])
                self.assertEqual(b3["duplicate_count"], 1)  # Alpha shifted to index 2 and was still caught!

            # Fresh chat / restart at start_image=0 resets traversal so Alpha is returned cleanly again.
            with patch.object(self.br, "render", return_value=fake_render_payload(order_v1)):
                fresh = json.loads(self.br.previews(self.w, URL, "parts", 1, start_image=0)[0].text)
                self.assertEqual(fresh["attachments"][0]["label"], "Alpha")
                self.assertEqual(fresh["duplicate_count"], 0)

    def test_priority4_redirects_robots_phase_errors_and_research_recovery(self):
        # 1. Synthetic redirect chains in research_tools.get()
        def run_get(route_map, start_url="https://example.com/start"):
            self.r.ROBOTS.clear()
            self.r.SCHEDULE.clear()

            def fake_raw(u, deadline, limit=self.r.LIMIT, asset_types=()):
                path = urlsplit(u).path
                if path == "/robots.txt":
                    return route_map.get("/robots.txt", (200, "text/plain", b"User-agent: *\nAllow: /", ""))
                return route_map[path]

            with patch.object(self.r, "raw", side_effect=fake_raw), patch.object(self.r, "pace"):
                return self.r.get(start_url, time.monotonic() + 5)

        # Valid 2-hop same-host redirect succeeds
        dest, kind, body = run_get({
            "/start": (302, "text/plain", b"", "/hop1"),
            "/hop1": (307, "text/plain", b"", "/final"),
            "/final": (200, "text/html", b"<p>Final page</p>", ""),
        })
        self.assertEqual(dest, "https://example.com/final")

        # HTTP 307 without Location header -> redirect_missing_location
        with self.assertRaises(self.r.AccessError) as ctx:
            run_get({"/start": (307, "text/plain", b"", "")})
        self.assertEqual(ctx.exception.status, "redirect_missing_location")

        # Cross-site redirect -> redirect_blocked
        with self.assertRaises(self.r.AccessError) as ctx:
            run_get({"/start": (302, "text/plain", b"", "https://other.org/page")})
        self.assertEqual(ctx.exception.status, "redirect_blocked")

        # Storefront root redirect -> redirect_blocked
        with self.assertRaises(self.r.AccessError) as ctx:
            run_get({"/start": (302, "text/plain", b"", "/")})
        self.assertEqual(ctx.exception.status, "redirect_blocked")

        # Redirect to disallowed private/non-https destination -> redirect_blocked
        with self.assertRaises(self.r.AccessError) as ctx:
            run_get({"/start": (302, "text/plain", b"", "http://127.0.0.1/admin")})
        self.assertEqual(ctx.exception.status, "redirect_blocked")

        # Redirect loop (>4 hops) -> redirect_loop
        with self.assertRaises(self.r.AccessError) as ctx:
            run_get({"/start": (302, "text/plain", b"", "/start")})
        self.assertEqual(ctx.exception.status, "redirect_loop")

        for code in (401,403,404,410):
            self.assertEqual(run_get({"/robots.txt":(code,"text/plain",b"",""),
                                     "/start":(200,"text/html",b"ok","")})[-1],b"ok")
        # robots.txt policy lookup failures stay distinct as robots_unavailable
        for rob_resp, expected_sub in (
            ((503, "text/plain", b"", ""), "robots.txt HTTP 503"),
            ((307, "text/plain", b"", ""), "redirect missing Location"),
            ((302, "text/plain", b"", "http://other.org/robots.txt"), "disallowed destination"),
            ((200, "text/html", b"<!doctype html><html>Blocked</html>", ""), "returned HTML"),
        ):
            with self.assertRaises(self.r.AccessError) as ctx:
                run_get({"/robots.txt": rob_resp, "/start": (200, "text/html", b"ok", "")})
            self.assertEqual(ctx.exception.status, "robots_unavailable")
            self.assertIn(expected_sub, str(ctx.exception))

        # 2. Chromium phase failure propagation in browser_reader
        with patch.object(self.br, "render", return_value={
            "error": "browser_error",
            "phase": "extract",
            "error_name": "Error",
            "reason": "Page navigated unexpectedly during extract",
        }):
            err = json.loads(self.br.browse(self.w, url=URL))
            self.assertEqual(err["status"], "browser_error")
            self.assertEqual(err["phase"], "extract")
            self.assertEqual(err["error_name"], "Error")
            self.assertIn("during extract", err["reason"])

        with patch.object(self.br, "render", return_value={
            "error": "browser_timeout",
            "phase": "follow_link",
            "error_name": "TimeoutError",
            "reason": "Chromium timed out during follow_link",
        }):
            to = json.loads(self.br.previews(self.w, URL, "", 2)[0].text)
            self.assertEqual(to["status"], "browser_timeout")
            self.assertEqual(to["phase"], "follow_link")

        # 3. Research recovery in discover(): two empty queries followed by one useful query, and full exhaustion
        def fake_find(q, mode, attempts, accept):
            if "useful" in q:
                attempts["bing"] = "results"
                return [{"url": "https://docs.example.org/guide", "title": "Widget useful guide", "snippet": "Widget specs"}]
            attempts["brave"] = "no_usable_links"
            attempts["bing"] = "no_usable_links"
            return []

        with patch.object(self.r, "find", side_effect=fake_find), \
             patch.object(self.r, "inspect", return_value=({"url": "https://docs.example.org/guide", "status": "read", "evidence": ["Specs"]}, [])):
            partial = self.r.discover("widget", [], [], ["empty one", "useful guide"], False, 2)
            self.assertEqual((partial["queries_total"], partial["queries_with_matches"], partial["queries_empty"]), (3, 1, 2))
            self.assertIn("2 of 3", partial["search_recovery"])
            self.assertTrue(all("elapsed_ms" in s for s in partial["searches"]))
            self.assertEqual(len(partial["pages"]), 1)

            exhausted = self.r.discover("widget", [], [], ["empty one", "empty two"], False, 2)
            self.assertEqual((exhausted["queries_total"], exhausted["queries_with_matches"], exhausted["queries_empty"]), (3, 0, 3))
            self.assertIn("No matching index results across all queries", exhausted["search_recovery"])

    def test_audit_regressions_srcset_traversal_and_robots_host(self):
        # 1. allowed() handles uppercase host without IndexError
        self.r.ROBOTS.clear()
        with patch.object(self.r, "raw", return_value=(200, "text/plain", b"User-agent: *\nDisallow: /secret*\n", "")), \
             patch.object(self.r, "pace"):
            with self.assertRaises(self.r.AccessError) as ctx:
                self.r.allowed("https://EXAMPLE.COM/secret-page", time.monotonic() + 5)
            self.assertEqual(ctx.exception.status, "robots_denied")

        # 2. start_image=0 with allow_duplicates=True still resets TRAVERSAL_STATE for subsequent pages
        files = {
            "/a.png": make_png((40, 40), (10, 20, 30)),
            "/b.png": make_png((40, 40), (40, 50, 60)),
        }
        images = [
            {"url": f"{CDN}/a.png", "fallbacks": [], "label": "A", "kind": "image", "size": 1600, "order": 0},
            {"url": f"{CDN}/b.png", "fallbacks": [], "label": "B", "kind": "image", "size": 1600, "order": 1},
            {"url": f"{CDN}/a.png?dup=1", "fallbacks": [], "label": "Adup", "kind": "image", "size": 1600, "order": 2},
        ]
        files["/a.png"] = make_png((40, 40), (10, 20, 30))

        def transport(url, deadline, limit=self.r.LIMIT, asset_types=()):
            path = urlsplit(url).path
            if path == "/robots.txt":
                return 200, "text/plain", b"User-agent: *\nAllow: /", ""
            return 200, "image/png", files[path], ""

        with patch.object(self.br, "render", return_value=fake_render_payload(images)), \
             patch.object(self.r, "raw", side_effect=transport), \
             patch.object(self.r, "pace"):
            b0 = json.loads(self.br.previews(self.w, URL, "items", 1, start_image=0, allow_duplicates=True)[0].text)
            self.assertEqual(b0["attached_count"], 1)
            # Subsequent page with allow_duplicates=False deduplicates against b0's recorded digest!
            b1 = json.loads(self.br.previews(self.w, URL, "items", 2, start_image=1, allow_duplicates=False)[0].text)
            self.assertEqual(b1["attached_count"], 1)
            self.assertEqual(b1["duplicate_count"], 1)

        # 3. Verify browser-read.cjs pickSrcset handles commas inside CDN URLs (Cloudinary/Amazon)
        import subprocess
        js_src = (STUDIO / "browser-read.cjs").read_text("utf8")
        start_idx = js_src.index("const resolveHttps=")
        end_idx = js_src.index("const addGroup=")
        snippet = (
            "const document={baseURI:'https://example.com/'};\n"
            + js_src[start_idx:end_idx]
            + "\nconst out=["
            + "pickSrcset('https://res.cloudinary.com/demo/image/upload/w_400,f_auto,q_auto/a.jpg 400w, https://res.cloudinary.com/demo/image/upload/w_800,f_auto,q_auto/a.jpg 800w'),"
            + "pickSrcset('https://cdn.example.org/p1.jpg 1x,https://cdn.example.org/p2.jpg 2x'),"
            + "pickSrcset('https://cdn.example.org/solo,param.jpg')];"
            + "console.log(JSON.stringify(out));"
        )
        proc = subprocess.run(["node", "-e", snippet], capture_output=True, text=True, check=True)
        parsed = json.loads(proc.stdout)
        self.assertEqual(parsed, [
            "https://res.cloudinary.com/demo/image/upload/w_800,f_auto,q_auto/a.jpg",
            "https://cdn.example.org/p2.jpg",
            "https://cdn.example.org/solo,param.jpg",
        ])


if __name__ == "__main__":
    assert __debug__, "Run without -O"
    unittest.main(verbosity=2)
