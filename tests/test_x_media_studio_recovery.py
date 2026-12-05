"""Media Studio on X: a clip of this file's name already in Library, and what a stop says when the file's clip can't be opened.

Small copies of Library and of a clip's own page, in an invisible browser; nothing is contacted. Only "Loading N%" has been seen on a real
account; the copies' processing and failure words are Media Studio's usual English ones, as the code expects them, and haven't been seen there.
"""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).parent))
from stage_browser import SharedBrowser

from video_publisher import audit_export, browser_backends, browser_forms
from video_publisher.browser_backends import Transaction
from video_publisher.core import Ledger, VpubError, file_sha, home, read_json

OWNER = "owner"
REASONS = ("x_media_processing", "x_media_failed", "x_media_no_form", "x_media_not_listed", "x_media_listed_twice")


class MediaStudio(SharedBrowser):
    """Library with its tiles, and a clip's own page showing its form, a word about its state, or details with no form.
    An upload's tile opens /library/1_2/edit and a tile already there opens its own number; every clip page shows what `clip` says."""

    def prepare(self):
        isolated = patch.dict(os.environ, VPUB_HOME=str(self.root / "runtime"), BILI_CLI_HOME=str(self.root / "bili"))
        isolated.start()
        self.addCleanup(isolated.stop)
        video = self.root / "clip.mp4"
        video.write_bytes(b"synthetic video")
        sha = file_sha(video)
        self.plan = {"confirmation": "c" * 64, "video": str(video), "video_sha256": sha,
                     "options": {"title": "My title", "description": "Words", "tags": [], "post_text": "My title\n\nWords", "ai_generated": True,
                                 "visibility": "account", "account": "default", "submission_mode": "draft_only"}}
        self.name = f"crosscast-{sha[:16]}.mp4"
        self.tiles = ""
        self.clip = "form"
        self.upload_lists = True
        self.uploads, self.chosen, self.opened = [], [], []
        self.open_seconds = 5
        for name, value in (("X_FIRST_CLICK_SECONDS", 0), ("X_LIBRARY_LOOK_SECONDS", 2), ("X_LIBRARY_SETTLE_SECONDS", 1), ("X_OPEN_SECONDS", 1)):
            held = patch.object(browser_forms, name, value, create=True)  # So the same copies can be run against code from before the look was added.
            held.start()
            self.addCleanup(held.stop)
        real_upload, real_wait = browser_forms.upload_file, browser_forms.wait_until

        async def upload_counted(page, path, **options):
            self.chosen.append(Path(path).name)
            return await real_upload(page, path, **options)

        async def wait_cut(page, predicate, *, seconds=120, label="page state"):
            """The wait for a file's form is ten minutes or more; here it is cut to open_seconds, and every other wait is as asked."""
            return await real_wait(page, predicate, seconds=self.open_seconds if seconds >= 600 else seconds, label=label)
        for name, value in (("upload_file", upload_counted), ("wait_until", wait_cut)):
            held = patch.object(browser_forms, name, value)
            held.start()
            self.addCleanup(held.stop)

    def tile(self, status="", page="7_8", name=None):
        label = f'<p class="status">{status}</p>' if status else ""
        return f"""<div class="tile"><img alt="">{label}<p onclick="location.href = '/library/{page}/edit'">{name or self.name}</p><span>0:12</span></div>"""

    def library(self):
        listed = (" const tile = document.createElement('div'); const name = document.createElement('p'); name.textContent = this.files[0].name;"
                  " name.onclick = () => { location.href = '/library/1_2/edit'; }; tile.append(name); document.getElementById('tiles').prepend(tile);")
        pick = "fetch('/upload', {method: 'POST', body: '{}'});" + (listed if self.upload_lists else "")
        return (f'<a href="https://analytics.twitter.com/user/{OWNER}/home">account</a><header><button>Upload Media</button>'
                f'<input type="file" accept="video/mp4" onchange="{pick}"></header><main id="tiles">{self.tiles}</main>')

    def clip_page(self):
        if self.clip == "form":
            return (f'<div class="form"><div><a download="{self.name}" href="#">Download</a><div>{self.name}</div><button type="button">Change thumbnail</button>'
                    """<button type="button" onclick="document.getElementById('words').hidden = false">Post</button></div>"""
                    '<input placeholder="Title" value="original"><textarea placeholder="Type a brief description here">original</textarea>'
                    """<textarea id="words" placeholder="What's happening?" hidden></textarea></div>""")
        if self.clip == "details":
            # What two field runs' clicks opened: this file's link and its title box, with no Change thumbnail.
            return f'<div class="details"><p>{self.name}</p><a download="{self.name}" href="#">Download</a><input placeholder="Title" value="original"></div>'
        return f'<div class="clip"><p>{self.name}</p><p>{self.clip}</p></div>'

    async def handle(self, route):
        url = urlsplit(route.request.url)
        if route.request.method == "POST":
            if url.path == "/upload":
                self.uploads.append(1)
            return await self.json_at(route, {})
        if url.hostname == "studio.x.com" and url.path == "/library":
            return await self.page_at(route, self.library())
        if url.hostname == "studio.x.com" and url.path.startswith("/library/"):
            self.opened.append(url.path)
            return await self.page_at(route, self.clip_page())
        await self.page_at(route, "<main></main>")

    def receipt(self):
        return read_json(home() / "browser-receipts" / f"{self.plan['confirmation']}-x.json")

    async def publish(self, resume=False):
        tx = Transaction("x", OWNER, self.plan, resume=resume)
        if not resume:
            tx.save(before_ids=[])
        return await browser_forms.publish_x(self.page, tx)

    async def stops(self, code, resume=False):
        with self.assertRaises(VpubError) as caught:
            await self.publish(resume)
        self.assertEqual(code, caught.exception.code, caught.exception.message)
        receipt = self.receipt()
        self.assertEqual(code, receipt["last_look"]["reason"])
        self.assertIn("Last look: {", caught.exception.message)
        self.assertIn("Nothing was posted", caught.exception.message)
        return caught.exception, receipt


