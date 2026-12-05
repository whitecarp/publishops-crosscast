"""What the console's composer says while a person types: the limits a plan is held to, counted the way core.load_plan counts them.

load_plan only speaks once a whole plan exists, with a video and every platform's options. These are its rules for the words alone, so the
composer can show where a title or caption stands before there is a plan. load_plan stays the authority: whatever it refuses, vpub plan and
vpub go still refuse, and each platform's own counter has the last word. Nothing here reads a file, writes one or makes a request.
"""
from __future__ import annotations

import re

from .core import (PLATFORMS, VpubError, X_POST_LIMIT, douyin_caption, douyin_caption_units, language_tag, title_limit, x_post_text,
                   x_weighted_length)
# Where YouTube's refused < and > are, and how far a post runs over X's limit, come from the helpers the CLI's refusals use,
# so the composer and vpub plan always name the same characters and the same numbers.
from .text_hints import angle_brackets, x_overflow

# The numbers load_plan writes inline. tests/test_ui_preflight.py builds real plans at these limits, so the two can't drift apart unseen.
DESCRIPTION_LIMIT = 2000
YOUTUBE_DESCRIPTION_LIMIT = 5000
YOUTUBE_DESCRIPTION_BYTES = 5000
YOUTUBE_TAG_BUDGET = 500
BILIBILI_TAGS = (1, 10)
DOUYIN_CAPTION_UNITS = 1000
INSTAGRAM_CAPTION_LIMIT = 2200
LANGUAGES = ("zh-Hans", "zh-Hant", "en", "ja", "und")
HASHTAG = re.compile(r"#?\w+")
TAG_BREAKS = re.compile(r"[,，\r\n]")


def words(value):
    return value if isinstance(value, str) else ""


def tag_list(value):
    """Tags as the composer's one box gives them, split at commas (the full-width one too) and line breaks. A list is taken as it is."""
    if isinstance(value, list):
        return [tag if isinstance(tag, str) else "" for tag in value]
    return [part.strip() for part in TAG_BREAKS.split(words(value)) if part.strip()]


def chosen(value):
    names = value if isinstance(value, list) else list(PLATFORMS)
    return [name for name in PLATFORMS if name in names]


def check(identity, field, ok, **details):
    return {"id": identity, "field": field, "ok": bool(ok), **details}


def length(identity, field, count, limit, unit, least=0):
    return check(identity, field, least <= count <= limit, count=count, limit=limit, unit=unit)


def platform_checks(platform, title, description, tags, ai_generated, language, x_method):
    """The checks load_plan makes on these words for one platform, in its order. Each says what it counted, so the composer can show it."""
    method = x_method if platform == "x" else None
    limit = title_limit(platform, method)
    youtube = platform == "youtube"
    checks = [check("title_present", "title", title.strip()),
              length("title_length", "title", len(title), limit, "characters"),
              check("title_one_line", "title", not any(c in title for c in "\r\n\x00"))]
    if youtube:
        brackets = angle_brackets(title)
        checks.append(check("title_angle_brackets", "title", not brackets, hints=brackets))
    checks.append(length("description_length", "description", len(description), YOUTUBE_DESCRIPTION_LIMIT if youtube else DESCRIPTION_LIMIT, "characters"))
    if "\x00" in description:
        checks.append(check("description_characters", "description", False))
    if youtube:
        checks.append(length("description_bytes", "description", len(description.encode("utf-8", "surrogatepass")), YOUTUBE_DESCRIPTION_BYTES, "utf8_bytes"))
        brackets = angle_brackets(description)
        checks.append(check("description_angle_brackets", "description", not brackets, hints=brackets))
    checks.append(check("tags_format", "tags", all(tag.strip() and not any(c in tag for c in ",\r\n\x00") for tag in tags)))
    if platform == "bilibili":
        checks.append(length("tags_count", "tags", len(tags), BILIBILI_TAGS[1], "tags", least=BILIBILI_TAGS[0]))
    if youtube:
        checks.append(length("tag_budget", "tags", sum(len(tag) + 1 for tag in tags), YOUTUBE_TAG_BUDGET, "characters"))
    if platform == "douyin":
        checks.append(length("caption_units", "caption", douyin_caption_units(douyin_caption(description, tags)), DOUYIN_CAPTION_UNITS, "utf16_units"))
    post = None
    if platform in {"x", "instagram"}:
        checks.append(check("hashtags_format", "tags", all(HASHTAG.fullmatch(tag) for tag in tags)))
        post = x_post_text(title, description, tags, ai_generated, language)
        if platform == "instagram":
            checks.append(length("caption_length", "post", len(post), INSTAGRAM_CAPTION_LIMIT, "characters"))
        else:
            try:
                weighted = x_weighted_length(post)
            except VpubError as exc:
                checks.append(check("post_weighted_length", "post", False, error=exc.code, count=None, limit=X_POST_LIMIT, unit="weighted"))
            else:
                checks.append(check("post_weighted_length", "post", weighted <= X_POST_LIMIT, count=weighted, limit=X_POST_LIMIT, unit="weighted",
                                    overflow=x_overflow(weighted, X_POST_LIMIT)))
    result = {"ok": all(item["ok"] for item in checks), "title_limit": limit, "checks": checks}
    if post is not None:
        result["post_text"] = post
    return result


def preflight(request):
    """What load_plan would say about these words on each chosen platform, and what vpub plan would flag for a person to look at.

    request holds title, description, tags (a list, or one comma-separated string), platforms, ai_generated, content_language and
    x_method (browser, the default, or api). Anything missing or of the wrong type counts as empty or as the default."""
    from .safety import check_public_text, public_text_flags
    request = request if isinstance(request, dict) else {}
    title, description, tags = words(request.get("title")), words(request.get("description")), tag_list(request.get("tags"))
    platforms = chosen(request.get("platforms"))
    ai_generated = request.get("ai_generated") is not False
    language = request.get("content_language") if isinstance(request.get("content_language"), str) else "und"
    try:
        language = language_tag(language)
    except VpubError:
        language = "und"
    x_method = request.get("x_method") if request.get("x_method") in {"browser", "api"} else "browser"
    try:
        check_public_text(title, description, tags)
        unsafe = False
    except VpubError:
        unsafe = True  # Every platform refuses it, so it is said once, by name only: the words themselves never come back.
    results = {platform: platform_checks(platform, title, description, tags, ai_generated, language, x_method) for platform in platforms}
    return {"ok": bool(platforms) and not unsafe and all(item["ok"] for item in results.values()),
            "platforms": results, "unsafe_text": unsafe,
            # Not refusals, as in vpub plan's text_flags: honest words can hold a link or a folder name.
            "flags": public_text_flags(title, description, tags) if not unsafe else [],
            "tags": tags, "content_language": language, "ai_generated": ai_generated, "x_method": x_method, "platform_writes": 0}
