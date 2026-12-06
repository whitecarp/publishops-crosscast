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

from video_publisher import browser_backends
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

    async def verify(self, **changes):
        receipt = {"identity": OWNER, "title": TITLE, "expected_text": TITLE, "expected_caption": CAPTION, "visibility": "public",
                   "final_submit_attempted": True, "final_presses": 1, "before_ids": self.before(), "same_title_cards_before": 0,
                   "state": "SUBMITTED_UNVERIFIED", "started_at": (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat(), **changes}
        return await browser_backends.verify(self.page, "douyin", OWNER, receipt)

    def assert_verified(self, result):
        self.assertEqual(("SUBMISSION_VERIFIED", OURS), (result["state"], result.get("id")), result.get("note"))
        self.assertIsNone(result.get("readback_reason"))

    def assert_pending(self, result, reason, cards_read=None):
        self.assertEqual("SUBMITTED_UNVERIFIED", result["state"])
        self.assertEqual(reason, result.get("readback_reason"), result.get("note"))
        if cards_read is not None:
            self.assertEqual(cards_read, result.get("readback_cards_read"))
        self.assertNotIn(TITLE, result["note"])  # The reason is said in fixed words, never with the post's own.

    async def test_spacing_one_comparison_evened_out_and_the_other_did_not_is_the_same_card(self):
        """The card shows a no-break space where the title has a space. The first comparison evened that out and took the card for this
        upload's; the second compared the words as they came and didn't, so the post stayed SUBMITTED_UNVERIFIED with its ID on record."""
        self.show(words=f"Round 2&nbsp;test {CAPTION}")
        self.assert_verified(await self.verify())

    async def test_that_spacing_is_the_same_card_when_its_id_is_already_known(self):
        self.show(words=f"Round 2&nbsp;test {CAPTION}")
        self.assert_verified(await self.verify(id=OURS))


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


if __name__ == "__main__":
    unittest.main()
