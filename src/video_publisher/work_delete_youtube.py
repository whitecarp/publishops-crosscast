"""One-shot free Studio deletion. DOM contracts are built, not live-certified."""
import json
import re
from urllib.parse import parse_qs, urlsplit

from . import browser_runtime as rt, work_delete_state as state, youtube_studio as yt
from .browser_backends import work_url
from .core import VpubError, stop_check


OPTIONS = re.compile(r'^(选项|選項|Options)$')
DELETE = re.compile(r'^\s*(Delete forever|永久删除|永久刪除)\s*$')
FINAL = re.compile(r'^(永久删除|永久刪除|删除草稿视频|刪除草稿影片|Delete forever|Delete draft)$')
MENU = 'ytcp-menu-service-item-renderer,tp-yt-paper-item,[role=menuitem]'
SAME = '(node, retained) => node === retained && node.isConnected'
CONTAINS = '(node, child) => node.isConnected && child.isConnected && node.contains(child)'
GONE = re.compile(r'^(?:This video has been removed by the uploader|This video has been deleted'
                  r'|此视频已被上传者(?:删除|移除)|此影片已由上傳者移除)[.!。]?$')
# Only the player's own error, never descriptions, comments or generic unavailable text.
GONE_PANEL = ('ytd-player-error-message-renderer #reason,'
              'ytd-watch-flexy #single-column-container ytd-background-promo-renderer .promo-body-text')
EMPTY = re.compile(r'^(?:No content available|没有可显示的内容|沒有可顯示的內容)$')
LIST_CLEAN = """nodes => {
  const shown = e => !!e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden'
      && !e.closest('[hidden],[aria-hidden="true"]');
  if (nodes.length !== 1) return false;
  if ([...document.querySelectorAll('ytcp-filter-chip,ytcp-chip #delete-icon,[role="progressbar"],[aria-busy="true"],'
      + '[role="alert"],[role="dialog"],[role="alertdialog"]')].some(shown)) return false;
  return ![...document.querySelectorAll('input')].some(e => shown(e)
      && ['text','search'].includes(e.type) && e.value.trim());
}"""
# Why a read could not prove the video absent, row by row, each with what it counts. The paginator names these for any list; this read
# names them itself, so that an unfinished draft is told apart from a row that is not one.
ROW_REASONS = (('draft_rows_unidentified', 'drafts_unidentified'), ('draft_titles_blank', 'draft_titles_blank'),
               ('unresolved_rows', 'unresolved_rows'), ('repeated_ids', 'repeated_ids'), ('blank_titles', 'blank_titles'))
TABLE_ROW_REASONS = {'unresolved_rows', 'repeated_ids', 'blank_titles'}
DRAFT_REASONS = {'draft_rows_unidentified', 'draft_titles_blank'}
COUNTS = ('pages', 'rows', 'resolved', 'published', 'drafts', 'drafts_identified', 'drafts_unidentified')


async def guard(page):
    stop_check('youtube')
    await rt.risk_check(page)
    stop_check('youtube')


async def same_node(locator, retained, label):
    current = await rt.unique_visible(locator, label)
    if retained is None or not await current.evaluate(SAME, retained):
        raise VpubError('wrong_work', 'A bound video control was replaced; no other control is pressed.')


async def retain(locator, label, held):
    handles = await locator.element_handles()
    held.extend(handles)
    shown = [handle for handle in handles if await handle.is_visible()]
    if len(shown) != 1:
        raise VpubError('layout_changed', f'Expected one visible {label}.')
    await same_node(locator, shown[0], label)
    return shown[0]


def validate(actual, target, operation):
    if operation not in {'inspect', 'delete', 'verify'}:
        raise VpubError('unsupported_operation', 'Use inspect, delete or verify.')
    if (target.get('platform') != 'youtube' or actual != target.get('identity')
            or not isinstance(actual, str) or not re.fullmatch(r'UC[A-Za-z0-9_-]{22}', actual)):
        raise VpubError('wrong_account', 'The publishing channel must match exactly.')
    wid = target.get('id')
    if (not isinstance(wid, str) or not re.fullmatch(r'[A-Za-z0-9_-]{11}', wid)
            or target.get('url') != work_url('youtube', actual, wid)):
        raise VpubError('wrong_work', 'Use the exact video ID and URL from the receipt.')


def evidence(target, **fields):
    return {'id': target['id'], 'identity': target['identity'], 'present': False, 'owned': False,
            'page_gone': False, 'list_absent': False, 'list_complete': False, 'fresh': False,
            'platform_writes': 0, 'note': 'Deletion is unconfirmed; only a fresh complete read can confirm it.', **fields}


