"""Douyin's read-back of a post from Creator Center's works list, in a real browser against a small copy of that list.

The copy keeps what the other Douyin tests copy from field checks: a card's title node goes on to hold the caption, the work's own time
sits beside it, and pressing the title opens the work's detail page in a tab of its own. It also loads ten cards at a time as it is scrolled
and says 没有更多作品 once it has shown them all, which is how this copy is built, not something a field check has recorded. Nothing here
contacts Douyin, and none of this has run on a real account.
"""
from datetime import datetime, timedelta, timezone
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from video_publisher import audit_export, browser_backends, browser_forms
from video_publisher.core import Ledger
from shared_chrome import ChromeCase, async_playwright

OWNER = "me"
TITLE = "Round 2 test"
CAPTION = "Caption words #CrossCastTest"
OURS = "7300000000000000001"
OTHER = "7300000000000000002"
MANAGE_PATH = urlsplit(browser_backends.MANAGE).path


def stamp(when):
    return f"{when.year}年{when.month:02d}月{when.day:02d}日 {when.hour:02d}:{when.minute:02d}"


def card(work, words, when):
    """One card as the works list shows it. `when` is None for a card whose own time can't be read."""
    time = f'<div class="info-time-1">{stamp(when)}</div>' if when else ""
    return (f'<div class="video-card-content-1" style="height: 140px"><div class="info-title-text-1" '
            f'onclick="window.open(\'/creator-micro/work-management/work-detail/{work}\')">{words}</div>{time}</div>')


def works_list(cards, batch=10, ends=True):
    """The list: `batch` cards at first, `batch` more each time it is scrolled to its foot, and its end marker once all have shown."""
    script = ("const cards = %s; let shown = 0;"
              "function more() { const list = document.getElementById('list');"
              " for (const card of cards.slice(shown, shown + %d)) list.insertAdjacentHTML('beforeend', card);"
              " shown = Math.min(cards.length, shown + %d); if (shown >= cards.length && %s) document.getElementById('end').hidden = false; }"
              "more(); addEventListener('scroll', () => {"
              " if (innerHeight + scrollY >= document.documentElement.scrollHeight - 200 && shown < cards.length) more(); });")
    return ('<!doctype html><meta charset="utf-8"><body><div id="list"></div><p id="end" hidden>没有更多作品</p><script>'
            + script % (json.dumps(cards), batch, batch, "true" if ends else "false") + "</script>")


