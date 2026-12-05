"""Defect 6: a YouTube deletion's read-back on a channel that also has unfinished drafts. Synthetic Studio pages only; nothing is
contacted. A draft's row is counted by whatever ID it shows, an unidentifiable one still keeps absence unproven and is named as a draft,
and a draft that carries the deleted video's ID is that video still listed."""
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
from urllib.parse import urlsplit

from shared_chrome import ChromeCase, async_playwright
import test_work_delete
from test_youtube_playlists import DRAFT as FIELD_DRAFT
import test_work_delete_youtube as deletion
from test_work_delete_youtube import CHANNEL, OTHER, VIDEO, draft
from video_publisher import audit_export, work_delete as wd, work_delete_state as state, work_delete_youtube as route
from video_publisher import youtube_studio as yt
from video_publisher.core import VpubError, atomic_json

TITLE = 'Private draft words'
NOTE_LIST = re.compile(r'(upload|short): pages=(\d+), rows=(\d+), resolved=(\d+), published=(\d+), drafts=(\d+), '
                       r'drafts_identified=(\d+), drafts_unidentified=(\d+), result=([a-z_,]+)')


def counts(note):
    """Each list's counts and reason words, as the note gives them."""
    found = {}
    for tab, *numbers, result in NOTE_LIST.findall(note):
        found[tab] = dict(zip(('pages', 'rows', 'resolved', 'published', 'drafts', 'drafts_identified', 'drafts_unidentified'),
                              map(int, numbers)), result=result.split(','))
    return found


