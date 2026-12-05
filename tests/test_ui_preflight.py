"""The composer's checks are the plan's own limits, counted the same way, so what it says while a person types is what vpub plan will say."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from video_publisher import core, text_hints, ui_preflight
from video_publisher.core import PLATFORMS, VpubError, X_POST_LIMIT, load_plan, title_limit, x_post_text, x_weighted_length
from video_publisher.ui_preflight import angle_brackets, preflight, x_overflow


def checks(result, platform):
    return {item["id"]: item for item in result["platforms"][platform]["checks"]}


class HintShapeTests(unittest.TestCase):
    """The composer uses the shared text_hints helpers, so it names the same characters and numbers as the CLI's refusals."""

    def test_an_arrow_is_found_where_an_editor_would_show_it_with_one_character_to_write_instead(self):
        found = angle_brackets("第一行\nA -> B")
        self.assertEqual([{"char": ">", "index": 7, "line": 2, "column": 4, "context": "A -> B", "suggestion": "→"}], found)
        self.assertEqual({"char", "index", "line", "column", "context", "suggestion"}, set(found[0]))

    def test_each_bracket_gets_the_character_that_reads_the_same(self):
        cases = {"a <- b": ["←"], "a <-> b": ["↔", "↔"], "x >= 1": ["≥"], "x <= 1": ["≤"], "a => b": ["⇒"], "<<书名>>": ["", "", "", ""],
                 "1 < 2": [""], "2 > 1": [""], "<b>": ["", ""], "--> next": ["→"], "a <== b": ["⇐"]}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(expected, [hint["suggestion"] for hint in angle_brackets(text)])
        self.assertEqual([], angle_brackets("没有尖括号 → 也没有问题"))

    def test_the_context_is_a_short_single_line_around_the_bracket(self):
        hint = angle_brackets("x" * 40 + "\n<" + "y" * 40)[0]
        self.assertEqual((2, 1, 41), (hint["line"], hint["column"], hint["index"]))
        self.assertNotIn("\n", hint["context"])
        self.assertIn("<", hint["context"])
        self.assertLessEqual(len(hint["context"]), 24)
        self.assertIs(ui_preflight.angle_brackets, text_hints.angle_brackets)
        self.assertIs(ui_preflight.x_overflow, text_hints.x_overflow)

    def test_x_overflow_says_what_is_left_or_how_far_over(self):
        self.assertEqual({"count": 60, "limit": 280, "over": 0, "remaining": 220}, x_overflow(60, 280))
        self.assertEqual({"count": 280, "limit": 280, "over": 0, "remaining": 0}, x_overflow(280, 280))
        self.assertEqual({"count": 293, "limit": 280, "over": 13, "remaining": -13}, x_overflow(293, 280))


class ComposerTests(unittest.TestCase):
    def test_douyin_titles_stop_at_its_own_limit(self):
        self.assertEqual(30, title_limit("douyin"))
        fits = checks(preflight({"title": "春" * 30, "platforms": ["douyin"]}), "douyin")["title_length"]
        over = checks(preflight({"title": "春" * 31, "platforms": ["douyin"]}), "douyin")["title_length"]
        self.assertEqual((True, 30, 30, "characters"), (fits["ok"], fits["count"], fits["limit"], fits["unit"]))
        self.assertEqual((False, 31), (over["ok"], over["count"]))

    def test_youtube_names_each_angle_bracket_with_its_place_and_replacement(self):
        result = preflight({"title": "春天 -> 夏天", "description": "第一行\n看 <这里>", "platforms": ["youtube"]})
        found = checks(result, "youtube")
        self.assertFalse(result["ok"])
        self.assertEqual([("→", 1, 5)], [(hint["suggestion"], hint["line"], hint["column"]) for hint in found["title_angle_brackets"]["hints"]])
        self.assertEqual([("<", 2, 3, ""), (">", 2, 6, "")],
                         [(hint["char"], hint["line"], hint["column"], hint["suggestion"]) for hint in found["description_angle_brackets"]["hints"]])
        self.assertTrue(checks(preflight({"title": "春天 → 夏天", "platforms": ["youtube"]}), "youtube")["title_angle_brackets"]["ok"])

    def test_other_platforms_take_angle_brackets(self):
        result = preflight({"title": "A -> B", "tags": "AI", "platforms": ["bilibili", "douyin"]})
        self.assertTrue(result["ok"], result)

    def test_x_counts_the_whole_post_as_x_weighs_it_and_says_what_is_left(self):
        words = {"title": "春日短片", "description": "今天的花开了。", "tags": "AI, spring", "content_language": "zh-Hans", "platforms": ["x"]}
        result = preflight(words)
        post = x_post_text("春日短片", "今天的花开了。", ["AI", "spring"], True, "zh-Hans")
        weighted = checks(result, "x")["post_weighted_length"]
        self.assertEqual(post, result["platforms"]["x"]["post_text"])
        self.assertTrue(post.endswith("AI 生成内容 / AI-generated"))
        self.assertEqual(x_weighted_length(post), weighted["count"])
        self.assertEqual(x_overflow(weighted["count"], X_POST_LIMIT), weighted["overflow"])
        self.assertEqual(X_POST_LIMIT - weighted["count"], weighted["overflow"]["remaining"])
        long = checks(preflight({**words, "description": "春" * 140}), "x")["post_weighted_length"]
        self.assertFalse(long["ok"])
        self.assertEqual(long["count"] - X_POST_LIMIT, long["overflow"]["over"])
        without = checks(preflight({**words, "ai_generated": False}), "x")["post_weighted_length"]
        self.assertLess(without["count"], weighted["count"])

    def test_x_titles_follow_the_route(self):
        self.assertEqual(70, preflight({"title": "t", "platforms": ["x"]})["platforms"]["x"]["title_limit"])
        self.assertEqual(100, preflight({"title": "t", "platforms": ["x"], "x_method": "api"})["platforms"]["x"]["title_limit"])
        self.assertEqual("browser", preflight({"title": "t", "x_method": "anything"})["x_method"])

    def test_tags_come_from_one_box_split_at_commas(self):
        self.assertEqual(["AI", "短片", "春天"], preflight({"tags": "AI, 短片，春天,, "})["tags"])
        self.assertEqual(["a,b"], preflight({"tags": ["a,b"]})["tags"])
        self.assertFalse(checks(preflight({"title": "t", "tags": ["a,b"], "platforms": ["bilibili"]}), "bilibili")["tags_format"]["ok"])
        self.assertFalse(checks(preflight({"title": "t", "tags": "two words", "platforms": ["x"]}), "x")["hashtags_format"]["ok"])

    def test_words_that_look_like_a_secret_are_named_and_never_echoed(self):
        result = preflight({"title": "password: hunter2!", "platforms": ["bilibili"]})
        self.assertTrue(result["unsafe_text"])
        self.assertFalse(result["ok"])
        self.assertNotIn("hunter2", json.dumps({key: value for key, value in result.items() if key != "platforms"}))
        flagged = preflight({"title": "看 https://example.com 的说明", "tags": "AI", "platforms": ["bilibili"]})
        self.assertEqual((True, ["link_or_contact"]), (flagged["ok"], flagged["flags"]))

    def test_missing_or_odd_input_counts_as_empty(self):
        result = preflight({"title": 5, "description": None, "tags": 7, "platforms": ["tiktok", "x"], "content_language": "not a tag!"})
        self.assertEqual(["x"], list(result["platforms"]))
        self.assertEqual(("und", []), (result["content_language"], result["tags"]))
        self.assertFalse(checks(result, "x")["title_present"]["ok"])
        self.assertEqual(list(PLATFORMS), list(preflight({"title": "t"})["platforms"]))
        self.assertFalse(preflight({"title": "t", "platforms": []})["ok"])
        self.assertEqual(0, preflight(None)["platform_writes"])


