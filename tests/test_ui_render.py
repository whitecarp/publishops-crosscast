"""The console in a real Chrome, at a desktop size and two phone sizes: every view renders with records and without, nothing spills sideways,
nothing goes wrong in the page, every request stays on 127.0.0.1, the composer answers as a person types and the language switch works.

Set VPUB_UI_SHOTS to a folder to also save four screenshots there at twice the pixel density."""
import contextlib
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from shared_chrome import ChromeCase, async_playwright
from test_ui_server import running, seed
from video_publisher.ui_preflight import preflight

SIZES = ((1280, 800), (390, 844), (360, 740))
READY = {"dashboard": ".headline", "queue": ".lede", "composer": "#c-title", "settings": ".dirs"}
NO_SPILL = "() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) <= window.innerWidth"


class ConsoleInChrome(ChromeCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        env = patch.dict(os.environ, {"VPUB_HOME": str(self.root / "vpub"), "BILI_CLI_HOME": str(self.root / "bili-cli")})
        env.start()
        self.addCleanup(env.stop)
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(channel="chrome", headless=True)
        self.problems, self.elsewhere, self.seen = [], [], []

    async def asyncTearDown(self):
        await self.browser.close()
        await self.pw.stop()

    def serve(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        return stack.enter_context(running())

    async def page_at(self, server, width, height, scale=1):
        window = await self.browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=scale)
        page = await window.new_page()
        page.on("console", lambda message: self.problems.append(message.text) if message.type in {"error", "warning"} else None)
        page.on("pageerror", lambda error: self.problems.append(str(error)))
        page.on("request", lambda request: self.seen.append(request.url))

        async def only_the_console(route):
            if route.request.url.startswith(server.url):
                await route.continue_()
            else:
                self.elsewhere.append(route.request.url)
                await route.abort()
        await page.route("**/*", only_the_console)
        return page

    async def show(self, page, server, view):
        await page.goto(server.url + "#/" + view)
        await page.wait_for_selector(READY[view])
        await page.wait_for_selector('#view[aria-busy="false"]')

    def assert_clean(self, server):
        self.assertEqual([], self.problems)
        self.assertEqual([], self.elsewhere)
        self.assertTrue(self.seen)
        self.assertEqual([], [url for url in self.seen if not url.startswith(server.url)])

    async def test_every_view_renders_with_records_at_every_size(self):
        seed()
        server = self.serve()
        for width, height in SIZES:
            page = await self.page_at(server, width, height)
            for view in READY:
                with self.subTest(size=width, view=view):
                    await self.show(page, server, view)
                    self.assertTrue(await page.evaluate(NO_SPILL), f"{view} spills sideways at {width}px")
                    self.assertEqual(await page.inner_text("#view-title"), {"dashboard": "概览", "queue": "发布队列", "composer": "预检", "settings": "设置"}[view])
            await self.show(page, server, "dashboard")
            self.assertEqual("5 条发布需要你处理。", await page.inner_text(".headline"))
            self.assertEqual(5, await page.locator(".prow").count())
            await self.show(page, server, "queue")
            self.assertEqual(7, await page.locator("button.attempt").count())
            self.assertEqual(["需要处理：章节还没加上"], await page.locator("button.attempt[data-state='SUBMISSION_VERIFIED'] .flag").all_inner_texts())
            await page.click("button.attempt[data-state='SUBMITTED_UNVERIFIED']")
            await page.wait_for_selector("dialog#receipt[open]")
            slip = await page.inner_text("#receipt-body")
            self.assertIn("readback_failed", slip)
            self.assertIn("vpub verify ", slip)
            self.assertIn("--person-checked", slip)
            self.assertTrue(await page.evaluate("() => { const p = document.querySelector('.slip-paper'); return p.scrollWidth <= p.clientWidth; }"))
            await page.keyboard.press("Escape")
            await page.wait_for_selector("dialog#receipt:not([open])", state="attached")
            await page.context.close()
        self.assert_clean(server)

    async def test_every_view_has_an_empty_state_on_a_fresh_install(self):
        server = self.serve()
        for width, height in SIZES:
            page = await self.page_at(server, width, height)
            for view in READY:
                with self.subTest(size=width, view=view):
                    await self.show(page, server, view)
                    self.assertTrue(await page.evaluate(NO_SPILL), f"{view} spills sideways at {width}px")
            await self.show(page, server, "dashboard")
            self.assertEqual("还没有发布记录。", await page.inner_text(".headline"))
            self.assertIn("vpub doctor", await page.inner_text(".empty"))
            await self.show(page, server, "queue")
            self.assertIn("队列是空的。", await page.inner_text(".empty"))
            await page.context.close()
        self.assertFalse((self.root / "vpub" / "publications.sqlite3").exists())
        self.assert_clean(server)

    async def test_the_composer_answers_as_you_type(self):
        server = self.serve()
        page = await self.page_at(server, 390, 844)
        await self.show(page, server, "composer")
        await page.fill("#c-title", "春日短片 -> 第二集")
        hint = page.locator('[data-platform="youtube"] [data-suggestion="→"]')
        await hint.wait_for()
        self.assertIn("->", await hint.inner_text())
        self.assertEqual("bad", await page.get_attribute("[data-verdict]", "data-verdict"))
        await page.fill("#c-tags", "AI, 短片")
        await page.fill("#c-description", "今天的花开了。")
        expected = preflight({"title": "春日短片 -> 第二集", "description": "今天的花开了。", "tags": "AI, 短片", "content_language": "zh-Hans", "platforms": ["x"]})
        left = next(item for item in expected["platforms"]["x"]["checks"] if item["id"] == "post_weighted_length")["overflow"]["remaining"]
        counter = page.locator('[data-platform="x"] [data-check="x-remaining"] .big')
        await page.wait_for_function("text => { const n = document.querySelector('[data-platform=\"x\"] [data-check=\"x-remaining\"] .big'); return n && n.textContent === text; }",
                                     arg=f"剩余 {left}")
        self.assertEqual(f"剩余 {left}", await counter.inner_text())
        await page.fill("#c-title", "春日短片 → 第二集")
        await page.wait_for_selector('[data-verdict="ok"]')
        await page.fill("#c-description", "春" * 140)
        await page.wait_for_function("() => /^超出 \\d+$/.test((document.querySelector('[data-platform=\"x\"] [data-check=\"x-remaining\"] .big') || {}).textContent || '')")
        self.assertTrue(await page.evaluate(NO_SPILL))
        self.assert_clean(server)

    async def test_the_language_switch_changes_every_word_and_is_remembered(self):
        seed()
        server = self.serve()
        page = await self.page_at(server, 1280, 800)
        await self.show(page, server, "queue")
        await page.click("#lang")
        await page.wait_for_function("() => document.documentElement.lang === 'en'")
        self.assertEqual("Release queue", await page.inner_text("#view-title"))
        self.assertEqual(["Overview", "Release queue", "Preflight", "Settings"], [text.strip() for text in await page.locator(".tabs a").all_inner_texts()])
        self.assertIn("Submitted, not verified", await page.inner_text("#view"))
        self.assertIn("Needs you: chapters not added yet", await page.inner_text("#view"))
        self.assertEqual("中文", await page.inner_text("#lang"))
        await page.reload()
        await page.wait_for_selector("button.attempt")
        self.assertEqual("en", await page.evaluate("() => document.documentElement.lang"))
        await self.show(page, server, "dashboard")
        self.assertEqual("5 publications need you.", await page.inner_text(".headline"))
        await page.click("#lang")
        await page.wait_for_function("() => document.documentElement.lang === 'zh-Hans'")
        self.assertEqual("5 条发布需要你处理。", await page.inner_text(".headline"))
        self.assert_clean(server)

    async def test_a_receipt_opens_and_closes_from_the_keyboard(self):
        seed()
        server = self.serve()
        page = await self.page_at(server, 1280, 800)
        await self.show(page, server, "queue")
        await page.focus("button.attempt[data-state='PREPARATION_INCOMPLETE']")
        await page.keyboard.press("Enter")
        await page.wait_for_selector("dialog#receipt[open]")
        self.assertEqual("receipt-close", await page.evaluate("() => document.activeElement.id"))
        self.assertIn("vpub resume ", await page.inner_text("#receipt-body"))
        await page.keyboard.press("Escape")
        await page.wait_for_function(
            "() => !document.getElementById('receipt').open && document.activeElement && document.activeElement.dataset.state === 'PREPARATION_INCOMPLETE'"
        )
        await page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => resolve()))")
        await page.keyboard.press("Shift+Tab")
        await page.wait_for_function("() => document.activeElement && document.activeElement.dataset.state === 'SUBMITTED_UNVERIFIED'")
        self.assertEqual("SUBMITTED_UNVERIFIED", await page.evaluate("() => document.activeElement.dataset.state"))
        self.assert_clean(server)

    async def test_screenshots_for_review(self):
        folder = os.environ.get("VPUB_UI_SHOTS")
        if not folder:
            self.skipTest("Set VPUB_UI_SHOTS to a folder to save the console's screenshots.")
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        seed()
        server = self.serve()
        page = await self.page_at(server, 1280, 800, scale=2)
        await self.show(page, server, "dashboard")
        await page.screenshot(path=str(folder / "dashboard-desktop.png"))
        await self.show(page, server, "queue")
        await page.screenshot(path=str(folder / "queue-desktop.png"))
        await page.context.close()
        page = await self.page_at(server, 390, 844, scale=2)
        await self.show(page, server, "composer")
        await page.fill("#c-title", "春日短片 -> 第二集")
        await page.fill("#c-tags", "AI, 短片, 春天")
        await page.fill("#c-description", "今天去公园拍了一些花。")
        # Only YouTube and X stay ticked, so one phone screen shows both the bracket hint and the X counter.
        for platform in ("bilibili", "douyin", "instagram"):
            await page.uncheck(f'input[name="platform"][value="{platform}"]')
        await page.wait_for_selector('[data-platform="bilibili"]', state="detached")
        await page.locator('[data-platform="youtube"] [data-suggestion="→"]').wait_for()
        await page.locator('[data-platform="x"] [data-check="x-remaining"]').wait_for()
        await page.evaluate("() => document.getElementById('results').scrollIntoView({block: 'start'})")
        await page.screenshot(path=str(folder / "composer-mobile-390.png"))
        await self.show(page, server, "settings")
        await page.screenshot(path=str(folder / "settings-mobile-390.png"))
        await page.context.close()
        self.assert_clean(server)