def unfiltered_query(query):
    """Studio adds this default query after navigation; filters remain forbidden."""
    if not query:
        return True
    try:
        fields = parse_qs(query, keep_blank_values=True, strict_parsing=True, max_num_fields=2)
        if set(fields) != {'filter', 'sort'} or any(len(v) != 1 for v in fields.values()):
            return False
        sort = json.loads(fields['sort'][0], object_pairs_hook=lambda pairs: pairs)
        return (json.loads(fields['filter'][0]) == []
                and isinstance(sort, list) and len(sort) == 2
                and ('columnType', 'date') in sort and ('sortOrder', 'DESCENDING') in sort)
    except (TypeError, ValueError):
        return False


async def owner(page, target, tab):
    address = urlsplit(page.url)
    if (address.scheme != 'https' or address.netloc != 'studio.youtube.com'
            or address.path != f"/channel/{target['identity']}/videos/{tab}"
            or not unfiltered_query(address.query) or address.fragment
            or await rt.identity(page, 'youtube') != target['identity']):
        raise VpubError('wrong_account', 'Studio did not retain the exact publishing channel list.')


async def empty_list(page):
    if await page.locator('ytcp-video-row').count():
        return False
    section = page.locator('ytcp-video-section-content')
    if await section.count() != 1 or not await section.evaluate_all(LIST_CLEAN):
        return False
    panel = section.locator('.no-content')
    if await panel.count() != 1 or not await panel.is_visible():
        return False
    # Studio can show an upload button alongside the empty-list heading.
    heading = panel.locator('.no-content-header')
    count = await heading.count()
    if count == 0:
        # Older layouts put the whole message directly in the panel.
        return await panel.filter(has_text=EMPTY).count() == 1
    return (count == 1 and await heading.is_visible()
            and bool(EMPTY.fullmatch((await heading.inner_text()).strip())))


async def own_list(page, target, *, diagnostics=None):
    """Both supported publication tabs, every page, with no lost or repeated rows. Each row must name exactly one video, as an unfinished
    draft's row may by its thumbnail alone. A row that names none could be the target, so it keeps the list incomplete; a row that names
    the target, a draft's included, is the target still listed."""
    matches, complete = [], True
    for tab in yt.STUDIO_LISTS:
        await guard(page)
        rows = await yt.content_rows(page, target['identity'], tab)
        await owner(page, target, tab)
        page_number = 0
        clean = True
        seen = set()
        count = dict.fromkeys(('published', 'drafts', 'drafts_identified', 'drafts_unidentified',
                               'unresolved_rows', 'repeated_ids', 'blank_titles', 'draft_titles_blank'), 0)

        def parse(raw):
            nonlocal page_number
            found = {}
            for row in map(yt.listed_row, raw):
                if target['id'] in row['ids']:
                    # Only the row's own edit link binds a press; a thumbnail or a draft's badge never does.
                    matches.append((tab, page_number, row['href'] == f"/video/{target['id']}/edit", row['draft']))
                count['drafts' if row['draft'] else 'published'] += 1
                if not row['id']:
                    count['drafts_unidentified' if row['draft'] else 'unresolved_rows'] += 1
                    continue
                count['drafts_identified'] += row['draft']
                count['repeated_ids'] += row['id'] in seen
                count['draft_titles_blank' if row['draft'] else 'blank_titles'] += not row['title']
                seen.add(row['id'])
                found[row['id']] = {'id': row['id'], 'title': row['title']}
            page_number += 1
            return found

        # The shared paginator invokes evaluate_all for each page; check filters,
        # identity and STOP on each snapshot, not just at the beginning of a tab.
        class CheckedRows:
            first = rows.first

            async def count(self):
                return await rows.count()

            async def evaluate_all(self, script):
                nonlocal clean
                await guard(page)
                await owner(page, target, tab)
                clean = clean and await page.locator('body').evaluate_all(LIST_CLEAN)
                clean = clean and all([await row.is_visible() for row in await rows.all()])
                return await rows.evaluate_all(script)

        detail = {}
        _, ended = await yt.studio_table(page, CheckedRows(), yt.LIST_ROWS, parse,
                                        require_last_page=True, empty_first_page=lambda: empty_list(page),
                                        diagnostics=detail)
        await guard(page)
        await owner(page, target, tab)
        complete = complete and ended and clean
        if diagnostics is not None:
            # The paginator's own words for rows are replaced by this read's, which tell a draft from any other row.
            reasons = ([word for word, counted in ROW_REASONS if count[counted]]
                       + [word for word in detail['reasons'] if word not in TABLE_ROW_REASONS] + ([] if clean else ['list_not_clean']))
            diagnostics.append({'tab': tab, 'pages': detail['pages'], 'rows': detail['rows'], 'resolved': detail['resolved'],
                                **{name: count[name] for name in COUNTS[3:]}, 'reasons': reasons})
    if len(matches) > 1:
        raise VpubError('wrong_work', 'The exact video occurs more than once; no delete is allowed.')
    return matches, bool(complete)


