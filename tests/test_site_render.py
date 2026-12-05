"""The public site is read on phones as narrow as 320 pixels as much as on desktops, in three languages. Chinese has no spaces to
break at, so a phrase or a table that doesn't fit pushes the whole page sideways, and a word left out of a dictionary shows up in
the wrong language. These load the real page from docs/ in Chrome at each size and in each language. The page is served under an
address that isn't real, and any request for something other than its own files is refused and counted."""
import json
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit

from shared_chrome import ChromeCase, async_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
ORIGIN = "https://crosscast.test"
SIZES = ((1280, 800), (414, 896), (390, 844), (360, 740), (320, 640))
LANGUAGES = ("zh-CN", "zh-TW", "en")
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".png": "image/png", ".svg": "image/svg+xml"}
RELEASES = "https://github.com/whitecarp/publishops-crosscast/releases"
# Characters that only Simplified Chinese writes this way. None belongs on the Traditional page outside the language switch.
SIMPLIFIED_ONLY = set("这说发时们为会过还进对开关让号简证认请读写页题单复检验账户设录频视选择键码链网络电脑应务级结现实测试记线图标语帮动态场"
                      "预览续传断错误节点赞数据报隐权费买卖钱联邮围华东门问与齐显风险护栏审删评论领专扫获产两样么尽当备业层历归档员质车"
                      "头亲见觉观规计订讯访识词译诚话该详谁调谢负贡财责货购贴贵资赛践跃轨转轮软轻载较辑输边迁运远连迟递逻遗邻钟钥铁银"
                      "销锁长闭闲间闻阅队阶际陆随难顶项顺须额飞马鸟云")
CJK = re.compile(r"[　-〿㐀-鿿豈-﫿＀-￯]")

# Everything wider than the screen that the reader would see. Something inside a box that scrolls or clips is judged by that box,
# which is checked in its own turn; the body and the page itself never count as such a box. Words kept for screen readers are left out.
WIDE = """() => {
  const screen = document.documentElement.clientWidth;
  const held = (el) => {
    for (let box = el.parentElement; box && box !== document.body; box = box.parentElement) {
      if (getComputedStyle(box).overflowX !== 'visible') return true;
    }
    return false;
  };
  const wide = [];
  for (const el of document.body.querySelectorAll('*')) {
    if (el.closest('.sr')) continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    if ((r.left < -1 || r.right > screen + 1) && !held(el)) {
      wide.push(el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\\s+/).join('.') : '')
        + ' ' + Math.round(r.left) + '..' + Math.round(r.right) + ' ' + (el.textContent || '').trim().slice(0, 30));
    }
  }
  return {page: document.documentElement.scrollWidth, screen: innerWidth, wide: wide.slice(0, 10),
          lang: document.documentElement.lang, waiting: document.documentElement.classList.contains('i18n-wait')};
}"""

# Every place the page writes a word from a dictionary, compared with that dictionary. HTML is compared as the browser reads it.
UNMATCHED = """(words) => {
  const read = (html) => { const t = document.createElement('template'); t.innerHTML = html; return t.innerHTML; };
  const off = [];
  for (const n of document.querySelectorAll('[data-i18n]')) {
    const key = n.getAttribute('data-i18n');
    if (!(key in words) || n.textContent !== words[key]) off.push(key);
  }
  for (const n of document.querySelectorAll('[data-i18n-html]')) {
    const key = n.getAttribute('data-i18n-html');
    if (!(key in words) || n.innerHTML !== read(words[key])) off.push(key);
  }
  for (const n of document.querySelectorAll('[data-i18n-aria]')) {
    const key = n.getAttribute('data-i18n-aria');
    if (!(key in words) || n.getAttribute('aria-label') !== words[key]) off.push(key);
  }
  if (document.title !== words._title) off.push('_title');
  if (document.querySelector('meta[name="description"]').content !== words._desc) off.push('_desc');
  return off;
}"""

# All the words a reader or a screen reader meets, outside the language switch, which names each language in its own script.
WORDS = """() => {
  const found = [document.title, document.querySelector('meta[name="description"]').content];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (!node.parentElement.closest('.lang-switch, script') && node.nodeValue.trim()) found.push(node.nodeValue.trim());
  }
  for (const el of document.body.querySelectorAll('[aria-label], [title], [alt]')) {
    if (el.closest('.lang-switch')) continue;
    for (const name of ['aria-label', 'title', 'alt']) if (el.hasAttribute(name)) found.push(el.getAttribute(name));
  }
  return found;
}"""

