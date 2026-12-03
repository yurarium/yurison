#!/usr/bin/env python3
"""boundary.py: a division is carried from a source or the name stays whole."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "names"))

import testkit  # noqa: E402
from facts.division import boundary as b  # noqa: E402

COVERS = ["adapters/facts/division/boundary.py"]


def main(s):
    # THE DEFAULT STORE IS A FILE THAT IS THERE. It named adapters/data/names/authors.yaml after
    # the move into facts/division, `fill_store` took the missing file for the documented
    # fallback, and the autopilot divided nothing for four months.
    s.check(b.STORE.exists(), f"the default store exists: {b.STORE}")

    # THE CASE THIS EXISTS FOR. 五十嵐純 gets its boundary from a stated reading; いがらしゆみこ
    # has none in its surface and romanised as one word.
    s.eq(b.carry("いがらしゆみこ", "イガラシ ユミコ"), "イガラシ ユミコ",
         "a stated division reaches a kana name written in one run")
    s.eq(b.cuts("イガラシ ユミコ"), (4,), "a division is an offset into the flattened reading")
    s.eq(b.cuts("イガラシユミコ"), (), "and a run states none")

    # OUR KANA, THEIR BOUNDARY. This is the whole safety argument, so it is pinned on the pair
    # openbd_reading.normalised names: the store holds とりいしづく off its own surface and openBD
    # files the same person トリイ シズク, with づ folded to ず by the collation.
    s.eq(b.carry("とりいしづく", "トリイ シズク"), "トリイ シヅク",
         "a filing key supplies the division and never the kana")
    s.eq(b.carry("いづみやおとは", "イズミヤ オトハ"), "イヅミヤ オトハ",
         "the same, on the name that first showed the fold")

    # WHAT MUST NOT BE CARRIED.
    s.eq(b.carry("わらびもちきなこ", "ワラビモチキナコ"), None,
         "a donor stating no division states nothing")
    s.eq(b.carry("わらびもちきなこ", "ワラビ モチキナ"), None,
         "and one that does not correspond is refused: seven kana against eight")
    s.eq(b.carry("わらびもちきなこ", "ワラビモチ キナコ"), "ワラビモチ キナコ",
         "the division this name really has, which is nonetheless only as good as its donor")
    s.eq(b.carry("あきやまはる", "アキヤマ ハルカ"), None,
         "a longer reading is a different name, whatever it shares with this one")
    s.eq(b.carry("いがらしゆみこ", " イガラシユミコ"), None,
         "a space at the edge is punctuation, not a claim about the name")

    # ── THE SEPARATOR IS THE SURFACE'S, WHOEVER STATES THE OFFSET ─────────────────────────────
    #
    # A kana name IS its own reading, so `・` coming back as a space respells it. This was fixed in
    # `from_surface`, then in `analyser_division.retire`, and `carry` was the third writer of the
    # same rule: スタジオクロマト・スタジオコロリド reached the published status page on 2026-08-15
    # as スタジオクロマト スタジオコロリド, with `a kana name's reading spells it` reporting it to a
    # reader. `stated` is the one place that reads a surface's separators now.
    s.eq(b.carry("スタジオクロマト・スタジオコロリド", "スタジオクロマト スタジオコロリド"),
         "スタジオクロマト・スタジオコロリド",
         "a donor states where the boundary is; the surface states what sits there")
    s.eq(b.carry("トリイ・シヅク", "トリイ シヅク"), "トリイ・シヅク",
         "and it holds for the pair the rule was first argued over")
    s.eq(b.stated("スタジオクロマト・スタジオコロリド"), {8: "・"},
         "an interpunct is stated at the offset it divides")
    s.eq(b.stated("トリイ シヅク"), {},
         "a space states nothing, being what `respace` writes anyway")
    s.eq(b.stated("A・ B"), {},
         "and a separator that is not all interpunct states a space, which asserts no character")
    s.eq(b.stated("・トリイ・シヅク"), {3: "・"},
         "a leading separator divides nothing, so it names no offset")

    # THE NAME THAT IS ONE WORD, which is the population this must never improve. ぬるめた's own
    # tankōbon cover prints こかむも in Latin as Kokamumo, set by the publisher, so the unsplit
    # rendering is already right and a rule that inferred a surname would break it against a
    # published form. Nothing states a division, so nothing is taken.
    s.eq(b.settle("こかむも", [])[1], b.NO_DONOR, "こかむも stays Kokamumo")
    s.eq(b.settle("こかむも", [("コカムモ", "a record with no division in it")])[1],
         b.NO_CORRESPONDENCE, "and a donor that divides nothing adds nothing")

    # DISAGREEMENT IS AN ANSWER. Two sources dividing it differently leave it whole.
    got, why = b.settle("あおたゆきこ", [("アオタ ユキコ", "one"), ("アオ タユキコ", "two")])
    s.eq(got, None, "two divisions of one name settle nothing")
    s.eq(why, b.DISAGREEMENT, "and the refusal says which kind it was")
    got, why = b.settle("あおたゆきこ", [("アオタ ユキコ", "one"), ("アオタ・ユキコ", "two")])
    s.eq(got, "アオタ ユキコ", "an interpunct and a space are the same division")
    s.eq(sorted(why), ["one", "two"], "and both donors are named")
    s.eq(b.settle("わらびもちきなこ", [])[1], b.NO_DONOR, "no donor is its own reason")

    # WHICH RECORDS ARE ASKED ABOUT.
    s.check(b.wants_boundary("いがらしゆみこ", {"reading": "イガラシユミコ"}),
            "a kana name read as one run is asked about")
    s.check(not b.wants_boundary("くわばら たもつ", {"reading": "クワバラ タモツ"}),
            "a surface that divides itself has already answered")
    s.check(not b.wants_boundary("五十嵐純", {"reading": "イガラシジュン"}),
            "a name holding a kanji is the stated reading's business, not this module's")
    s.check(not b.wants_boundary("タイザン5", {"reading": "タイザン5"}),
            "a digit has to be read before it can be divided")
    s.check(not b.wants_boundary("なもり", {"reading": "ナモリ"}),
            "and a name too short to divide is not a question")

    # AND THE GENERAL QUESTION, which is the one `fill` asks. A name holding a kanji was excluded
    # on the reasoning that a stated reading brings its own division, and 太陽まりい is the
    # counter-case: the media-arts catalogue states タイヨウマリイ, correctly, with no division in
    # it at all, so the ordinary path answered and left the person romanised as one word.
    s.check(b.wants_division("太陽まりい", {"reading": "タイヨウマリイ"}),
            "a kanji name whose stated reading states no division is asked about")
    s.check(not b.wants_boundary("太陽まりい", {"reading": "タイヨウマリイ"}),
            "and a donor that supplies no kana still cannot answer for it")
    s.check(not b.wants_division("冬木先輩", {"reading": "フユキ センパイ"}),
            "a reading that already divides is settled, whoever divided it")
    s.check(not b.wants_division("タイザン5", {"reading": "タイザン5"}),
            "a digit in the reading has to be read before the name can be divided")

    # THE STORE'S OWN JOIN, and the basis rule that keeps a guess out of it.
    names = {
        "タグチケンジ": {"reading": "タグチケンジ", "reading_basis": "surface"},
        "田口ケンジ": {"reading": "タグチ ケンジ", "reading_basis": "stated"},
        "ニシマゴメユキ": {"reading": "ニシマゴメユキ", "reading_basis": "surface"},
        "西馬ごめゆき": {"reading": "ニシマ ゴメユキ", "reading_basis": "analyser"},
    }
    s.eq([d for _r, d in b.store_donors(names, "タグチケンジ")], ["田口ケンジ"],
         "the same reading under another spelling states this name's division")
    s.eq(b.store_donors(names, "ニシマゴメユキ"), [],
         "an analyser's boundary is not evidence, which is madb_reading.py's argument")

    added, refusals = b.fill(names)
    s.eq(added, {"タグチケンジ": "タグチ ケンジ"}, "the settled name divides")
    s.eq(names["タグチケンジ"]["reading_boundary"], "田口ケンジ", "and says where it came from")
    s.eq(refusals[b.NO_DONOR], 1, "the unsettled one is counted, not mangled")
    s.eq(b.fill(names)[0], {}, "a second run finds nothing left to do")

    # THE SAME PERSON UNDER TWO SPELLINGS OF THEIR OWN NAME, which is where a kanji surface gets
    # divided without anybody guessing. 山本和音 and 山本 和音 are one artist and the corpus holds
    # both; the spaced one states the division and the closed one had none.
    two = {"山本和音": {"reading": "ヤマモトカズネ", "reading_basis": "stated"},
           "山本 和音": {"reading": "ヤマモト カズネ", "reading_basis": "stated"}}
    got, _left = b.fill(two)
    s.eq(got, {"山本和音": "ヤマモト カズネ"}, "the division carries onto the reading of a kanji name")
    s.eq(two["山本和音"]["reading_boundary"], "山本 和音", "and names the record it came from")

    # THE STORE ON DISK, which is what build.py's autopilot calls.
    import tempfile
    import yaml
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "authors.yaml"
        p.write_text(yaml.safe_dump({"names": {
            "アイザキウタウ": {"reading": "アイザキウタウ", "reading_basis": "surface"},
            "相崎うたう": {"reading": "アイザキ ウタウ", "reading_basis": "stated"}}},
            allow_unicode=True))
        added, _left = b.fill_store(p)
        s.eq(added, {"アイザキウタウ": "アイザキ ウタウ"}, "the store on disk divides too")
        back = yaml.safe_load(p.read_text())["names"]["アイザキウタウ"]
        s.eq(back["reading"], "アイザキ ウタウ", "and the file holds it")
        s.eq(back["reading_boundary"], "相崎うたう", "with the record it came from")
    s.eq(b.fill_store(pathlib.Path(tmp) / "gone.yaml"), ({}, {}),
         "no store is the documented fallback, not an error")

    # ── The division that was written into prose, and the migration that moved it ─────────────
    # `ndl_heading.entry` and `openbd_reading.boundary_entries` stated where a name divides in
    # `reading_note`. 293 records cited it there and nowhere else, so every count reading
    # `reading_boundary` read them as sourceless and could not tell 293 from 0.
    s.eq(b.divisions("ワラビモチ キナコ"), 2, "a reading in two pieces states one division")
    s.eq(b.divisions("わらびもちきなこ"), 1, "and an unbroken surface states none")
    s.eq(b.divisions("さりい・Ｂ"), 1,
         "an interpunct is a character in a name here, which is why this is not `cuts`")
    s.eq(len(b.cuts("トリイ・シヅク")), 1, "while a donor writing one is dividing the name")

    NDL = ("The National Diet Library's author heading on record R100000002-I031868330 divides "
           "this person as 'アクタ リンコ'. The kana here are the name's own surface.")
    s.eq(b.donors_named_in(NDL),
         ["the National Diet Library's author heading on record R100000002-I031868330"],
         "the heading names the record it was read off")
    # THE SENTENCE THAT WRITES A FULL STOP INSIDE ITSELF, and the first pattern stopped at it: 37
    # records kept their division in prose because openBD's own note says `e.g.` in the middle.
    OPENBD = ("openBD's collationkey on 8 volume(s), e.g. 'きみが死ぬまで恋をしたい 3' (講談社), "
              "divides this name as 'アオノ ナチ'. It divides 'アオノナチ'.")
    s.eq(b.donors_named_in(OPENBD), ["openBD's collationkey"],
         "a full stop inside the sentence does not end it")
    s.eq(b.donors_named_in("まんが王国 prints this reading in the byline of the 2 book(s) it sells "
                           "under this name."), [],
         "a note that argues only about the sounds names no donor")
    s.eq(b.donors_named_in(None), [], "and a record with no note names none either")

    moved, left = b.from_notes({
        "わらびもちきなこ": {"reading": "ワラビモチ キナコ", "reading_source_kind": "derived",
                             "reading_note": NDL},
        "あおのなち": {"reading": "アオノ ナチ", "reading_source_kind": "derived",
                       "reading_note": OPENBD},
        "こかむも": {"reading": "コカムモ", "reading_source_kind": "derived"},
        "山本和音": {"reading": "ヤマモト カズネ", "reading_source_kind": "national-library"},
        "生肉": {"reading": "ナマ ニク", "reading_source_kind": "derived",
                 "reading_note": "the shop files them under these kana"}})
    s.eq(sorted(moved), ["あおのなち", "わらびもちきなこ"],
         "a division stated in prose moves into the field")
    s.eq(sorted(left), ["生肉"],
         "and a record whose kana are ours and whose prose names nobody is reported, not skipped")
    s.eq(b.from_notes({"わらびもちきなこ": {"reading": "ワラビモチ キナコ",
                                            "reading_boundary": "already said",
                                            "reading_note": NDL}}), ({}, {}),
         "a record that already names its donor is left alone, so a second run costs nothing")

    marked_donors(s)
    titles(s)


def marked_donors(s):
    """A division lent by an anonymous edit has to say so on the record that received it.

    THE STATE 8 RECORDS WERE IN ON 2026-08-09, and it is not invented. ヤブウチユウ is a kana credit
    whose sounds are its own surface, so nothing about its reading is in doubt; the space in
    `Yabuuchi Yuu` came from やぶうち優, whose reading is Wikidata's. The interface sees the record it
    is drawing and never the donor, so the doubt stayed on a page nobody was looking at.
    """
    WD = {"reading": "ヤブウチ ユウ", "reading_basis": "community-printed",
          "reading_source": "wikidata", "reading_source_kind": "community-db"}
    NDL = {"reading": "アクタ リンコ", "reading_basis": "stated",
           "reading_source_kind": "national-library"}
    names = {"やぶうち優": dict(WD), "圷倫子": dict(NDL)}
    s.eq(b.donor_basis(names, ["やぶうち優"]), "community-printed",
         "a donor whose own reading is a community database's owes the borrower a mark")
    s.eq(b.donor_basis(names, ["圷倫子"]), None,
         "and a national library's heading owes nothing")
    # THE WEAKEST DONOR DOES NOT DECIDE. Two records dividing a name the same way are two statements
    # of one division, and where either is a library's the space is the library's.
    s.eq(b.donor_basis(names, ["やぶうち優", "圷倫子"]), None,
         "a division something better also states is that better thing's")
    s.eq(b.donor_basis(names, ["its own byline"]), None,
         "and a label naming no record is the artist's own division, which is the best there is")
    s.eq(b.donor_basis(names, []), None, "nothing lent, nothing owed")

    # `fill` writes the field as it divides, and `restate_donor_bases` answers for the divisions
    # settled on earlier runs, which is every one of the 8: a divided reading is never revisited.
    store = {"やぶうち優": dict(WD), "圷倫子": dict(NDL),
             "ヤブウチユウ": {"reading": "ヤブウチ ユウ", "reading_basis": "surface",
                              "reading_boundary": "やぶうち優"},
             "アクタリンコ": {"reading": "アクタ リンコ", "reading_basis": "surface",
                              "reading_boundary": "圷倫子"}}
    s.eq(b.restate_donor_bases(store), {"ヤブウチユウ": "community-printed"},
         "the borrower is marked and the one who borrowed from a library is not")
    s.eq(store["ヤブウチユウ"]["reading_boundary_basis"], "community-printed",
         "written into a field, because a fact held in prose cannot be counted")
    s.check("reading_boundary_basis" not in store["アクタリンコ"],
            "and no mark is invented for a division a cataloguing authority states")
    # A STALE MARK IS REMOVED RATHER THAN LEFT STANDING. A record whose donor got a better reading
    # keeps saying the space is an anonymous edit's for as long as nothing takes the field away.
    store["やぶうち優"].update(NDL, reading="ヤブウチ ユウ")
    s.eq(b.restate_donor_bases(store), {}, "a donor that improves clears the borrower's mark")
    s.check("reading_boundary_basis" not in store["ヤブウチユウ"],
            "so the record stops claiming a doubt that is no longer there")

    # ── the analyser's own boundary, where it says the halves are a surname and a given name ────
    #
    # THE OWNER RAISED `上田香子` RENDERING `Uedakyōko` on 2026-08-09. The write-up proposed spacing
    # by the surface's kanji boundary, and that is the thing NAMES-PLAN rejected twice: with no
    # space in the surface it means proposing where a KANJI RUN ends. What the analyser returns is
    # a segmentation it already made, and the pass was throwing it away.
    SURNAME = ("名詞", "固有名詞", "人名", "姓")
    GIVEN = ("名詞", "固有名詞", "人名", "名")
    s.eq(b.from_analyser("ウエダキョウコ",
                         [("上田", "ウエダ", SURNAME), ("香子", "キョウコ", GIVEN)]),
         "ウエダ キョウコ", "a surname and a given name divide")

    # AND A MORPHEME BOUNDARY IS NOT A NAME BOUNDARY, which is the whole narrowing. Every one of
    # these is a real record the naive version divided: 118 splits of which most invent a person.
    s.eq(b.from_analyser("クロバ", [("くろ", "クロ", ("名詞", "普通名詞", "一般", "*")),
                                   ("ば", "バ", ("名詞", "普通名詞", "*", "*"))]),
         None, "くろば is one pen name and stays one")
    s.eq(b.from_analyser("ルイス", [("るい", "ルイ", ("名詞", "普通名詞", "一般", "*")),
                                   ("す", "ス", ("名詞", "普通名詞", "*", "*"))]),
         None, "and so does るいす")
    s.eq(b.from_analyser("ユリサン", [("ゆり", "ユリ", ("名詞", "固有名詞", "人名", "名")),
                                     ("山", "サン", ("名詞", "普通名詞", "一般", "*"))]),
         None, "a given name beside an ordinary noun is not a pair")
    s.eq(b.from_analyser("サトウメメコ",
                         [("さとう", "サトウ", SURNAME), ("メメ", "メメ", GIVEN),
                          ("子", "コ", GIVEN)]),
         None, "three morphemes are not a pair either")

    # IT CHECKS ITSELF. The morphemes' readings must concatenate to exactly the stored reading, or
    # the two strings are not each other's.
    s.eq(b.from_analyser("ウエダキョウコ",
                         [("上田", "ウエダ", SURNAME), ("香子", "カオルコ", GIVEN)]),
         None, "a reading the morphemes do not add up to carries nothing")

    # THE BASIS DOES NOT IMPROVE, which is the owner's Wikidata ruling in another place: the string
    # a reader sees gets better and the claim behind it does not.
    from facts import division as _d
    s.eq(_d.cites_its_source("analyser"), False, "an analyser cites nobody")
    s.eq(_d.is_marked("analyser"), True, "so a division it supplies stays marked")


    # ── AN INTERPUNCT IS PART OF THE NAME, NOT A SPACE ────────────────────────────────────────
    #
    # `flat` takes the interpunct out with the spaces, because a source writing トリイ・シヅク and
    # one writing トリイ シヅク state the same division. Writing a SPACE back where the surface had
    # `・` states something else, and for a KANA surface it respells the name: a kana name is its
    # own reading, so スタジオクロマト・スタジオコロリド divided as スタジオクロマト スタジオコロリド
    # no longer spells itself. It reached the live site and blocked a gate.
    s.eq(b.from_surface("スタジオクロマト・スタジオコロリド",
                               "スタジオクロマトスタジオコロリド"),
         "スタジオクロマト・スタジオコロリド",
         "a division the surface writes with an interpunct is written back with one")
    s.eq(b.from_surface("かしい 葵", "カシイアオイ"), "カシイ アオイ",
         "and a division the surface writes with a space still gets a space")

    # A SEPARATOR HOLDING BOTH IS WRITTEN AS A SPACE, which is the safer of the two: the surface
    # stated a space as well, and a space divides without asserting a character.
    s.eq(b.from_surface("アイ・ ウエ", "アイウエ"), "アイ ウエ",
         "a separator that is not entirely interpuncts comes back a space")

    # AND `respace` TAKES WHAT IT IS GIVEN, defaulting to what every caller wanted before.
    s.eq(b.respace("アイウエオ", [2]), "アイ ウエオ", "no separator named means a space")
    s.eq(b.respace("アイウエオ", [2], {2: "・"}), "アイ・ウエオ",
         "and a named one is used at its own offset")


def titles(s):
    """A kana title takes the catalogue's division onto its own kana, and nothing else does."""
    donors = b.catalogue_donors([
        ("トラにツバサ", "トラ ニ ツバサ", "C1"),
        ("ふたりはこんな", "フタリ ワ コンナ", "C2"),
        ("リリィシステム", "LILY SYSTEM", "C3"),
        ("まだわれず", "マダワレズ", "C4"),
        ("ふたつ", "フタ ツ", "C5"), ("ふたつ", "フ タツ", "C6"),
    ])
    s.eq(set(donors), {"トラにツバサ", "ふたつ", "ふたりはこんな", "リリィシステム"},
         "a yomi stating no division donates nothing")
    names = {"トラにツバサ": {"reading": "トラニツバサ", "furigana_spans": [["x", None]]},
             "ふたりはこんな": {"reading": "フタリハコンナ"},
             "リリィシステム": {"reading": "リリィシステム"},
             "ふたつ": {"reading": "フタツ"},
             "もうわかれた": {"reading": "モウ ワカレタ"},
             "アオバとカノン": {"reading": "アオバトカノン"}}
    added, refusals = b.fill_titles(names, donors)
    s.eq(added, {"トラにツバサ": "トラ ニ ツバサ"}, "the title the catalogue divides is divided")
    s.eq(names["トラにツバサ"].get("reading_boundary"),
         "the media-arts database's yomi on record C1", "and names the record it came from")
    s.eq(names["トラにツバサ"].get("furigana_spans"), None,
         "and drops spans cut from the undivided reading")
    s.eq(names["ふたりはこんな"]["reading"], "フタリハコンナ",
         "a yomi reading は as ワ is not our kana, so the title stays whole")
    s.eq(names["リリィシステム"]["reading"], "リリィシステム",
         "a Latin parallel title in the yomi field is not a reading")
    s.eq(names["ふたつ"]["reading"], "フタツ", "two records dividing one title differently decide nothing")
    s.eq(names["アオバとカノン"]["reading"], "アオバトカノン", "a title the catalogue never recorded stays whole")
    s.eq(refusals[b.NO_DONOR], 1, "and is counted as having no donor")
    s.eq(b.fill_titles(names, donors)[0], {}, "a second run divides nothing again")

    ruled = {"トラにツバサ": {"reading": "トラニツバサ", "reading_reviewed": "2026-09-02"}}
    added, refusals = b.fill_titles(ruled, donors)
    s.eq((added, ruled["トラにツバサ"]["reading"], refusals[b.RULED]), ({}, "トラニツバサ", 1),
         "a reading a reviewer ruled on is left as ruled, and counted")

    # THE TITLE STORE IS A FILE THAT IS THERE, for the reason the author store's test gives.
    s.check(b.TITLES.exists(), f"the default title store exists: {b.TITLES}")
    import tempfile
    import yaml
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "titles.yaml"
        p.write_text(yaml.safe_dump({"names": {
            "トラにツバサ": {"reading": "トラニツバサ", "reading_basis": "surface"},
            "あめ": {"reading": "アメ", "reading_basis": "surface"}}}, allow_unicode=True))
        added, _left = b.fill_titles_store(donors, p)
        s.eq(added, {"トラにツバサ": "トラ ニ ツバサ"}, "the title store on disk divides")
        back = yaml.safe_load(p.read_text())["names"]
        s.eq((back["トラにツバサ"]["reading"], back["あめ"]["reading"]), ("トラ ニ ツバサ", "アメ"),
             "and the file holds it, the rest untouched")
        before = p.read_text()
        s.eq(b.fill_titles_store(donors, p)[0], {}, "a second run divides nothing")
        s.eq(p.read_text(), before, "and writes nothing")
        s.eq(b.fill_titles_store(donors, pathlib.Path(tmp) / "gone.yaml"), ({}, {}),
             "no store is the documented fallback, not an error")


if __name__ == "__main__":
    raise SystemExit(testkit.run(main, pathlib.Path(__file__).name))