class LibraryCheckTests(MediaStudio):
    """Before a new upload, Library is looked at for a clip of this file's name."""

    async def test_a_ready_clip_of_this_files_name_is_opened_and_nothing_is_uploaded(self):
        """From a field run: a dry run left the clip in Library, and uploading the same file again made two tiles of one name, which get no click."""
        self.tiles = self.tile()
        result = await self.publish()
        self.assertEqual("PREVIEW_READY", result["state"])
        self.assertEqual(([], []), (self.chosen, self.uploads))
        self.assertEqual((True, True, self.name), (result["media_selected"], result["reused_media"], result["upload_filename"]))
        self.assertEqual("https://studio.x.com/library/7_8/edit", result["media_url"])
        self.assertEqual((1, False), (result["library_look"]["listed"], result["library_look"]["reloaded"]))
        self.assertEqual(1, result["open_look"]["clicks"])
        self.assertEqual("My title", await self.page.get_by_placeholder("Title", exact=True).input_value())

    async def test_two_clips_of_this_files_name_stop_before_anything_is_uploaded_or_opened(self):
        self.tiles = self.tile() + self.tile(page="9_9")
        failure, receipt = await self.stops("x_media_listed_twice")
        self.assertEqual(([], [], []), (self.chosen, self.uploads, self.opened))
        self.assertIn("keep one of them", failure.message)
        self.assertIn("never deletes anything", failure.message)
        self.assertEqual(2, receipt["last_look"]["listed"])
        self.assertFalse(receipt["media_selected"])
        self.assertEqual("checking_library", receipt["phase"])

    async def test_a_clip_still_processing_is_not_uploaded_again_and_is_left_for_later(self):
        self.tiles = self.tile("Processing")
        self.clip = "Processing"
        failure, receipt = await self.stops("x_media_processing")
        self.assertEqual([], self.chosen)
        self.assertIn("Retry later", failure.message)
        self.assertIs(True, receipt["last_look"]["says_processing"])
        self.assertFalse(receipt["media_selected"])

    async def test_a_tile_still_loading_is_named_as_processing_too(self):
        """The one word a real account has shown: "Loading 73%". Here it never moves, so it holds no click back for long."""
        self.tiles = self.tile("Loading 73%")
        self.clip = "Loading 73%"
        with patch.object(browser_forms, "X_LOADING_STALL_SECONDS", 1), patch.object(browser_forms, "X_LOADING_CLEAR_SECONDS", 1):
            failure, receipt = await self.stops("x_media_processing")
        self.assertEqual([], self.chosen)
        self.assertEqual([73], receipt["last_look"]["loading"])

    async def test_a_failed_clip_is_not_uploaded_again_and_re_uploading_is_safe_once_it_is_gone(self):
        self.tiles = self.tile("Processing failed")
        self.clip = "Processing failed"
        failure, receipt = await self.stops("x_media_failed")
        self.assertEqual([], self.chosen)
        self.assertIn("Re-uploading is safe once that clip is gone", failure.message)
        self.assertIn("never deletes anything", failure.message)
        self.assertIs(True, receipt["last_look"]["says_failed"])
        # The person deletes the failed clip in Media Studio. The resume finds none of its name and uploads the file once.
        self.tiles, self.clip = "", "form"
        result = await self.publish(resume=True)
        self.assertEqual("PREVIEW_READY", result["state"])
        self.assertEqual([self.name], self.chosen)
        self.assertNotIn("reused_media", result)
        self.assertNotIn("last_look", result)  # The stop it explained is over.

    async def test_a_clip_whose_page_has_no_form_says_to_look_in_media_studio(self):
        self.tiles = self.tile()
        self.clip = "details"
        failure, receipt = await self.stops("x_media_no_form")
        self.assertEqual([], self.chosen)
        self.assertIn("Open Media Studio and check it", failure.message)
        self.assertGreaterEqual(receipt["last_look"]["clicks"], 1)
        self.assertEqual("original", await self.page.get_by_placeholder("Title", exact=True).input_value())

    async def test_other_files_showing_end_the_look_and_the_file_goes_up_once(self):
        """Other files' names say Library's list has loaded, so a look before every new upload doesn't cost the full minute."""
        self.tiles = self.tile(name="holiday.mp4", page="5_5")
        with patch.object(browser_forms, "X_LIBRARY_LOOK_SECONDS", 60):
            result = await self.publish()
        self.assertEqual("PREVIEW_READY", result["state"])
        self.assertEqual(([self.name], [1]), (self.chosen, self.uploads))
        look = result["library_look"]
        self.assertEqual((0, 1, False), (look["listed"], look["files_showing"], look["reloaded"]))
        self.assertLess(look["looked_seconds"], 20)
        self.assertEqual("https://studio.x.com/library/1_2/edit", result["media_url"])

    async def test_an_empty_library_is_loaded_again_before_the_file_goes_up(self):
        result = await self.publish()
        self.assertEqual("PREVIEW_READY", result["state"])
        self.assertEqual(([self.name], [1]), (self.chosen, self.uploads))
        self.assertEqual((0, 0, True), (result["library_look"]["listed"], result["library_look"]["files_showing"], result["library_look"]["reloaded"]))