class DraftRowTests(deletion.OfflineCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.seed('youtube', VIDEO, CHANNEL)
        self.page = deletion.FakeYouTube(self.target)
        self.page.deleted = True

    async def read(self):
        result = await route.readback(self.page, self.target)
        self.assertTrue(result['fresh'])
        self.assertEqual(0, result['platform_writes'])
        self.assert_unpressed()
        # Only fixed words and counts: never a title, nor another video's ID.
        for private in (TITLE, OTHER, 'draftAAAAAA', 'draftBBBBBB', 'Published words'):
            self.assertNotIn(private, result['note'])
        return result, counts(result['note'])

    async def test_drafts_identified_by_thumbnail_edit_link_or_data_attribute_do_not_block_absence(self):
        for via in (('thumbnail',), ('edit',), ('mark',), ('thumbnail', 'edit', 'mark')):
            with self.subTest(via=via):
                self.page.pages['upload'] = [[(OTHER, 'Published words'), draft('draftAAAAAA', TITLE, via=via)]]
                result, lists = await self.read()
                self.assertTrue(state.verified(result, self.target), result)
                self.assertEqual({'pages': 1, 'rows': 2, 'resolved': 2, 'published': 1, 'drafts': 1, 'drafts_identified': 1,
                                  'drafts_unidentified': 0, 'result': ['complete']}, lists['upload'])
                self.assertIn('list=complete, cause=none, target=not_listed.', result['note'])

    async def test_an_unidentifiable_draft_still_blocks_and_is_named_with_counts(self):
        self.page.pages['upload'] = [[(OTHER, 'Published words'), draft(None, TITLE, via=())]]
        result, lists = await self.read()
        self.assertTrue(result['page_gone'])
        self.assertFalse(result['list_complete'] or result['list_absent'] or result['present'])
        self.assertFalse(state.verified(result, self.target))
        self.assertEqual({'pages': 1, 'rows': 2, 'resolved': 1, 'published': 1, 'drafts': 1, 'drafts_identified': 0,
                          'drafts_unidentified': 1, 'result': ['draft_rows_unidentified']}, lists['upload'])
        self.assertIn('list=incomplete, cause=drafts, target=not_listed.', result['note'])
        self.assertNotIn('unresolved_rows', result['note'])

    async def test_a_draft_whose_places_name_two_videos_could_be_either(self):
        self.page.pages['upload'] = [[draft('draftAAAAAA', TITLE, via=('thumbnail', 'other'))]]
        result, lists = await self.read()
        self.assertFalse(state.verified(result, self.target))
        self.assertEqual((1, 0, ['draft_rows_unidentified']),
                         (lists['upload']['drafts_unidentified'], lists['upload']['resolved'], lists['upload']['result']))

    async def test_a_row_with_no_id_and_no_draft_words_is_not_called_a_draft(self):
        self.page.pages['upload'] = [[(None, TITLE)]]
        result, lists = await self.read()
        self.assertFalse(state.verified(result, self.target))
        self.assertEqual((1, 0, ['unresolved_rows']), (lists['upload']['published'], lists['upload']['drafts'], lists['upload']['result']))
        self.assertIn('cause=other', result['note'])

    async def test_a_draft_with_the_targets_id_is_presence_never_absence(self):
        self.page.keep_target = True
        for via in (('thumbnail',), ('mark',), ('thumbnail', 'other')):
            with self.subTest(via=via):
                self.page.pages['upload'] = [[(OTHER, 'Published words'), draft(VIDEO, TITLE, via=via)]]
                result, lists = await self.read()
                self.assertTrue(result['present'])
                self.assertFalse(result['list_absent'] or result['page_gone'])
                self.assertFalse(state.verified(result, self.target))
                self.assertIn('target=listed_as_draft.', result['note'])
                self.assertEqual(1, lists['upload']['drafts'])
        # Present, so never deleted; but a row with no edit link of its own has nothing to bind a press to.
        for words, says in (('en', 'as an unfinished draft without'), (None, 'video without')):
            self.page.pages['upload'] = [[draft(VIDEO, TITLE, words=words)]]
            for operation in ('inspect', 'delete'):
                with self.subTest(operation=operation, words=words), self.assertRaises(VpubError) as caught:
                    await route.execute(self.page, CHANNEL, self.target, operation, self.path)
                self.assertEqual('wrong_work', caught.exception.code)
                self.assertIn(says, str(caught.exception))
        self.page.pages['upload'] = [[draft(VIDEO, TITLE)]]
        answer = await route.execute(self.page, CHANNEL, self.target, 'verify', self.path)
        self.assertTrue(answer['present'])
        self.assertFalse(state.verified(answer, self.target))
        self.assertIn('target=listed_as_draft.', answer['note'])
        self.assertNotIn('options', self.page.events)
        self.assert_unpressed()

    async def test_the_target_beside_its_own_draft_row_is_never_one_bound_row(self):
        self.page.keep_target = True
        self.page.pages['upload'] = [[(VIDEO, 'Approved'), draft(VIDEO, TITLE)]]
        with self.assertRaises(VpubError) as caught:
            await route.execute(self.page, CHANNEL, self.target, 'delete', self.path)
        self.assertEqual('wrong_work', caught.exception.code)
        self.assert_unpressed()

    async def test_drafts_on_a_second_page(self):
        first = [(OTHER, 'Published words'), ('published02', 'Published words')]
        self.page.pages['upload'] = [first, [draft('draftAAAAAA', TITLE), draft('draftBBBBBB', TITLE, via=('edit',))]]
        result, lists = await self.read()
        self.assertTrue(state.verified(result, self.target), result)
        self.assertEqual({'pages': 2, 'rows': 4, 'resolved': 4, 'published': 2, 'drafts': 2, 'drafts_identified': 2,
                          'drafts_unidentified': 0, 'result': ['complete']}, lists['upload'])
        self.assertEqual({'pages': 1, 'rows': 0, 'resolved': 0, 'published': 0, 'drafts': 0, 'drafts_identified': 0,
                          'drafts_unidentified': 0, 'result': ['complete']}, lists['short'])

        self.page.pages['upload'] = [first, [draft('draftAAAAAA', TITLE), draft(None, TITLE, via=())]]
        result, lists = await self.read()
        self.assertFalse(state.verified(result, self.target))
        self.assertEqual((2, 4, 1, 1, ['draft_rows_unidentified']),
                         tuple(lists['upload'][k] for k in ('pages', 'rows', 'drafts_identified', 'drafts_unidentified', 'result')))
        self.assertIn('cause=drafts', result['note'])

        # The target on page two as a draft is still the target listed.
        self.page.keep_target = True
        self.page.pages['upload'] = [first, [draft(VIDEO, TITLE)]]
        result, _ = await self.read()
        self.assertTrue(result['present'])
        self.assertFalse(state.verified(result, self.target))

    async def test_draft_words_in_english_and_chinese_studios(self):
        for words in ('en', 'zh-Hans', 'zh-Hant'):
            with self.subTest(words=words):
                self.page.pages = {'upload': [[(OTHER, 'Published words')]], 'short': [[draft(None, TITLE, via=(), words=words)]]}
                result, lists = await self.read()
                self.assertFalse(state.verified(result, self.target))
                self.assertEqual((1, 1, ['draft_rows_unidentified']),
                                 (lists['short']['drafts'], lists['short']['drafts_unidentified'], lists['short']['result']))
                self.assertEqual(['complete'], lists['upload']['result'])
                self.page.pages['short'] = [[draft('draftAAAAAA', TITLE, words=words)]]
                result, lists = await self.read()
                self.assertTrue(state.verified(result, self.target), result)
                self.assertEqual(1, lists['short']['drafts_identified'])

    async def test_other_interference_is_named_apart_from_drafts(self):
        self.page.pages['upload'] = [[draft('draftAAAAAA', TITLE)]]
        self.page.pager = False
        result, lists = await self.read()
        self.assertEqual(['pagination_control_missing'], lists['upload']['result'])
        self.assertIn('cause=other,', result['note'])
        self.page.pages['upload'] = [[draft(None, TITLE, via=())]]
        result, lists = await self.read()
        self.assertEqual(['draft_rows_unidentified', 'pagination_control_missing'], lists['upload']['result'])
        self.assertIn('cause=drafts+other,', result['note'])
        self.page.pager, self.page.clean = True, False
        result, lists = await self.read()
        self.assertEqual(['draft_rows_unidentified', 'list_not_clean'], lists['upload']['result'])
        self.page.clean = True
        self.page.pages['upload'] = [[draft('draftAAAAAA', TITLE)], [draft('draftAAAAAA', TITLE)]]
        result, lists = await self.read()
        self.assertEqual(['repeated_ids'], lists['upload']['result'])
        self.assertIn('cause=other,', result['note'])
        self.page.pages['upload'] = [[draft('draftAAAAAA', '')]]
        result, lists = await self.read()
        self.assertEqual(['draft_titles_blank'], lists['upload']['result'])
        self.assertIn('cause=drafts,', result['note'])
        self.page.pages['upload'] = [[draft(f'draft{i:06d}', TITLE)] for i in range(21)]
        result, lists = await self.read()
        self.assertEqual((20, ['page_limit']), (lists['upload']['pages'], lists['upload']['result']))

    async def test_the_note_reaches_the_receipt_and_the_command_answer(self):
        self.page.pages['upload'] = [[(OTHER, 'Published words'), draft(None, TITLE, via=())]]
        result, _ = await self.read()
        saved = state.save_result(self.path, self.target, result)
        self.assertEqual('DELETE_PENDING', saved['state'])
        self.assertIn('draft_rows_unidentified', self.path.read_text(encoding='utf-8'))
        self.assertEqual(result['note'], wd.public_result(saved)['evidence']['note'])
        self.assertNotIn(TITLE, self.path.read_text(encoding='utf-8'))


class ListedRowTests(unittest.TestCase):
    """The row reading itself, on what LIST_ROWS gives back."""

    def row(self, **fields):
        return yt.listed_row({'href': '', 'title': 'Words', 'links': [], 'pictures': [], 'marks': [], 'signs': [], **fields})

    def test_every_place_a_row_names_its_video(self):
        for fields in ({'href': f'/video/{VIDEO}/edit'}, {'links': [f'https://studio.youtube.com/video/{VIDEO}/edit?o=U']},
                       {'links': [f'https://studio.youtube.com/video/{VIDEO}/analytics/tab-overview']},
                       {'links': [f'https://youtu.be/{VIDEO}']}, {'links': [f'https://www.youtube.com/watch?v={VIDEO}']},
                       {'links': [f'https://www.youtube.com/shorts/{VIDEO}']},
                       {'pictures': [f'https://i.ytimg.com/vi/{VIDEO}/mqdefault.jpg']},
                       {'pictures': [f'https://i9.ytimg.com/vi_webp/{VIDEO}/mqdefault.webp?sqp=a&rs=b']}, {'marks': [VIDEO]}):
            with self.subTest(fields=fields):
                self.assertEqual(VIDEO, self.row(**fields)['id'])

    def test_places_that_name_no_video_or_another_site(self):
        for fields in ({'links': ['https://studio.youtube.com/channel/UCaaaaaaaaaaaaaaaaaaaaaa/videos']},
                       {'links': [f'https://studio.youtube.com.example/video/{VIDEO}/edit']},
                       {'links': [f'https://example.com/watch?v={VIDEO}']}, {'links': [f'https://www.youtube.com/watch?v={VIDEO}&v={OTHER}']},
                       {'pictures': ['https://i.ytimg.com/img/no_thumbnail.jpg']},
                       {'pictures': [f'https://example.com/vi/{VIDEO}/mqdefault.jpg']}, {'marks': ['too-short']},
                       {'links': ['https://[broken']}, {'title': VIDEO}):
            with self.subTest(fields=fields):
                self.assertIsNone(self.row(**fields)['id'])

    def test_disagreeing_places_name_no_one_video(self):
        row = self.row(href=f'/video/{VIDEO}/edit', pictures=[f'https://i.ytimg.com/vi/{OTHER}/mqdefault.jpg'])
        self.assertEqual(({VIDEO, OTHER}, None), (row['ids'], row['id']))

    def test_studio_draft_words_only_as_whole_words(self):
        for signs in (['Draft'], ['DRAFT'], ['EDIT DRAFT'], [' Edit\n draft '], ['草稿'], ['编辑草稿'], ['編輯草稿'], ['继续编辑'], ['繼續編輯']):
            with self.subTest(signs=signs):
                self.assertTrue(self.row(signs=signs)['draft'])
        for signs in (['Drafts'], ['Draft saved'], ['Public'], ['公开'], ['草稿箱'], []):
            with self.subTest(signs=signs):
                self.assertFalse(self.row(signs=signs)['draft'])
        # The title is the person's own words and is never read for Studio's.
        self.assertFalse(self.row(title='Draft')['draft'])


class ExportTests(unittest.TestCase):
    """The audit export takes the note's fixed words and counts, the earlier notes' as well, and nothing else of it."""
    setUp = test_work_delete.WorkDeletionTests.setUp
    seed = test_work_delete.WorkDeletionTests.seed

    def exported(self, note):
        if not hasattr(self, 'key'):
            self.key, _ = self.seed('youtube')
        key = self.key
        atomic_json(state.receipt_path(key), {'state': 'DELETE_PENDING', 'target': {'key': key}, 'delete_attempted': True,
                                              'evidence': {'id': VIDEO, 'page_gone': True, 'list_absent': False, 'note': note}})
        data = audit_export.export_data()
        text = json.dumps(data, ensure_ascii=False)
        for private in (TITLE, OTHER, VIDEO, 'PRIVATE_CANARY'):
            self.assertNotIn(private, text)
        return data['deletions'][0]['list_read']

    def test_draft_counts_and_reasons_reach_the_export(self):
        reads = [{'tab': 'upload', 'pages': 2, 'rows': 4, 'resolved': 3, 'published': 2, 'drafts': 2, 'drafts_identified': 1,
                  'drafts_unidentified': 1, 'reasons': ['draft_rows_unidentified']},
                 {'tab': 'short', 'pages': 1, 'rows': 0, 'resolved': 0, 'published': 0, 'drafts': 0, 'drafts_identified': 0,
                  'drafts_unidentified': 0, 'reasons': []}]
        note = route.list_note(reads, [], False)
        self.assertEqual({'list': 'incomplete', 'cause': 'drafts', 'target': 'not_listed', 'lists': [
            {'list': 'upload', 'pages': 2, 'rows': 4, 'resolved': 3, 'published': 2, 'drafts': 2, 'drafts_identified': 1,
             'drafts_unidentified': 1, 'reasons': ['draft_rows_unidentified']},
            {'list': 'short', 'pages': 1, 'rows': 0, 'resolved': 0, 'published': 0, 'drafts': 0, 'drafts_identified': 0,
             'drafts_unidentified': 0, 'reasons': []}]}, self.exported(note + f' PRIVATE_CANARY {TITLE} {OTHER}'))

    def test_an_earlier_notes_reasons_reach_the_export_too(self):
        note = ('Deletion requires a fresh complete read. upload: pages=1, rows=1, resolved=0, result=unresolved_rows; '
                'short: pages=1, rows=0, resolved=0, result=complete')
        found = self.exported(note)
        self.assertEqual((None, None, None), (found['list'], found['cause'], found['target']))
        self.assertEqual([('upload', 1, 1, 0, None, ['unresolved_rows']), ('short', 1, 0, 0, None, [])],
                         [(r['list'], r['pages'], r['rows'], r['resolved'], r['drafts'], r['reasons']) for r in found['lists']])

    def test_unknown_words_and_free_text_never_pass(self):
        found = self.exported('upload: pages=1, rows=2, result=secret_words,unresolved_rows; short: pages=1, rows=1, '
                              f'result=PRIVATE_CANARY,page_limit. list=incomplete, cause=other, target=listed. {TITLE}')
        self.assertEqual([('upload', ['other', 'unresolved_rows'])], [(r['list'], r['reasons']) for r in found['lists']])
        self.assertEqual(('incomplete', 'other', 'listed'), (found['list'], found['cause'], found['target']))
        self.assertIsNone(self.exported(f'A browser read timed out. {TITLE}'))
        self.assertIsNone(self.exported(None))


# A small copy of Studio's content list, after the rows a real channel showed: a published row links its title and thumbnail to the edit
# page; a draft's title has no link, and its row has Studio's Draft badge and Edit draft button. Images are never fetched.
STYLE = ('<style>ytcp-video-row,ytcp-video-section-content,ytcp-icon-button,ytcp-button{display:block;min-height:10px;min-width:10px}'
         '.caps{text-transform:uppercase}</style>')
PLACEHOLDER = 'data:image/gif;base64,R0lGODlhAQABAAAAACw='
GONE = '<ytd-player-error-message-renderer><div id="reason">This video has been removed by the uploader.</div></ytd-player-error-message-renderer>'
WORDS = {'en': ('Draft', 'Edit draft'), 'zh-Hans': ('草稿', '编辑草稿'), 'zh-Hant': ('草稿', '編輯草稿')}


def published_row(video, title='Published words', extra=''):
    return (f'<ytcp-video-row><a id="thumbnail-anchor" href="/video/{video}/edit"><img src="https://i.ytimg.com/vi/{video}/mqdefault.jpg"></a>'
            f'<a id="video-title" href="/video/{video}/edit">{title}</a><div id="description">Words, and '
            f'<a href="https://www.youtube.com/watch?v={OTHER}">another video</a></div><a href="https://youtu.be/{video}" aria-label="View"></a>'
            f'<div class="tablecell-visibility"><span>Public</span></div>{extra}</ytcp-video-row>')


def draft_row(video=None, words='en', place='thumbnail', title=TITLE):
    picture = f'https://i9.ytimg.com/vi/{video}/mqdefault.jpg?sqp=synthetic&rs=synthetic' if video and place == 'thumbnail' else PLACEHOLDER
    mark = f' data-video-id="{video}"' if video and place == 'mark' else ''
    anchor = f'<a id="thumbnail-anchor" href="https://studio.youtube.com/video/{video}/edit">' if video and place == 'edit' else '<a>'
    badge, button = WORDS[words]
    return (f'<ytcp-video-row{mark}>{anchor}<img src="{picture}"></a><a id="video-title">{title}</a>'
            f'<div class="tablecell-visibility"><span class="caps">{badge}</span></div>'
            f'<ytcp-button><button><div class="caps">{button}</div></button></ytcp-button></ytcp-video-row>')


class StudioCopyTests(ChromeCase):
    """LIST_ROWS itself, in Chrome, and a whole read-back against the copy."""
    quick_pauses = True  # The copy has no timers of its own.

    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, {'VPUB_HOME': str(Path(temp.name) / 'vpub'), 'BILI_CLI_HOME': str(Path(temp.name) / 'bili')})
        env.start()
        self.addCleanup(env.stop)
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(channel='chrome', headless=True)
        self.page = await self.browser.new_page()
        self.page.set_default_timeout(8000)
        self.lists = {'upload': [], 'short': []}
        await self.page.route('**/*', self.handle)
        identity = patch.object(route.rt, 'identity', new=AsyncMock(return_value=CHANNEL))
        identity.start()
        self.addCleanup(identity.stop)
        self.target = {'key': 'a' * 64, 'platform': 'youtube', 'id': VIDEO, 'identity': CHANNEL, 'account': 'default',
                       'title': 'Approved', 'url': f'https://www.youtube.com/watch?v={VIDEO}', 'generation': 'g', 'attempt': 'a'}

    async def asyncTearDown(self):
        await self.browser.close()

    async def handle(self, route_):
        url = urlsplit(route_.request.url)
        if url.hostname == 'www.youtube.com' and url.path == '/watch':
            return await self.html(route_, GONE)
        if url.hostname == 'studio.youtube.com' and url.path.startswith(f'/channel/{CHANNEL}/videos/'):
            return await self.html(route_, self.list_page(self.lists[url.path.rsplit('/', 1)[1]]))
        await route_.abort()  # Thumbnails and anything else: nothing leaves the machine.

    async def html(self, route_, body):
        await route_.fulfill(status=200, content_type='text/html; charset=utf-8', body='<!doctype html><title>t</title>' + STYLE + '<body>' + body)

    def list_page(self, pages):
        if not pages:
            return ('<ytcp-video-section-content><div class="no-content"><div class="no-content-header">No content available</div></div>'
                    '</ytcp-video-section-content>')
        return (f'<ytcp-video-section-content>{"".join(pages[0])}</ytcp-video-section-content>'
                f'<ytcp-icon-button id="navigate-after" aria-disabled="{str(len(pages) == 1).lower()}"></ytcp-icon-button>'
                f'<script>const pages = {json.dumps(["".join(rows) for rows in pages])}; let at = 0;'
                "document.getElementById('navigate-after').onclick = function () { if (at + 1 >= pages.length) return; at += 1;"
                "document.querySelector('ytcp-video-section-content').innerHTML = pages[at];"
                "this.setAttribute('aria-disabled', String(at + 1 >= pages.length)); };</script>")

    async def rows_of(self, *rows):
        self.lists['upload'] = [list(rows)]
        await self.page.goto(f'https://studio.youtube.com/channel/{CHANNEL}/videos/upload')
        return [yt.listed_row(row) for row in await self.page.locator('ytcp-video-row').evaluate_all(yt.LIST_ROWS)]

    async def test_the_row_script_reads_each_place_and_only_studios_own_words(self):
        # A title of Draft, a hidden Edit draft button and a description's link to another video say nothing of a published row.
        hidden = '<ytcp-button hidden><button>Edit draft</button></ytcp-button>'
        icon = (f'<ytcp-video-row><img src="https://i.ytimg.com/vi/draftDDDDDD/default.jpg"><a id="video-title">{TITLE}</a>'
                '<ytcp-icon-button role="button" aria-label="Edit draft"><svg></svg></ytcp-icon-button></ytcp-video-row>')
        # FIELD_DRAFT is the stopped upload's row a field read found under Shorts, with no ID anywhere in it.
        rows = await self.rows_of(published_row(VIDEO, title='Draft', extra=hidden), draft_row('draftAAAAAA'),
                                  draft_row(None, words='zh-Hans'), draft_row('draftBBBBBB', words='zh-Hant', place='mark'),
                                  draft_row('draftCCCCCC', place='edit'), icon, FIELD_DRAFT)
        self.assertEqual([(VIDEO, False, 'Draft'), ('draftAAAAAA', True, TITLE), (None, True, TITLE), ('draftBBBBBB', True, TITLE),
                          ('draftCCCCCC', True, TITLE), ('draftDDDDDD', True, TITLE), (None, True, 'crosscast e1bc62c1f38c4234')],
                         [(row['id'], row['draft'], row['title']) for row in rows])
        self.assertEqual(set(), rows[2]['ids'])

    async def test_a_whole_read_back_with_drafts_on_the_second_page(self):
        first = [published_row(OTHER), published_row('publishedDD')]
        self.lists['upload'] = [first, [draft_row('draftAAAAAA'), draft_row('draftBBBBBB', words='zh-Hans', place='mark')]]
        result = await route.readback(self.page, self.target)
        self.assertTrue(state.verified(result, self.target), result)
        self.assertEqual({'pages': 2, 'rows': 4, 'resolved': 4, 'published': 2, 'drafts': 2, 'drafts_identified': 2,
                          'drafts_unidentified': 0, 'result': ['complete']}, counts(result['note'])['upload'])

        self.lists['upload'] = [first, [draft_row('draftAAAAAA'), draft_row(None, words='zh-Hant')]]
        result = await route.readback(self.page, self.target)
        self.assertTrue(result['page_gone'])
        self.assertFalse(state.verified(result, self.target))
        self.assertEqual((1, 1, ['draft_rows_unidentified']), tuple(counts(result['note'])['upload'][k] for k in
                                                                    ('drafts_identified', 'drafts_unidentified', 'result')))
        self.assertIn('list=incomplete, cause=drafts, target=not_listed.', result['note'])

        self.lists['upload'] = [first, [draft_row(VIDEO)]]
        result = await route.readback(self.page, self.target)
        self.assertTrue(result['present'])
        self.assertFalse(result['page_gone'] or result['list_absent'])
        self.assertIn('target=listed_as_draft.', result['note'])
        for private in (TITLE, OTHER, 'draftAAAAAA', 'Published words'):
            self.assertNotIn(private, result['note'])


if __name__ == '__main__':
    unittest.main()
