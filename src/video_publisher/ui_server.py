"""vpub ui: a small web console on this computer that only reads.

It shows what local files already say: which platforms have a sign-in on record, what each attempt's receipt holds with the exact command
that moves it on, and how a title or caption measures up before there is a plan. It never acts on a platform, starts Chrome or makes a
network request. The commands it shows are there to be copied; it runs none of them.

It listens on 127.0.0.1 alone. Any web page the person has open can still send requests to that address, so each request has to show it
comes from the console's own page. The Host must be this server's own, which a DNS-rebinding page can't fake: its requests carry its own
name. Every /api request also carries a token that only the console's own page has, written into that page when it was served, and a
POST must be JSON from the console's own origin, which a plain cross-site form can't send.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
import json
import os
from pathlib import Path
import secrets
import socket
import socketserver
import sqlite3
import sys
import threading
from urllib.parse import urlsplit

from .core import NOT_ON_SALE, PLATFORMS, VpubError, config, home, now, part_left_undone

ADDRESS = "127.0.0.1"
TOKEN_HEADER = "X-CrossCast-CSRF"
TOKEN_SLOT = b"{{CSRF_TOKEN}}"
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
SECURITY_HEADERS = {"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                    "Cache-Control": "no-store", "X-Frame-Options": "DENY", "Cross-Origin-Opener-Policy": "same-origin",
                    "Cross-Origin-Resource-Policy": "same-origin"}
STATIC = {"/": ("index.html", "text/html; charset=utf-8"), "/index.html": ("index.html", "text/html; charset=utf-8"),
          "/app.css": ("app.css", "text/css; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/icon.svg": ("icon.svg", "image/svg+xml")}
BODY_MOST = 64 * 1024  # A title, a description and tags. Anything bigger isn't the composer.
QUEUE_MOST = 500  # Newest attempts shown; vpub receipts has every one.
BROWSER_PLATFORMS = ("youtube", "douyin", "instagram", "x")
# The add-on's license would sit here in config.json once it can be bought. Nothing reads it yet; the console only says whether it is set.
LICENSE_SLOT = "pro_license"

VERIFIED = {"SUBMISSION_VERIFIED", "EXISTING_VERIFIED", "AGENT_REPORTED_VERIFIED"}
DELETED = {"AGENT_REPORTED_DELETED", "DELETED_VERIFIED"}
UNVERIFIED = {"SUBMITTED_UNVERIFIED", "UNKNOWN", "BROWSER_VERIFICATION_REQUIRED", "UPLOAD_UNVERIFIED", "WAITING_FOR_PUBLIC"}
WAITING = {"WAITING_FOR_USER", "WAITING_FOR_BROWSER", "BROWSER_IN_PROGRESS", "METADATA_EDIT_IN_PROGRESS", "DELETE_PENDING", "REPOST_PREPARING"}
REJECTED = {"PLATFORM_REJECTED"}
INCOMPLETE = {"PREPARATION_INCOMPLETE", "IN_PROGRESS"}
CATEGORIES = ("verified", "unverified", "incomplete", "waiting", "rejected", "draft", "deleted", "other")


def category(state):
    """The kind of state a publication is in, for grouping only. The state itself is always shown too."""
    from .overview import DRAFTS
    for name, states in (("verified", VERIFIED), ("deleted", DELETED), ("draft", DRAFTS), ("unverified", UNVERIFIED),
                         ("waiting", WAITING), ("rejected", REJECTED), ("incomplete", INCOMPLETE)):
        if state in states:
            return name
    return "incomplete" if isinstance(state, str) and state.startswith("UPLOAD") else "other"


def quietly(read, default=None):
    try:
        return read()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, VpubError, sqlite3.Error):
        return default


# --- What the local files say ------------------------------------------------------------------------------------------------------

def ledger_rows(limit=None):
    """The publication ledger, opened read-only: looking never creates it, never takes the publish lock and never waits on a publish."""
    path = home() / "publications.sqlite3"
    if not path.is_file():
        return []
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)
    try:
        db.row_factory = sqlite3.Row
        query = "SELECT * FROM publications ORDER BY updated_at DESC" + (" LIMIT ?" if limit else "")
        rows = db.execute(query, (limit,) if limit else ()).fetchall()
    finally:
        db.close()
    found = []
    for row in rows:
        data = quietly(lambda: json.loads(row["data"]), {})
        found.append({**dict(row), "data": data if isinstance(data, dict) else {}})
    return found


def needs_attention(row):
    """The same rule vpub status uses."""
    from .overview import DRAFTS, FINISHED
    receipt = row["data"].get("receipt") if isinstance(row["data"].get("receipt"), dict) else {}
    return (row["state"] not in FINISHED | DRAFTS or part_left_undone(receipt)) and not row["data"].get("dismissed")


def structured_error(data, receipt):
    """A failed attempt's code and words, wherever this kind of record keeps them: the publish step's error, the receipt's own error
    object, or the error and error_message pair that core.error_fields writes."""
    for source in (data.get("error"), receipt.get("error")):
        if isinstance(source, dict) and (source.get("code") or source.get("message")):
            return {"code": str(source.get("code") or ""), "message": source.get("message") if isinstance(source.get("message"), str) else None}
    if isinstance(receipt.get("error"), str):
        return {"code": receipt["error"], "message": receipt.get("error_message") if isinstance(receipt.get("error_message"), str) else None}
    if isinstance(receipt.get("code"), str):
        return {"code": receipt["code"], "message": receipt.get("message") if isinstance(receipt.get("message"), str) else None}
    return None


def parts_left(receipt):
    """Chapters, widgets or a collection still to land on a work that is up, as vpub publish's left_to_finish names them."""
    if not part_left_undone(receipt):
        return None
    parts = [name for name, field in (("chapters", "chapters_state"), ("widgets", "widgets_state")) if receipt.get(field) not in {None, "VERIFIED"}]
    if isinstance(receipt.get("season"), dict) and receipt["season"].get("added") is False:
        parts.append("collection")
    reason = receipt.get("next") or receipt.get("widgets_next")
    return {"parts": parts, "note": reason if isinstance(reason, str) and reason.strip() else None}