class OpeningStopTests(MediaStudio):
    """A wait for the file's form that runs out keeps its last look, in the receipt and the export, and names the clip's state."""

    async def test_a_file_never_listed_says_re_uploading_is_safe(self):
        self.upload_lists = False
        failure, receipt = await self.stops("x_media_not_listed")
        self.assertEqual([self.name], self.chosen)
        self.assertIn("never listed", failure.message)
        self.assertIn("so re-uploading is safe", failure.message)
        self.assertIn("uploads the file again only if Library shows no file of its name", failure.message)
        look = receipt["last_look"]
        self.assertEqual((0, 0, 0), (look["clicks"], look["names_showing"], look["listed"]))
        self.assertNotIn("name_first_at", look)
        self.assertEqual("uploading", receipt["phase"])

    async def test_a_timeout_keeps_its_last_look_in_the_receipt_and_the_export(self):
        self.upload_lists = False
        result = await browser_backends.execute(self.page, "x", OWNER, {"action": "publish", "plan": self.plan})
        self.assertEqual(("PREPARATION_INCOMPLETE", "x_media_not_listed"), (result["state"], result["error"]["code"]))
        self.assertIn("Last look: {", result["error"]["message"])
        receipt = self.receipt()
        self.assertEqual("x_media_not_listed", receipt["last_look"]["reason"])
        self.assertEqual("/library", receipt["last_look"]["path"])
        data = {"plan_hash": self.plan["confirmation"], "title": "My title", "options": {"method": "browser", "account": "default", "visibility": "account"},
                "approved_plan": {"video_bytes": 15}, "started_at": "2026-12-01T00:00:00+00:00"}
        ledger = Ledger()
        try:
            key = ledger.claim("x", "default", self.plan["video_sha256"], data)
            ledger.save(key, result["state"], {**data, "receipt": result})
        finally:
            ledger.close()
        exported = audit_export.export_data()
        publication = exported["publications"][0]
        self.assertEqual(("x_media_not_listed", "blocked", "uploading"), (publication["error_code"], publication["phase"], publication["blocked_phase"]))
        look = publication["last_look"]
        self.assertEqual(("x_media_not_listed", 0, 0, False), (look["reason"], look["clicks"], look["names_showing"], look["on_media_page"]))
        self.assertIn("x_media_not_listed", [event.get("error_code") for event in exported["events"] if event["type"] == "transition"])
        text = json.dumps(exported)
        for private in (self.name, self.plan["video_sha256"], "Last look", "/library", "studio.x.com", "My title", OWNER):
            self.assertNotIn(private, text)

    async def test_a_reused_clip_whose_own_page_shows_no_form_names_its_state(self):
        """A plan that names a clip's page opens it by address, and a form that never shows there gets the same named stop."""
        self.plan["options"]["existing_media_url"] = "https://studio.x.com/library/7_8/edit"
        for number, (clip, code) in enumerate((("Processing", "x_media_processing"), ("Processing failed", "x_media_failed"), ("details", "x_media_no_form"))):
            with self.subTest(clip=clip):
                self.clip = clip
                self.plan["confirmation"] = str(number) * 64  # Each its own attempt.
                with patch.object(browser_forms, "X_FORM_SECONDS", 1):
                    failure, receipt = await self.stops(code)
                self.assertEqual([], self.chosen)
                self.assertIn("never uploads the file again", failure.message)
                self.assertIs(True, receipt["last_look"]["on_media_page"])
                self.assertNotIn("re-uploading is safe", failure.message.lower())


