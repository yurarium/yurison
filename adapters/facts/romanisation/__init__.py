#!/usr/bin/env python3
"""How a kana reading becomes Latin script. One entry point, three styles, two kinds of name.

WHY THIS IS ONE FACT. Romanising runs kana to Latin, then capitals, then the punctuation and
width an English reader can read. Before this module the three were assembled at each
call site, and the two call sites did not assemble the same pipeline. `build.py` applied all three;
`romfloor.py` applied the first two. So `ＮＯＡＨ編集部` came out `NOAH Editorial Department` when the
store held a reading and `ＮＯＡＨEditorial Department` when the floor spelled it, and the difference
reached readers as part of `full-width forms in English renderings`.

That is the test for a fact: two places could disagree, and they did.

WHAT THE CALLER STILL DECIDES, and it is one thing. A person's name and a title capitalise
differently, because a grammatical particle cannot occur inside a personal name: 宮原 都 is read
`to`, which is also the particle と, and lower-casing part of somebody's name is worse than
capitalising a particle in a title. The caller says which it has; it does not say how either is
spelled.

WHAT IT DOES NOT OWN. The READING is somebody else's fact, and this module takes one as given and
says nothing about whether it is right or where it divides. See BLINDSPOT.md.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "names"))

import re                                                               # noqa: E402
import unicodedata                                                      # noqa: E402

import kana as _kana                                                    # noqa: E402

STYLES = ("macron", "double", "plain")

PERSON = "person"
TITLE = "title"


def normalise(text):
    """Punctuation and width an English reader can read, without touching letters.

    PUBLIC, BECAUSE A CALLER THAT ASSEMBLES ITS OWN STRING STILL OWES THIS STEP. `build._floored`
    joins floored runs with the raw text between them, and its docstring said it was asking the one
    romaniser while in fact it was assembling a fourth pipeline that stopped here. Anything that
    builds a rendering out of parts finishes with this call.

    FULL-WIDTH LATIN IS A WIDTH AND NOT A SPELLING. `ＮＯＡＨ` and `NOAH` are the same four letters,
    and a reader who asked for English did not ask for the wide ones. This is the step `romfloor`
    was missing, which is why a desk name spelled by the floor kept its full-width letters while the
    same name spelled from a stored reading lost them.
    """
    if not text:
        return text
    try:
        import pass4_analyser as _p4
    except Exception:                                                   # noqa: BLE001
        # THE CALLER build.py REPLACED GUARDED THIS, so the module keeps the guarantee: a missing
        # analyser degrades the punctuation and never fails the build. It is caught rather than
        # checked because the import reaches sudachipy, which is the part that can be absent.
        return text
    return _p4.latinise(text)


#: Script a reading writes as kana or kanji. A word with none of it was never romanised.
_JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uff66-\uff9f]")

#: Punctuation that closes on the word before it, and that opens on the word after it.
_CLOSES = r",.!?:;)\]}…”’"
_OPENS = r"(\[{“‘"


def _as_written(reading, cased, surface=None):
    """`cased` with every word the title writes in Latin letters spelled as the title writes it.

    A TITLE'S OWN ENGLISH IS NOT OURS TO CAPITALISE. SRG!! My sister is a reincarnated elf from a
    game!? romanised as `My Sister Is A Reincarnated Elf From A Game!?`, and Avalon's `Towards the
    happiness, with you.` as `Towards The Happiness , With You .`. Those words were never kana, so
    the casing rule has nothing to say about them.

    THE CASE COMES FROM THE SURFACE AND NOT THE READING, because an analyser's reading lower-cases
    Latin: MURCIÉLAGO is held as `murciélago`. A word the surface does not hold, or a call with no
    surface, keeps the cased form. Matched word for word, which holds because the kana step keeps
    the reading's spacing; where the counts differ the cased string is returned as it was.
    """
    if not surface:
        return cased
    words, out = reading.split(), cased.split(" ")
    if len(words) != len(out):
        return cased
    flat = unicodedata.normalize("NFKC", surface)
    low = flat.lower()
    # READ FORWARD THROUGH THE SURFACE, because a word may occur twice in two cases: `The Town at
    # Three in the Morning` gave its second `the` the first one's capital when each word was looked
    # up from the start.
    got, at = [], 0
    for w, o in zip(words, out):
        if any(c.isalpha() for c in w) and not _JAPANESE.search(w):
            n = unicodedata.normalize("NFKC", w)
            i = low.find(n.lower(), at)
            if i >= 0:
                got.append(flat[i:i + len(n)])
                at = i + len(n)
                continue
        got.append(o)
    return " ".join(got)


