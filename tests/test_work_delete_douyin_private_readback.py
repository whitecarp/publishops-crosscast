"""A private card's own editor can identify it during an existing deletion read-back."""
import os
from pathlib import Path
import tempfile
import time
from unittest.mock import AsyncMock, patch
from urllib.parse import urlsplit

from shared_chrome import ChromeCase, async_playwright
from test_work_delete_douyin import Detail, FakeDouyin, HomeContext, OTHER, OWNER, WORK
from test_work_delete_douyin_readback import NOTE
from test_work_delete_youtube import Locator, Node, OfflineCase, walk
from video_publisher import browser_runtime as rt, work_delete_douyin as route, work_delete_state as state
from video_publisher.core import VpubError


SECOND = '7700000000000000002'


class Tabs(HomeContext):
    """The browser's tabs: the list's own, and each tab it opened that is still open."""
    @property
    def pages(self):
        return [self.page] + [tab for tab in self.page.opened if not tab.closed]


class PrivateEditorPage(FakeDouyin):
    def __init__(self, target):
        super().__init__(target)
        self.private = {OTHER}
        self.cards = [(OTHER, 'Same title')]
        self.deleted = True
        self.editor_url = None  # Each card's own editor, unless a test gives every card this one.
        self.editor_links = []
        self.link = False
        self.in_place = False  # True, or the cards whose editor opens in the list's own tab.
        self.wrong_trigger = False
        self.popups = 0

    @property
    def context(self):
        return Tabs(self)

    def expect_popup(self, **kwargs):
        self.popups += 1  # Each one would be a wait of up to POPUP_MS for a tab.
        return super().expect_popup(**kwargs)

    def render(self):
        super().render()
        shown = [wid for wid, _ in self.cards if not (self.deleted and wid == self.target['id'] and not self.keep_target)]
        for card, wid in zip([n for n in self.nodes if n.kind == 'dycard'], shown):
            card.attrs['wid'] = wid
            if wid in self.private:
                card.children.append(Node('edit-label', '编辑作品'))

    def select(self, selector, nodes):
        kinds = {route.PRIVATE_EDIT_MENU: 'edit-menu', '.semi-dropdown-showing': 'showing',
                 '[class*="edit-btn-"].semi-dropdown-showing': 'showing', 'a[href]': 'link'}
        if selector in kinds:
            return [n for n in nodes if n.kind == kinds[selector]]
        return super().select(selector, nodes)

    def address(self, wid):
        return self.editor_url or route.bb.douyin_editor_address(wid)

    def open_menus(self):
        return [n for n in walk(self.nodes) if n.kind in {'edit-menu', 'showing'}]

    def hover(self, locator):
        hovered = locator.one()
        if hovered.kind == 'dytitle':
            # The pointer leaves the menu and its trigger, which closes it, as on the real list.
            self.nodes = [n for n in self.nodes if n.kind not in {'edit-menu', 'showing'}]
            for n in self.nodes:
                n.children = [child for child in n.children if child.kind != 'showing']
        if hovered.kind != 'edit-label':
            return
        card = next(n for n in self.nodes if hovered in n.children)
        wid = card.attrs['wid']
        (self.nodes if self.wrong_trigger else card.children).append(Node('showing'))
        links = []
        if self.link:
            href = self.editor_links.pop(0) if self.editor_links else self.address(wid)
            links.append(Node('link', attrs={'href': href}))
        # Pressing the item opens the editor and leaves the menu open, as a field fixture's hover menu did.
        self.nodes.append(Node('edit-menu', '编辑作品', children=links, action=lambda: self.open_editor(wid)))

    def open_editor(self, wid):
        self.events.append('open-editor')
        if self.in_place is True or wid in (self.in_place or ()):
            self.url = self.address(wid)
            for node in walk(self.nodes):
                node.connected = False
            self.nodes = []
            return
        detail = Detail(self, wid)
        detail.url = self.address(wid)
        self.opened.append(detail)


