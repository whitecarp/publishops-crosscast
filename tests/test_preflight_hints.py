"""A preflight refusal says exactly what to change: where the < and > that YouTube refuses are, and how far an X post runs over. Offline; nothing is contacted."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from video_publisher import audit_journal, browser_edits, cli, edits
from video_publisher.core import X_POST_LIMIT, VpubError, atomic_json, load_plan, x_weighted_length
from video_publisher.text_hints import angle_bracket_message, angle_brackets, x_overflow, x_overflow_message

COUNTS_TWO = "X counts Chinese, Japanese and Korean characters and recognized emoji as 2"
LOOK_ALIKE = "remove it, or use a look-alike such as ‹ ›"


class AngleBracketTests(unittest.TestCase):
    def test_an_ascii_arrow_is_one_entry_for_its_bracket_with_the_arrow_to_write(self):
        self.assertEqual([{"char": ">", "index": 8, "line": 1, "column": 9, "context": "Plan A -> Plan B", "suggestion": "→"}],
                         angle_brackets("Plan A -> Plan B"))
        self.assertEqual('YouTube titles cannot contain < or >. Found ">" at line 1, column 9, in "Plan A -> Plan B": replace "->" with "→".',
                         angle_bracket_message("title", "Plan A -> Plan B"))

    def test_each_ascii_arrow_and_comparison_has_its_own_replacement(self):
        for text, written, wanted in (("a <- b", "<-", ["←"]), ("a => b", "=>", ["⇒"]), ("x <= 5", "<=", ["≤"]), ("x >= 5", ">=", ["≥"]),
                                      ("a <-> b", "<->", ["↔", "↔"]), ("a <=> b", "<=>", ["⇔", "⇔"]), ("Click --> here", "-->", ["→"]),
                                      ("back <-- here", "<--", ["←"]), ("so ==> this", "==>", ["⇒"]), ("from <== that", "<==", ["⇐"])):
            with self.subTest(text=text):
                self.assertEqual(wanted, [entry["suggestion"] for entry in angle_brackets(text)])
                self.assertIn(f'"{written}" with "{wanted[0]}"', angle_bracket_message("title", text))

    def test_a_lone_bracket_is_to_be_removed_or_written_as_a_look_alike(self):
        for text in ("I <3 it", "1 > 0", "a >== b", ">_<"):
            with self.subTest(text=text):
                self.assertTrue(all(entry["suggestion"] == "" for entry in angle_brackets(text)))
                message = angle_bracket_message("description", text)
                self.assertTrue(message.startswith("YouTube descriptions cannot contain < or >. Found "), message)
                self.assertIn("look-alike", message)
                self.assertNotIn("Replace", message)
        self.assertTrue(angle_bracket_message("title", "I <3 it").endswith(f": {LOOK_ALIKE}."))

    def test_several_brackets_give_the_count_and_the_first_three_positions(self):
        text = "<b>bold</b> -> next"
        self.assertEqual([(1, ""), (3, ""), (8, ""), (11, ""), (14, "→")], [(entry["column"], entry["suggestion"]) for entry in angle_brackets(text)])
        message = angle_bracket_message("title", text)
        self.assertIn('Found 5 of them. The first three: "<" at line 1, column 1, in "<b>bold</b> -> next"; ">" at line 1, column 3, ', message)
        self.assertIn('"<" at line 1, column 8, in "<b>bold</b> -> next". ', message)
        self.assertNotIn("column 11", message)
        self.assertTrue(message.endswith('Replace "->" with "→"; remove any other < or >, or use a look-alike such as ‹ ›.'), message)
        self.assertEqual('YouTube titles cannot contain < or >. Found 2 of them: "<" at line 1, column 3, in "a <-> b"; ">" at line 1, column 5, '
                         'in "a <-> b". Replace "<->" with "↔".', angle_bracket_message("title", "a <-> b"))
        self.assertTrue(angle_bracket_message("title", ">>> go").endswith("Remove them, or use look-alikes such as ‹ ›."))

    def test_positions_in_a_text_of_several_lines(self):
        text = "Intro\nStep 1 -> Step 2\r\nscore <= 10\rlast > one"
        found = angle_brackets(text)
        self.assertEqual([(">", 2, 9, "→"), ("<", 3, 7, "≤"), (">", 4, 6, "")],
                         [(entry["char"], entry["line"], entry["column"], entry["suggestion"]) for entry in found])
        self.assertEqual([entry["char"] for entry in found], [text[entry["index"]] for entry in found])
        self.assertEqual(["Step 1 -> Step 2", "score <= 10", "last > one"], [entry["context"] for entry in found])
        message = angle_bracket_message("description", text)
        self.assertIn('Found 3 of them: ">" at line 2, column 9, in "Step 1 -> Step 2"; "<" at line 3, column 7, in "score <= 10"; ">" at line 4, column 6, ', message)
        self.assertTrue(message.endswith('Replace "->" with "→" and "<=" with "≤"; remove any other < or >, or use a look-alike such as ‹ ›.'), message)

    def test_columns_count_a_chinese_character_or_an_emoji_once(self):
        self.assertEqual([(6, 7, "中文标题 -> 第二部分")], [(entry["index"], entry["column"], entry["context"]) for entry in angle_brackets("中文标题 -> 第二部分")])
        self.assertEqual(4, angle_brackets("\U0001f3ae -> 游戏")[0]["column"])
        self.assertIn('Found ">" at line 2, column 6, in "第二行 -> 结尾"', angle_bracket_message("description", "第一行\n第二行 -> 结尾"))

    def test_text_without_ascii_brackets_has_nothing_to_say(self):
        for text in ("", "Plain words", "A → B ‹ok› ＜全角＞ ≤ ≥", "line one\nline two"):
            with self.subTest(text=text):
                self.assertEqual([], angle_brackets(text))
                self.assertIsNone(angle_bracket_message("title", text))

    def test_the_context_is_a_short_stretch_of_the_brackets_own_line(self):
        text = "x" * 40 + " -> " + "y" * 40 + "\nnext line"
        entry, = angle_brackets(text)
        self.assertEqual((24, "xxxxxxxxxx -> yyyyyyyyyy"), (len(entry["context"]), entry["context"]))
        self.assertIn('in "…xxxxxxxxxx -> yyyyyyyyyy…"', angle_bracket_message("description", text))
        start, = angle_brackets("> " + "z" * 40)
        self.assertEqual(("> " + "z" * 22, 1), (start["context"], start["column"]))
        self.assertIn('in "> ' + "z" * 22 + '…"', angle_bracket_message("title", "> " + "z" * 40))

    def test_chapter_titles_are_named_by_chapter(self):
        self.assertEqual('YouTube chapter titles cannot contain < or >. Found ">" at chapter 2, column 4, in "A -> B": replace "->" with "→".',
                         angle_bracket_message("chapter title", "Intro\nA -> B\nOutro"))


class XOverflowTests(unittest.TestCase):
    def test_at_the_limit_nothing_is_over_and_nothing_remains(self):
        self.assertEqual({"count": 280, "limit": 280, "over": 0, "remaining": 0}, x_overflow(280, 280))
        self.assertEqual({"count": 270, "limit": 280, "over": 0, "remaining": 10}, x_overflow(270, 280))
        self.assertEqual("comes to 280, within X's 280, with 0 to spare.", x_overflow_message(280, 280))
        self.assertEqual("comes to 270, within X's 280, with 10 to spare.", x_overflow_message(270, 280))

    def test_one_over_the_limit(self):
        self.assertEqual({"count": 281, "limit": 280, "over": 1, "remaining": -1}, x_overflow(281, 280))
        self.assertEqual(f"comes to 281, over X's 280 by 1: cut at least 1 ({COUNTS_TWO}, so about 1 Chinese character or 1 Latin letter).",
                         x_overflow_message(281, 280))

    def test_the_owners_example_reads_as_asked(self):
        self.assertEqual(f"comes to 296, over X's 280 by 16: cut at least 16 ({COUNTS_TWO}, so about 8 Chinese characters or 16 Latin letters).",
                         x_overflow_message(296, 280))
        self.assertIn("about 8 Chinese characters or 15 Latin letters", x_overflow_message(295, 280))

    def test_cutting_the_chinese_characters_it_names_is_enough(self):
        for text in ("中" * 150, "中" * 140 + "a", "中" * 141 + "ab"):
            with self.subTest(length=len(text)):
                count = x_weighted_length(text)
                over = x_overflow(count, X_POST_LIMIT)["over"]
                self.assertGreater(over, 0)
                characters = -(-over // 2)
                self.assertIn(f"about {characters} Chinese character", x_overflow_message(count, X_POST_LIMIT))
                self.assertLessEqual(x_weighted_length(text.replace("中", "", characters)), X_POST_LIMIT)
        self.assertEqual({"count": 300, "limit": 280, "over": 20, "remaining": -20}, x_overflow(x_weighted_length("中" * 150), X_POST_LIMIT))


class PlanTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        env = patch.dict(os.environ, {"VPUB_HOME": str(self.folder / "home"), "BILI_CLI_HOME": str(self.folder / "bili")})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(setattr, audit_journal, "RUN", None)
        audit_journal.RUN = None
        self.video = self.folder / "final.mp4"
        self.video.write_bytes(b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + bytes(1024))
        self.manifest = self.folder / "publish.json"

    def plan(self, platform, **options):
        base = ({"visibility": "private", "ai_generated": False, "made_for_kids": False, "category_id": "27"} if platform == "youtube"
                else {"account": "default", "method": "browser", "visibility": "account", "ai_generated": False})
        atomic_json(self.manifest, {"schema_version": 1, "video": str(self.video), "content_language": "und", "title": options.pop("title", "T"),
                                    "description": options.pop("description", ""), "tags": [], "platforms": {platform: {**base, **options}}})
        return load_plan(self.manifest)

    def refused(self, platform, **options):
        with self.assertRaises(VpubError) as caught:
            self.plan(platform, **options)
        return caught.exception

    def test_a_youtube_title_arrow_keeps_its_code_and_says_where_and_what_to_write(self):
        error = self.refused("youtube", title="Plan A -> Plan B")
        self.assertEqual("invalid_title", error.code)
        self.assertEqual('YouTube titles cannot contain < or >. Found ">" at line 1, column 9, in "Plan A -> Plan B": replace "->" with "→".', error.message)
        self.assertEqual("Plan A → Plan B", self.plan("youtube", title="Plan A → Plan B")["platforms"]["youtube"]["title"])

    def test_a_youtube_description_gives_the_count_and_the_first_three(self):
        error = self.refused("youtube", description="Intro\nStep 1 -> Step 2\nscore <= 10\n<b>end</b>")
        self.assertEqual("invalid_description", error.code)
        self.assertTrue(error.message.startswith("YouTube descriptions cannot contain < or >. Found 6 of them. The first three: "), error.message)
        self.assertIn('">" at line 2, column 9, in "Step 1 -> Step 2"; "<" at line 3, column 7, in "score <= 10"; "<" at line 4, column 1, in "<b>end</b>". ', error.message)
        self.assertIn('Replace "->" with "→" and "<=" with "≤"; remove any other < or >', error.message)

    def test_youtube_chapter_titles_name_the_chapter(self):
        chapters = [{"start_seconds": 0, "title": "Intro"}, {"start_seconds": 30, "title": "A -> B"}, {"start_seconds": 60, "title": "End"}]
        error = self.refused("youtube", method="browser", chapters=chapters, duration_seconds=100)
        self.assertEqual("invalid_chapters", error.code)
        self.assertEqual('YouTube chapter titles cannot contain < or >. Found ">" at chapter 2, column 4, in "A -> B": replace "->" with "→".', error.message)

    def test_an_x_post_over_the_limit_says_by_how_much_and_what_to_cut(self):
        # "T", two new lines, then the description.
        error = self.refused("x", description="a" * (X_POST_LIMIT - 3 + 16))
        self.assertEqual("x_text_too_long", error.code)
        self.assertTrue(error.message.startswith(f"CrossCast's preflight estimate comes to 296, over X's 280 by 16: cut at least 16 ({COUNTS_TWO}, "
                                                 "so about 8 Chinese characters or 16 Latin letters). The title, description, tags and AI line all count"), error.message)
        self.assertIn("X's composer remains authoritative", error.message)
        self.assertIn("Nothing was uploaded", error.hint)

    def test_a_chinese_post_fits_once_the_named_characters_are_cut(self):
        error = self.refused("x", description="中" * 150)  # 1 + 2 + 300 = 303
        self.assertIn("comes to 303, over X's 280 by 23: cut at least 23", error.message)
        self.assertIn("about 12 Chinese characters or 23 Latin letters", error.message)
        self.assertEqual(279, x_weighted_length(self.plan("x", description="中" * 138)["platforms"]["x"]["post_text"]))

    def test_the_json_answer_carries_the_code_and_the_whole_message(self):
        atomic_json(self.manifest, {"schema_version": 1, "video": str(self.video), "content_language": "und", "title": "A -> B", "description": "",
                                    "tags": [], "platforms": {"youtube": {"visibility": "private", "ai_generated": False, "made_for_kids": False, "category_id": "27"}}})
        output = io.StringIO()
        with patch.object(sys, "argv", ["vpub", "plan", str(self.manifest)]), redirect_stdout(output), self.assertRaises(SystemExit) as stopped:
            cli.main()
        self.assertEqual(2, stopped.exception.code)
        answer = json.loads(output.getvalue())
        self.assertEqual({"ok": False, "error": {"code": "invalid_title", "hint": "",
                                                 "message": 'YouTube titles cannot contain < or >. Found ">" at line 1, column 4, in "A -> B": replace "->" with "→".'}}, answer)


TEXT = {"expected_identity": "owner", "title": "T", "description": "D", "content_language": "en", "metadata_language": "en", "metadata_mode": "target_only"}


class EditTests(unittest.TestCase):
    def test_an_x_correction_over_the_limit_says_how_much_to_cut(self):
        with self.assertRaises(VpubError) as caught:
            edits.validate_patch("x", {**TEXT, "description": "a" * 290}, False, False)
        self.assertEqual("x_text_too_long", caught.exception.code)
        self.assertTrue(caught.exception.message.startswith(f"CrossCast's preflight estimate comes to 293, over X's 280 by 13: cut at least 13 ({COUNTS_TWO}, "
                                                            "so about 7 Chinese characters or 13 Latin letters)."), caught.exception.message)
        self.assertIn("Shorten it; nothing was saved.", caught.exception.message)

    def test_a_youtube_chapter_correction_names_the_chapter(self):
        chapters = [{"start_seconds": 0, "title": "Intro"}, {"start_seconds": 30, "title": "x <= y"}, {"start_seconds": 60, "title": "End"}]
        with self.assertRaises(VpubError) as caught:
            edits.validate_patch("youtube", {"expected_identity": "owner", "chapters": chapters, "duration_seconds": 100})
        self.assertEqual("invalid_chapters", caught.exception.code)
        self.assertIn('Found "<" at chapter 2, column 3, in "x <= y": replace "<=" with "≤".', caught.exception.message)

    def test_a_youtube_text_correction_is_refused_before_studio_opens_but_a_read_back_is_not(self):
        for field, code, value in (("title", "invalid_title", "Before -> after"), ("description", "invalid_description", "1 > 0")):
            with self.subTest(field=field):
                with self.assertRaises(VpubError) as caught:
                    edits.validate_patch("youtube", {**TEXT, field: value}, False, None)
                self.assertEqual(code, caught.exception.code)
                self.assertEqual(angle_bracket_message(field, value), caught.exception.message)
                self.assertEqual(value, edits.validate_patch("youtube", {**TEXT, field: value}, True, None)[field])
        self.assertEqual("Before → after", edits.validate_patch("youtube", {**TEXT, "title": "Before → after"}, False, None)["title"])


class XEditPageTests(unittest.IsolatedAsyncioTestCase):
    async def test_a_preserved_ai_line_over_the_limit_says_how_much_to_cut_before_any_press(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"VPUB_HOME": str(Path(folder) / "home"), "BILI_CLI_HOME": str(Path(folder) / "bili")}):
            # An adopted post keeps the AI line it already has, which takes a text that fits on its own 14 over.
            proposed = edits.validate_patch("x", {**TEXT, "description": "a" * (X_POST_LIMIT - 3)}, False, None)
            page = MagicMock()
            page.goto = AsyncMock()
            current = {"text": "Old caption\n\nAI-generated", "id": "123", "author": "owner", "is_ad": False}
            with patch.object(browser_edits, "x_edit_post", new=AsyncMock(return_value=(MagicMock(), current, None))), \
                 patch.object(browser_edits, "risk_check", new=AsyncMock()), \
                 patch.object(browser_edits.x_pages, "open_menu", new=AsyncMock()) as menu, self.assertRaises(VpubError) as caught:
                await browser_edits.execute(page, "x", "owner", {"patch": proposed, "receipt": {"id": "123"}, "edit_receipt_path": str(Path(folder) / "edit.json")})
            self.assertFalse((Path(folder) / "edit.json").exists())
        self.assertEqual("x_text_too_long", caught.exception.code)
        self.assertEqual(f"CrossCast's preflight estimate, including any preserved AI line, comes to 294, over X's 280 by 14: cut at least 14 ({COUNTS_TWO}, "
                         "so about 7 Chinese characters or 14 Latin letters). Shorten it; nothing was saved.", caught.exception.message)
        menu.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
