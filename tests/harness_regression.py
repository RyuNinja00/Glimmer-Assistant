"""Isolated Windows regressions with real Workshop, DPAPI and optional Chromium."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"outputs/Glimmer-Studio"), str(ROOT/"work/deferral")]
import workshop as w
import browser_reader
import preferences
import reddit_auth
import reddit_api
import research_tools as research
import scale

URL = "https://www.reddit.com/r/demo/comments/abc/post/"
BROWSER = "--browser" in sys.argv
if BROWSER:
    sys.argv.remove("--browser")


def listing(*children):
    return dict(kind="Listing", data=dict(children=list(children)))


def thread():
    post = dict(kind="t3", data=dict(id="abc", title="Sample", selftext="Original"))
    replies = listing(*(dict(kind="t1", data=dict(id=f"x{i}", body=f"Reply {i}")) for i in range(9)))
    return [listing(post), listing(dict(kind="t1", data=dict(id="p", body="[deleted]", replies=replies)),
                                   dict(kind="more"))]


def response(data, status=200):
    return Mock(status=status, headers={}, read=Mock(return_value=json.dumps(data).encode()))


class Regression(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = root
        for name, value in (("BOX", root/"Inbox"), ("OUT", root/"Results")):
            value.mkdir()
            self.enterContext(patch.object(w, name, value))
        self.enterContext(patch.object(reddit_auth, "STORE", root/"private/reddit.bin"))
        self.project = w.BOX/"Demo"
        self.project.mkdir()

    def test_search(self):
        (self.project/"code.txt").write_bytes(b"left||right\nleft\nright\nleft|right\n")
        def count(**args):
            return json.loads(w.project_map("Inbox/Demo", **args))["files"][0]["matches"]
        self.assertEqual(count(query="left||right"), 1)
        self.assertEqual(count(query="|"), 2)
        self.assertEqual(count(any_of=["right", "LEFT"]), 4)
        self.assertEqual(count(any_of=["one"]*5+["left"]), 3)
        for terms in ([""], [" "], ["z"*91], ["ok"]*7, "bad"):
            with self.assertRaises(ValueError):
                count(any_of=terms)
        with self.assertRaises(ValueError):
            count(query="left", any_of=["right"])

    def test_filter_preferences(self):
        self.assertEqual(research.search_mode(), "off")
        with patch.object(research, "__file__", str(self.root/"research_tools.py")):
            self.assertEqual(research.search_mode(), "off")
            file = self.root/"Research settings.json"
            for mode in ("moderate", "on", "off"):
                file.write_text(json.dumps({"safe_search":mode}))
                self.assertEqual(research.search_mode(), mode)
                self.assertEqual(research.search_mode("off"), "off")
            file.write_text('{"safe_search":"invalid"}')
            with self.assertRaises(ValueError):
                research.search_mode()

    def test_provider_requests(self):
        from ddgs.engines.brave import Brave
        from ddgs.engines.bing import Bing
        from ddgs.engines.startpage import Startpage
        from ddgs.engines.google import Google
        from ddgs.engines.duckduckgo import Duckduckgo
        from ddgs.results import TextResult
        for mode,brave,startpage,google in (("off","off","none","off"),("on","strict","heavy","active")):
            with patch("ddgs.base.HttpClient") as client:
                Brave().build_payload("sample","us-en",mode,None)
                cookies=client.return_value.client.set_cookies.call_args.args[1]
                self.assertEqual(cookies["safesearch"],brave)
            with patch.object(Startpage,"get_sc",return_value="fixture"):
                self.assertEqual(Startpage().build_payload("sample","us-en",mode,None)["qadf"],startpage)
            with patch("ddgs.DDGS") as client, patch.object(Bing,"request",side_effect=TimeoutError) as bing, \
                 patch.object(Google,"request",return_value="fixture") as request, \
                 patch.object(Google,"extract_results",return_value=[TextResult("Sample","https://example.com/article","sample")]):
                client.return_value.text.side_effect=TimeoutError("private diagnostic")
                attempts={}
                self.assertEqual(research.find("sample",mode,attempts)[0]["title"],"Sample")
                self.assertEqual(attempts,dict(brave="TimeoutError",bing="TimeoutError",startpage="TimeoutError",google="results"))
                self.assertEqual(bing.call_args.kwargs["params"]["adlt"],brave)
                self.assertEqual(request.call_args.kwargs["params"]["safe"],google)
                request.side_effect=TimeoutError("private diagnostic")
                with patch.object(Duckduckgo,"request",return_value=None) as ddg:
                    self.assertEqual(research.find("sample",mode,attempts),[])
                    # 9.14.4 posts form data, 9.16.3 uses GET query parameters.
                    self.assertIn(Duckduckgo.search_method, ("GET", "POST"))
                    field = "params" if Duckduckgo.search_method == "GET" else "data"
                    self.assertEqual(ddg.call_args.kwargs[field]["kp"],"-2" if mode=="off" else "1")
                self.assertEqual(attempts["google"],"TimeoutError")

    def test_public_topic_tags(self):
        url="https://example.com/posts?tag=NSFW&tag=history"
        self.assertEqual(research.safe(url+"&utm_medium=feed"), url)
        self.assertEqual(research.safe("https://amazon.com/s?k=art&tag=referral"), "https://amazon.com/s?k=art")
        with self.assertRaises(ValueError):
            research.safe(url+"&access_token=private")

    def test_short_visible_passages(self):
        self.assertEqual(research.snippets(["", "Adult art history."], {"art"}), ["Adult art history."])
        self.assertEqual(research.snippets(["Page 1", "A full article about painting."], set()), ["A full article about painting."])
        self.assertEqual(research.snippets(["Page 1"], {"painting"}), [])

    def test_generated_search_terms(self):
        topic = ("adult art history "*10).strip()+"?"
        self.assertEqual(len(topic), 180)
        with patch("ddgs.DDGS") as ddgs, patch.object(research,"explicit_results",return_value=[]):
            search = ddgs.return_value.text
            search.return_value=[]
            for shopping,stores,count in ((False,[],3),(True,[],2),(True,["example.com","amazon.com"],2)):
                search.reset_mock()
                result=research.discover(topic,[],stores,[],shopping,1)
                self.assertEqual(result["queries_total"], count)
                actual={c.args[0] for c in search.call_args_list}
                self.assertEqual(len(actual), count)
                self.assertTrue(all(topic in q for q in actual))
                self.assertTrue(all(c.kwargs["safesearch"]=="off" for c in search.call_args_list))
                if stores:
                    self.assertEqual(actual, {"site:example.com "+topic,"site:amazon.com/dp/ "+topic})
            search.reset_mock()
            for bad in (topic+"!", "password=private"):
                for main,questions in ((bad,[]),("art",[bad])):
                    with self.assertRaises(ValueError):
                        research.discover(main,[],[],questions,False,1)
            search.assert_not_called()

    def test_recover_unrelated_search(self):
        wrong = dict(href="https://example.com/page",title="Other topic",body="Different")
        good = dict(href="https://example.com/books",title="Book covers",body="Covers")
        with patch("ddgs.DDGS") as ddgs, patch.object(research,"explicit_results",return_value=[good]), \
             patch.object(research,"inspect",return_value=({"url":good["href"],"status":"read"},[])):
            ddgs.return_value.text.return_value=[wrong]
            out=research.discover("Book covers",[],[],["book covers"],False,1)
            self.assertEqual(len(out["searches"]),1)
            self.assertEqual(out["searches"][0]["backends"],{"brave":"no_matching_links","bing":"results"})
            self.assertEqual(out["pages"][0]["url"],good["href"])
        with patch("ddgs.DDGS") as ddgs, patch.object(research,"explicit_results",return_value=[]):
            ddgs.return_value.text.return_value=[]
            out=research.discover("Book covers",[],[],["Book covers"],False,1)
            self.assertIn("search_recovery",out)

    def test_read(self):
        for lines in (["match", "A"*2400+"B"*300, "more", "skip"],
                      ["match"]*180+["x"*2700+"match", "tail", "end", "skip"]):
            (self.project/"test.txt").write_bytes("\n".join(lines).encode())
            result = {}
            cursor = {}
            for _ in range(6):
                page = json.loads(w.read_file("Demo/test.txt", contains="match", context_lines=2, **cursor))
                for line in page["lines"]:
                    idx, value = line.split(": ", 1)
                    result[int(idx)] = result.get(int(idx), "")+value
                cursor = page["next"]
                if not cursor:
                    break
            self.assertIsNone(cursor)
            self.assertEqual(result, dict(enumerate(lines[:-1], 1)))

    def test_private(self):
        names = ("token.json", "tokens.txt", ".env", "app.env", "access_token.txt")
        for name in names:
            (self.project/name).write_bytes(b"private-fixture")
            with self.assertRaises(ValueError):
                w.read_file("Demo/"+name)
        (self.project/"app.env.md").write_bytes(b"Useful notes")
        with self.assertRaises(ValueError) as error:
            w.read_file("Demo/toke.json")
        visible = w.list_files("Inbox/Demo")+w.project_map("Inbox/Demo")+w.revise_project("Inbox/Demo", [])+str(error.exception)
        self.assertIn("app.env.md", visible)
        self.assertIn("Useful notes", visible)
        for text in ("token.json", "tokens.txt", "access_token.txt", "private-fixture"):
            self.assertNotIn(text, visible)
        self.assertEqual(json.loads(w.project_map("Inbox/Demo"))["omitted_count"], len(names))
        (self.project/"alias.txt").hardlink_to(self.project/"tokens.txt")
        self.assertNotIn("alias.txt", w.list_files("Inbox/Demo"))
        # One linked file is left out and named. It no longer blocks the rest of the project.
        staged = w.revise_project("Inbox/Demo", [])
        self.assertIn("alias.txt (File unavailable or linked", staged)
        self.assertNotIn("private-fixture", staged)
        self.assertFalse((w.OUT.parent/json.loads(staged)["relative_folder"]/"alias.txt").exists())

    def test_memory(self):
        def recall(project, key):
            return json.loads(w.project_memory(project, key=key))
        self.assertEqual(recall("A-B", "lid")["notes"], [])
        for key, value in (("lid_gap", "0.3"), ("lid-gap", "0.5")):
            w.project_memory("A-B", "remember", key, value)
        w.project_memory("A_B", "remember", "lid_gap", "9")
        ambiguous = recall("A-B", "lid gap")
        self.assertEqual(ambiguous["ambiguous_keys"], ["lid-gap", "lid_gap"])
        self.assertEqual(ambiguous["notes"], [])
        with self.assertRaises(ValueError):
            w.project_memory("A-B", "forget", "lid gap")
        w.project_memory("A-B", "remember", "lid_gap", "0.8")
        self.assertEqual(recall("a-b", "lid_gap")["notes"][0]["value"], "0.8")
        w.project_memory("A-B", "forget", "lid_gap")
        self.assertEqual(recall("A-B", "lid gap")["notes"][0]["value"], "0.5")
        self.assertEqual(recall("A_B", "lid_gap")["notes"][0]["value"], "9")
        self.assertEqual(recall("A B", "lid_gap")["notes"], [])
        with self.assertRaises(ValueError):
            w.project_memory("A-B", "remember", "blank", " ")

    def test_notes(self):
        note = json.loads(w.save_handoff("Demo", "A"*3900, ["Measure", "B"*390], blockers=["Need stock"]))
        result = json.loads(w.resume_project("Demo"))
        self.assertEqual(result["last_blockers"], ["Need stock"])
        self.assertEqual(result["last_next_steps"][0], "Measure")
        self.assertTrue(result["actions_truncated"])
        self.assertEqual(result["actions_source"], note["file"])
        self.assertIn("omitted", result["actions_scope"])
        self.assertIn("continued in file", result["handoffs"][0][1])
        self.assertIn("B"*390, Path(note["path"]).read_text())

    def test_multiline_note_preserves_action_context(self):
        note = json.loads(w.save_handoff("Demo", "Previous summary", ["Check first\nthen run"],
                                        blockers=["Missing stock\nfor the second part"]))
        result = json.loads(w.resume_project("Demo"))
        self.assertEqual(result["actions_source"], note["file"])
        self.assertEqual(result["last_blockers"], ["Missing stock\nfor the second part"])
        self.assertEqual(result["last_next_steps"], ["Check first\nthen run"])
        self.assertFalse(result["actions_truncated"])
        self.assertNotIn("actions_source", json.loads(w.resume_project("Unknown")))

    def test_math(self):
        self.assertAlmostEqual(json.loads(w.calculate("1.001**1500"))["result"], 1.001**1500)
        for expr in ("2**5000", "1/0", "(-2)**0.5", "exp(1000)", "1e999", "open('test')"):
            with self.assertRaises(ValueError):
                w.calculate(expr)
        self.assertEqual(json.loads(w.calculate("sqrt(25)"))["result"], 5)

    def test_paths(self):
        files = {"site/index.html": '<link href="../css/app.css?v=2"><script type="module" src="../js/main.mjs"></script>'
                 '<img src="https://example.com/banner.png"><img src="//cdn.example.com/icon.png">',
                 "js/main.mjs": 'import "./part.js";', "js/part.js": "document.getElementById('ghost');",
                 "css/app.css": '@import "./base.css";', "css/base.css": "body {color: gray}",
                 "pkg/a/main.py": "from ..shared import x\n", "pkg/shared.py": "x=1"}
        def warnings():
            return json.loads(w.stage_code(files))["warnings"]
        self.assertEqual(len(warnings()), 1)
        self.assertIn("#ghost", warnings()[0])
        files["site/index.html"] += '<p id="ghost">ok</p>'
        self.assertEqual(warnings(), [])
        files["site/index.html"] += '<link href="../../css/app.css">'
        files["js/main.mjs"] += 'import "../no.js";'
        files["pkg/a/main.py"] += "from ....pkg.shared import x\n"
        files["css/app.css"] += "a {background:url('../no.png')}"
        self.assertEqual(len(warnings()), 4)

    def test_scale(self):
        src = w.BOX/"Estimator"
        original, expected = scale.populate(src)
        text = w.revise_project("Inbox/Estimator", scale.EDITS)
        self.assertIn('"changed"', text[:2000])
        result = json.loads(text)
        self.assertEqual([result[k] for k in ("changed_count","file_count","image_count","unchanged_count")],
                         [2,120,32,118])
        self.assertEqual(json.loads(w.locate(result["manifest"]).read_bytes()), result["files"])
        self.assertIn("new/"+scale.RATE, w.read(result["diff_file"]))
        scale.verify_source(src, original)
        scale.verify(Path(result["folder"]), expected)

    def test_preferences(self):
        folder = self.root/"prefs"
        folder.mkdir()
        file = folder/"settings.json"
        with patch.object(preferences, "settings", file), patch.object(preferences, "D", folder):
            preferences.save_search("off")
            for target in ("json.dump", "os.fsync", "os.replace"):
                with patch(target, side_effect=OSError), self.assertRaises(OSError):
                    preferences.save_search("on")
                self.assertEqual(list(folder.iterdir()), [file])
                self.assertEqual(json.loads(file.read_bytes()), {"safe_search":"off"})
            preferences.save_search("moderate")
            self.assertEqual(json.loads(file.read_bytes())["safe_search"], "moderate")

    def test_shopping(self):
        rows = [dict(title=f"Pack {i}", price=p, currency=c, shipping=s, pack=n, url=f"https://example.com/{i}")
                for i, (p,c,s,n) in enumerate([(19,"USD",None,2),(25,"USD",5,10),(20,"EUR",0,1)])]
        file = w.BOX/"quotes.json"
        def compare():
            file.write_bytes(json.dumps(rows).encode())
            return json.loads(research.publish(w, research.reviewed(w, ["Inbox/quotes.json"]), True))
        eur, usd, partial = compare()["comparison_summary"]
        self.assertEqual((eur["currency"],eur["before_tax"]), ("EUR","20"))
        self.assertEqual((usd["before_tax"],usd["unit_with_shipping"],usd["pack"]), ("30","3.0000","10"))
        self.assertNotIn("before_tax", partial)
        self.assertEqual(partial["missing_costs"], ["shipping"])
        rows *= 6
        result = compare()
        self.assertEqual(result["other_offers"], 8)
        self.assertEqual(len(w.read(result["all_offers"]).splitlines()), 19)
        self.assertFalse(research.matches_rule("/"+"a"*1000, "/"+"*a"*900+"*b$"))
        self.assertFalse(research.matches_rule("/aba", "/ab*ba$"))
        self.assertTrue(research.matches_rule("/abba", "/ab*ba$"))

    def test_auth(self):
        reddit_auth.save("fixture", "synthetic", "test_user")
        self.assertNotIn(b"synthetic", reddit_auth.STORE.read_bytes())
        self.assertEqual(reddit_auth.load()["client_secret"], "synthetic")
        token = response(dict(access_token="fake", token_type="bearer"))
        with patch("urllib3.PoolManager.request", side_effect=[token, response(thread())]) as send:
            result = reddit_api.worker("abc", 0)
            self.assertEqual(result["comments_read"], 9)
            self.assertEqual(result["comments"][0]["parent"], "t1_p")
            self.assertTrue(result["more_unloaded"])
            self.assertEqual(result["next_comment"], 8)
            self.assertEqual(reddit_api.parse(thread(), "abc", 8)["comments"][0]["text"], "Reply 8")
            first, last = send.call_args_list
            self.assertEqual(first.args, ("POST", reddit_api.TOKEN))
            self.assertEqual(last.args, ("GET", reddit_api.API+"abc?limit=120&raw_json=1"))
            self.assertTrue(all(not c.kwargs["redirect"] and not c.kwargs["retries"] for c in (first,last)))
            self.assertNotIn("synthetic", json.dumps(result))
        huge = response({})
        huge.read.return_value = b"x"*32769
        for replies, status in (([huge],"response_too_large"), ([response({},401)],"unauthorized"),
                                ([token,response({},429)],"rate_limited"), ([response({},302)],"redirect_refused"),
                                ([token,response({},307)],"redirect_refused"), ([token,response([])],"malformed_response"),
                                ([TimeoutError("private")],"timeout"), ([response({})],"malformed_response")):
            with patch("urllib3.PoolManager.request", side_effect=replies) as send:
                self.assertEqual(reddit_api.worker("abc",0), {"status":status})
                self.assertEqual(send.call_count,len(replies))
        reddit_auth.STORE.write_bytes(b"broken")
        self.assertEqual(reddit_api.fallback(URL, 0, time.monotonic()+8)["status"], "credentials_unavailable")
        reddit_auth.clear()
        self.assertFalse(reddit_auth.STORE.exists())

    def test_browser_fallback(self):
        with patch.object(browser_reader, "render", return_value=dict(error="robots_denied",reason="public rule")), \
             patch("subprocess.run") as run:
            def browse(url):
                return json.loads(browser_reader.browse(w, url))
            self.assertNotIn("reddit_api", browse(URL))
            reddit_auth.save("fixture", "synthetic", "test_user")
            self.assertNotIn("reddit_api", browse(URL.replace("reddit.com", "reddit.com.example.com")))
            self.assertEqual(browse("https://reddit.com/r/demo/s/share")["reddit_api"]["status"], "full_thread_url_needed")
            run.assert_not_called()
            run.return_value.stdout = json.dumps(reddit_api.parse(thread(), "abc", 0)).encode()
            result = browse(URL)
            self.assertEqual(result["public_access"]["status"], "robots_denied")
            self.assertEqual(result["status"], "authorized_api")
            run.side_effect = subprocess.TimeoutExpired("worker", 1)
            result = browse(URL)
            self.assertEqual((result["status"],result["reddit_api"]["status"]), ("robots_denied","timeout"))

    @unittest.skipUnless(BROWSER, "Supply --browser for real Chromium")
    def test_browser(self):
        for page, status in (("<title>Robot check</title><dialog open>Welcome</dialog>", "manual_review"),
                             ("<title>Age verification: policy research</title><p>Article on public policy.</p>", "rendered"),
                             ("<title>Age verification: policy research</title><dialog open>Verify your age</dialog>", "age_check"),
                             ("<title>FAQ</title><p>Read about age verification systems.</p>", "rendered"),
                             ("<script>alert('Verify you are human')</script>", "manual_review"),
                             ("<script>alert('Verify package integrity')</script><p>Download manual.</p>", "rendered"),
                             ("<script>alert('Verify this image')</script><p>Adult art history.</p>", "rendered"),
                             ("<script>alert('Verify you are human to view this page')</script>", "manual_review"),
                             ("<script>alert('Verify your age')</script>", "age_check"),
                             ("<script>alert('Hello')</script><p>This is an ordinary page.</p>", "rendered")):
            with patch.object(research, "get", return_value=(URL, "text/html", page.encode())), \
                 patch.object(research, "raw", side_effect=AssertionError):
                result = json.loads(browser_reader.browse(w,URL))
                self.assertEqual(result["status"], status, page)
                if "Verify this image" in page:
                    self.assertIn("Adult art history.", result["passages"])
        with patch.object(research, "get", side_effect=research.AccessError("robots_denied","public rule")):
            self.assertEqual(json.loads(browser_reader.browse(w,URL))["status"], "robots_denied")
        code = json.loads(w.stage_code({"index.html": '<p id="real" style="width:720px">Hello</p>'}))
        entry = code["relative_folder"]+"/index.html"
        screens = json.loads(w.test_page(entry))["screens"]
        self.assertIn("p#real", str(screens[0]["overflow_elements"]))
        self.assertTrue(screens[2]["passed"])
        bad = json.loads(w.test_page(entry, True, [["expect","wrong","Hello"]]))
        self.assertTrue(all(not r["passed"] and "real" in r["available_ids"] for r in bad["screens"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