#: The counters a title writes after a number, by their first character. A LIST AND NOT A SCRIPT
#: TEST, because any kanji let 2222楠 and 40原 (names) and 2怒る (a verb) through as counters.
#: A counter missing here prints as it did before, spaced or glued; add it when one is seen.
_COUNTER = re.compile(
    "[才歳年月日週時分秒回話巻章幕部期号人名枚本冊杯匹頭個件階位番倍円度点歩夜皿服滴食輪限集"
    "頁代周曲作編発組通票色泊着戦勝敗試問局区丁席面段層羽台機隻軒粒錠袋箱足体首"
    "つヶケ]")
_KANA_START = re.compile(r"^[\u3040-\u30ff]")


def _counted(reading, cased, surface=None):
    """`cased` with each number joined to its counter, `15-sai` and `2016-nen 9-gatsu`.

    A NUMBER AND ITS COUNTER ARE ONE WORD, and the romanisation printed them two ways and neither
    readable: `15Sai` where the reading glued them and `2016 Nen` where it spaced them. The
    counter takes a hyphen and no capital, as Hepburn writes an age or a date.

    ONLY THE SURFACE SAYS WHICH KANA FOLLOWING A NUMBER IS A COUNTER. A reading spells 2で割って
    and 15才 the same way, digits and then kana, and `de` is a particle. A counter is one of
    `_COUNTER` directly after the digits; hiragana words (1いいね), katakana words (10ページ) and
    other kanji (40原) stay as they are. Matched word for word, as `_as_written` is.
    """
    if not surface:
        return cased
    words, out = reading.split(), cased.split(" ")
    if len(words) != len(out):
        return cased
    flat = unicodedata.normalize("NFKC", surface)

    # READ FORWARD THROUGH THE SURFACE, so a number written twice is judged at each place.
    at, got, i = 0, [], 0
    while i < len(words):
        w, o = words[i], out[i]
        # A BRACKET MAY OPEN ON THE NUMBER, `(2016 ネン` and `【4 ガツ`, and it is kept as it came.
        m = re.match(r"^[^\w\s]*(\d+)(.*)$", w)
        body = o.lstrip(_OPENS + "（【「『［〔")
        pre = o[:len(o) - len(body)]
        if not m or not body.startswith(m.group(1)):
            got.append(o)
            i += 1
            continue
        num, rest = m.groups()
        o = body
        hit = re.compile(rf"(?<!\d){num}(?!\d)").search(flat, at)
        counted = bool(hit) and _COUNTER.match(flat, hit.end()) is not None
        if hit:
            at = hit.end()
        if counted and rest and _KANA_START.match(rest) and o.startswith(num):
            tail = o[len(num):]
            got.append(f"{pre}{num}-{tail[:1].lower()}{tail[1:]}")
        elif (counted and not rest and i + 1 < len(words) and _KANA_START.match(words[i + 1])
              and o == num):
            nxt = out[i + 1]
            got.append(f"{pre}{num}-{nxt[:1].lower()}{nxt[1:]}")
            i += 1
        else:
            got.append(pre + o)
        i += 1
    return " ".join(got)