def list_note(reads, matches, complete):
    """What the list read found, in fixed words and counts only: never a title, nor another video's ID. It says whether unfinished drafts
    alone kept absence unproven, so they are told apart from a list that was not read to its end or not clean."""
    words = [word for read in reads for word in read['reasons']]
    causes = [name for name, found in (('drafts', any(word in DRAFT_REASONS for word in words)),
                                       ('other', any(word not in DRAFT_REASONS for word in words))) if found]
    listed = ('not_listed' if not matches else 'listed_as_draft' if all(match[3] for match in matches) else 'listed')
    parts = [f"{read['tab']}: " + ', '.join(f'{name}={read[name]}' for name in COUNTS)
             + f", result={','.join(read['reasons']) or 'complete'}" for read in reads]
    return (f"Deletion requires a fresh complete read. list={'complete' if complete else 'incomplete'}, "
            f"cause={'none' if complete else '+'.join(causes) or 'other'}, target={listed}. " + '; '.join(parts))


async def exact_gone(page, target):
    await guard(page)
    await page.goto(target['url'], wait_until='domcontentloaded', timeout=60000)

    def same_address():
        address = urlsplit(page.url)
        return (address.scheme == 'https' and address.netloc == 'www.youtube.com' and address.path == '/watch'
                and parse_qs(address.query, keep_blank_values=True) == {'v': [target['id']]} and not address.fragment)

    for elapsed in range(0, 10001, 500):
        await guard(page)
        if not same_address():
            return False
        panels = page.locator(GONE_PANEL)
        visible = [node for node in await panels.all() if await node.is_visible()]
        if visible:
            gone = len(visible) == 1 and bool(GONE.fullmatch((await visible[0].inner_text()).strip()))
            await guard(page)
            return gone and same_address()
        if elapsed < 10000:
            await page.wait_for_timeout(500)
    return False


async def readback(page, target, writes=0):
    gone = await exact_gone(page, target)
    reads = []
    matches, complete = await own_list(page, target, diagnostics=reads)
    return evidence(target, present=bool(matches), owned=bool(matches), page_gone=gone and not matches,
                    list_absent=not matches and complete, list_complete=complete, fresh=True,
                    platform_writes=writes, note=list_note(reads, matches, complete))


async def bound_row(page, target, position):
    tab, index = position[:2]
    rows = await yt.content_rows(page, target['identity'], tab)
    for _ in range(index):
        await owner(page, target, tab)
        after = await rt.unique_visible(page.locator('#navigate-after'), 'next video page')
        if await after.get_attribute('aria-disabled') != 'false':
            raise VpubError('wrong_work', 'The target page is no longer reachable.')
        await guard(page)
        await after.click(timeout=15000)
        await rows.first.wait_for(state='visible', timeout=15000)
    row = rows.filter(has=page.locator(f'a[href="/video/{target["id"]}/edit"]'))
    await check_row(page, target, tab, row)
    return tab, row


async def check_row(page, target, tab, row, retained=None):
    await owner(page, target, tab)
    if await row.count() != 1 or not await row.is_visible():
        raise VpubError('wrong_work', 'The delete control is not bound to one exact video row.')
    title = await rt.unique_visible(row.locator('a#video-title'), 'exact video title')
    if not target.get('title') or (await title.inner_text()).strip() != target['title'].strip():
        raise VpubError('wrong_work', 'The exact video title changed; inspect the receipt.')
    if retained is not None:
        await same_node(row, retained, 'original video row')