def video_name(data):
    plan = data.get("approved_plan") if isinstance(data.get("approved_plan"), dict) else {}
    source = plan.get("video")
    return Path(source).name if isinstance(source, str) and source else None


def attempt_view(row, busy):
    """One attempt as the queue shows it. The next command is vpub status's own, so the two never disagree."""
    from .overview import attempt
    data = row["data"]
    receipt = data.get("receipt") if isinstance(data.get("receipt"), dict) else {}
    try:
        item = attempt(row, busy)
    except Exception:
        item = {"key": row["key"], "platform": row["platform"], "state": row["state"], "title": data.get("title"),
                "updated_at": row["updated_at"], "next_command": None, "note": None, "unreadable": True}
    attention = needs_attention(row)
    hint = receipt.get("hint")
    item.update(category=category(row["state"]), attention=attention, dismissed=bool(data.get("dismissed")), account=row.get("account"),
                video=video_name(data), video_sha=row.get("media_sha"), started_at=data.get("started_at"),
                error=structured_error(data, receipt), hint=hint if isinstance(hint, str) else None, left=parts_left(receipt),
                final_submit_attempted=receipt.get("final_submit_attempted") if isinstance(receipt.get("final_submit_attempted"), bool) else None,
                platform_status=receipt.get("platform_status") if isinstance(receipt.get("platform_status"), str) else None,
                after_checking_by_hand=f"vpub dismiss {row['key']} --person-checked" if attention else None)
    return item


def queue():
    from .overview import workspace_lock_state
    rows = ledger_rows(QUEUE_MOST + 1)
    busy = quietly(lambda: workspace_lock_state()["busy"])
    groups = {}
    for row in rows[:QUEUE_MOST]:
        item = attempt_view(row, busy)
        group = groups.setdefault(row.get("media_sha") or row["key"], {"video_sha": row.get("media_sha"), "video": None, "title": None,
                                                                       "updated_at": row["updated_at"], "attempts": []})
        group["video"] = group["video"] or item.get("video")
        group["title"] = group["title"] or item.get("title")
        group["attempts"].append(item)
    for group in groups.values():
        group["attempts"].sort(key=lambda item: PLATFORMS.index(item["platform"]) if item["platform"] in PLATFORMS else len(PLATFORMS))
    shown = [attempt for group in groups.values() for attempt in group["attempts"]]
    return {"videos": list(groups.values()), "total": len(shown), "truncated": len(rows) > QUEUE_MOST,
            "attention_total": sum(1 for item in shown if item["attention"]), "workspace_busy": busy,
            "scope": "Local receipts only. Each command here is for a person to copy; the console runs none of them.",
            "platform_writes": 0}