class SameAsThePlanTests(unittest.TestCase):
    """At each limit the composer and load_plan give the same answer, from a real plan with these words."""

    OPTIONS = {"bilibili": {"visibility": "public", "ai_generated": True},
               "youtube": {"visibility": "private", "ai_generated": True, "made_for_kids": False, "category_id": "22"},
               "douyin": {"visibility": "public", "ai_generated": True},
               "instagram": {"visibility": "account", "ai_generated": True},
               "x": {"visibility": "account", "ai_generated": True}}

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        env = patch.dict(os.environ, {"VPUB_HOME": str(self.folder / "home")})
        env.start()
        self.addCleanup(env.stop)
        (self.folder / "clip.mp4").write_bytes(b"\0")

    def plan_takes(self, platform, title, description, tags):
        manifest = self.folder / "plan.json"
        core.atomic_json(manifest, {"schema_version": 1, "video": "clip.mp4", "title": title, "description": description, "tags": tags,
                                    "content_language": "zh-Hans", "platforms": {platform: dict(self.OPTIONS[platform])}})
        try:
            load_plan(manifest)
        except VpubError:
            return False
        return True

    def test_the_composer_and_the_plan_agree(self):
        cases = [("春" * 30, "", ["AI"]), ("春" * 31, "", ["AI"]), ("t" * 70, "", ["AI"]), ("t" * 71, "", ["AI"]), ("t" * 80, "", ["AI"]),
                 ("t" * 81, "", ["AI"]), ("t" * 100, "", ["AI"]), ("t" * 101, "", ["AI"]), ("", "", ["AI"]), ("   ", "", ["AI"]),
                 ("a <b>", "", ["AI"]), ("A -> B", "", ["AI"]), ("标题", "d" * 2000, ["AI"]), ("标题", "d" * 2001, ["AI"]),
                 ("标题", "d" * 5000, ["AI"]), ("标题", "d" * 5001, ["AI"]), ("标题", "春" * 1700, ["AI"]), ("标题", "x -> y", ["AI"]),
                 ("标题", "", []), ("标题", "", [f"t{n}" for n in range(10)]), ("标题", "", [f"t{n}" for n in range(11)]),
                 ("标题", "", ["t" * 120 for _ in range(4)]), ("标题", "", ["t" * 130 for _ in range(4)]), ("标题", "", ["two words"]),
                 ("标题", "说" * 990, ["AI", "春天"]), ("标题", "说" * 980, ["AI"]), ("标题", "春" * 125, ["AI"]), ("标题", "春" * 140, ["AI"]),
                 ("t" * 100, "d" * 2000, [f"tag{n}x" for n in range(10)]), ("标题", "@某人", ["AI"]), ("password: hunter2!", "", ["AI"])]
        compared = 0
        for title, description, tags in cases:
            for platform in PLATFORMS:
                with self.subTest(platform=platform, title=title[:12], description=description[:12], tags=tags[:2]):
                    composer = preflight({"title": title, "description": description, "tags": tags, "platforms": [platform], "content_language": "zh-Hans"})
                    self.assertEqual(self.plan_takes(platform, title, description, tags), composer["ok"])
                    compared += 1
        self.assertEqual(len(cases) * len(PLATFORMS), compared)


if __name__ == "__main__":
    unittest.main()
