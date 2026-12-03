#!/usr/bin/env python3
"""naming/integrate.py: the job's answers become curated entries only when a person's would.

COVERS = ['adapters/naming/integrate.py']
"""
import pathlib
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit                                                          # noqa: E402
import integrate as ni                                                  # noqa: E402

TEXT = """titles:
  "既にある":
    en: "Already"
    basis: translated
    source: yurarium
    source_kind: derived
    reviewed: '2026-10-01'
    note: >-
      Named before.

authors:
  "誰か":
    en: "Someone"
"""
NOTE = "The platform page gives the English title on its logo, so it is the work's own name."


def main(s):
    official = {"key": "星の本", "en": "Star Book", "basis": "official-jp", "source_kind": "platform",
                "source_url": "https://comic-walker.com/detail/KC_1", "translation": "The Book of Stars",
                "translation_note": "星 is star and 本 a book, joined by の.", "note": NOTE}
    ours = {"key": "月の本", "en": "The Moon Book", "basis": "translated", "source_kind": "derived",
            "note": "月 is the moon and 本 a book; the page describes a diary kept by moonlight."}
    asked = {"星の本", "月の本", "既にある", "黙る"}
    text, written, refused = ni.integrate(TEXT, [official, ours, {**ours, "key": "既にある"}],
                                          asked, "2026-10-16")
    doc = yaml.safe_load(text)
    s.eq(written, ["星の本", "月の本"], "a sound answer to a title it was asked about is written")
    s.eq(doc["titles"]["星の本"]["source"], "comic-walker.com",
         "an official name cites the page it stands on, its host as the source")
    s.eq((doc["titles"]["月の本"]["source"], doc["titles"]["月の本"]["source_kind"]),
         ("yurarium", "derived"), "a translation of ours is attributed to us")
    s.eq(doc["titles"]["星の本"]["translation"], "The Book of Stars",
         "our own rendering stands beside the official name with its note")
    s.eq(list(doc["authors"]), ["誰か"], "and every entry lands in titles, before authors")
    same = ni.entry({**official, "translation": "STAR BOOK"}, "2026-10-16")[0]
    s.check("translation" not in same and same["en"] == "Star Book",
            "a rendering that is the official name in other letters is dropped, the name kept")
    s.eq(dict(refused), {"既にある": "already named", "黙る": "no answer"},
         "an existing key is never overwritten, and a title left unanswered is reported")

    bad = [{"key": "外の本", **{k: v for k, v in ours.items() if k != "key"}},
           {**official, "key": "星の本", "source_kind": "derived"},
           {**official, "source_url": ""},
           {**ours, "note": "Moon."},
           {"key": "月の本", "skip": "the page did not load"}]
    _, written, refused = ni.integrate(TEXT, bad, {"星の本", "月の本"}, "2026-10-16")
    s.eq(written, [], "and an unsound one is not")
    why = [w for _, w in refused]
    s.check(why[0] == "not a title it was asked about", "a key it was not asked about is refused")
    s.check("cannot rest on" in why[1], "an official name resting on our own judgement is refused")
    s.check("has to cite" in why[2], "an official name with no page is refused")
    s.check("does not say why" in why[3], "a note too thin to say why is refused")
    s.check(why[4].startswith("declined"), "a skip is reported as the job declining")

    long = ni.render("長い", {**ni.entry(ours, "2026-10-16")[0], "note": "word " * 60})
    s.check(all(len(l) <= ni.WIDTH for l in long.splitlines()) and "basis: translated" in long,
            "a note is folded at the file's width and the vocabulary written bare")

    rom = {"key": "つる", "en": "Tsuru-san", "basis": "romaji", "source_kind": "derived",
           "note": "A given name and the polite さん, which is the whole of the title as printed."}
    s.check("translation_refused" in ni.entry(rom, "2026-10-18")[1],
            "a romanisation with no refusal recorded is refused")
    kept = ni.entry({**rom, "translation_refused": "Our rendering keeps the name and the さん."},
                    "2026-10-18")[0]
    s.check("translation_refused" in ni.render("つる", kept),
            "and one with a refusal is written with it")

    dashed = ni.entry({**ours, "note": ours["note"] + " A moon — a book."}, "2026-10-16")[0]
    s.check("—" not in dashed["note"], "an em dash in a note does not reach the file")
    s.eq(ni.answers_of({"result": 'Here: {"names": [{"key": "x"}]}'}), [{"key": "x"}],
         "answers are read from the text when the structured output is absent")
    s.eq(ni.answers_of({"structured_output": {"names": [{"key": "y"}]}, "result": "{}"}),
         [{"key": "y"}], "and from the structured output when it is there")
    words(s)