def bili_home():
    """Where the included bili-cli keeps its sign-in, worked out as bili_cli.config does but without creating the folder."""
    chosen = os.environ.get("BILI_CLI_HOME")
    if chosen:
        return Path(chosen), "BILI_CLI_HOME"
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home())) / "bili-cli", "default"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "bili-cli", "default"


def profile_dir(platform):
    """The dedicated browser profile, where browser_runtime.profile_dir puts it."""
    return home() / "accounts" / "default" / (platform + "-browser-profile")


def sign_in_evidence(platform):
    """What files on this computer say about a sign-in. Only a live check can say whether it still works, and the console never makes one.
    Bilibili's credential file holds the sign-in itself, so it is only looked for, never opened."""
    live = f"vpub auth status {platform}"
    if platform == "bilibili":
        folder, _ = bili_home()
        return {"evidence": "saved" if (folder / "credential.json").is_file() else "none", "keeper": "bili-cli", "live_check": live}
    from . import adapters
    from .overview import sign_in
    found = quietly(lambda: sign_in(platform), {"saved": None})
    if platform == "youtube" and adapters.addon_installed():
        return {"evidence": "token" if found.get("saved") else "none", "keeper": "api", "live_check": live}
    if found.get("saved"):
        return {"evidence": "recorded", "keeper": "browser", "identity": found.get("identity"), "verified_at": found.get("verified_at"), "live_check": live}
    profile = profile_dir(platform)
    used = quietly(lambda: profile.is_dir() and any(profile.iterdir()), False)
    # A sign-in can finish after its window stopped being watched, leaving a profile and no record (see adapters.auth_status).
    return {"evidence": "profile_only" if used else "none", "keeper": "browser", "live_check": live}


def window(rows, days, moment):
    since = moment - timedelta(days=days)
    return [row for row in rows if (when := quietly(lambda: datetime.fromisoformat(row["updated_at"]))) and when.tzinfo and when >= since]


def tally(rows):
    counts = Counter(category(row["state"]) for row in rows)
    return {name: counts.get(name, 0) for name in CATEGORIES}


def statistics(rows):
    moment = datetime.now(timezone.utc)
    latest = next((row for row in rows if row["state"] in VERIFIED), None)
    return {"total": len(rows), "attention": sum(1 for row in rows if needs_attention(row)), "all_time": tally(rows),
            "last_7_days": tally(window(rows, 7, moment)), "last_30_days": tally(window(rows, 30, moment)),
            "by_platform": {platform: tally([row for row in rows if row["platform"] == platform]) for platform in PLATFORMS},
            "last_verified": {"platform": latest["platform"], "title": latest["data"].get("title"), "at": latest["updated_at"]} if latest else None}


def dashboard():
    from . import cli
    from .overview import stop_state, unconfirmed_actions, workspace_lock_state
    rows = ledger_rows()
    summary = cli.capabilities_summary()
    doctor = quietly(cli.doctor, {})
    platforms = []
    for platform in PLATFORMS:
        route = quietly(lambda: cli.platform_routes(platform), {})
        platforms.append({"platform": platform, "default_method": route.get("default_method"),
                          "publish_backend": route.get("publish_backend"), "live_upload_verified": route.get("live_upload_verified"),
                          "optional_api_route": route.get("optional_api_route"), "scope": summary["platforms"][platform]["scope"],
                          "sign_in": sign_in_evidence(platform)})
    return {"generated_at": now(), "version": summary["version"], "platforms": platforms, "statistics": statistics(rows),
            "stop": quietly(stop_state, {"active": None}), "workspace_busy": quietly(lambda: workspace_lock_state()["busy"]),
            "unconfirmed_actions": len(quietly(lambda: unconfirmed_actions(rows), []) or []),
            "computer": {"ready": doctor.get("ready"), "issues": doctor.get("issues") or [], "python": doctor.get("python"),
                         "google_chrome": bool(doctor.get("google_chrome")), "dependencies": doctor.get("dependencies") or {},
                         "bili_cli_version": doctor.get("bili_cli_version"), "installed_from": doctor.get("installed_from")},
            "paid_api_addon": {"installed": summary["paid_api_addon"]["installed"], "availability": summary["paid_api_addon"]["availability"]},
            "limits": summary["limits"], "account_status": "Not checked; the console makes no platform requests.",
            "platform_writes": 0}


