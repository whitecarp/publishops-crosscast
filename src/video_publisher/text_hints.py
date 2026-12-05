"""What exactly to change when a preflight check refuses words: where the < and > that YouTube refuses are, and how far a post runs over X's limit.

Pure and dependency-free, so the checks in core, chapters and edits and a web console all say the same thing. Whether words are allowed is
still decided by those checks; these functions only describe what they found.
"""
import re

# Most < and > in real copy are ASCII arrows and comparisons, and each of those has one Unicode character that says the same thing.
# A lone bracket has no such twin, so the advice for it is to remove it or use a look-alike.
LOOK_ALIKE = "‹ ›"
CONTEXT = 24
LINE_BREAK = re.compile(r"\r\n|\r|\n")
BRACKET = re.compile(r"[<>]")


def _same_in_a_row(line, start, step, char):
    """How many of char stand in a row in line from start, walking by step."""
    count = 0
    while 0 <= start + count * step < len(line) and line[start + count * step] == char:
        count += 1
    return count


def _arrow(line, at):
    """The ASCII arrow or comparison the bracket at line[at] is part of, and the character to write instead: ("->", "→"), or ("", "") for a lone bracket."""
    if line[at] == ">":
        before = line[at - 1] if at else ""
        if before in ("-", "="):
            start = at - _same_in_a_row(line, at - 1, -1, before)
            if start and line[start - 1] == "<":
                return line[start - 1:at + 1], "↔" if before == "-" else "⇔"
            return line[start:at + 1], "→" if before == "-" else "⇒"
        # ">==" is not a comparison anyone writes, so only a single = makes one.
        if line[at + 1:at + 2] == "=" and line[at + 2:at + 3] != "=":
            return ">=", "≥"
        return "", ""
    after = line[at + 1:at + 2]
    if after in ("-", "="):
        end = at + 1 + _same_in_a_row(line, at + 1, 1, after)
        if line[end:end + 1] == ">":
            return line[at:end + 1], "↔" if after == "-" else "⇔"
        if after == "-":
            return line[at:end], "←"
        # "<=" compares; "<==" points, like "==>".
        return line[at:end], "≤" if end - at == 2 else "⇐"
    return "", ""


def _lines(text):
    """Each line of text, with the index its first character has in text. \\r\\n, \\r and \\n each end a line."""
    start = 0
    for found in LINE_BREAK.finditer(text):
        yield start, text[start:found.start()]
        start = found.end()
    yield start, text[start:]


def _scan(text):
    """Every bracket: its entry for angle_brackets, the ASCII its suggestion replaces, and its context as a message shows it."""
    found = []
    for number, (offset, line) in enumerate(_lines(text), 1):
        for bracket in BRACKET.finditer(line):
            at = bracket.start()
            replaced, suggestion = _arrow(line, at)
            start = max(0, min(at - CONTEXT // 2, len(line) - CONTEXT))
            context = line[start:start + CONTEXT]
            shown = ("…" if start else "") + context + ("…" if start + CONTEXT < len(line) else "")
            found.append(({"char": bracket.group(), "index": offset + at, "line": number, "column": at + 1,
                           "context": context, "suggestion": suggestion}, replaced, shown))
    return found


def _listed(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def angle_brackets(text):
    """Every ASCII < and > in text, in order, as {"char", "index", "line", "column", "context", "suggestion"}.

    index is the 0-based position in text; line and column are 1-based, and column counts characters (code points), so a Chinese character
    is one column. \\r\\n, \\r and \\n each end a line. context is up to 24 characters of the bracket's own line around it, as written.

    suggestion is the one character that replaces the ASCII arrow or comparison the bracket belongs to, or "" for a lone bracket, which is
    better removed or written as a look-alike such as ‹ ›. What it replaces is the bracket with the run of - or = that touches it:
      "->", "-->" become →    "<-", "<--" become ←    "<->", "<-->" become ↔
      "=>", "==>" become ⇒    "<=>", "<==>" become ⇔   "<==" becomes ⇐
      "<=" becomes ≤          ">=" becomes ≥           (a single =; ">==" stays lone)
    So "->" gives one entry, for its >, with suggestion →, and "<->" gives two, one for each bracket, both with suggestion ↔.
    """
    return [entry for entry, _, _ in _scan(text)]


def angle_bracket_message(field, text):
    """YouTube's refusal of < and > in text, saying which character, where and what to write instead; None when text has none.

    field is singular, as the message names it: "title", "description" or "chapter title". For "chapter title" pass the titles one per
    line, and the message names each place by chapter number instead of line. With several brackets it gives their count and the first three.
    """
    found = _scan(text)
    if not found:
        return None
    unit = "chapter" if field == "chapter title" else "line"
    places = [f'"{entry["char"]}" at {unit} {entry["line"]}, column {entry["column"]}, in "{shown}"' for entry, _, shown in found[:3]]
    swaps = list(dict.fromkeys(f'"{replaced}" with "{entry["suggestion"]}"' for entry, replaced, _ in found if entry["suggestion"]))
    lone = sum(1 for entry, _, _ in found if not entry["suggestion"])
    if len(found) == 1:
        advice = f"replace {swaps[0]}" if swaps else f"remove it, or use a look-alike such as {LOOK_ALIKE}"
        return f"YouTube {field}s cannot contain < or >. Found {places[0]}: {advice}."
    located = f"Found {len(found)} of them" + (": " if len(found) <= 3 else ". The first three: ") + "; ".join(places)
    if swaps and lone:
        advice = f"Replace {_listed(swaps)}; remove any other < or >, or use a look-alike such as {LOOK_ALIKE}."
    elif swaps:
        advice = f"Replace {_listed(swaps)}."
    else:
        advice = f"Remove them, or use look-alikes such as {LOOK_ALIKE}."
    return f"YouTube {field}s cannot contain < or >. {located}. {advice}"


def x_overflow(count, limit):
    """How X's weighted count stands against its limit: over is how much to cut (0 when it fits), remaining what is left (negative when over)."""
    return {"count": count, "limit": limit, "over": max(0, count - limit), "remaining": limit - count}


def _counted(number, noun):
    return f"{number} {noun}" + ("" if number == 1 else "s")


def x_overflow_message(count, limit):
    """The part of the sentence after "CrossCast's preflight estimate": what the post comes to, how far over X's limit and how much to cut.

    X counts a Chinese, Japanese or Korean character or a recognized emoji as 2, so the cut is also given in Chinese characters, rounded up.
    """
    over = max(0, count - limit)
    if not over:
        return f"comes to {count}, within X's {limit}, with {limit - count} to spare."
    return (f"comes to {count}, over X's {limit} by {over}: cut at least {over} (X counts Chinese, Japanese and Korean characters and recognized "
            f"emoji as 2, so about {_counted(-(-over // 2), 'Chinese character')} or {_counted(over, 'Latin letter')}).")
