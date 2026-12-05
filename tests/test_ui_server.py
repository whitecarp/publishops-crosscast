"""vpub ui: a console on 127.0.0.1 that only reads. Any page the person has open can send requests to that address, so every request has
to come from the console's own page, and nothing a view does may reach a platform, start a browser or leave the computer."""
import contextlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import socket
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from video_publisher import adapters, cli, ui_server
from video_publisher.browser_runtime import remember_identity
from video_publisher.core import Ledger, PLATFORMS, atomic_json, home, now

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/video_publisher/ui_static"
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
VIDEO_A, VIDEO_B, VIDEO_C = "a" * 64, "b" * 64, "c" * 64


def attempt(ledger, platform, video, state, title, method, receipt, error=None, plan_hash=None, **extra):
    """One publication record, written the way vpub publish writes it: a claim, then the record saved with its receipt's state."""
    plan_hash = plan_hash or (video[:8] + platform)
    key = ledger.claim(platform, "default", video, {})
    record = {"plan_hash": plan_hash, "title": title, "identity": {"identity": "owner-" + platform},
              "options": {"account": "default", "method": method, "title": title},
              "approved_plan": {"video": str(Path("C:/videos") / (video[:6] + ".mp4")), "confirmation": plan_hash},
              "started_at": now(), "receipt": {"state": state, "method": method, **receipt}, **extra}
    if error:
        record["error"] = error
    ledger.save(key, state, record)
    return key


def seed():
    """Fixture receipts in the real on-disk format: the ledger, a durable browser receipt, saved sign-in records and bili-cli's file."""
    ledger = Ledger()
    keys = {}
    try:
        keys["bilibili"] = attempt(ledger, "bilibili", VIDEO_A, "SUBMISSION_VERIFIED", "春日短片 第一集", "cli",
                                   {"id": "BV1test411c7m", "url": "https://www.bilibili.com/video/BV1test411c7m"})
        keys["youtube_unverified"] = attempt(ledger, "youtube", VIDEO_A, "SUBMITTED_UNVERIFIED", "春日短片 第一集", "browser",
                                             {"final_submit_attempted": True, "phase": "reading_back"},
                                             error={"code": "readback_failed", "message": "Studio did not show the new video in time."})
        keys["douyin"] = attempt(ledger, "douyin", VIDEO_A, "PREPARATION_INCOMPLETE", "春日短片", "browser",
                                 {"final_submit_attempted": False, "phase": "uploading"},
                                 error={"code": "browser_timeout", "message": "The upload page did not finish loading."}, plan_hash="durableplan")
        keys["youtube_chapters"] = attempt(ledger, "youtube", VIDEO_B, "SUBMISSION_VERIFIED", "Spring short, part 2", "browser",
                                           {"id": "abcdefghijk", "url": "https://www.youtube.com/watch?v=abcdefghijk", "chapters_state": "PENDING"})
        keys["instagram"] = attempt(ledger, "instagram", VIDEO_B, "PREVIEW_READY", "Spring short, part 2", "browser", {"final_submit_attempted": False})
        keys["x"] = attempt(ledger, "x", VIDEO_B, "WAITING_FOR_USER", "Spring short, part 2", "browser", {"observation": "X asked for a check."})
        keys["unknown"] = attempt(ledger, "x", VIDEO_C, "UNKNOWN", "Rain test", "browser", {"final_submit_attempted": True},
                                  error={"code": "browser_step_timeout", "message": "The post button stayed busy."})
    finally:
        ledger.close()
    # The worker's own copy of a receipt, which vpub status reads for an unfinished upload's progress.
    atomic_json(home() / "browser-receipts" / "durableplan-douyin.json", {"state": "PREPARATION_INCOMPLETE", "phase": "uploading",
                                                                          "offset": 300, "bytes": 1200, "updated_at": now()})
    remember_identity("youtube", "default", "@crosscast-test")
    profile = home() / "accounts" / "default" / "douyin-browser-profile"
    profile.mkdir(parents=True)
    (profile / "Local State").write_text("{}", encoding="utf-8")
    bili = Path(os.environ["BILI_CLI_HOME"])
    bili.mkdir(parents=True, exist_ok=True)
    (bili / "credential.json").write_text('{"sessdata": "NOT-A-REAL-VALUE"}', encoding="utf-8")
    return keys