def folder(identity, path, **more):
    return {"id": identity, "path": str(path), "exists": quietly(Path(path).exists, False), **more}


def settings(server=None):
    from .overview import stop_state
    from .preferences import read as preferences
    root = home()
    bili, bili_source = bili_home()
    chosen = quietly(preferences)
    saved = quietly(config, {})
    saved = saved if isinstance(saved, dict) else {}
    return {"folders": [folder("home", root, set_by="VPUB_HOME" if os.environ.get("VPUB_HOME") else "default"),
                        folder("config", root / "config.json"), folder("ledger", root / "publications.sqlite3"),
                        folder("browser_receipts", root / "browser-receipts"), folder("snapshots", root / "jobs"),
                        folder("audit", root / "audit"), folder("bili_cli", bili, set_by=bili_source)],
            "browser_profiles": [folder("profile", profile_dir(platform), platform=platform) for platform in BROWSER_PLATFORMS],
            "preferences": chosen if isinstance(chosen, dict) else {"error": "invalid_preferences"},
            "stop": quietly(stop_state, {"active": None}),
            "license": {"state": "not_on_sale", "message": NOT_ON_SALE, "config_key": LICENSE_SLOT, "configured": bool(saved.get(LICENSE_SLOT)),
                        "activation": "Not available. Once the add-on is on sale, activating it will be a CLI step the person confirms; the console never activates anything."},
            "console": {"address": ADDRESS, "port": server.port if server else None, "read_only": True, "token": "per process",
                        "stop": "Press Ctrl+C in the window where vpub ui runs."},
            "platform_writes": 0}


# --- The server -------------------------------------------------------------------------------------------------------------------

def static_files():
    package = resources.files("video_publisher") / "ui_static"
    return {name: (package / name).read_bytes() for name in {name for name, _ in STATIC.values()}}


def failure(code, message):
    return {"ok": False, "error": {"code": code, "message": message}}