RNOTE = "The first chapter writes the title 青葉と花音, two names joined by と."
KANA_TEXT = TEXT.replace("authors:\n", """  "あめとむち":
    en: "The Carrot and the Stick"
    basis: translated
    source: yurarium
    source_kind: derived
    reviewed: '2026-10-01'
    note: >-
      An idiom.

authors:
""")


def words(s):
    """Where a kana title's words fall: the title's own kana with the job's spaces, or nothing."""
    ok = {"reading": "アオバ ト カノン", "reading_note": RNOTE}
    s.eq(ni.division("アオバとカノン", ok)[0]["reading"], "アオバ ト カノン",
         "a division of the title's own kana is taken")
    s.check(ni.division("アオバとカノン", {**ok, "reading": "アオバ ト カノソ"})[1],
            "a reading with a kana changed is refused")
    s.check(ni.division("ふたりはこんな", {**ok, "reading": "フタリ ワ コンナ"})[1],
            "は read as ワ is not the title's own kana, so it is refused")
    whole = ni.division("ぐがぐもぐるてん", {"reading": "グガグモグルテン",
                                            "reading_note": "A coinage with no word in it."})[0]
    s.eq((whole["reading"], "reading_boundary" in whole), ("グガグモグルテン", False),
         "a title the job says is one word is written whole, a decision with nothing divided")
    s.check(ni.division("アオバとカノン", {**ok, "reading": "アオバトカノソ"})[1],
            "and a whole reading with a kana changed is refused like a divided one")
    s.check(ni.division("アオバとカノン", {**ok, "reading_note": "ok"})[1],
            "a division with no argument is refused")

    named = {"key": "アオバとカノン", "en": "Aoba and Kanon", "basis": "translated",
             "source_kind": "derived", "note": "Two given names joined by と, the ordinary and.",
             **ok}
    text, written, _ = ni.integrate(TEXT, [named], {"アオバとカノン"}, "2026-12-03")
    e = yaml.safe_load(text)["titles"]["アオバとカノン"]
    s.eq((e["en"], e["reading"], e["reading_basis"], e["reading_boundary"]),
         ("Aoba and Kanon", "アオバ ト カノン", "surface", ni.DIVIDED_BY),
         "a new name is written with its words, the kana the title's own")

    only = [{"key": "あめとむち", "reading": "アメ ト ムチ", "reading_note": "飴と鞭, two nouns joined by と."},
            {"key": "すきなひと", "reading": "スキナ ヒト", "reading_note": "好きな人, the adjective and its noun."},
            {"key": "ぬるめた", "skip": "one coined word"}]
    asked = {"あめとむち", "すきなひと", "ぬるめた"}
    text, written, refused = ni.integrate(KANA_TEXT, only, asked, "2026-12-03", divide_only=asked)
    doc = yaml.safe_load(text)["titles"]
    s.eq(written, ["あめとむち", "すきなひと"], "a named title's words are written")
    s.eq((doc["あめとむち"]["en"], doc["あめとむち"]["reading"]),
         ("The Carrot and the Stick", "アメ ト ムチ"),
         "into its existing entry, beside the name it already had")
    s.eq(doc["すきなひと"]["reading"], "スキナ ヒト", "and as an entry of its own where it had none")
    s.check(dict(refused)["ぬるめた"].startswith("declined"), "a title left whole is reported")
    s.check(not ni.curate.problems("titles", "すきなひと", doc["すきなひと"]),
            "and what is written passes the check a person's entry passes")
    again = ni.integrate(text, only[:1], asked, "2026-12-03", divide_only=asked)
    s.eq(dict(again[2]).get("あめとむち"), "its entry already states a reading",
         "a reading already stated is not written twice")
    twice = ni.integrate(KANA_TEXT, [only[1], only[1]], asked, "2026-12-03", divide_only=asked)
    s.eq((twice[1], dict(twice[2]).get("すきなひと")), (["すきなひと"], "answered twice"),
         "a key answered twice in one run is written once")
    refuted = KANA_TEXT.replace("authors:\n", """  "すきなひと":
    reading_refuted: >-
      Nothing states how this is read.
    source: yurarium
    source_kind: derived
    reviewed: '2026-10-01'

authors:
""")
    got = ni.integrate(refuted, [only[1]], asked, "2026-12-03", divide_only=asked)
    s.check(not got[1] and "refutation" in dict(got[2])["すきなひと"],
            "a reading added to a held entry is checked as the whole entry, so a refuted one is refused")
    odd = KANA_TEXT.replace('  "あめとむち":', '  "あめとむち":  # a comment')
    got = ni.integrate(odd, [only[0]], asked, "2026-12-03", divide_only=asked)
    s.eq(dict(got[2])["あめとむち"], "its entry is not written in a form this can find",
         "an entry it cannot find is reported as that, not as already holding a reading")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "naming.integrate"))
