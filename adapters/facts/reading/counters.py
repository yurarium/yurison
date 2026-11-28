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

#: 日 after these numbers is カ, as the day of the month or a count of days. After any other it is ニチ.
_DAYS_KA = {2, 3, 4, 5, 6, 7, 8, 9, 10, 14, 20, 24}
_DAY = ("ニチ", "カ")

#: What may follow a counter inside the analyser's token: 日目, 日間, 日後. Anything else means the
#: token is a word that only opens on the counter's character, 本当 or 分野, and is left alone.
SUFFIXES = ("", "目", "間", "後", "前", "半")


def number(surface):
    """The integer a token of digits writes, half- or full-width, or None."""
    if not surface:
        return None
    flat = unicodedata.normalize("NFKC", surface)
    return int(flat) if flat.isascii() and flat.isdigit() else None


def ending(n):
    """How `n` ends when said: its last digit, or 10, 100, 1000 or 10000 when it is round."""
    if n % 10:
        return n % 10
    for unit in ROUND:
        if n % (unit * 10):
            return unit
    return ROUND[-1]


def _usual_forms(counter):
    if counter == "日":
        return _DAY
    usual, after = COUNTERS[counter]
    return (usual, *set(after.values()))


def counted(n, surface, reading):
    """`reading`, the analyser's kana for a token `surface` that follows the number `n`, with the
    counter it opens on read as it is after `n`.

    The token may run past the counter into one of SUFFIXES, 日間 or 日目, and the rest of its
    reading is kept. A token
    that does not open on a listed counter, or whose reading does not open on any form of it, is
    returned unchanged rather than guessed at.
    """
    if n is None or not surface or not reading:
        return reading
    c = surface[0]
    if surface[1:] not in SUFFIXES:
        return reading
    if c == "日":
        want = _DAY[1] if n in _DAYS_KA else _DAY[0]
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
