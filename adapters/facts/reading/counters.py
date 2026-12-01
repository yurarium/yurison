#!/usr/bin/env python3
"""How a counter is read after a number written in digits.

WHY THIS EXISTS. A counter's first sound changes with the number before it: 1本 is いっぽん,
3本 さんぼん, 2本 にほん. SudachiDict reads a digit as an isolated numeral and the counter after
it from no rule anyone could find. It gives ポン after every number from 1 to 100, カ for 日 after
3 to 9 and after 14 and 24 but ニチ after 2 and 20, and ハナシ for 話 after 4, 5, 7, 14 and 24
where the counter is ワ. So 19日 shipped as `19-ka` and おまけの15話 as `15-hanashi`.

WHAT A ROW IS. A counter, the reading it takes after most numbers, and the readings it takes after
the numbers that change it. The number is judged by how it is SAID LAST: 11本 ends on いち and is
じゅういっぽん, 30本 ends on じゅう, 300本 on ひゃく. 日 is the exception and is judged by the whole
number, because its カ readings (ふつか to とおか, じゅうよっか, はつか, にじゅうよっか) are words
of their own and not a sound change.

WHAT IT DOES NOT CHANGE. A counter missing here keeps the analyser's reading, which for 年, 月,
歳, 巻, 枚 and most others is right because they do not change. The doubling in いっかい belongs to
the number, which is printed as digits, so 回 is カイ after every number and is not listed.
"""
import unicodedata

#: The characters a number is written in: ASCII and full-width digits, and nothing NFKC folds there.
DIGITS = "0123456789０１２３４５６７８９"

#: The way a number ends when it is said: its last digit, or the round unit it ends on.
ROUND = (10, 100, 1000, 10000)

# After 1, 6, 8, 10 and 100 the number ends in a doubled consonant (いっ, ろっ, はっ, じゅっ,
# ひゃっ) and an h-counter hardens to p. After 3 (さん) and the round units ending in ん
# (せん, まん) it voices to b.
_DOUBLED = {1, 6, 8, 10, 100}
_NASAL = {3, 1000, 10000}

#: `counter: (usual, {ending: reading})`.
COUNTERS = {
    "本": ("ホン", {**dict.fromkeys(_DOUBLED, "ポン"), **dict.fromkeys(_NASAL, "ボン")}),
    "匹": ("ヒキ", {**dict.fromkeys(_DOUBLED, "ピキ"), **dict.fromkeys(_NASAL, "ビキ")}),
    "杯": ("ハイ", {**dict.fromkeys(_DOUBLED, "パイ"), **dict.fromkeys(_NASAL, "バイ")}),
    # 分 AND 泊 HARDEN AFTER ん TOO, さんぷん and よんぷん, and do not voice.
    "分": ("フン", dict.fromkeys(_DOUBLED | _NASAL | {4}, "プン")),
    "泊": ("ハク", dict.fromkeys(_DOUBLED | _NASAL | {4}, "パク")),
    "歩": ("ホ", dict.fromkeys(_DOUBLED | {3, 4}, "ポ")),
    "発": ("ハツ", dict.fromkeys(_DOUBLED | {3}, "パツ")),
    "階": ("カイ", dict.fromkeys(_NASAL, "ガイ")),
    "軒": ("ケン", dict.fromkeys(_NASAL, "ゲン")),
    "足": ("ソク", dict.fromkeys(_NASAL, "ゾク")),
    # 話 IS ワ AFTER A NUMBER, and the analyser's ハナシ is the noun "story".
    "話": ("ワ", {}),
}

#: 日 after these numbers is カ, as the day of the month or a count of days: ふつか to とおか and
#: はつか. After any other it is ニチ, except a number past ten ending in 4, which ends on よっか
#: (じゅうよっか, にじゅうよっか, さんじゅうよっか).
_DAYS_KA = {2, 3, 4, 5, 6, 7, 8, 9, 10, 20}


def _day_is_ka(n):
    return n in _DAYS_KA or (n > 10 and n % 10 == 4)
_DAY = ("ニチ", "カ")

#: What may follow a counter inside the analyser's token: 日目, 日間, 日後. Anything else means the
#: token is a word that only opens on the counter's character, 本当 or 分野, and is left alone.
SUFFIXES = ("", "目", "間", "後", "前", "半")