class ExportedLookTests(unittest.TestCase):
    def test_a_last_look_keeps_its_reason_counts_and_answers_and_no_words(self):
        look = {"reason": "x_media_no_form", "clicks": 2, "names_showing": 1, "listed": 1, "path": "/library/<n>_<n>/edit", "loading": [73],
                "says_failed": False, "on_media_page": True, "name": "crosscast-0123456789abcdef.mp4", "first_click_at": "soon"}
        exported = audit_export.last_look(look)
        self.assertEqual(("x_media_no_form", 2, 1, 1, False, True), (exported["reason"], exported["clicks"], exported["names_showing"], exported["listed"], exported["says_failed"], exported["on_media_page"]))
        self.assertIsNone(exported["first_click_at"])
        self.assertNotIn("library", json.dumps(exported))
        self.assertNotIn("crosscast", json.dumps(exported))
        self.assertEqual("other", audit_export.last_look({"reason": "Private page words"})["reason"])
        self.assertIsNone(audit_export.last_look("Private page words"))

    def test_each_named_state_survives_the_export_as_its_own_code(self):
        for code in (*REASONS, "upload_too_slow"):
            with self.subTest(code=code):
                event = {"type": "transition", "phase": "checking_library", "error_code": code, "message": "Private page contents"}
                exported = audit_export.project_event(event, lambda at: at)
                self.assertEqual((code, "checking_library"), (exported["error_code"], exported["phase"]))
                self.assertNotIn("Private", str(exported))


if __name__ == "__main__":
    unittest.main()
