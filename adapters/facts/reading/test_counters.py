#!/usr/bin/env python3
"""counters: a counter read as it is after the number in front of it.

COVERS = ['adapters/facts/reading/counters.py']

THE FAULT THIS IS FOR. SudachiDict reads a counter after a digit without regard to the digit, so
19日 shipped as `19-ka`, 32日目 as `32-kame` and おまけの15話 as `15-hanashi`.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import testkit                                                          # noqa: E402
from facts.reading import counters as c                                 # noqa: E402


def main(s):
    s.eq(c.number("15"), 15, "digits are a number")
    s.eq(c.number("１５"), 15, "full-width digits too")
    s.eq(c.number("十五"), None, "a kanji numeral is the analyser's to read")
    s.eq([c.ending(n) for n in (1, 11, 30, 300, 3000, 20000)], [1, 1, 10, 100, 1000, 10000],
         "a number ends on what is said last")

    # ── 日 is judged by the whole number ───────────────────────────────────────────────────────
    s.eq(c.counted(19, "日", "カ"), "ニチ", "19日 is じゅうくにち")
    s.eq(c.counted(5, "日", "カ"), "カ", "5日 is いつか")
    s.eq(c.counted(20, "日", "ニチ"), "カ", "20日 is はつか")
    s.eq(c.counted(24, "日", "カ"), "カ", "24日 is にじゅうよっか")
    s.eq(c.counted(32, "日", "カ"), "ニチ", "32日 is さんじゅうににち")
    s.eq(c.counted(32, "日目", "カメ"), "ニチメ", "and the rest of a longer token is kept")
    s.eq(c.counted(7, "日間", "カカン"), "カカン", "7日間 is なのかかん")
    s.eq(c.counted(11, "日間", "カカン"), "ニチカン", "11日間 is じゅういちにちかん")

    # ── a sound change follows the last thing said ─────────────────────────────────────────────
    s.eq(c.counted(3, "本", "ポン"), "ボン", "3本 is さんぼん")
    s.eq(c.counted(2, "本", "ポン"), "ホン", "2本 is にほん")
    s.eq(c.counted(11, "本", "ポン"), "ポン", "11本 is じゅういっぽん")
    s.eq(c.counted(3, "本目", "ポンメ"), "ボンメ", "3本目 is さんぼんめ")
    s.eq(c.counted(3, "分", "フン"), "プン", "3分 is さんぷん")
    s.eq(c.counted(5, "分", "フン"), "フン", "5分 is ごふん")
    s.eq(c.counted(3, "階", "カイ"), "ガイ", "3階 is さんがい")

    # ── 話 is the counter, not the noun ────────────────────────────────────────────────────────
    s.eq(c.counted(15, "話", "ハナシ"), "ワ", "15話 is じゅうごわ")
    s.eq(c.counted(3, "話", "ワ"), "ワ", "and where the analyser had it right it stays")

    # ── what is not listed is left alone ───────────────────────────────────────────────────────
    s.eq(c.counted(15, "才", "サイ"), "サイ", "a counter that does not change")
    s.eq(c.counted(40, "原", "ハラ"), "ハラ", "a word that is not a counter")
    s.eq(c.counted(None, "本", "ホン"), "ホン", "no number, nothing to agree with")
    s.eq(c.counted(3, "本当", "ホントウ"), "ホントウ", "a word opening on a counter's character")

    # ── review fixes ───────────────────────────────────────────────────────────────────────────
    s.eq(c.number("①"), None, "a circled number is a part marker, not a count")
    s.eq(c.number("²"), None, "nor is a superscript")
    s.eq(c.ending(0), 0, "0 ends on no sound change")
    s.eq(c.counted(0, "本", "ポン"), "ホン", "so 0本 keeps the usual reading")
    s.eq(c.counted(34, "日間", "ニチカン"), "カカン", "34日間 is さんじゅうよっかかん")
    s.eq(c.counted(44, "日", "ニチ"), "カ", "44日 is よんじゅうよっか")
    s.eq(c.counted(12, "分", "ブン"), "フン", "分 after a number is minutes")

    # ── the neighbours ─────────────────────────────────────────────────────────────────────────
    s.eq(c.in_context(["12", "分", "の", "エチュード"], ["イチニ", "ブン", "ノ", "エチュード"]),
         ["イチニ", "フン", "ノ", "エチュード"], "12分のエチュード is twelve minutes")
    s.eq(c.in_context(["3", "分", "の", "1"], ["サン", "ブン", "ノ", "イチ"]),
         ["サン", "ブン", "ノ", "イチ"], "3分の1 is a fraction and keeps ブン")
    s.eq(c.in_context(["1", ".", "6", "分"], ["イチ", "テン", "ロク", "フン"]),
         ["イチ", "テン", "ロク", "フン"], "1.6分 is not judged on the 6")
    s.eq(c.in_context(["3", "本"], ["サン", "ポン"]), ["サン", "ボン"], "a plain number still is")
    s.eq(c.in_context([None, "本"], ["サン", "ポン"]), ["サン", "ポン"], "a compound before is no number")


if __name__ == "__main__":
    raise SystemExit(testkit.run(main, pathlib.Path(__file__).name))