def number(surface):
    """The integer a token of digits writes, half- or full-width, or None.

    ONLY THOSE TWO WIDTHS. NFKC also folds ① and ² to digits, and a circled number is a part
    marker that the title writes as a shape, not a count."""
    if not surface or not all(c in DIGITS for c in surface):
        return None
    return int(unicodedata.normalize("NFKC", surface))


def ending(n):
    """How `n` ends when said: its last digit, or 10, 100, 1000 or 10000 when it is round.

    0 is ゼロ or れい and ends on no sound change, so it answers 0 and every counter keeps its usual
    reading after it."""
    if n == 0:
        return 0
    if n % 10:
        return n % 10
    for unit in ROUND:
        if n % (unit * 10):
            return unit
    return ROUND[-1]


#: Readings the analyser gives a counter that are another word written with the same character.
#: 分 read ブン is the fraction word of 3分の1, chosen by the analyser for 12分のエチュード too.
#: `in_context` decides whether a fraction is meant before this is used.
_OTHER_WORD = {"分": ("ブン",)}


def _usual_forms(counter):
    if counter == "日":
        return _DAY
    usual, after = COUNTERS[counter]
    return (usual, *set(after.values()), *_OTHER_WORD.get(counter, ()))


def counted(n, surface, reading):
    """`reading`, the analyser's kana for a token `surface` that follows the number `n`, with the
    counter it opens on read as it is after `n`.

    The token may run past the counter into one of SUFFIXES, 日間 or 日目, and the rest of its
    reading is kept. A token that does not open on a listed counter, or whose reading does not open
    on any form of it, is returned unchanged rather than guessed at.
    """
    if n is None or not surface or not reading:
        return reading
    c = surface[0]
    if surface[1:] not in SUFFIXES:
        return reading
    if c == "日":
        want = _DAY[1] if _day_is_ka(n) else _DAY[0]
    elif c in COUNTERS:
        usual, after = COUNTERS[c]
        want = after.get(ending(n), usual)
    else:
        return reading
    # THE LONGEST FORM FIRST, so ニチ is not mistaken for a reading that merely opens on ニ.
    for form in sorted(_usual_forms(c), key=len, reverse=True):
        if reading.startswith(form):
            return want + reading[len(form):]
    # SUDACHI'S ハナシ IS NOT A FORM OF THE COUNTER, it is the other word, so it is replaced whole
    # when the token is the counter alone.
    if c == "話" and surface == "話":
        return want
    return reading


#: What may sit inside a number between its digit groups: 2.5, 1,000. A counter after one of these
#: is judged by the whole number, which a token at a time cannot see, so it is left as read.
_INSIDE_A_NUMBER = ".．,，"


def in_context(surfaces, readings):
    """`readings`, one per token, with every counter read after the number in front of it.

    `surfaces` and `readings` are parallel lists for one string as the analyser cut it; an entry
    that is not a token (a compound the caller read itself) is None in both. The neighbours decide
    two things one token cannot:

    A NUMBER IS WHOLE ONLY WHERE NOTHING JOINS IT TO THE ONE BEFORE. 1.6分 is cut 1 / . / 6 / 分,
    and the 6 alone would give プン where いってんろくふん is meant.

    分 BEFORE の AND A NUMBER IS A FRACTION, 3分の1, and its ブン is right. Anywhere else after a
    number 分 is minutes, which is how 12分のエチュード, A Twelve-Minute Étude, is read.
    """
    out = list(readings)
    for i, (surf, r) in enumerate(zip(surfaces, readings)):
        if i == 0 or surf is None or r is None:
            continue
        before = surfaces[i - 2] if i >= 2 else None
        if before and before in _INSIDE_A_NUMBER and i >= 3 and number(surfaces[i - 3]) is not None:
            continue
        if (surf == "分" and i + 2 < len(surfaces) and surfaces[i + 1] == "の"
                and number(surfaces[i + 2] or "") is not None):
            continue
        out[i] = counted(number(surfaces[i - 1]), surf, r)
    return out


def counter_rules_source():
    """This module's source, for a cache keyed on how readings are made (`renderer_fingerprint`)."""
    import inspect
    import sys
    return inspect.getsource(sys.modules[__name__])