# What the language switch must give back exactly when the reader returns to Simplified Chinese.
STATE = """() => ({
  text: [...document.querySelectorAll('[data-i18n]')].map((n) => n.textContent),
  html: [...document.querySelectorAll('[data-i18n-html]')].map((n) => n.innerHTML),
  aria: [...document.querySelectorAll('[data-i18n-aria]')].map((n) => n.getAttribute('aria-label')),
  title: document.title,
  description: document.querySelector('meta[name="description"]').content,
  lang: document.documentElement.lang,
  docs: [...document.querySelectorAll('a[data-doc]')].map((a) => a.href),
  pressed: [...document.querySelectorAll('button[data-lang]')].map((b) => b.getAttribute('aria-pressed')),
})"""


def words(name):
    """A dictionary in site.js as the page holds it, with the repository's address put in where a value is built around it."""
    script = (SITE / "site.js").read_text(encoding="utf-8")
    repo = re.search(r'var REPO = "([^"]+)";', script)[1]
    block = script.split(f"var {name} = {{", 1)[1].split("\n  };", 1)[0].replace('" + REPO + "', repo)
    found = re.findall(r'(?m)(?:^\s*|, )([A-Za-z_][A-Za-z0-9_]*): "((?:[^"\\]|\\.)*)"', block)
    return {key: json.loads(f'"{value}"') for key, value in found}


