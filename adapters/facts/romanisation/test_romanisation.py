#!/usr/bin/env python3
"""facts/romanisation: kana to Latin, one entry point.

COVERS = ['adapters/facts/romanisation/__init__.py',
          'adapters/facts/romanisation/checks.py']

Most cases here are a wrong spelling this project shipped, kept because a romaniser fails silently:
it returns something that looks like a word whether or not it is the right one.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "names"))
import testkit                                                          # noqa: E402
from facts import romanisation as r                                     # noqa: E402


def main(s):
    as_written(s)
    # THE THREE STYLES DISAGREE ABOUT ONE THING, which is how a long vowel is written. Anything
    # else differing between them is a fault, and this is the shape the browser ships.
    s.eq(r.romanise("ユウリ", "macron"), "Yūri", "macron writes a long vowel with a macron")
    s.eq(r.romanise("ユウリ", "double"), "Yuuri", "double writes it doubled")
    s.eq(r.romanise("ユウリ", "plain"), "Yuri", "plain drops the length")
    s.eq(set(r.styles("ユウリ")), set(r.STYLES), "styles() answers in all three")

    # THE PLAIN STYLE REMOVES A DIACRITIC, and いい has none to remove. Niina lost an i and became
    # Nina, which is a different name.
    s.eq(r.romanise("ニイナ", "plain"), "Niina", "plain keeps both i of いい")

    # AN APOSTROPHE INSIDE A NAME SURVIVES CAPITALISATION. Shin'ichi, never Shin'Ichi.
    s.check("'" in r.romanise("シンイチ", "macron", r.PERSON), "an internal apostrophe is kept")
    s.check("Ichi" not in r.romanise("シンイチ", "macron", r.PERSON),
            "and the letter after it is not capitalised")

    # A PERSONAL NAME HOLDS NO GRAMMATICAL PARTICLE. 宮原 都 reads `to`, which is also the particle
    # と, and lower-casing part of somebody's name is worse than capitalising a particle in a title.
    s.eq(r.romanise("ミヤハラ ト", "macron", r.PERSON), "Miyahara To",
         "a person's name capitalises every part")
    s.check(r.romanise("ユリ ノ ハナ", "macron", r.TITLE) != r.romanise("ユリ ノ ハナ", "macron", r.PERSON),
            "a title and a person are cased differently, which is the only thing kind decides")

    # FULL-WIDTH LATIN IS A WIDTH AND NOT A SPELLING. This is the case the two call sites disagreed
    # about: the build folded it and the floor did not, so `ＮＯＡＨ編集部` reached readers both as
    # `NOAH Editorial Department` and as `ＮＯＡＨEditorial Department`.
    s.eq(r.romanise("ＮＯＡＨ"), "NOAH", "full-width Latin folds to the same four letters")
    s.check("Ｍ" not in r.romanise("マンガタイムキララＭＡＸ"), "and folds inside a longer string")

    # A STYLE OR A KIND NOBODY OFFERS IS AN ERROR, not a silent fallback to macron. A caller that
    # passes 'hepburn' has a bug and should hear about it.
    for bad in ("hepburn", "MACRON", ""):
        try:
            r.romanise("ユリ", bad)
            s.check(False, f"style {bad!r} is refused")
        except ValueError:
            s.check(True, f"style {bad!r} is refused")
    try:
        r.romanise("ユリ", "macron", "organisation")
        s.check(False, "an unknown kind is refused")
    except ValueError:
        s.check(True, "an unknown kind is refused")

    # EMPTY IN, EMPTY OUT. The build asks for a rendering of every record it holds, including the
    # ones with no reading, and a crash there would be a fault in this module and not in the data.
    for empty in ("", None):
        s.eq(r.romanise(empty), empty, f"{empty!r} passes through")


    # THE CHECK THAT BELONGS TO THIS FACT, exercised on a context built here rather than on the
    # real one, so the assertion is about the check and not about today's data.
    from facts.romanisation import checks as c
    clean = {"names_shipped": {"authors": {"x": {"romaji": {"macron": "Yasuda Kosuke"}}}}}
    s.eq(c.kana_left_in_a_romanisation(clean), 0, "a clean romanisation counts nothing")
    for bad in ("Nishisawa 5 ミリ", "RDー Sounds", "takeヶhara"):
        ctx = {"names_shipped": {"authors": {"x": {"romaji": {"macron": bad}}}}}
        s.eq(c.kana_left_in_a_romanisation(ctx), 1, f"{bad!r} is counted")
    # IT READS THE FINISHED STRING and shares no table with the romaniser, which is the whole
    # reason it can catch the romaniser being wrong.
    s.check(c.KANA_ANY.search("ミ") and not c.KANA_ANY.search("Mi"),
            "the pattern asks about the character and not about a mora table")
    s.eq(c.kana_left_in_a_romanisation({"names_shipped": {}}), 0, "an empty context counts nothing")

    # IT LOOKS AT EVERY KIND THE FILE SHIPS. Scoping it to authors alone would have missed the
    # composed credit lines, which is where the one live case is.
    for kind in ("titles", "authors", "publishers", "credit_parts", "phrases"):
        ctx = {"names_shipped": {kind: {"x": {"romaji": {"macron": "ミ"}}}}}
        s.eq(c.kana_left_in_a_romanisation(ctx), 1, f"{kind} is looked at")


def as_written(s):
    # A TITLE'S OWN ENGLISH KEEPS ITS CASE, taken from the surface because a reading may lower-case it.
    rd = "SRG!!   My   sister   is   a   game!? ～ ゲーム カラ テンセイ ～"
    sf = "SRG!! My sister is a game!?～ゲームから転生～"
    s.eq(r.romanise(rd, surface=sf), "SRG!! My sister is a game!? ~ Gēmu kara Tensei ~",
         "the English half reads as the title writes it")
    s.eq(r.romanise(rd), "SRG!! My Sister Is A Game!? ~ Gēmu kara Tensei ~",
         "and with no surface nothing says how it is written, so it is cased as before")
    s.eq(r.romanise("murciélago - ムルシエラゴ -", surface="MURCIÉLAGO-ムルシエラゴ-"),
         "MURCIÉLAGO - Murushierago -", "a reading that lower-cased the Latin takes the surface's case")
    s.eq(r.romanise("The Town at Three in the Morning ゴゼン", surface="The Town at Three in the Morning 午前"),
         "The Town at Three in the Morning Gozen", "a word written twice in two cases keeps each its own")
    s.eq(r.romanise("murciélago", surface="何か別の"), "Murciélago",
         "a word the surface does not hold is cased by the rule")

    # PUNCTUATION SITS AGAINST ITS WORD.
    s.eq(r.romanise("ショー ト 、 レイ", surface="しょーと、れい"), "Shō to, Rei", "no space before a comma")
    s.eq(r.romanise("カレシ ノ オンナトモダチ ( ワタシ ニ )"), "Kareshi no Onnatomodachi (Watashi ni)",
         "none inside a bracket, and the surface is not needed for that")
    s.eq(r.romanise("Avalon : Towards the happiness , with you . : コウフク",
                    surface="Avalon:Towards the happiness, with you.:幸福"),
         "Avalon: Towards the happiness, with you.: Kōfuku", "nor before a colon or a full stop")

    # A FULL STOP, APOSTROPHE OR HYPHEN JOINS TWO WORDS ONLY WHERE THE TITLE JOINS THEM.
    s.eq(r.romanise("SSSS . GRIDMAN コミック", surface="SSSS.GRIDMANコミック"), "SSSS.GRIDMAN Komikku",
         "SSSS.GRIDMAN is one word")
    s.eq(r.romanise("T . T ラバーズ 。", surface="T.Tラバーズ。"), "T.T Rabāzu.", "and so is T.T")
    s.eq(r.romanise("Girl ' s Best Time .", surface="Girl's Best Time."), "Girl's Best Time.",
         "an apostrophe the title writes inside a word")
    s.eq(r.romanise("AND - ONE !!", surface="AND-ONE!!"), "AND-ONE!!", "a hyphen likewise")
    s.eq(r.romanise("Long way to go - メイド", surface="Long way to go-メイド"), "Long way to go - Meido",
         "a hyphen between a title's two halves stays spaced")
    s.eq(r.romanise("T . ラバーズ", surface="T. ラバーズ"), "T. Rabāzu", "and a full stop the title spaces stays spaced")

    # A TITLE'S CLOSING ! AND ? ARE ITS OWN, where a source's reading left them out.
    s.eq(r.romanise("アイドル ビー バック", surface="アイドルビーバック!"), "Aidoru Bī Bakku!",
         "a dropped exclamation mark comes back from the title")
    s.eq(r.romanise("カクノ ウサギ ワ ユメ", surface="角野兎は夢?"), "Kakuno Usagi wa Yume?", "and a question mark")
    s.eq(r.romanise("チ モ ナミダ モ アル!!", surface="血も涙もある‼\ufe0e"), "Chi mo Namida mo Aru!!",
         "a reading that ends in the marks already keeps its own")
    s.eq(r.romanise("アイドル ビー バック", surface="アイドルビーバック"), "Aidoru Bī Bakku",
         "a title with no closing mark gains none")
    s.eq(r.romanise("ミヤハラ ミヤコ", kind=r.PERSON, surface="宮原都!"), "Miyahara Miyako",
         "and a personal name takes none")

    # A NUMBER AND ITS COUNTER ARE ONE WORD, glued in the reading or spaced.
    s.eq(r.romanise("15サイ", surface="15才"), "15-sai", "an age")
    s.eq(r.romanise("2016 ネン 9 ガツ ゴウ", surface="2016年9月号"), "2016-nen 9-gatsu Gō",
         "a spaced reading joins the same way")
    s.eq(r.romanise("ソノ コ ノ 2ツ ウエ", surface="その子の2つ上"), "Sono Ko no 2-tsu Ue",
         "つ is a counter")
    s.eq(r.romanise("エイティエイト ヲ 2 デ ワッテ", surface="エイティエイトを2で割って"),
         "Eitieito o 2 de Watte", "a particle after a number is not a counter")
    s.eq(r.romanise("キョウ ノ 10 ページ", surface="今日の10ページ"), "Kyō no 10 Pēji",
         "nor is a katakana word")
    s.eq(r.romanise("10 ページ ノ 3 フン", surface="10ページの3分"), "10 Pēji no 3-fun",
         "each number is judged where it stands")
    s.eq(r.romanise("（2016 ネン 8 ガツ）", surface="(2016年8月)"), "(2016-nen 8-gatsu)",
         "a bracket the reading glues to the number")
    s.eq(r.romanise("40 ハラ", surface="40原"), "40 Hara", "a kanji that is not a counter stays apart")
    s.eq(r.romanise("2 オコル アネ", surface="2怒る姉"), "2 Okoru Ane", "and so does a verb")
    s.eq(r.romanise("15サイ"), "15Sai", "and with no surface nothing says it is a counter")


if __name__ == "__main__":
    raise SystemExit(testkit.run(main, pathlib.Path(__file__).name))