class ConsoleServer(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False
    # HTTPServer turns address reuse on. On Windows that would let another program bind this port while the console holds it.
    allow_reuse_address = False

    def __init__(self, port=0):
        self.token = secrets.token_urlsafe(32)
        self.files = static_files()
        super().__init__((ADDRESS, port), ConsoleHandler)

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        # HTTPServer's own version looks the name up with getfqdn, which can ask a DNS server. The console makes no request at all.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    @property
    def port(self):
        return self.server_address[1]

    @property
    def url(self):
        return f"http://{ADDRESS}:{self.port}/"

    def hosts(self):
        return {f"{ADDRESS}:{self.port}", f"localhost:{self.port}"}

    def origins(self):
        return {"http://" + host for host in self.hosts()}


class ConsoleHandler(BaseHTTPRequestHandler):
    server_version = "CrossCast"
    sys_version = ""
    timeout = 15  # A connection that sends nothing doesn't keep a thread.

    def log_message(self, format, *args):
        pass  # Stderr carries only the console's own lines.

    def end_headers(self):
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        super().end_headers()

    def do_GET(self):
        self.answer("GET")

    def do_POST(self):
        self.answer("POST")

    def send(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, value):
        # ASCII escapes keep a receipt's half emoji from breaking the reply; JSON reads them back the same.
        self.send(status, json.dumps(value, ensure_ascii=True).encode("ascii"), "application/json; charset=utf-8")

    def refusal(self, method, path):
        """Why this request isn't the console's own page asking, or None."""
        hosts = self.headers.get_all("Host") or []
        if len(hosts) != 1 or hosts[0].strip().lower() not in self.server.hosts():
            return 403, failure("forbidden_host", "This console answers only to its own address on 127.0.0.1.")
        if not path.startswith("/api/"):
            return None
        origin = self.headers.get("Origin")
        if origin is not None and origin not in self.server.origins():
            return 403, failure("forbidden_origin", "Requests from other pages are refused.")
        site = self.headers.get("Sec-Fetch-Site")
        if site is not None and site not in {"same-origin", "none"}:
            return 403, failure("forbidden_origin", "Requests from other pages are refused.")
        given = self.headers.get(TOKEN_HEADER) or ""
        if not hmac.compare_digest(given.encode("latin-1", "replace"), self.server.token.encode("ascii")):
            return 403, failure("bad_token", "This request didn't come from the console's own page. Reload the page.")
        if method == "POST" and (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
            return 415, failure("json_only", "Send JSON.")
        return None

    def answer(self, method):
        try:
            path = urlsplit(self.path).path
            refused = self.refusal(method, path)
            if refused:
                return self.send_json(*refused)
            if path.startswith("/api/"):
                return self.api(method, path)
            if method != "GET" or path not in STATIC:
                return self.send_json(404 if method == "GET" else 405, failure("not_found", "Nothing here."))
            name, kind = STATIC[path]
            body = self.server.files[name]
            if name == "index.html":
                body = body.replace(TOKEN_SLOT, self.server.token.encode("ascii"))
            self.send(200, body, kind)
        except (ConnectionError, socket.timeout):
            pass  # The page went away mid-answer; there is no one left to tell.
        except Exception as exc:
            self.send_json(500, failure("internal_error", type(exc).__name__))

    def api(self, method, path):
        views = {"/api/dashboard": dashboard, "/api/queue": queue, "/api/settings": lambda: settings(self.server)}
        if path in views:
            if method != "GET":
                return self.send_json(405, failure("method_not_allowed", "Use GET."))
            return self.send_json(200, {"ok": True, "data": views[path]()})
        if path != "/api/preflight":
            return self.send_json(404, failure("not_found", "No such view."))
        if method != "POST":
            return self.send_json(405, failure("method_not_allowed", "Use POST."))
        try:
            size = int(self.headers.get("Content-Length") or "")
        except ValueError:
            return self.send_json(411, failure("length_required", "Say how long the request is."))
        if not 0 < size <= BODY_MOST:
            return self.send_json(413, failure("too_large", "The composer sends at most 64 KB."))
        try:
            request = json.loads(self.rfile.read(size).decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return self.send_json(400, failure("invalid_json", "Send one JSON object."))
        if not isinstance(request, dict):
            return self.send_json(400, failure("invalid_json", "Send one JSON object."))
        from .ui_preflight import preflight
        return self.send_json(200, {"ok": True, "data": preflight(request)})


def make_server(port=0):
    if type(port) is not int or not 0 <= port <= 65535:
        raise VpubError("invalid_port", "Use a port from 1 to 65535, or 0 for a free one.")
    try:
        return ConsoleServer(port)
    except OSError as exc:
        raise VpubError("port_unavailable", f"Port {port} on 127.0.0.1 is already taken or not allowed.",
                        "Run vpub ui without --port to take a free one, or choose another port.") from exc


def open_in_browser(url):
    """Hand the address to the person's default browser, without waiting for it. Linux without a desktop has none, and its fallbacks are
    text browsers that would take over this terminal, so there it only prints the address."""
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return False
    import webbrowser

    def go():
        try:
            webbrowser.open(url)
        except Exception:
            pass  # The address is printed either way.
    threading.Thread(target=go, name="vpub-ui-browser", daemon=True).start()
    return True


def serve(port=0, open_browser=True):
    """Serve until Ctrl+C. The address goes to stderr as soon as it is known, since stdout holds the one JSON answer at the end."""
    server = make_server(port)
    url = server.url
    try:
        print(json.dumps({"event": "console_ready", "url": url, "read_only": True,
                          "note": "Only reads local files; never contacts a platform. Press Ctrl+C to stop."}), file=sys.stderr, flush=True)
        opened = open_in_browser(url) if open_browser else False
        try:
            server.serve_forever(poll_interval=0.5)
        except KeyboardInterrupt:
            pass
    finally:
        server.server_close()
    return {"stopped": True, "url": url, "browser_opened": opened, "platform_writes": 0,
            "note": "The console only read local files. Nothing was sent to any platform."}