async def execute(page, actual, target, operation, receipt_path):
    validate(actual, target, operation)
    writes, held = 0, []
    try:
        reads = []
        matches, complete = await own_list(page, target, diagnostics=reads)
        if not matches:
            return await readback(page, target)
        if operation != 'verify' and not matches[0][2]:
            # It is still listed, so it was not deleted; but only a row's own edit link binds a press to it.
            raise VpubError('wrong_work', f"Studio lists this exact video {'as an unfinished draft ' if matches[0][3] else ''}without "
                                          "a link to its own edit page, so no delete control can be bound to it. Nothing was pressed.")
        if operation != 'delete':
            return evidence(target, present=True, owned=True, list_complete=complete, fresh=True,
                            note=list_note(reads, matches, complete))
        tab, row = await bound_row(page, target, matches[0])
        original_row = await retain(row, 'exact video row', held)
        if await rt.visible(page.get_by_role('dialog')) or await rt.visible(page.locator(MENU).filter(has_text=DELETE)):
            raise VpubError('layout_changed', 'An existing menu or dialog has no bound deletion origin.')
        await row.hover()
        options = row.get_by_role('button', name=OPTIONS)
        options_control = await retain(options, 'exact video options', held)
        await guard(page)
        await check_row(page, target, tab, row, original_row)
        await same_node(options, options_control, 'exact video options')
        if not await original_row.evaluate(CONTAINS, options_control):
            raise VpubError('wrong_work', 'Options left the original video row.')
        if await rt.visible(page.get_by_role('dialog')) or await rt.visible(page.locator(MENU).filter(has_text=DELETE)):
            raise VpubError('layout_changed', 'An unbound menu or dialog appeared before Options.')
        stop_check('youtube')
        await options_control.click(timeout=10000)
        control = page.locator(MENU).filter(has_text=DELETE)
        delete_control = await retain(control, 'video delete menu', held)
        # Studio renders its ordinary menu inside a dialog. Retain only the
        # wrappers containing this exact Delete node; never accept a separate
        # confirmation merely because it is also labelled as a dialog.
        menu_dialogs = page.get_by_role('dialog').or_(page.get_by_role('alertdialog'))
        handles = await menu_dialogs.element_handles()
        held.extend(handles)
        wrappers = [node for node in handles if await node.is_visible()]
        if not all([await node.evaluate(CONTAINS, delete_control) for node in wrappers]):
            raise VpubError('layout_changed', 'An unrelated dialog is open beside the video menu.')

        async def menu_bound():
            await check_row(page, target, tab, row, original_row)
            await same_node(control, delete_control, 'original video delete menu')
            current = [node for node in await menu_dialogs.all() if await node.is_visible()]
            if len(current) != len(wrappers):
                raise VpubError('layout_changed', 'The video menu dialog changed before Delete.')
            for node in current:
                if (not any([await node.evaluate(SAME, old) for old in wrappers])
                        or not await node.evaluate(CONTAINS, delete_control)):
                    raise VpubError('layout_changed', 'An unbound confirmation appeared before Delete.')

        await menu_bound()
        state.begin_press(receipt_path, target)
        await guard(page)
        await menu_bound()
        stop_check('youtube')
        writes = 1  # An attempted destructive flow, not an acknowledgement of a server write.
        await delete_control.click(timeout=10000)
        dialog = page.get_by_role('dialog')
        original_dialog = await retain(dialog, 'video delete confirmation', held)

        async def dialog_bound(query, handle, label):
            await check_row(page, target, tab, row, original_row)
            await same_node(dialog, original_dialog, 'original video confirmation')
            await same_node(query, handle, label)
            if (not await original_dialog.evaluate(CONTAINS, handle)
                    or not await rt.visible(dialog.get_by_text(target['title'], exact=True))):
                raise VpubError('wrong_work', 'The confirmation no longer contains the bound video control and title.')

        box = dialog.get_by_role('checkbox')
        box_control = await retain(box, 'delete acknowledgement', held)
        if await box_control.get_attribute('aria-checked') != 'true':
            checkbox = dialog.locator('ytcp-checkbox-lit#confirm-checkbox')
            checkbox_control = await retain(checkbox, 'delete checkbox', held)
            await guard(page)
            await dialog_bound(box, box_control, 'delete acknowledgement')
            await dialog_bound(checkbox, checkbox_control, 'delete checkbox')
            stop_check('youtube')
            await checkbox_control.click(timeout=10000)
        final = dialog.get_by_role('button', name=FINAL)
        final_control = await retain(final, 'final video delete', held)
        # Pin before any later read: a locator must never adopt a replacement dialog.
        await guard(page)
        await dialog_bound(box, box_control, 'delete acknowledgement')
        if await box_control.get_attribute('aria-checked') != 'true':
            raise VpubError('layout_changed', 'The delete acknowledgement did not remain checked.')
        await dialog_bound(final, final_control, 'final video delete')
        stop_check('youtube')
        await yt.act_and_settle(page, lambda: final_control.click(timeout=15000))
        return await readback(page, target, writes)
    except Exception as exc:
        if type(exc).__name__ != 'TimeoutError':
            raise
        # Never retry a timed-out press or serialize browser error text/page contents.
        return evidence(target, platform_writes=writes, note='A browser read or press timed out; verify only. No click was retried.')
    finally:
        for handle in held:
            await handle.dispose()