class PublicReadBackTests(ChromeCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, {"VPUB_HOME": temp.name})
        env.start()
        self.addCleanup(env.stop)
        self.now = datetime.now() - timedelta(minutes=1)
        self.old = self.now - timedelta(days=2)
        self.loads, self.details = [], []
        self.page_body = works_list([])
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(channel="chrome", headless=True)
        self.context = await self.browser.new_context()
        self.page = await self.context.new_page()

        async def answer(route):
            path = urlsplit(route.request.url).path
            if path == MANAGE_PATH:
                self.loads.append(path)
                body = self.page_body
            elif "/work-detail/" in path:
                self.details.append(path)
                body = "<!doctype html><body>Detail"
            else:
                body = "<!doctype html><body>"
            await route.fulfill(status=200, content_type="text/html; charset=utf-8", body=body)
        await self.context.route("**/*", answer)
        # The copy answers at once, so the waits the code asks for are cut short; each is still a real wait.
        pause = self.page.wait_for_timeout

        async def shorter(ms):
            await pause(min(ms, 100))
        waits = patch.object(self.page, "wait_for_timeout", shorter)
        waits.start()
        self.addCleanup(waits.stop)

    async def asyncTearDown(self):
        await self.browser.close()
        await self.pw.stop()

    def show(self, newer=0, ours=True, older=5, words=None, batch=10, ends=True, extra=()):
        """`newer` cards with other titles that came after the upload, then this upload's card, then `older` cards from before it."""
        cards = [card(f"73000000000000002{at:02d}", f"Newer work {at}", self.now) for at in range(newer)]
        if ours:
            cards.append(card(OURS, words or f"{TITLE} {CAPTION}", self.now))
        cards += list(extra)
        cards += [card(f"72000000000000001{at:02d}", f"Older work {at}", self.old) for at in range(older)]
        self.page_body = works_list(cards, batch, ends)

    def before(self, older=5):
        return [f"72000000000000001{at:02d}" for at in range(older)]

    def receipt(self, **changes):
        return {"identity": OWNER, "title": TITLE, "expected_text": TITLE, "expected_caption": CAPTION, "visibility": "public",
                "final_submit_attempted": True, "final_presses": 1, "before_ids": self.before(), "same_title_cards_before": 0,
                "state": "SUBMITTED_UNVERIFIED", "started_at": (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat(), **changes}

    async def verify(self, **changes):
        return await browser_backends.verify(self.page, "douyin", OWNER, self.receipt(**changes))

    def assert_verified(self, result):
        self.assertEqual(("SUBMISSION_VERIFIED", OURS), (result["state"], result.get("id")), result.get("note"))
        self.assertIsNone(result.get("readback_reason"))

    def assert_pending(self, result, reason, cards_read=None):
        self.assertEqual("SUBMITTED_UNVERIFIED", result["state"])
        self.assertEqual(reason, result.get("readback_reason"), result.get("note"))
        if cards_read is not None:
            self.assertEqual(cards_read, result.get("readback_cards_read"))
        self.assertNotIn(TITLE, result["note"])  # The reason is said in fixed words, never with the post's own.

    # Past the first ten cards.

    async def test_a_new_card_past_the_first_ten_is_found_and_confirmed(self):
        """Thirteen posts went up after this one, so its card is the fourteenth. Only its own time shows it came after the upload began."""
        self.show(newer=13)
        result = await self.verify()
        self.assert_verified(result)
        self.assertGreaterEqual(result["readback_cards_read"], 14)
        self.assertEqual(1, len(self.loads))

    async def test_a_known_work_past_the_first_ten_is_confirmed_where_it_is(self):
        self.show(newer=13)
        result = await self.verify(id=OURS)
        self.assert_verified(result)
        self.assertEqual(14, result["readback_cards_read"])  # Read up to its card and no further.
        self.assertEqual(1, len(self.loads))
        self.assertEqual([f"/creator-micro/work-management/work-detail/{OURS}"], self.details)  # Only a card with its title is opened.

    async def test_an_older_card_with_this_title_past_the_first_ten_is_not_taken_for_it(self):
        """The list read before the upload held only its first cards, so an older card further down is missing from it and looks new.
        Its own time says it is older, and the read stops there."""
        self.show(newer=13, ours=False, extra=[card(OTHER, f"{TITLE} {CAPTION}", self.old)])
        result = await self.verify()
        self.assertNotIn("id", result)
        self.assert_pending(result, "list_passed_upload", 14)
        self.assertEqual([], self.details)

    async def test_a_card_past_the_first_ten_whose_time_cannot_be_read_is_not_taken_for_it(self):
        self.show(newer=13, ours=False, extra=[card(OTHER, f"{TITLE} {CAPTION}", None)])
        result = await self.verify()
        self.assertNotIn("id", result)
        self.assert_pending(result, "newness_unproven")

    async def test_a_new_card_among_the_first_cards_shown_is_taken_without_moving_the_list(self):
        """The first ten answer as works() has always read them, which is as many as the list shows at first."""
        self.show(older=8, batch=5)
        result = await self.verify()
        self.assert_verified(result)
        self.assertEqual(5, result["readback_cards_read"])

    async def test_a_new_card_past_the_first_ten_beside_another_new_one_with_its_title_is_not_chosen(self):
        self.show(newer=13, extra=[card(OTHER, f"{TITLE} {CAPTION}", self.now)])
        result = await self.verify()
        self.assertNotIn("id", result)
        self.assert_pending(result, "more_than_one_new")

    # One rule for the words.

    async def test_spacing_one_comparison_evened_out_and_the_other_did_not_is_the_same_card(self):
        """The card shows a no-break space where the title has a space. The first comparison evened that out and took the card for this
        upload's; the second compared the words as they came and didn't, so the post stayed SUBMITTED_UNVERIFIED with its ID on record."""
        self.show(words=f"Round 2&nbsp;test {CAPTION}")
        self.assert_verified(await self.verify())

    async def test_that_spacing_is_the_same_card_when_its_id_is_already_known(self):
        self.show(words=f"Round 2&nbsp;test {CAPTION}")
        self.assert_verified(await self.verify(id=OURS))

    # No second load once the ID is known.

    async def test_a_work_found_by_its_title_is_confirmed_from_the_same_read(self):
        self.show()
        self.assert_verified(await self.verify())
        self.assertEqual(1, len(self.loads))

    def published(self):
        """The publish step's attempt right after its one press, as much of it as browser_forms.finish reads and writes."""
        receipt = {"identity": OWNER, "title": TITLE, "expected_text": TITLE, "expected_caption": CAPTION, "visibility": "public",
                   "final_submit_attempted": True, "final_presses": 1, "before_ids": self.before(), "same_title_cards_before": 0}

        class Tx:
            platform, identity = "douyin", OWNER
            options = {"title": TITLE}

            def __init__(self):
                self.receipt = dict(receipt)

            def save(self, **changes):
                self.receipt.update(changes)
                return dict(self.receipt)
        return Tx()

    async def test_the_read_after_publishing_is_not_made_again_to_confirm_it(self):
        """The publish step reads the list, finds the new card's ID, and hands it to the read-back, which went and loaded the whole list again."""
        self.show()
        result = await browser_forms.finish(self.page, self.published(), self.before())
        self.assert_verified(result)
        self.assertEqual(1, len(self.loads))

    async def test_the_read_after_publishing_holds_its_card_to_the_same_words_rule(self):
        """The publish step looked for its new card by the title's words as they came, so a card showing a no-break space in its title
        wasn't found there, and the attempt ended readback_pending after eight loads of the list until a later vpub verify confirmed it."""
        self.show(words=f"Round 2&nbsp;test {CAPTION}")
        result = await browser_forms.finish(self.page, self.published(), self.before())
        self.assert_verified(result)
        self.assertEqual(1, len(self.loads))

    async def test_the_read_after_publishing_finds_a_card_under_review_by_the_same_words_rule(self):
        self.show(ours=False, extra=['<div class="video-card-content-1"><div class="info-title-text-1">Round 2&nbsp;test ' + CAPTION
                                     + "</div><span>审核中</span></div>"])
        result = await browser_forms.finish(self.page, self.published(), self.before())
        self.assertEqual(("SUBMITTED_UNVERIFIED", "platform_review", "UNDER_REVIEW"), (result["state"], result["phase"], result["platform_status"]))
        self.assertEqual(1, len(self.loads))

    async def test_a_list_another_command_read_is_not_used_to_confirm_a_work(self):
        """Only the command that read the list uses that read again. A vpub verify after a vpub works reads the list for itself."""
        self.show()
        await browser_backends.execute(self.page, "douyin", OWNER, {"action": "works"})
        result = await browser_backends.execute(self.page, "douyin", OWNER, {"action": "verify", "receipt": self.receipt(id=OURS)})
        self.assert_verified(result)
        self.assertEqual(2, len(self.loads))

    # Saying why.

    async def test_a_list_that_ends_without_the_card_says_so_and_how_many_cards_it_read(self):
        self.show(ours=False, older=15)
        result = await self.verify(id=OURS)
        self.assert_pending(result, "list_ended_without_card", 15)
        self.assertIn("15 cards", result["note"])
        self.assertEqual(1, len(self.loads))

    async def test_a_list_that_stops_coming_before_its_end_is_not_taken_for_its_end(self):
        self.show(ours=False, older=15, ends=False)
        self.assert_pending(await self.verify(id=OURS), "list_end_not_reached", 15)

    async def test_a_long_list_is_read_only_so_far(self):
        self.show(ours=False, older=30)
        with patch.object(browser_backends, "DOUYIN_READ_BACK_CARDS", 12):
            self.assert_pending(await self.verify(id=OURS), "card_not_found_within_bound", 12)

    async def test_a_card_with_this_title_and_another_id_is_not_this_work(self):
        self.show(ours=False, extra=[card(OTHER, f"{TITLE} {CAPTION}", self.now)])
        result = await self.verify(id=OURS)
        self.assert_pending(result, "id_mismatch")
        self.assertEqual(OURS, result["id"])

    async def test_a_card_with_this_title_that_was_there_before_the_upload_is_not_this_one(self):
        self.show(ours=False, extra=[card(OTHER, f"{TITLE} {CAPTION}", self.old)])
        result = await self.verify(before_ids=self.before() + [OTHER])
        self.assertNotIn("id", result)
        self.assert_pending(result, "not_new")

    async def test_a_card_still_under_review_says_so(self):
        self.show(ours=False, extra=['<div class="video-card-content-1"><div class="info-title-text-1">' + f"{TITLE} {CAPTION}" + "</div><span>审核中</span></div>"])
        result = await self.verify()
        self.assertEqual(("platform_review", "UNDER_REVIEW"), (result["phase"], result["platform_status"]))
        self.assert_pending(result, "card_waiting")
        self.assertEqual([], self.details)

    async def test_a_confirmed_read_clears_the_reason_an_earlier_one_left(self):
        self.show()
        result = await self.verify(id=OURS, readback_reason="list_end_not_reached", readback_cards_read=60)
        self.assert_verified(result)
        self.assertEqual(1, result["readback_cards_read"])


class WordsAndReasonsTests(unittest.TestCase):
    """The rules on their own, with no browser."""

    def test_the_words_rule_evens_out_spacing_and_marks_and_nothing_else(self):
        has = browser_backends.douyin_card_has
        for shown in ("Round 2\u00a0test more", "Round  2 test", "Round 2 te\u200bst", " Round 2 test"):
            with self.subTest(shown=shown):
                self.assertTrue(has(TITLE, shown))
        self.assertTrue(has("Tags #one #two", "Tags #one#two and words"))
        for title, shown in (("Version 1.2", "Version 12"), ("We are now here", "We are nowhere"), ("Round 2 test", "Round 3 test"), ("", "Anything")):
            with self.subTest(title=title):
                self.assertFalse(has(title, shown))

    def test_a_list_read_from_its_links_gives_no_new_work_without_the_title(self):
        """A list whose cards are links is read whole, with no look at the title, so the title is held to each work where the new one is chosen."""
        receipt = {"title": TITLE, "before_ids": [], "visibility": "public"}
        found = {OTHER: {"id": OTHER, "url": "u", "text": "Another post"}}
        kept, reason = browser_backends.douyin_discovered(receipt, found, {"stop": "links", "cards_read": 1, "unopened": []}, None)
        self.assertNotIn("id", kept)
        self.assertEqual("card_not_found_within_bound", reason)

    def test_a_card_is_held_to_the_title_and_to_the_words_its_receipt_expects(self):
        """An edit sets the words a receipt expects to the new title. A card showing only the old one isn't confirmed, as before."""
        found = {OURS: {"id": OURS, "text": f"{TITLE} {CAPTION}"}}
        self.assertEqual((True, None), browser_backends.douyin_confirmed({"id": OURS, "title": TITLE, "expected_text": TITLE}, found, {}))
        self.assertEqual((False, "title_mismatch"),
                         browser_backends.douyin_confirmed({"id": OURS, "title": TITLE, "expected_text": "Edited title"}, found, {}))


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, {"VPUB_HOME": temp.name})
        env.start()
        self.addCleanup(env.stop)

    def exported(self, receipt):
        ledger = Ledger()
        try:
            key = ledger.claim("douyin", "default", "a" * 64, {"receipt": receipt, "options": {"account": "default", "method": "browser"}})
            ledger.save(key, receipt["state"], {"receipt": receipt, "options": {"account": "default", "method": "browser"}})
        finally:
            ledger.close()
        return audit_export.export_data()["publications"][0]["readback"]

    def test_why_a_read_back_stayed_pending_and_how_far_it_read_reach_the_export(self):
        said = self.exported({"state": "SUBMITTED_UNVERIFIED", "title": "PRIVATE title", "readback_reason": "card_not_found_within_bound", "readback_cards_read": 60})
        self.assertEqual(("card_not_found_within_bound", 60), (said["reason"], said["cards_read"]))
        self.assertNotIn("PRIVATE", json.dumps(said))

    def test_only_its_own_words_and_counts_pass(self):
        said = self.exported({"state": "SUBMITTED_UNVERIFIED", "readback_reason": "PRIVATE https://example.org/x", "readback_cards_read": -1})
        self.assertEqual(("other", None), (said["reason"], said["cards_read"]))

    def test_the_export_knows_every_reason_the_read_back_gives(self):
        self.assertEqual(set(browser_backends.DOUYIN_READ_BACK_SAYS), audit_export.READ_BACK_REASONS)


if __name__ == "__main__":
    unittest.main()
