#!/usr/bin/env python3
"""Split a text into sentences or paragraphs and check that each one was reviewed.

The script does not judge the writing. It lists every sentence or paragraph
with an id, then reads the reviewer's answers and reports anything that was
missed or flagged. It also writes the brief for the cold read, so that the
reader with no context receives the text and nothing else. Works on English,
Chinese and mixed Markdown. Needs only the Python standard library (3.8 or
newer).

    sentences.py list FILE [--paragraphs]
    sentences.py check FILE ANSWERS --pass {select,sentence,paragraph}
    sentences.py brief FILE [--questions QUESTIONS]

Exit codes for check: 0 complete with nothing flagged, 1 complete with flags,
2 incomplete or invalid.
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path

LINKS = {
    "start", "cause", "result", "contrast", "condition", "example", "detail",
    "background", "sequence", "restatement", "none", "n/a",
}
# Number of "|"-separated answers expected after the id.
FIELDS = {"select": 2, "sentence": 4, "paragraph": 3}

ABBREVIATIONS = {
    "e.g", "i.e", "al", "cf", "vs", "dr", "mr", "mrs", "ms", "prof", "st",
    "fig", "eq", "no", "vol", "p", "pp", "ch", "sec", "ed", "eds", "approx",
}
CJK = re.compile(r"[　-〿㐀-䶿一-鿿＀-￯]")
PROTECTED = re.compile(r"`[^`]*`|https?://[^\s)>\]，。；、]+|\]\([^)]*\)")
TERMINATOR = re.compile(r"[。！？!?]+|\.+")
CLOSERS = "”’」』）》】〉)]\"*"
CONTINUES = "，、；：,;:"
OPENERS = "“‘「『\""

FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+")
RULE = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
ITEM = re.compile(r"^\s*(?:[-*+•]\s+|\d{1,3}[.)]\s+|\d{1,3}、\s*)")
TABLE_RULE = re.compile(r"^[\s|:\-]+$")

BRIEF = """\
You have been handed the text below and nothing else. You do not know who wrote
it, why, or what work lies behind it. Read it only as it stands.

Rules:
- Do not open files, search, browse or use any tool. Work only from the text
  below.
- Do not fill gaps with guesses about what the writer probably meant. General
  knowledge that any educated reader has is fine; anything specific to this
  text's subject that the text does not say is a gap.
- Saying that you did not understand something is the useful answer here. Do
  not smooth it over.
- Answer in the language of the text.
{questions}
Report, in this order:

1. The framework you see. In a few sentences: what the text is organised
   around, what it is trying to answer, and how its parts relate. Describe only
   what you can see in the text.
2. Paragraph by paragraph. For each paragraph, in order, quote its first few
   words, then say in your own words what it tells you. Where you cannot, write
   "not understood" and say why.
3. Named things. List every specific thing the text names: an experiment, a
   design, a test, a concept, a dataset, a measure, a policy, a document, an
   abbreviation, a person or a group. For each, answer three questions from the
   text alone: what is it; how was it done or how does it work; what is it for
   here. After each answer, quote the words of the text that give it, or write
   "not in the text".
{question_task}{verdict}. Verdict. Did you understand the text: yes, partly or no. Then list every
   place you did not understand or had to guess, each with the words of the
   text it concerns.

-----BEGIN TEXT-----
{text}
-----END TEXT-----
"""

QUESTIONS = """
The person this text was written for asked these questions, in their own words:

{lines}
"""

QUESTION_TASK = """4. The reader's questions. For each question above, give the answer you take
   from the text and quote the words that give it, or write "not answered".