class Isolated(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        env = patch.dict(os.environ, {"VPUB_HOME": str(self.root / "vpub"), "BILI_CLI_HOME": str(self.root / "bili-cli")})
        env.start()
        self.addCleanup(env.stop)


@contextlib.contextmanager
def running():
    server = ui_server.make_server(0)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)


def ask(server, path, method="GET", body=None, headers=None, token=True, host=None):
    connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=15)
    sent = {"Host": host if host is not None else f"127.0.0.1:{server.port}"}
    if token:
        sent[ui_server.TOKEN_HEADER] = server.token if token is True else token
    sent.update(headers or {})
    try:
        connection.request(method, path, body=body, headers=sent)
        response = connection.getresponse()
        return response.status, {name.lower(): value for name, value in response.getheaders()}, response.read()
    finally:
        connection.close()


def answer(server, path, **options):
    status, _, body = ask(server, path, **options)
    if status != 200:
        raise AssertionError(f"{path}: {status} {body[:200]!r}")
    value = json.loads(body)
    assert value["ok"] is True
    return value["data"]


def preflight(server, value, **options):
    headers = {"Content-Type": "application/json", **options.pop("headers", {})}
    return ask(server, "/api/preflight", "POST", json.dumps(value).encode("utf-8"), headers=headers, **options)


class AddressTests(Isolated):
    def test_it_listens_on_127_0_0_1_only_and_has_no_host_option(self):
        with running() as server:
            self.assertEqual("127.0.0.1", server.server_address[0])
            self.assertEqual(f"http://127.0.0.1:{server.port}/", server.url)
            self.assertNotEqual(0, server.port)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.parser().parse_args(["ui", "--host", "0.0.0.0"])

    def test_a_request_for_another_host_is_refused(self):
        """A DNS-rebinding page reaches this address under its own name, so its Host is never the console's."""
        with running() as server:
            for host in ("attacker.example", f"attacker.example:{server.port}", f"127.0.0.1:{server.port + 1}", f"192.168.1.20:{server.port}", "127.0.0.1"):
                for path in ("/", "/api/dashboard"):
                    with self.subTest(host=host, path=path):
                        status, _, body = ask(server, path, host=host)
                        self.assertEqual(403, status)
                        self.assertEqual("forbidden_host", json.loads(body)["error"]["code"])
            self.assertEqual(200, ask(server, "/", host=f"localhost:{server.port}")[0])
            self.assertEqual(200, ask(server, "/api/settings", host=f"LOCALHOST:{server.port}")[0])

    def test_a_request_without_a_host_is_refused(self):
        with running() as server:
            connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=15)
            connection.putrequest("GET", "/", skip_host=True)
            connection.endheaders()
            self.assertEqual(403, connection.getresponse().status)
            connection.close()

    def test_a_taken_port_is_a_clear_error(self):
        blocker = socket.socket()
        self.addCleanup(blocker.close)
        blocker.bind(("127.0.0.1", 0))
        blocker.listen(1)
        with self.assertRaises(cli.VpubError) as raised:
            ui_server.make_server(blocker.getsockname()[1])
        self.assertEqual("port_unavailable", raised.exception.code)
        for port in (-1, 65536, "8000"):
            with self.subTest(port=port), self.assertRaises(cli.VpubError) as raised:
                ui_server.make_server(port)
            self.assertEqual("invalid_port", raised.exception.code)