def _closed_up(text, surface=None):
    """`text` with punctuation sitting against its word, the way English prints it.

    A READING IS DIVIDED AT EVERY SYMBOL, so the romanisation printed `Shō to , Rei`, `Curse . :`
    and `( Watashi ni )`. Closing punctuation takes no space before it and an opening bracket none
    after. A full stop, an apostrophe or a hyphen between two words closes up on both sides only
    where the title itself writes them joined, `SSSS.GRIDMAN`, `Girl's` and `AND-ONE!!`, which only
    the surface can say: a reading divides `T.T` and `Rabāzu. Next` the same way, and a hyphen
    standing between a title's two halves is printed spaced.
    """
    if not text:
        return text
    t = re.sub(rf"\s+([{_CLOSES}])", r"\1", text)
    t = re.sub(rf"([{_OPENS}])\s+", r"\1", t)
    if surface:
        flat = unicodedata.normalize("NFKC", surface).lower()

        def join(m):
            a, p, b = m.group(1), m.group(2), m.group(3)
            return f"{a}{p}{b}" if f"{a}{p}{b}".lower() in flat else m.group(0)
        t = re.sub(r"(?<![A-Za-z0-9])([A-Za-z0-9]+)(\.) ([A-Za-z0-9]+)", join, t)
        t = re.sub(r"(?<![A-Za-z0-9])([A-Za-z0-9]+) ?(['’-]) ?([A-Za-z0-9]+)", join, t)
    return t


def _ends_as_written(text, surface, kind):
    """`text` ending in the title's own ! and ?, where the reading dropped them.

    A SOURCE'S READING LEAVES PUNCTUATION OUT, so アイドルビーバック! romanised as `Aidoru Bī Bakku`
    off a reading that is right in every kana. The marks belong to the title, and only the surface
    has them. A romanisation already ending in either mark is the reading's own answer and is left
    alone; a personal name has none to take.
    """
    if not text or not surface or kind != TITLE:
        return text
    flat = unicodedata.normalize("NFKC", surface).replace("\ufe0e", "").replace("\ufe0f", "")
    tail = re.search(r"[!?]+$", flat.rstrip())
    if not tail or re.search(r"[!?]$", text.rstrip()):
        return text
    return text.rstrip() + tail.group(0)


def romanise(reading, style="macron", kind=TITLE, surface=None):
    """A kana reading as Latin script, in one style, capitalised for what it names.

    `style` is one of STYLES and decides only how a long vowel is written (NAMES-PLAN section 8.1).
    `kind` is PERSON or TITLE and decides only whether a particle may be lower-cased.
    `surface` is the name as written, which only says where a full stop joins two words.
    """
    if style not in STYLES:
        raise ValueError(f"style must be one of {STYLES}, not {style!r}")
    if kind not in (PERSON, TITLE):
        raise ValueError(f"kind must be {PERSON!r} or {TITLE!r}, not {kind!r}")
    if not reading:
        return reading
    spelled = _kana.romanise(reading, style)
    cased = _as_written(reading, _kana.title_case(spelled, particles=(kind == TITLE)), surface)
    cased = _counted(reading, cased, surface)
    return _ends_as_written(_closed_up(normalise(cased), surface), surface, kind)


def styles(reading, kind=TITLE, surface=None):
    """All three styles of one reading, which is the shape the build ships to the browser.

    The browser holds all three because the style is the reader's choice and none of the three is
    derivable from the others: Yūri, Yuuri and Yuri all come from the kana and none from each other.
    """
    return {s: romanise(reading, s, kind, surface) for s in STYLES}


def _checks():
    from . import checks as _c
    return _c


#: WHAT THIS FACT CAN BE CHECKED ON, named as `check.py` registers it. Exposed from the entry point
#: because a check is part of a fact's public surface: `adapters/lint/facts.py` refused check.py
#: reaching for the submodule directly, which was correct and is how this got written.
CHECKS = {
    "kana left in a romanisation": lambda ctx: _checks().kana_left_in_a_romanisation(ctx),
}