"""


def brief(text, questions=""):
    """Return the prompt for the cold reader: fixed instructions and the text."""
    asked = [q.strip() for q in questions.splitlines() if q.strip()]
    lines = "\n".join("%d. %s" % (n, q) for n, q in enumerate(asked, 1))
    return BRIEF.format(
        questions=QUESTIONS.format(lines=lines) if asked else "",
        question_task=QUESTION_TASK if asked else "",
        verdict=5 if asked else 4,
        text=text.strip(),
    )


# --- splitting -------------------------------------------------------------

def join_lines(lines):
    """Join hard-wrapped lines, without adding spaces between CJK characters."""
    out = ""
    for line in (l.strip() for l in lines):
        if not line:
            continue
        if out and not (CJK.match(out[-1]) and CJK.match(line[0])):
            out += " "
        out += line
    return out


def parse_blocks(text):
    """Return [(kind, [text, ...]), ...] for the blocks of a Markdown text."""
    blocks = []
    lines = text.splitlines()
    kind, parts = None, []

    def flush():
        nonlocal kind, parts
        if kind:
            joined = [join_lines(p) for p in parts]
            joined = [j for j in joined if j]
            if joined:
                # A list whose items are separated by blank lines is one list.
                if kind == "list" and blocks and blocks[-1][0] == "list":
                    blocks[-1][1].extend(joined)
                else:
                    blocks.append((kind, joined))
        kind, parts = None, []

    i = 0
    while i < len(lines):
        line = lines[i]
        fence = FENCE.match(line)
        if fence:
            flush()
            body = [line]
            i += 1
            while i < len(lines):
                body.append(lines[i])
                i += 1
                if body[-1].strip().startswith(fence.group(1)):
                    break
            blocks.append(("code", ["\n".join(body)]))
            continue
        if line.lstrip().startswith(">"):
            flush()
            quoted = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                quoted.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            blocks.extend(parse_blocks("\n".join(quoted)))
            continue
        i += 1
        if not line.strip() or RULE.match(line):
            flush()
        elif HEADING.match(line):
            flush()
            blocks.append(("heading", [HEADING.sub("", line).strip()]))
        elif line.lstrip().startswith("|"):
            if kind != "table":
                flush()
                kind = "table"
            if not TABLE_RULE.match(line):
                parts.append([line])
        elif ITEM.match(line):
            if kind != "list":
                flush()
                kind = "list"
            parts.append([ITEM.sub("", line)])
        elif kind in ("list", "paragraph"):
            parts[-1].append(line)
        else:
            flush()
            kind, parts = "paragraph", [[line]]
    flush()
    return blocks


def _ends_sentence(text, start, mark, end):
    """Is the punctuation `mark`, with closers ending at `end`, a boundary?"""
    run = mark.group()
    sentence = text[start:end]
    rest = text[end:]
    after = rest.lstrip()
    if not after:
        return True
    if rest[0] in CONTINUES:
        return False
    # Inside a bracket that closes later in the same text.
    for left, right in (("（", "）"), ("(", ")")):
        if text.count(left) == text.count(right) and sentence.count(left) > sentence.count(right):
            return False
    closed_quote = any(c in "”’」』\"" for c in text[mark.end():end])
    if closed_quote and (rest[0] in OPENERS or (run[-1] in "！？!?" and CJK.match(rest[0]))):
        return False
    closed_bracket = any(c in "）)" for c in text[mark.end():end])
    if closed_bracket and sentence.lstrip()[0] not in "（(" and not rest[0].isspace():
        return False
    if run[0] in "。！？":
        return True
    if run[0] in "!?":
        return rest[0].isspace() or bool(CJK.match(rest[0]))
    # A full stop.
    if not rest[0].isspace() or after[0].islower():
        return False
    word = re.search(r"([A-Za-z.]+|\d+)$", text[start:mark.start()])
    if word and len(run) == 1:
        token = word.group(1)
        if token.lower() in ABBREVIATIONS:
            return False
        if len(token) == 1 and token.isupper() and token != "I":
            return False
        if token.isdigit() and text[start:mark.start()].strip() == token:
            return False
    return True


def split_sentences(text):
    protected = [m.span() for m in PROTECTED.finditer(text)]
    sentences, start = [], 0
    for mark in TERMINATOR.finditer(text):
        if mark.start() < start or any(a <= mark.start() < b for a, b in protected):
            continue
        end = mark.end()
        while end < len(text) and text[end] in CLOSERS:
            so_far = text[start:end]
            # A straight quote or asterisk only closes if one is open.
            if text[end] == '"' and so_far.count('"') % 2 == 0:
                break
            if text[end] == "*" and so_far.count("*") % 4 == 0:
                break
            end += 1
        if _ends_sentence(text, start, mark, end):
            sentences.append(text[start:end].strip())
            start = end
    if text[start:].strip():
        sentences.append(text[start:].strip())
    return sentences


def units(text, paragraphs=False):
    """Return [(id, paragraph number, kind, text), ...].

    An id depends on a sentence and the one before it, not on its position. If
    another part of the text changes, answers already given stay valid.
    """
    pieces = []
    for p, (kind, parts) in enumerate(parse_blocks(text), 1):
        if paragraphs:
            if kind not in ("heading", "code", "table"):
                pieces.append((p, kind, "\n".join(parts)))
            continue
        for part in parts:
            whole = kind in ("code", "table", "heading")
            pieces += [(p, kind, t) for t in ([part] if whole else split_sentences(part))]
    out, seen, before = [], {}, ""
    for p, kind, piece in pieces:
        uid = hashlib.sha256((before + "\0" + piece).encode("utf-8")).hexdigest()[:5]
        seen[uid] = seen.get(uid, 0) + 1
        if seen[uid] > 1:
            uid += "-%d" % seen[uid]
        out.append((uid, p, kind, piece))
        before = piece
    return out


# --- checking --------------------------------------------------------------

def read_answers(text, which):
    """Return ({id: [answers]}, [errors])."""
    answers, errors = {}, []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("```"):
            continue
        cells = [c.strip() for c in line.split("|")]
        if cells[0] == "id":
            continue
        uid, values = cells[0], cells[1:]
        want = FIELDS[which]
        if len(values) != want:
            errors.append("line %d: expected %d answers after the id, found %d" % (n, want, len(values)))
        elif any(v == "" for v in values):
            errors.append("line %d: empty answer" % n)
        elif uid in answers:
            errors.append("line %d: %s is answered twice" % (n, uid))
        elif which == "select" and values[0].lower() not in ("keep", "drop"):
            errors.append("line %d: say keep or drop, not '%s'" % (n, values[0]))
        elif which == "sentence" and values[1].lower() not in LINKS:
            errors.append("line %d: unknown link '%s'" % (n, values[1]))
        elif which == "sentence" and values[3].strip().lower() == "same":
            errors.append("line %d: after 'same:' say what you compared it with (a page, a line, the original wording)" % n)
        else:
            answers[uid] = values
    return answers, errors


def same_with_evidence(value):
    """A facts answer of 'same' must say what it was compared with."""
    head, _, evidence = value.partition(":")
    return head.strip().lower() == "same" and bool(evidence.strip())


def problems(values, which, kind):
    low = [v.lower() for v in values]
    found = []
    if which == "sentence":
        if low[0] == "none":
            found.append("serves none of the reader's questions")
        if low[1] == "none":
            found.append("no clear link to the sentence before")
        if low[1] == "n/a" and kind == "paragraph":
            found.append("link not given")
        if low[1] == "restatement":
            found.append("repeats what was just said")
        if low[2] not in ("-", "none", "n/a"):
            found.append("unclear: " + values[2])
        if low[3] != "n/a" and not same_with_evidence(values[3]):
            found.append("facts: " + values[3])
    elif which == "paragraph":
        if low[0] == "several":
            found.append("says more than one thing")
        if low[1] == "none":
            found.append("answers none of the reader's questions")
        if low[2] == "none":
            found.append("does not follow from the paragraph before")
    return found


def check(text, answer_text, which):
    """Return (exit code, report)."""
    items = units(text, paragraphs=(which == "paragraph"))
    answers, errors = read_answers(answer_text, which)
    noun = "paragraph" if which == "paragraph" else "sentence"
    out = []

    known = {u[0] for u in items}
    missing = [u for u in items if u[0] not in answers]
    stray = [a for a in answers if a not in known]
    if not items:
        errors.append("the text is empty")
    out += ["Error: " + e for e in errors]
    out += ["Not checked: %s  %s" % (u[0], u[3]) for u in missing]
    if stray:
        out.append("Ignored %d answers for %ss no longer in the text." % (len(stray), noun))
    out.append("%d of %d %ss checked." % (len(items) - len(missing), len(items), noun))
    if errors or missing:
        return 2, "\n".join(out)

    if which == "select":
        dropped = [u for u in items if answers[u[0]][0].lower() == "drop"]
        out.append("Kept %d, dropped %d." % (len(items) - len(dropped), len(dropped)))
        return 0, "\n".join(out)

    flagged = [(u, problems(answers[u[0]], which, u[2])) for u in items]
    flagged = [(u, f) for u, f in flagged if f]
    if not flagged:
        out.append("Nothing flagged.")
        return 0, "\n".join(out)
    out.append("%d flagged:" % len(flagged))
    last = None
    for u, found in flagged:
        if u[1] != last and which == "sentence":
            out.append("\nParagraph %d" % u[1])
        last = u[1]
        out.append("  %s  %s" % (u[0], u[3]))
        out += ["      - " + f for f in found]
    return 1, "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("list", help="list the sentences or paragraphs of a text")
    p.add_argument("file")
    p.add_argument("--paragraphs", action="store_true")
    p = sub.add_parser("check", help="check that every sentence or paragraph was reviewed")
    p.add_argument("file")
    p.add_argument("answers")
    p.add_argument("--pass", dest="which", required=True, choices=sorted(FIELDS))
    p = sub.add_parser("brief", help="write the prompt for the cold reader")
    p.add_argument("file")
    p.add_argument("--questions", help="file with the reader's own questions, one per line")
    args = parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        text = Path(args.file).read_text(encoding="utf-8-sig")
        answers = Path(args.answers).read_text(encoding="utf-8-sig") if args.command == "check" else ""
        asked = Path(args.questions).read_text(encoding="utf-8-sig") if getattr(args, "questions", None) else ""
    except OSError as error:
        print("Error: %s" % error, file=sys.stderr)
        return 2

    if args.command == "brief":
        if not text.strip():
            print("Error: the text is empty", file=sys.stderr)
            return 2
        print(brief(text, asked), end="")
        return 0
    if args.command == "list":
        last = None
        for uid, p, kind, piece in units(text, args.paragraphs):
            if p != last and not args.paragraphs:
                print("%sParagraph %d (%s)" % ("\n" if last else "", p, kind))
            last = p
            print("%s | %s" % (uid, piece))
        return 0
    code, report = check(text, answers, args.which)
    print(report)
    return code


if __name__ == "__main__":
    sys.exit(main())