class PrivateEditorReadbackTests(OfflineCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.seed('douyin', WORK, OWNER)
        self.page = PrivateEditorPage(self.target)

        async def hover(locator, **kwargs):
            locator.page.hover(locator)

        hover_patch = patch.object(Locator, 'hover', hover)
        hover_patch.start()
        self.addCleanup(hover_patch.stop)
        self.title_box = AsyncMock()
        self.title_box.input_value.return_value = 'Same title'
        caption = AsyncMock()
        caption.inner_text.return_value = ''
        boxes = patch.object(route.bb, 'douyin_editor_boxes', return_value=(self.title_box, caption))
        boxes.start()
        self.addCleanup(boxes.stop)

    async def verify(self):
        result = await route.execute(self.page, OWNER, self.target, 'verify', self.path)
        self.assertEqual(0, result['platform_writes'])
        self.assertTrue(NOTE.fullmatch(result['note']), result['note'])
        self.assert_unpressed()
        return result

    async def test_child_editor_or_its_link_proves_distinct_private_id(self):
        for link in (False, True):
            with self.subTest(link=link):
                self.page = PrivateEditorPage(self.target)
                self.page.link = link
                result = await self.verify()
                self.assertTrue(state.verified(result, self.target), result)
                self.assertIn('private_unresolved=0', result['note'])
                self.assertEqual(0 if link else 1, self.page.events.count('open-editor'))
                self.assertTrue(all(tab.closed for tab in self.page.opened))
                self.assertEqual([], self.page.open_menus())
                self.assertEqual(0, self.page.popups)

    async def test_private_target_cannot_be_reported_absent(self):
        self.page.cards = [(WORK, 'Same title')]
        self.page.private = {WORK}
        self.page.keep_target = True
        result = await self.verify()
        self.assertTrue(result['present'] and result['owned'])
        self.assertFalse(result['page_gone'] or result['list_absent'])

    async def test_foreign_editor_ambiguous_query_and_unbound_menu_stay_pending(self):
        editor = route.bb.douyin_editor_address(OTHER)
        for field, value in [('foreign_popup', True), ('wrong_trigger', True),
                             ('editor_url', editor + '&mid=' + WORK),
                             ('editor_url', editor + '&unrecognized=x'),
                             ('editor_url', editor.replace('creator.douyin.com', 'other.invalid'))]:
            with self.subTest(field=field, value=value):
                self.page = PrivateEditorPage(self.target)
                setattr(self.page, field, value)
                result = await self.verify()
                self.assertFalse(result['list_complete'] or result['list_absent'])
                self.assertIn('private_unresolved=1', result['note'])
                if not self.page.foreign_popup:  # A tab the list didn't open is not this read's to close.
                    self.assertTrue(all(tab.closed for tab in self.page.opened))

    async def test_in_place_editor_cannot_confirm_an_inventory_it_replaced(self):
        self.page.in_place = True
        result = await self.verify()
        self.assertFalse(result['list_complete'])
        self.assertIn('editor_replaced_list', result['note'])
        self.assertEqual(route.bb.MANAGE, self.page.url)  # The tab went back to the list, not left on the editor.

    async def test_same_tab_editor_stays_pending_at_once_and_keeps_a_target_it_saw(self):
        # The target is read first, as a public card or as a private one through its own editor tab, and the next card's
        # editor then opens in the list's own tab.
        for private_target in (False, True):
            with self.subTest(private_target=private_target):
                self.page = PrivateEditorPage(self.target)
                self.page.cards = [(WORK, 'Same title'), (OTHER, 'Same title')]
                self.page.keep_target = True
                self.page.private = {WORK, OTHER} if private_target else {OTHER}
                self.page.in_place = {OTHER}
                waits = []

                async def wait(ms):
                    waits.append(ms)

                self.page.wait_for_timeout = wait
                result = await self.verify()
                self.assertTrue(result['present'] and result['owned'])
                self.assertFalse(result['page_gone'] or result['list_absent'] or result['list_complete'])
                self.assertFalse(state.verified(result, self.target))
                self.assertIn('list=editor_replaced_list;', result['note'])
                self.assertIn('rows=2; resolved=1; private_unresolved=1.', result['note'])
                # No wait for a tab that never comes: the editor taking the list's tab ends the read at once.
                self.assertEqual(0 if private_target else 1, self.page.popups)
                self.assertEqual([], waits)
                self.assertEqual(route.bb.MANAGE, self.page.url)

    async def test_same_tab_editor_before_the_target_never_reports_it_absent(self):
        self.page.cards = [(OTHER, 'Same title'), (WORK, 'Approved')]
        self.page.in_place = True
        result = await self.verify()
        self.assertFalse(result['present'])
        self.assertFalse(result['list_absent'] or result['list_complete'])
        self.assertFalse(state.verified(result, self.target))
        self.assertIn('rows=1; resolved=0; private_unresolved=1.', result['note'])

    async def test_editor_content_that_disagrees_with_bound_card_is_unresolved(self):
        self.title_box.input_value.return_value = 'Different work'
        result = await self.verify()
        self.assertFalse(result['list_absent'] or result['list_complete'])

    async def test_an_editor_laid_out_otherwise_leaves_the_card_unresolved(self):
        route.bb.douyin_editor_boxes.side_effect = VpubError('layout_changed', 'Synthetic editor layout')
        result = await self.verify()
        self.assertFalse(result['list_absent'] or result['list_complete'])
        self.assertIn('list=unresolved_id;', result['note'])
        self.assertTrue(all(tab.closed for tab in self.page.opened))

    async def test_two_same_title_private_cards_need_two_distinct_bound_ids(self):
        self.page.cards = [(OTHER, 'Same title'), (SECOND, 'Same title')]
        self.page.private = {OTHER, SECOND}
        self.page.link = True
        for last, complete in ((SECOND, True), (OTHER, False)):
            with self.subTest(last=last):
                self.page.editor_links = [route.bb.douyin_editor_address(wid) for wid in (OTHER, last)]
                self.assertEqual(complete, (await self.verify())['list_complete'])
                self.assertEqual([], self.page.editor_links)

    async def test_two_private_cards_through_their_own_editor_tabs_both_resolve(self):
        # From a review: the first card's menu stayed open after its editor tab, so the second card's menu had no provable owner.
        self.page.cards = [(OTHER, 'Same title'), (SECOND, 'Same title')]
        self.page.private = {OTHER, SECOND}
        result = await self.verify()
        self.assertTrue(state.verified(result, self.target), result)
        self.assertIn('rows=2; resolved=2; private_unresolved=0.', result['note'])
        self.assertEqual(2, self.page.events.count('open-editor'))
        self.assertEqual([OTHER, SECOND], [route.private_editor_work(tab.url) for tab in self.page.opened])
        self.assertTrue(all(tab.closed for tab in self.page.opened))
        self.assertEqual([], self.page.open_menus())

    async def test_challenge_on_private_editor_stops_without_delete(self):
        self.page.popup_risk = True
        with self.assertRaises(VpubError) as failure:
            await self.verify()
        self.assertEqual('human_verification_required', failure.exception.code)
        self.assert_unpressed()

    async def test_write_path_never_opens_a_private_editor(self):
        self.page.cards = [(WORK, 'Approved')]
        self.page.private = {WORK}
        self.page.deleted = False
        for op in ('inspect', 'delete'):
            result = await route.execute(self.page, OWNER, self.target, op, self.path)
            self.assertFalse(result['owned'])
            self.assertEqual(0, result['platform_writes'])
        self.assertNotIn('open-editor', self.page.events)
        self.assert_unpressed()

    async def test_a_read_back_that_finds_a_private_target_cannot_authorize_deleting_it(self):
        self.page.cards = [(WORK, 'Approved')]
        self.page.private = {WORK}
        self.page.deleted = False
        self.title_box.input_value.return_value = 'Approved'
        found = await self.verify()
        self.assertTrue(found['present'] and found['owned'])
        self.assertEqual(1, self.page.events.count('open-editor'))
        self.page.events.clear()
        result = await route.execute(self.page, OWNER, self.target, 'delete', self.path)
        self.assertFalse(result['owned'] or result['present'])
        self.assertNotIn('open-editor', self.page.events)
        self.assert_unpressed()

    async def test_the_read_after_one_press_identifies_private_cards(self):
        self.page.cards = [(WORK, 'Approved'), (OTHER, 'Same title')]
        self.page.deleted = False
        result = await route.execute(self.page, OWNER, self.target, 'delete', self.path)
        self.assertTrue(state.verified(result, self.target), result)
        self.assertEqual(1, result['platform_writes'])
        self.assertEqual((1, 1), (self.page.menu_count, self.page.final_count))
        self.assertEqual([WORK], self.page.deleted_ids)
        events = self.page.events
        self.assertEqual(1, events.count('open-editor'))
        self.assertLess(events.index('final'), events.index('open-editor'))  # Only the read after the press opens an editor.
        self.assertEqual(['mark'], [event for event in events if event == 'mark'])


class PrivateEditorChromeTests(ChromeCase):
    """In a real browser against small copies of the pages: a private card's menu item holds a link, opens a new tab, or opens
    the editor in the list's own tab. Every request is answered here; nothing reaches a real site."""
    TITLES = {OTHER: ('Secret one', 'First line'), SECOND: ('Secret two', 'Second line')}

    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        env = patch.dict(os.environ, {'VPUB_HOME': str(self.root / 'vpub'), 'BILI_CLI_HOME': str(self.root / 'bili')})
        env.start()
        self.addCleanup(env.stop)
        # The copy of the list shows no account number; which account it is isn't what these tests are about.
        identity = patch.object(rt, 'identity', AsyncMock(return_value=OWNER))
        identity.start()
        self.addCleanup(identity.stop)
        self.target = {'key': 'a' * 64, 'platform': 'douyin', 'id': WORK, 'identity': OWNER, 'account': 'default',
                       'title': 'Approved', 'url': route.bb.work_url('douyin', OWNER, WORK),
                       'generation': 'generation-1', 'attempt': 'attempt-1'}
        self.opens, self.public = 'tab', ''
        self.editors, self.pressed = [], []
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(channel='chrome', headless=True)
        self.context = await self.browser.new_context()
        self.page = await self.context.new_page()
        await self.context.route('**/*', self.answer)

    async def asyncTearDown(self):
        await self.browser.close()
        await self.pw.stop()

    def card(self, wid):
        title, caption = self.TITLES[wid]
        return (f'<div class="video-card-content-1"><div class="info-title-text-1" onmouseenter="closeMenus()" '
                f'onclick="fetch(\'/pressed\')">{title} {caption}</div><span>私密</span><div class="edit-btn-1">'
                f'<span onmouseenter="openMenu(this, \'{wid}\')">编辑作品</span></div></div>')

    def works_list(self):
        return (f"""<div role="tablist"><div role="tab" aria-selected="true">全部</div></div>{self.public}"""
                + self.card(OTHER) + self.card(SECOND) + """<div>没有更多作品</div>
<ul class="semi-dropdown-menu edit-menu-1" id="menu" hidden><li class="drop-item-1 semi-dropdown-item" id="item">编辑作品</li></ul>
<script>
const editor = wid => '/creator-micro/content/post/video?mid=' + wid + '&enter_from=edit_item';
function closeMenus() {
  document.querySelectorAll('.semi-dropdown-showing').forEach(node => node.classList.remove('semi-dropdown-showing'));
  document.getElementById('menu').hidden = true;
}
function openMenu(label, wid) {
  const item = document.getElementById('item');
  label.parentElement.classList.add('semi-dropdown-showing');
  if (OPENS === 'link') item.innerHTML = '<a href="' + editor(wid) + '">编辑作品</a>';
  else item.onclick = () => OPENS === 'tab' ? window.open(editor(wid)) : (location.href = editor(wid));
  document.getElementById('menu').hidden = false;
}
const OPENS = '""" + self.opens + "';\n</script>")

    async def answer(self, request_route):
        address = urlsplit(request_route.request.url)
        body = ''
        if address.netloc == 'www.douyin.com' and address.path == '/video/' + WORK:
            body = '<div role="alert">该作品已被删除</div>'
        elif address.path == urlsplit(route.bb.MANAGE).path:
            body = self.works_list()
        elif address.path == '/creator-micro/content/post/video':
            self.editors.append(address.query)
            wid = route.private_editor_work(request_route.request.url)
            title, caption = self.TITLES.get(wid, ('', ''))
            body = f'<input placeholder="填写作品标题，为作品获得更多流量" value="{title}"><div contenteditable="true">{caption}</div>'
        elif address.path == '/pressed':
            self.pressed.append(1)
        await request_route.fulfill(status=200, content_type='text/html; charset=utf-8', body='<!doctype html><body>' + body)

    async def verify(self):
        started = time.monotonic()
        with patch.object(self.page, 'expect_popup', wraps=self.page.expect_popup) as popups:
            result = await route.execute(self.page, OWNER, self.target, 'verify', str(self.root / 'receipt.json'))
        self.seconds, self.popups = time.monotonic() - started, popups.call_count
        self.assertEqual(0, result['platform_writes'])
        self.assertTrue(NOTE.fullmatch(result['note']), result['note'])
        self.assertEqual([], self.pressed)  # A private title opens nothing, and none was pressed.
        self.assertEqual(route.bb.MANAGE, self.page.url)  # The list's tab ends on the list.
        self.assertEqual([self.page], self.context.pages)  # Every tab the read opened is closed.
        return result

    async def test_a_link_in_the_menu_names_each_private_card_without_opening_it(self):
        self.opens = 'link'
        result = await self.verify()
        self.assertTrue(state.verified(result, self.target), result)
        self.assertIn('rows=2; resolved=2; private_unresolved=0.', result['note'])
        self.assertEqual([], self.editors)

    async def test_each_private_card_is_read_in_the_editor_tab_its_own_menu_opens(self):
        result = await self.verify()
        self.assertTrue(state.verified(result, self.target), result)
        self.assertIn('rows=2; resolved=2; private_unresolved=0.', result['note'])
        self.assertEqual([f'mid={wid}&enter_from=edit_item' for wid in (OTHER, SECOND)], self.editors)
        self.assertEqual(0, self.popups)

    async def test_an_editor_in_the_lists_own_tab_stays_pending_without_waiting_for_a_tab(self):
        self.opens = 'place'
        result = await self.verify()
        self.assertFalse(state.verified(result, self.target))
        self.assertFalse(result['present'] or result['list_absent'] or result['list_complete'])
        self.assertIn('list=editor_replaced_list;', result['note'])
        self.assertIn('rows=2; resolved=0; private_unresolved=1.', result['note'])
        self.assertEqual(1, len(self.editors))
        self.assertEqual(0, self.popups)
        self.assertLess(self.seconds, route.bb.POPUP_MS / 1000)

    async def test_a_target_seen_before_the_editor_took_the_tab_stays_present(self):
        self.opens = 'place'
        self.public = (f'<div class="video-card-content-1"><div class="info-title-text-1" '
                       f'onclick="window.open(\'{route.DETAIL}{WORK}\')">Approved</div></div>')
        result = await self.verify()
        self.assertTrue(result['present'] and result['owned'])
        self.assertFalse(result['page_gone'] or result['list_absent'] or result['list_complete'])
        self.assertIn('rows=3; resolved=1; private_unresolved=1.', result['note'])
        self.assertEqual(1, self.popups)  # The public card's own detail tab, which the target is read from.