class SiteTests(ChromeCase):
    async def asyncSetUp(self):
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(channel="chrome", headless=True)
        self.elsewhere, self.missing, self.errors = [], [], []
        self.pro_url = None  # What a test puts in SITE_CONFIG.proUrl, or None for site.js as it is.

    async def asyncTearDown(self):
        await self.browser.close()
        await self.pw.stop()

    async def answer(self, route):
        address = urlsplit(route.request.url)
        if f"{address.scheme}://{address.netloc}" != ORIGIN:
            self.elsewhere.append(route.request.url)
            await route.abort()
            return
        path = (SITE / (address.path.lstrip("/") or "index.html")).resolve()
        if SITE.resolve() not in path.parents or not path.is_file():
            self.missing.append(address.path)
            await route.fulfill(status=404, body="")
            return
        body = path.read_bytes()
        if path.name == "site.js" and self.pro_url is not None:
            body = body.replace(b'proUrl: ""', b"proUrl: " + json.dumps(self.pro_url).encode(), 1)
        await route.fulfill(status=200, content_type=TYPES.get(path.suffix, "application/octet-stream"), body=body)

    async def window(self, width=390, height=844, motion="reduce"):
        context = await self.browser.new_context(viewport={"width": width, "height": height}, reduced_motion=motion)
        await context.route("**/*", self.answer)
        page = await context.new_page()
        page.on("console", lambda message: self.errors.append(message.text) if message.type == "error" else None)
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        return page

    async def open(self, page, lang=None):
        await page.goto(f"{ORIGIN}/index.html" + (f"?lang={lang}" if lang else ""), wait_until="load")

    def assert_kept_to_itself(self):
        self.assertEqual([], self.elsewhere)
        self.assertEqual([], self.missing)
        self.assertEqual([], self.errors)

    def test_the_dictionaries_can_be_read_here(self):
        """The other tests read site.js the way it is written; if it is written differently, they'd compare against nothing."""
        for name in ("TW", "EN"):
            with self.subTest(name=name):
                found = words(name)
                self.assertGreater(len(found), 100)
                self.assertIn("/blob/main/docs/", found["res1t"])
                self.assertNotIn("REPO", found["res1t"])

    async def test_nothing_is_wider_than_the_screen_at_any_size_in_any_language(self):
        problems = []
        for width, height in SIZES:
            page = await self.window(width, height)
            for lang in LANGUAGES:
                await self.open(page, lang)
                seen = await page.evaluate(WIDE)
                if seen["lang"] != lang or seen["waiting"]:
                    problems.append((lang, width, "language", seen["lang"], seen["waiting"]))
                if seen["page"] > seen["screen"]:
                    problems.append((lang, width, "page", seen["page"], seen["screen"]))
                if seen["wide"]:
                    problems.append((lang, width, "wide", seen["wide"]))
            await page.context.close()
        self.assertEqual([], problems)
        self.assert_kept_to_itself()

    async def test_every_word_is_swapped_for_its_translation(self):
        page = await self.window()
        for lang, name in (("zh-TW", "TW"), ("en", "EN")):
            with self.subTest(lang=lang):
                await self.open(page, lang)
                self.assertEqual([], await page.evaluate(UNMATCHED, words(name)))
                seen = await page.evaluate(WORDS)
                if lang == "en":
                    self.assertEqual([], [text for text in seen if CJK.search(text)])
                else:
                    self.assertEqual([], [text for text in seen if SIMPLIFIED_ONLY & set(text)])
        self.assert_kept_to_itself()

    async def test_switching_languages_comes_back_to_the_same_chinese(self):
        page = await self.window()
        await self.open(page)
        first = await page.evaluate(STATE)
        self.assertEqual("zh-CN", first["lang"])
        self.assertEqual(["true", "false", "false"], first["pressed"])
        for order in (("zh-TW", "en", "zh-CN"), ("en", "zh-TW", "zh-CN")):
            with self.subTest(order=order):
                for lang in order:
                    await page.click(f'button[data-lang="{lang}"]')
                    self.assertEqual(lang, await page.evaluate("() => document.documentElement.lang"))
                self.assertEqual(first, await page.evaluate(STATE))
                self.assertEqual(f"{ORIGIN}/index.html", page.url)
        await page.click('button[data-lang="en"]')
        self.assertEqual(f"{ORIGIN}/index.html?lang=en", page.url)
        await self.open(page)  # The choice is kept for the next visit.
        self.assertEqual("en", await page.evaluate("() => document.documentElement.lang"))
        await page.click('button[data-lang="zh-CN"]')
        self.assertEqual(first, await page.evaluate(STATE))
        self.assert_kept_to_itself()

    async def test_the_pro_button_says_not_on_sale_until_its_address_is_set(self):
        chinese = words("ZH")
        for address in (None, "javascript:alert(1)", "http://shop.example/pro", "https://shop.example/pro"):
            self.pro_url = address
            for lang, name in (("zh-CN", None), ("zh-TW", "TW"), ("en", "EN")):
                with self.subTest(address=address, lang=lang):
                    page = await self.window()
                    await self.open(page, lang)
                    button = page.locator("#proCta")
                    text = (await button.text_content()).strip()
                    if address == "https://shop.example/pro":
                        self.assertEqual(address, await button.get_attribute("href"))
                        self.assertEqual(words(name)["_proOpen"] if name else chinese["_proOpen"], text)
                    else:
                        self.assertEqual(RELEASES, await button.get_attribute("href"))
                        self.assertEqual(words(name)["proCta"] if name else "还没开售，查看版本发布", text)
                    await page.context.close()
        self.assert_kept_to_itself()

    async def test_the_board_only_moves_when_the_reader_allows_it(self):
        for motion, expected in (("reduce", "none"), ("no-preference", "trunk")):
            with self.subTest(motion=motion):
                page = await self.window(motion=motion)
                await self.open(page)
                moving = await page.evaluate("() => getComputedStyle(document.querySelector('.lane'), '::before').animationName")
                self.assertEqual(expected, moving)
                await page.context.close()
        self.assert_kept_to_itself()

    async def test_the_first_tab_shows_the_skip_link(self):
        page = await self.window(320, 640)
        await self.open(page)
        await page.keyboard.press("Tab")
        focused = await page.evaluate("""() => { const el = document.activeElement; const r = el.getBoundingClientRect();
          return {skip: el.classList.contains('skip'), top: r.top, right: r.right, outline: getComputedStyle(el).outlineStyle}; }""")
        self.assertTrue(focused["skip"])
        self.assertGreaterEqual(focused["top"], 0)
        self.assertLessEqual(focused["right"], 320)
        self.assertNotEqual("none", focused["outline"])
        self.assert_kept_to_itself()


if __name__ == "__main__":
    unittest.main()