class TokenTests(Isolated):
    def test_the_page_carries_a_fresh_token_and_no_inline_code(self):
        with running() as first, running() as second:
            status, headers, page = ask(first, "/", token=False)
            self.assertEqual(200, status)
            self.assertTrue(headers["content-type"].startswith("text/html"))
            text = page.decode("utf-8")
            self.assertIn(f'<meta name="csrf-token" content="{first.token}">', text)
            self.assertNotIn(second.token, text)
            self.assertNotEqual(first.token, second.token)
            self.assertGreaterEqual(len(first.token), 40)
        self.assertEqual([], re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", text))
        self.assertNotRegex(text, r"\sstyle=|\son[a-z]+=|javascript:")

    def test_every_api_request_needs_the_token(self):
        with running() as server:
            for path in ("/api/dashboard", "/api/queue", "/api/settings"):
                for token in (False, "", "wrong-token", server.token[:-1], server.token + "x"):
                    with self.subTest(path=path, token=token):
                        status, _, body = ask(server, path, token=token)
                        self.assertEqual(403, status)
                        self.assertEqual("bad_token", json.loads(body)["error"]["code"])
                self.assertEqual(200, ask(server, path)[0])
            for token in (False, "wrong-token"):
                with self.subTest(post=token):
                    self.assertEqual(403, preflight(server, {"title": "x"}, token=token)[0])
            self.assertEqual(200, preflight(server, {"title": "x"})[0])

    def test_a_post_from_another_origin_is_refused(self):
        with running() as server:
            for origin in ("http://attacker.example", "null", f"http://127.0.0.1:{server.port + 1}", f"https://127.0.0.1:{server.port}"):
                with self.subTest(origin=origin):
                    status, _, body = preflight(server, {"title": "x"}, headers={"Origin": origin})
                    self.assertEqual(403, status)
                    self.assertEqual("forbidden_origin", json.loads(body)["error"]["code"])
            status, _, _ = preflight(server, {"title": "x"}, headers={"Sec-Fetch-Site": "cross-site"})
            self.assertEqual(403, status)
            for origin in (f"http://127.0.0.1:{server.port}", f"http://localhost:{server.port}"):
                with self.subTest(origin=origin):
                    self.assertEqual(200, preflight(server, {"title": "x"}, headers={"Origin": origin, "Sec-Fetch-Site": "same-origin"})[0])

    def test_only_json_is_taken(self):
        with running() as server:
            for kind in ("text/plain", "application/x-www-form-urlencoded", "multipart/form-data; boundary=x", ""):
                with self.subTest(kind=kind):
                    status, _, _ = ask(server, "/api/preflight", "POST", b'{"title": "x"}', headers={"Content-Type": kind})
                    self.assertEqual(415, status)
            self.assertEqual(200, ask(server, "/api/preflight", "POST", b'{"title": "x"}', headers={"Content-Type": "application/json; charset=utf-8"})[0])
            self.assertEqual(400, ask(server, "/api/preflight", "POST", b"[1, 2]", headers={"Content-Type": "application/json"})[0])
            self.assertEqual(400, ask(server, "/api/preflight", "POST", b"{nope", headers={"Content-Type": "application/json"})[0])
            self.assertEqual(413, ask(server, "/api/preflight", "POST", b" " * (ui_server.BODY_MOST + 1), headers={"Content-Type": "application/json"})[0])
            self.assertEqual(405, ask(server, "/api/dashboard", "POST", b"{}", headers={"Content-Type": "application/json"})[0])
            self.assertEqual(405, ask(server, "/api/preflight")[0])
            self.assertEqual(404, ask(server, "/api/receipts")[0])

    def test_every_answer_carries_the_security_headers(self):
        with running() as server:
            answers = [ask(server, path) for path in ("/", "/app.js", "/app.css", "/icon.svg", "/api/dashboard", "/missing", "/api/queue?x=1")]
            answers += [ask(server, "/", host="attacker.example"), ask(server, "/api/queue", token=False), preflight(server, {}, headers={"Origin": "null"})]
            for status, headers, _ in answers:
                with self.subTest(status=status):
                    self.assertEqual(CSP, headers["content-security-policy"])
                    self.assertEqual("nosniff", headers["x-content-type-options"])
                    self.assertEqual("no-referrer", headers["referrer-policy"])
                    self.assertEqual("no-store", headers["cache-control"])
                    self.assertEqual("DENY", headers["x-frame-options"])
            self.assertEqual([200, 200, 200, 200, 200, 404, 200], [status for status, _, _ in answers[:7]])
            self.assertTrue(answers[1][1]["content-type"].startswith("text/javascript"))
            self.assertTrue(answers[4][1]["content-type"].startswith("application/json"))


class ViewTests(Isolated):
    def test_the_queue_shows_each_video_on_each_platform_with_what_happened_and_the_safe_next_step(self):
        keys = seed()
        with running() as server:
            data = answer(server, "/api/queue")
        self.assertEqual(7, data["total"])
        self.assertFalse(data["truncated"])
        self.assertEqual({VIDEO_A, VIDEO_B, VIDEO_C}, {video["video_sha"] for video in data["videos"]})
        items = {item["key"]: item for video in data["videos"] for item in video["attempts"]}
        self.assertEqual({"SUBMISSION_VERIFIED", "SUBMITTED_UNVERIFIED", "PREPARATION_INCOMPLETE", "PREVIEW_READY", "WAITING_FOR_USER", "UNKNOWN"},
                         {item["state"] for item in items.values()})
        unverified = items[keys["youtube_unverified"]]
        self.assertEqual(("unverified", True), (unverified["category"], unverified["attention"]))
        self.assertEqual({"code": "readback_failed", "message": "Studio did not show the new video in time."}, unverified["error"])
        self.assertEqual(f"vpub verify {keys['youtube_unverified']}", unverified["next_command"])
        self.assertEqual(f"vpub dismiss {keys['youtube_unverified']} --person-checked", unverified["after_checking_by_hand"])
        self.assertIs(True, unverified["final_submit_attempted"])
        incomplete = items[keys["douyin"]]
        self.assertEqual(("incomplete", f"vpub resume {keys['douyin']}", "browser_timeout"), (incomplete["category"], incomplete["next_command"], incomplete["error"]["code"]))
        self.assertEqual(25.0, incomplete["progress"]["percent"])
        chapters = items[keys["youtube_chapters"]]
        self.assertEqual(("verified", True, ["chapters"]), (chapters["category"], chapters["attention"], chapters["left"]["parts"]))
        self.assertEqual(f"vpub verify {keys['youtube_chapters']}", chapters["next_command"])
        verified = items[keys["bilibili"]]
        self.assertEqual(("verified", False, None, None), (verified["category"], verified["attention"], verified["error"], verified["after_checking_by_hand"]))
        self.assertEqual(("draft", False), (items[keys["instagram"]]["category"], items[keys["instagram"]]["attention"]))
        self.assertEqual(("waiting", "vpub auth login x"), (items[keys["x"]]["category"], items[keys["x"]]["next_command"]))
        self.assertEqual("aaaaaa.mp4", items[keys["bilibili"]]["video"])
        self.assertEqual(5, data["attention_total"])
        for item in items.values():
            for command in filter(None, (item["next_command"], item["after_checking_by_hand"])):
                with self.subTest(command=command):
                    self.assertTrue(command.startswith("vpub "))
                    cli.parser().parse_args(command.split()[1:])

    def test_the_dashboard_says_what_local_files_can_and_only_that(self):
        seed()
        atomic_json(home() / "STOP.json", {"reason": "Operator paused publication", "at": now()})
        with running() as server:
            data = answer(server, "/api/dashboard")
        stats = data["statistics"]
        self.assertEqual((7, 5), (stats["total"], stats["attention"]))
        self.assertEqual({"verified": 2, "unverified": 2, "incomplete": 1, "waiting": 1, "rejected": 0, "draft": 1, "deleted": 0, "other": 0}, stats["all_time"])
        self.assertEqual(stats["all_time"], stats["last_7_days"])
        self.assertEqual(2, stats["by_platform"]["youtube"]["verified"] + stats["by_platform"]["youtube"]["unverified"])
        self.assertIn(stats["last_verified"]["platform"], {"bilibili", "youtube"})
        sign_in = {item["platform"]: item["sign_in"] for item in data["platforms"]}
        self.assertEqual(list(PLATFORMS), [item["platform"] for item in data["platforms"]])
        self.assertEqual(("recorded", "@crosscast-test"), (sign_in["youtube"]["evidence"], sign_in["youtube"]["identity"]))
        self.assertEqual("saved", sign_in["bilibili"]["evidence"])
        self.assertEqual("profile_only", sign_in["douyin"]["evidence"])
        self.assertEqual(("none", "none"), (sign_in["instagram"]["evidence"], sign_in["x"]["evidence"]))
        for platform, item in sign_in.items():
            with self.subTest(platform=platform):
                self.assertEqual(f"vpub auth status {platform}", item["live_check"])
                self.assertEqual("auth", cli.parser().parse_args(item["live_check"].split()[1:]).command)
        self.assertNotIn("NOT-A-REAL-VALUE", json.dumps(data))
        self.assertTrue(data["stop"]["active"])
        self.assertEqual("Operator paused publication", data["stop"]["reason"])
        self.assertEqual(0, data["platform_writes"])
        self.assertEqual({"cli", "browser"}, {item["default_method"] for item in data["platforms"]} - {"api"})

    def test_settings_name_the_folders_in_use_and_keep_the_license_a_placeholder(self):
        atomic_json(home() / "config.json", {"report_language": "zh", "preferred_platforms": ["bilibili", "youtube"], "show_first": True})
        with running() as server:
            data = answer(server, "/api/settings")
        folders = {item["id"]: item for item in data["folders"]}
        self.assertEqual((str(home()), "VPUB_HOME", True), (folders["home"]["path"], folders["home"]["set_by"], folders["home"]["exists"]))
        self.assertEqual((str(self.root / "bili-cli"), "BILI_CLI_HOME"), (folders["bili_cli"]["path"], folders["bili_cli"]["set_by"]))
        self.assertFalse(folders["ledger"]["exists"])
        self.assertEqual(["youtube", "douyin", "instagram", "x"], [item["platform"] for item in data["browser_profiles"]])
        self.assertEqual(("zh", ["bilibili", "youtube"], True), tuple(data["preferences"][name] for name in ("report_language", "preferred_platforms", "show_first")))
        self.assertEqual(("not_on_sale", cli.NOT_ON_SALE, "pro_license", False),
                         tuple(data["license"][name] for name in ("state", "message", "config_key", "configured")))
        self.assertEqual(("127.0.0.1", True), (data["console"]["address"], data["console"]["read_only"]))

    def test_unreadable_preferences_are_said_not_repaired(self):
        (home() / "config.json").write_text("{not json", encoding="utf-8")
        with running() as server:
            data = answer(server, "/api/settings")
        self.assertEqual({"error": "invalid_preferences"}, data["preferences"])
        self.assertEqual("{not json", (home() / "config.json").read_text(encoding="utf-8"))

    def test_a_fresh_install_shows_empty_views_and_creates_nothing(self):
        with running() as server:
            queue, dashboard = answer(server, "/api/queue"), answer(server, "/api/dashboard")
            answer(server, "/api/settings")
        self.assertEqual(([], 0, 0), (queue["videos"], queue["total"], queue["attention_total"]))
        self.assertEqual((0, None), (dashboard["statistics"]["total"], dashboard["statistics"]["last_verified"]))
        self.assertTrue(all(item["sign_in"]["evidence"] == "none" for item in dashboard["platforms"]))
        self.assertFalse((home() / "publications.sqlite3").exists())
        self.assertFalse((self.root / "bili-cli").exists())

    def test_looking_changes_no_record(self):
        seed()
        ledger = Ledger()
        before = [(row["key"], row["state"], row["updated_at"]) for row in ledger.rows()]
        ledger.close()
        with running() as server:
            for path in ("/api/dashboard", "/api/queue", "/api/settings"):
                answer(server, path)
        ledger = Ledger()
        self.assertEqual(before, [(row["key"], row["state"], row["updated_at"]) for row in ledger.rows()])
        ledger.close()


def refuse(*_, **__):
    raise AssertionError("The console must not reach a platform, a browser or the network.")


class NothingLeavesTests(Isolated):
    def test_no_view_starts_a_browser_runs_a_program_or_opens_a_connection(self):
        seed()
        real_lookup = socket.getaddrinfo

        def local_only(host, *args, **kwargs):
            if host not in {"127.0.0.1", "localhost"}:
                raise AssertionError(f"Looked up {host}")
            return real_lookup(host, *args, **kwargs)
        guards = [patch("webbrowser.open", refuse), patch("webbrowser.open_new", refuse), patch("webbrowser.open_new_tab", refuse),
                  patch("subprocess.Popen", refuse), patch("urllib.request.urlopen", refuse), patch("socket.getaddrinfo", local_only),
                  patch("socket.getfqdn", refuse), patch("httpx.Client.send", refuse), patch("httpx.AsyncClient.send", refuse),
                  patch("patchright.async_api.async_playwright", refuse), patch("patchright.sync_api.sync_playwright", refuse),
                  *(patch.object(adapters, name, refuse) for name in ("browser_call", "bili", "auth_status", "auth_login", "preflight", "verify", "publish")),
                  patch.object(ui_server, "open_in_browser", refuse)]
        with contextlib.ExitStack() as stack:
            for guard in guards:
                stack.enter_context(guard)
            with running() as server:
                for path in ("/", "/app.js", "/app.css", "/icon.svg", "/api/dashboard", "/api/queue", "/api/settings"):
                    with self.subTest(path=path):
                        self.assertEqual(200, ask(server, path)[0])
                status, _, body = preflight(server, {"title": "春日 -> 夏天", "description": "看 <这里>", "tags": "AI, 短片", "platforms": list(PLATFORMS)})
                self.assertEqual(200, status, body)


class CommandTests(Isolated):
    def test_ui_help_parses_and_lists_its_options(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as stopped:
            cli.parser().parse_args(["ui", "--help"])
        self.assertEqual(0, stopped.exception.code)
        self.assertIn("--port", out.getvalue())
        self.assertIn("--no-browser", out.getvalue())
        args = cli.parser().parse_args(["ui", "--port", "8765", "--no-browser"])
        self.assertEqual(("ui", 8765, True), (args.command, args.port, args.no_browser))
        self.assertEqual((0, False), (cli.parser().parse_args(["ui"]).port, cli.parser().parse_args(["ui"]).no_browser))
        self.assertIn("ui", cli.parser().format_help())

    def test_it_prints_its_address_opens_no_browser_when_asked_not_to_and_stops_on_ctrl_c(self):
        err = io.StringIO()
        with patch.object(ui_server.ConsoleServer, "serve_forever", side_effect=KeyboardInterrupt), \
                patch.object(ui_server, "open_in_browser", refuse), contextlib.redirect_stderr(err):
            result = cli.execute(cli.parser().parse_args(["ui", "--no-browser"]))
        line = json.loads(err.getvalue().strip().splitlines()[-1])
        self.assertEqual("console_ready", line["event"])
        self.assertRegex(line["url"], r"^http://127\.0\.0\.1:\d+/$")
        self.assertEqual((True, line["url"], False, 0), (result["stopped"], result["url"], result["browser_opened"], result["platform_writes"]))
        self.assertTrue(cli.finished(result))

    def test_without_no_browser_it_hands_the_address_to_the_browser_launcher(self):
        opened = []
        with patch.object(ui_server.ConsoleServer, "serve_forever", side_effect=KeyboardInterrupt), \
                patch.object(ui_server, "open_in_browser", side_effect=lambda url: opened.append(url) or True), contextlib.redirect_stderr(io.StringIO()):
            result = cli.execute(cli.parser().parse_args(["ui"]))
        self.assertEqual([result["url"]], opened)
        self.assertTrue(result["browser_opened"])

    def test_the_launcher_stays_quiet_where_there_is_no_desktop(self):
        with patch.object(ui_server.sys, "platform", "linux"), patch.dict(os.environ, {}, clear=False), patch("webbrowser.open", refuse):
            os.environ.pop("DISPLAY", None)
            os.environ.pop("WAYLAND_DISPLAY", None)
            self.assertFalse(ui_server.open_in_browser("http://127.0.0.1:1/"))

    def test_the_bili_cli_folder_is_the_one_bili_cli_uses(self):
        from bili_cli import config as bili_config
        self.assertEqual(bili_config.home(), ui_server.bili_home()[0])
        with patch.dict(os.environ, {"APPDATA": str(self.root / "appdata"), "XDG_CONFIG_HOME": str(self.root / "xdg")}):
            os.environ.pop("BILI_CLI_HOME")
            self.assertEqual((bili_config.home(), "default"), ui_server.bili_home())


class StaticTests(unittest.TestCase):
    def test_the_page_asks_nothing_of_any_other_address(self):
        for name in ("index.html", "app.css", "app.js", "icon.svg"):
            text = (STATIC / name).read_text(encoding="utf-8")
            with self.subTest(name=name):
                self.assertEqual([], [url for url in re.findall(r"(?:https?:)?//[\w.-]+\.[a-z]{2,}[^\s'\")]*", text) if "www.w3.org/2000/svg" not in url])
                self.assertNotIn("@import", text)
                self.assertNotIn("innerHTML", text)
                self.assertNotRegex(text, r"\beval\(|new Function")

    def test_every_word_is_in_both_languages(self):
        script = (STATIC / "app.js").read_text(encoding="utf-8")
        zh = script.split("    zh: {", 1)[1].split("    en: {", 1)[0]
        en = script.split("    en: {", 1)[1].split("\n    }\n  };", 1)[0]
        keys = lambda block: set(re.findall(r"^\s+'?([\w-]+)'?: '", block, re.M))
        self.assertGreater(len(keys(zh)), 200)
        self.assertEqual(set(), keys(zh) ^ keys(en))
        named = set(re.findall(r"\bt\('([\w-]+)'", script)) | set(re.findall(r'data-i18n(?:-aria)?="([\w-]+)"', (STATIC / "index.html").read_text(encoding="utf-8")))
        self.assertEqual(set(), {name for name in named if not name.endswith("_")} - keys(zh))
        # Keys built from a prefix and a value the server sends: every value it can send has its words.
        from video_publisher.ui_preflight import preflight
        checks = {item["id"] for words in ({"title": "a <b>", "description": "\x00", "tags": "x y"}, {}) for result in preflight(words)["platforms"].values() for item in result["checks"]}
        built = {"p_": PLATFORMS, "cat_": ui_server.CATEGORIES, "why_": ui_server.CATEGORIES, "view_": ("dashboard", "queue", "composer", "settings"),
                 "c_": checks, "flag_": ("link_or_contact", "private_path"), "lang_": ("zh-Hans", "zh-Hant", "en", "ja", "und"),
                 "dir_": ("home", "config", "ledger", "browser_receipts", "snapshots", "audit", "bili_cli", "profile"),
                 "left_": ("chapters", "widgets", "collection"), "filter_": ("all", "attention", "verified", "drafts")}
        self.assertEqual(set(), {name for name in named if name.endswith("_")} - set(built))
        self.assertGreaterEqual(len(checks), 15)
        for prefix, values in built.items():
            with self.subTest(prefix=prefix):
                self.assertEqual(set(), {prefix + value for value in values} - keys(zh))

    def test_the_wheel_ships_the_page(self):
        declared = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        for pattern in ("ui_static/*.html", "ui_static/*.css", "ui_static/*.js", "ui_static/*.svg"):
            self.assertIn(f'"{pattern}"', declared)
        self.assertEqual({"index.html", "app.css", "app.js", "icon.svg"}, set(ui_server.static_files()))
        self.assertIn(b"{{CSRF_TOKEN}}", ui_server.static_files()["index.html"])


if __name__ == "__main__":
    unittest.main()
