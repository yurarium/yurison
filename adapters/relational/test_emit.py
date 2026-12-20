#!/usr/bin/env python3
"""adapters/relational/emit: a corpus file built out of tables rather than beside them.

COVERS = ['adapters/relational/emit.py']

WHAT THIS HAS TO ASSERT AND WHY IT IS BYTE EQUALITY. An emitter that produces something ALMOST the
same as what the compiler produced is a second producer with a bug, which is the fault STORE-PLAN §6
exists to end rather than to introduce. Comparing parsed objects would let key order drift; comparing
text does not.

THE COMPARISON IS AGAINST THE SHIPPED FILE, which is available because §6 moves one domain at a time
and the file is still on disk from the run that wrote it. That window is the whole reason the plan
refuses a cutover: a domain moved with nothing to compare against is a domain moved on faith.

IT CAUGHT TWO REAL FAULTS on the first comparison, both taken on in §5h. 130 credits had their RAW
title filed as a spelling, where the registry answers for the FOLD of it, so `二三　夏一` shipped
beside `二三夏一`. And `アンソロジー` is a credit whose spelling was withdrawn and whose folded title
the registry still answers for, which the loader was dropping. Neither is visible from either side
alone.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "names"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import testkit                                                          # noqa: E402
import relational                                                       # noqa: E402
from relational import emit                                             # noqa: E402

BUILD = pathlib.Path(__file__).resolve().parents[2] / "data" / "build"


def _unit(s):
    """What holds with no build on disk: the emitters over a store made here."""
    # ── HOSTS THAT REFUSE READERS OUTSIDE JAPAN reach the interface, which marks their links ──
    geo, _c, _r = relational.build(path=":memory:", source={"meta": {"platforms": []}})
    held = [h for h, in geo.execute("SELECT host FROM geoblocked_host ORDER BY host")]
    s.check(len(held) > 0, "the register's geoblocked hosts reach the store")
    s.eq(emit.meta(geo, "x", 14, None, [], 0)["japan_only"], held,
         "and `feed/meta.json` lists every one of them, so every link to one can be marked")
    geo.execute("DELETE FROM geoblocked_host")
    s.eq(emit.meta(geo, "x", 14, None, [], 0)["japan_only"], [],
         "and lists none where the register records none")
    geo.execute("DROP TABLE geoblocked_host")
    s.eq(emit.meta(geo, "x", 14, None, [], 0)["japan_only"], [],
         "and a store published before the table existed emits none rather than stopping the site")
    # ── THE RUN'S REPORT ON ITSELF, §13 ───────────────────────────────────────────────────────
    #
    # BUILT HERE RATHER THAN READ FROM THE STORE ON DISK, because these tables are written after
    # the compile by three separate passes and a test that needed all three to have run would be a
    # test of whether somebody built recently.
    rep = relational.load_rulings(relational.create(":memory:"))
    relational.note(rep, {"generated": "2026-08-14", "releases": 1260, "works": 2574,
                          "platforms": 23, "series_rows": 3039, "collapsed.samples": 36,
                          "collapsed.thin_sitemap": 8, "ledger.runs_held": 40,
                          "madb_release": "1.2.21"})
    rep.execute("INSERT INTO run_source (source, files, works, rows, retrieved, in_scope, empty,"
                " stated_rows, conforming_rows) VALUES ('comicfuz',2,129,6189,'2026-08-14',1,0,"
                " 6189, 6180)")
    rep.execute("INSERT INTO check_result (kind, name, value, budget, why, not_measured, seconds,"
                " seq) VALUES ('budget','uncertain readings',53,53,'names nobody has settled',"
                "NULL,0.4,0)")
    rep.execute("INSERT INTO check_result (kind, name, value, budget, why, not_measured, seconds,"
                " seq) VALUES ('invariant','ruby covers its surface',0,NULL,NULL,NULL,0.2,0)")
    rep.execute("INSERT INTO check_finding (kind, name, seq, finding)"
                " VALUES ('invariant','ruby covers its surface',0,'w00001: ruby is short')")

    # ── TWO WORKS RELATED AND NOT MERGED, READ FROM BOTH SIDES ──────────────────────────────
    #
    # 怨霊日和's 【読み切り版】 and its serialisation are two works with one title, so each page has
    # to say which way the relation runs and how long the other one is, or it reads as a link to
    # itself. The schema refuses a pair stored backwards or a `precedes` naming neither side.
    rel = relational.load_rulings(relational.create(":memory:"))
    for wid, n, first, latest in (("w00336", 4, "2026-02-18", "2026-03-11"),
                                  ("w03314", 6, "2026-09-09", "2026-10-07")):
        rel.execute("INSERT INTO work (id, title) VALUES (?, '怨霊日和')", (wid,))
        rel.execute("INSERT INTO serialisation (work, chapters, first, latest) VALUES (?,?,?,?)",
                    (wid, n, first, latest))
    rel.execute("INSERT INTO work_relation (a, b, precedes, note) VALUES"
                " ('w00336','w03314','w00336','the 読み切り版 came first')")
    by = {r["id"]: r for r in emit.series(rel, "2026-10-11")["series"]}
    s.eq(by["w00336"]["related"], [{"id": "w03314", "work": "怨霊日和", "order": "precedes",
                                    "chapters": 6, "first": "2026-09-09", "latest": "2026-10-07",
                                    "note": "the 読み切り版 came first"}],
         "the earlier work names what it was continued as, with that work's length and dates")
    s.eq(by["w03314"]["related"][0]["order"], "follows",
         "and the later one reads the same pair from its own side")
    # TWO TITLES OF ONE SERIES ARE A DIFFERENT RELATION, so the page can say which.
    for wid, t in (("w02460", "酔みくちゃんとちひろさん"), ("w03344", "夏みくちゃんとちひろさん")):
        rel.execute("INSERT INTO work (id, title) VALUES (?, ?)", (wid, t))
        rel.execute("INSERT INTO serialisation (work, chapters, first, latest) VALUES (?,1,?,?)",
                    (wid, "2024-06-21", "2024-06-21"))
    rel.execute("INSERT INTO work_relation (a, b, precedes, kind) VALUES"
                " ('w02460','w03344','w02460','series')")
    by = {r["id"]: r for r in emit.series(rel, "2026-10-18")["series"]}
    s.eq((by["w03344"]["related"][0]["kind"], by["w03344"]["related"][0]["order"]),
         ("series", "follows"), "a later title in a series reads the earlier one as its predecessor")
    s.check("kind" not in by["w00336"]["related"][0], "and a version pair carries no kind")

    # A SOURCE THE PLATFORM WITHDREW IS NOT THE HEADLINE where another carries the work, and it
    # says where it stands while a reachable one says nothing (PERSISTENCE-PLAN step 5).
    rel.execute("INSERT INTO work (id, title) VALUES ('w09001', '移った作品')")
    for plat in ("裏サンデー", "マンガワン"):
        rel.execute("INSERT OR IGNORE INTO platform (name) VALUES (?)", (plat,))
    rel.execute("INSERT INTO offer (work, platform, url, instalments, free, retrieved, standing,"
                " standing_since) VALUES ('w09001','裏サンデー','https://u.example/1',7,7,"
                "'2026-12-02','withdrawn','2026-12-02')")
    rel.execute("INSERT INTO offer (work, platform, url, instalments, free, retrieved, standing)"
                " VALUES ('w09001','マンガワン','https://m.example/1',27,3,'2026-12-02','reachable')")
    first = rel.execute("SELECT id FROM offer WHERE url = 'https://u.example/1'").fetchone()[0]
    rel.execute("INSERT INTO serialisation (work, offer, chapters) VALUES ('w09001', ?, 27)",
                (first,))
    row = {r["id"]: r for r in emit.series(rel, "2026-12-02")["series"]}["w09001"]
    s.eq((row["url"], row["free"], row["sources"][0]["platform"]),
         ("https://m.example/1", 3, "マンガワン"),
         "the headline is the platform still carrying the work, though the compiler chose the "
         "withdrawn one")
    s.eq([(x["platform"], x.get("standing"), x.get("standing_since")) for x in row["sources"]],
         [("マンガワン", None, None), ("裏サンデー", "withdrawn", "2026-12-02")],
         "and only the withdrawn source states where it stands")
    # WHERE NOTHING ELSE CARRIES IT, the withdrawn offer stays the headline; a refusal never moves it.
    for wid, plat, url, st in (("w09002", "裏サンデー", "https://u.example/2", "withdrawn"),
                               ("w09003", "コミックX", "https://x.example/3", "refused")):
        rel.execute("INSERT INTO work (id, title) VALUES (?, ?)", (wid, wid))
        rel.execute("INSERT OR IGNORE INTO platform (name) VALUES (?)", (plat,))
        rel.execute("INSERT INTO offer (work, platform, url, instalments, free, standing)"
                    " VALUES (?,?,?,5,2,?)", (wid, plat, url, st))
        oid = rel.execute("SELECT id FROM offer WHERE url = ?", (url,)).fetchone()[0]
        if st == "refused":
            rel.execute("INSERT OR IGNORE INTO platform (name) VALUES ('Q')")
            rel.execute("INSERT INTO offer (work, platform, url, instalments, free)"
                        " VALUES (?, 'Q', 'https://q.example/3', 5, 0)", (wid,))
        rel.execute("INSERT INTO serialisation (work, offer, chapters) VALUES (?, ?, 5)", (wid, oid))
    by = {r["id"]: r for r in emit.series(rel, "2026-12-02")["series"]}
    s.eq([(by[w]["url"], by[w]["free"]) for w in ("w09002", "w09003")],
         [("https://u.example/2", 2), ("https://x.example/3", 2)],
         "a work every source withdrew keeps its own headline, and a refused one stays the headline")
    rel.execute("INSERT INTO work (id, title) VALUES ('w09004', '見えない')")
    rel.execute("INSERT INTO offer (work, platform, url, instalments, retrieved)"
                " VALUES ('w09004', 'Q', 'https://q.example/4', 3, '2026-08-02')")
    o4 = rel.execute("SELECT id FROM offer WHERE url = 'https://q.example/4'").fetchone()[0]
    rel.execute("INSERT INTO serialisation (work, offer, chapters, latest)"
                " VALUES ('w09004', ?, 3, '2026-06-15')", (o4,))
    rel.execute("INSERT INTO work_state (work, state) VALUES ('w09004', 'slow')")
    rel.execute("INSERT INTO work (id, title) VALUES ('w09005', '見える')")
    rel.execute("INSERT INTO offer (work, platform, url, instalments, retrieved)"
                " VALUES ('w09005', 'Q', 'https://q.example/5', 3, '2026-11-25')")
    o5 = rel.execute("SELECT id FROM offer WHERE url = 'https://q.example/5'").fetchone()[0]
    rel.execute("INSERT INTO serialisation (work, offer, chapters, latest)"
                " VALUES ('w09005', ?, 3, '2026-06-15')", (o5,))
    rel.execute("INSERT INTO work_state (work, state) VALUES ('w09005', 'slow')")
    by = {r["id"]: r for r in emit.series(rel, "2026-12-02")["series"]}
    s.eq("held_since" in by["w09005"], False,
         "a slow work a platform read a week ago is not held")
    s.eq((by["w09004"].get("held_since"), "held_since" in by["w09001"]), ("2026-08-02", False),
         "a work no platform has shown us for two weeks says the day it is held at, on the build's "
         "day; a work read today says nothing of the kind")
    try:
        rel.execute("INSERT INTO work_relation (a, b, kind) VALUES ('w00336','w02460','sequel')")
        s.check(False, "a kind the schema does not name must be refused")
    except Exception:                                                   # noqa: BLE001
        s.check(True, "a kind the schema does not name is refused")
    for bad, why in ((("w03314", "w00336", None), "a pair stored out of identifier order"),
                     (("w00336", "w03314", "w00001"), "a `precedes` naming neither work")):
        try:
            rel.execute("INSERT INTO work_relation (a, b, precedes) VALUES (?,?,?)", bad)
            s.check(False, f"{why} must be refused")
        except Exception:                                                # noqa: BLE001
            s.check(True, f"{why} is refused")

    # A STORY AND THE BOOK COLLECTING IT, each page told which side it is on.
    for wid, t in (("w01460", "SM百合えっちアンソロジー"), ("w02566", "SM百合えっちアンソロジー『カガミアワセ』")):
        rel.execute("INSERT INTO work (id, title) VALUES (?, ?)", (wid, t))
    rel.execute("INSERT INTO work_relation (a, b, kind, holds) VALUES"
                " ('w01460','w02566','collection','w01460')")
    rel.execute("INSERT INTO serialisation (work, chapters, first, latest) VALUES"
                " ('w02566',1,'2024-08-29','2024-08-29')")
    by = {r["id"]: r for r in emit.series(rel, "2026-11-08")["series"]}
    s.eq((by["w02566"]["related"][0]["kind"], by["w02566"]["related"][0]["holds"],
          by["w02566"]["related"][0]["id"]), ("collection", "other", "w01460"),
         "the story's page names the book that collects it")
    s.check("holds" not in by["w03344"]["related"][0], "and a pair that is no collection says nothing")
    for bad, why in ((("w00336", "w02460", "collection", None), "a collection naming no book"),
                     (("w00336", "w02460", "collection", "w00001"), "a collection whose book is"
                                                                    " neither work"),
                     (("w00336", "w02460", "series", "w00336"), "a book named on a series pair")):
        try:
            rel.execute("INSERT INTO work_relation (a, b, kind, holds) VALUES (?,?,?,?)", bad)
            s.check(False, f"{why} must be refused")
        except Exception:                                                # noqa: BLE001
            s.check(True, f"{why} is refused")
    # A 単話 LISTING IS A SHOP SELLING BY THE CHAPTER, and the record it left in the print half is
    # no book. One folded with a record holding volumes is a book run and stays one.
    src = [{"url": "https://bookwalker.jp/de7214a66a-78d3-4abf-b57d-412c92df7ec9/",
            "sold_by_chapter": True}]
    lone = emit._chapter_listings(src, [{"work_id": "bw-7214a66a-78d3-4abf-b57d-412c92df7ec9",
                                         "work_ids": ["bw-7214a66a-78d3-4abf-b57d-412c92df7ec9"],
                                         "volumes": 0}])
    s.check(lone[0].get("sold_by_chapter"), "the story's own listing holds no volume and says so")
    run = emit._chapter_listings([{"url": "https://bookwalker.jp/series/188653/",
                                   "sold_by_chapter": True}],
                                 [{"work_id": "C418294", "work_ids": ["C418294", "bw-188653"],
                                   "volumes": 13}])
    s.check(not run[0].get("sold_by_chapter"), "while 付き合ってあげてもいいかな's thirteen volumes stay a run")
    s.check(not emit._chapter_listings([], lone[:0] + [{"work_id": "bw-1", "volumes": 0}])[0]
            .get("sold_by_chapter"), "and a listing no chapter route names is left as it was")

    # A STORE FROM BEFORE `holds` IS STILL READ, because the site builds from the newest emitter
    # against whichever store was last published.
    old = relational.create(":memory:")
    old.execute("ALTER TABLE work_relation DROP COLUMN holds")
    s.check(not emit._has_column(old, "work_relation", "holds"), "an older store has no `holds`")
    s.check(emit._has_column(rel, "work_relation", "holds"), "and this one does")
    for wid in ("w02460", "w03344"):
        old.execute("INSERT INTO work (id, title) VALUES (?, 't')", (wid,))
        old.execute("INSERT INTO serialisation (work, chapters) VALUES (?, 1)", (wid,))
    old.execute("INSERT INTO work_relation (a, b, kind) VALUES ('w02460','w03344','series')")
    s.eq([r.get("related") for r in emit.series(old, "2026-11-08")["series"]
          if r["id"] == "w02460"][0],
         [{"id": "w03344", "work": "t", "kind": "series", "chapters": 1, "first": None,
           "latest": None}],
         "and emits its relations without one")

    got = emit.run(rep)
    # THE DOTTED KEYS COME BACK APART, which is the whole reason `run_report` can hold scalars and
    # still serve a shape with sections in it.
    s.eq(got["collapsed"], {"samples": 36, "thin_sitemap": 8},
         "a section stored as dotted scalars is served as a section")
    s.check("ledger" not in got,
            "and the ledger's own keys stay out of it, being the ledger's rather than the run's")
    s.eq(got["releases"], 1260, "a count comes back a number rather than the text it is stored as")
    s.eq(got["madb_release"], "1.2.21", "and the bibliography's release as the tag it is, for the footer")
    s.eq([x["source"] for x in got["sources"]], ["comicfuz"], "the census is the connector list")
    s.eq(got["sources"][0]["in_scope"], True, "with its flags as booleans rather than as 0 and 1")

    got = emit.checks(rep)
    s.eq([i["name"] for i in got["invariants"]], ["ruby covers its surface"],
         "an invariant is reported under its own kind")
    s.eq(got["invariants"][0]["violations"], 0,
         "and records `violations`, which is what the status page counts; reading a key it does "
         "not have made every check on that page render as failing")
    s.eq(got["invariants"][0]["examples"], ["w00001: ruby is short"],
         "with the findings that make a violation actionable")
    s.eq(got["budgets"][0]["budget"], 53, "a budget carries the ceiling it may not pass")
    s.check("not_measured" not in got["budgets"][0],
            "and says nothing about not being measured where it was")

    # A BUDGET THE RUN DID NOT MEASURE SAYS SO, which is what lets a reader tell "nothing to
    # report" from "not asked". `check.py` records that twenty-one budgets once caught every
    # exception and answered 0, and a gate banked the number nobody had measured.
    rep.execute("INSERT INTO check_result (kind, name, value, budget, why, not_measured, seconds,"
                " seq) VALUES ('budget','unreadable bookwalker rows',NULL,15,'rows',"
                "'source-quality budget; measured at check-in',0.0,1)")
    skipped = next(b for b in emit.checks(rep)["budgets"]
                   if b["name"] == "unreadable bookwalker rows")
    s.eq(skipped["value"], None, "a budget nobody measured reports no value")
    s.eq(skipped["not_measured"], "source-quality budget; measured at check-in",
         "and says why, rather than reporting the best possible number")

    # ── WHICH MONTHS GET AN ARCHIVE, AND WHY THE MONTH IN PROGRESS IS ONE OF THEM ─────────────
    #
    # THE MONTH IN PROGRESS USED TO BE WITHHELD and that erased updates readers had been shown. A
    # row leaves the 14-day window long before its month ends, and until the month closed there was
    # no file holding it, so the site's carry-forward had nothing to carry and a row the store
    # stopped building simply vanished. 246 of August's rows went that way. The rule is asserted
    # here because it is the kind that gets tidied back to `<` by anyone who reads the ceiling as an
    # off-by-one.
    s.eq(emit.archived_months(["2026-08-30", "2026-08-05", "2026-07-05"], "2026-07", "2026-08-31"),
         ["2026-08", "2026-07"],
         "the month the run was made in is archived, alongside the months that are done")
    s.eq(emit.archived_months(["2026-06-30"], "2026-07", "2026-08-31"), [],
         "and a month below `archive_from` is not, being a back catalogue imported in one pass "
         "rather than updates as they happened")
    s.eq(emit.archived_months(["2026-09-01"], "2026-07", "2026-08-31"), [],
         "nor is a month AFTER the run, which a date the platform states in advance can reach")
    s.eq(emit.archived_months(["2026-08", "bad", ""], "2026-07", "2026-08-31"),
         ["2026-08"], "and a date too short to name a month names none, rather than raising")

    # ── EVERY TITLE THE CORPUS HOLDS, FROM WHICHEVER SIDE ASKS ────────────────────────────────
    #
    # `emit.titles` is pure over the three collections that carry a title, because `build.py` has
    # them in memory before the store exists and `population` gets them back out of it afterwards.
    # Two callers, one function, and this is what holds for both.
    doc = emit.titles(
        [{"work": "ゆびさきと恋々"}, {"work": None}, {}],
        [{"work": "私の百合はお仕事です", "collection": "アンソロジー"},
         {"collection": None}, {"work": "ゆびさきと恋々"}],
        [{"title": {"ja": "citrus", "en": "Citrus"}}, {"title": {}}, {"title": None}],
        "2026-08-15")
    s.eq(doc["titles"], sorted(["ゆびさきと恋々", "私の百合はお仕事です", "アンソロジー", "citrus"]),
         "a title is taken from a series row, a release, a release's collection and a work")
    s.eq(doc["count"], 4, "counted once each, a work serialised and released being one title")
    s.check("ゆびさきと恋々" in doc["titles"] and doc["titles"].count("ゆびさきと恋々") == 1,
            "and a title two collections both carry appears once")
    s.eq(emit.titles([], [], [])["titles"], [],
         "no collections is no titles, which is the answer `population` refuses to invent")
    s.eq(doc["generated"], "2026-08-15", "the run's date rides along, as the file states it")

    # ── A CATALOGUED SPELLING GAINS OUR RENDERING AND KEEPS ITS OWN ───────────────────────────
    #
    # A cataloguer writes the parallel English title into the title itself, so the record under
    # 『おとなになっても=Even if we become adults』 holds the publisher's English and nothing of
    # ours. It names the same work as the record it is an alias of, where the translation is
    # already written, and 52 such spellings were counted as titles with no translation while a
    # reader who moves official-jp down EN_ORDER read English on two tabs and a romanisation on
    # the third.
    SHOWN = {"en": "Even If We Grow Up", "basis": "translated", "reading": "オトナ ニ ナッテモ",
             "en_forms": {"translated": "Even If We Grow Up"}}
    CATALOGUED = {"en": "Even if we become adults", "basis": "official-jp",
                  "reading": "オトナ ニ ナッテモ = Even if we become adults",
                  "en_forms": {"official-jp": "Even if we become adults"}}
    got = emit.our_form_from(CATALOGUED, SHOWN)
    s.eq(got["en_forms"], {"official-jp": "Even if we become adults",
                           "translated": "Even If We Grow Up"},
         "the spelling gains the translation the work already has")
    s.eq(got["en"], "Even if we become adults",
         "and keeps the English of its own, which is what a reader is shown for that spelling")
    s.eq(got["reading"], CATALOGUED["reading"],
         "with its own reading untouched, that being an answer about THIS spelling")

    # THE MAP IS A NEW OBJECT, which is the sharing that broke both earlier attempts. An entry made
    # by copying another shallowly holds the SAME `en_forms`, so a form written into one would
    # appear on the record a reader is shown as well.
    s.check(got["en_forms"] is not CATALOGUED["en_forms"]
            and got["en_forms"] is not SHOWN["en_forms"],
            "on a forms map of its own rather than either record's")
    s.eq(CATALOGUED["en_forms"], {"official-jp": "Even if we become adults"},
         "so the entry handed in is not altered")
    s.eq(SHOWN["en_forms"], {"translated": "Even If We Grow Up"},
         "and neither is the record the form came from")

    # AND NOTHING IS OVERWRITTEN. A spelling that already carries a translation of its own has
    # been decided about, and the target's is not a better answer than the one somebody wrote.
    MINE = dict(CATALOGUED, en_forms={"official-jp": "Even if we become adults",
                                      "translated": "Even Once We Are Grown"})
    s.eq(emit.our_form_from(MINE, SHOWN)["en_forms"]["translated"], "Even Once We Are Grown",
         "a spelling with a translation of its own keeps it")
    s.check(emit.our_form_from(CATALOGUED, {"en_forms": {"licensed": "Even If We Grow Up"}})
            is CATALOGUED,
            "and a target holding no translation of ours carries nothing across")

    # AND THE SHIPPED ENTRY NAMES THE TITLE IT TOOK THE FORM FROM. A store built back from the
    # file restores links from `alias_of`, so an entry that gained a translation without one came
    # back without its English: six titles failed the parity block this way.
    linked = relational.create(":memory:")
    for folded in ("おとなになっても", "おとなになっても=Evenifwebecomeadults"):
        linked.execute("INSERT INTO surface (kind, folded) VALUES ('title', ?)", (folded,))
    linked.execute("UPDATE surface SET alias_of = (SELECT id FROM surface WHERE folded = ?)"
                   " WHERE folded = ?", ("おとなになっても", "おとなになっても=Evenifwebecomeadults"))
    _real_raw = emit._raw
    emit._raw = lambda _db, _kind: {"おとなになっても": SHOWN,
                                     "おとなになっても=Evenifwebecomeadults": CATALOGUED}
    try:
        mapped = emit._map(linked, "title")
    finally:
        emit._raw = _real_raw
    cat = mapped.get("おとなになっても=Evenifwebecomeadults") or {}
    s.eq(cat.get("alias_of"), "おとなになっても",
         "a spelling with its own record names the title its translation came from")
    s.eq((cat.get("en_forms") or {}).get("translated"), "Even If We Grow Up",
         "and still gains that translation")
    s.check("alias_of" not in (mapped.get("おとなになっても") or {}),
            "while the title it points at is not marked as anyone's alias")


def newest_sighting_first(s):
    """A day of the served feed puts its latest sightings at the top, in the store's own order."""
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.executescript((pathlib.Path(relational.__file__).parent / "schema.sql").read_text())
    db.execute("INSERT INTO platform (name) VALUES ('P')")
    # Written in the order a store keeps: rows first seen earlier hold earlier rowids, and the
    # incremental write never moves them, so the order on disk says nothing about the minute.
    for rid, day, at in [("a", "2026-12-19", None), ("b", "2026-12-19", "2026-12-19T12:07"),
                         ("c", "2026-12-20", None), ("d", "2026-12-19", "2026-12-20T00:37"),
                         ("e", "2026-12-19", None)]:
        db.execute("INSERT INTO release (id, platform, published, feed_date, work_raw,"
                   " first_seen_at) VALUES (?,?,?,?,?,?)", (rid, "P", day, day, "w" + rid, at))
    db.executemany("INSERT INTO run_report (key, value) VALUES (?,?)",
                   [("generated", "2026-12-20"), ("window_days", "14")])
    doc = emit.feed_files(db)["feed/current.json"]
    doc = json.loads(doc) if isinstance(doc, str) else doc
    s.eq([r["id"] for r in doc["releases"]], ["c", "d", "b", "a", "e"],
         "days newest first; in a day the latest minute first, and rows with none as stored")
    s.check(all("first_seen_at" not in r for r in doc["releases"]),
            "the minute orders the file and is not another field a reader is served")


def main(s):
    newest_sighting_first(s)
    # ── THE UNIT ASSERTIONS RUN ALWAYS AND THE PARITY COMPARISON RUNS WHERE THERE IS A BUILD ──
    #
    # §13 STOPPED `build.py` WRITING THESE FILES, which closes the window §6 opened deliberately:
    # for as long as the compiler wrote them, an emitter could be held to what it produced, and
    # that is what proved the store and the compiler agreed. There is nothing left to disagree,
    # because the emitters are now the only producer.
    #
    # SO THE COMPARISON IS A BONUS AND NOT THE PROOF. A developer with an old build still gets it;
    # a clean checkout does not, and the assertions below the parity block are what hold in both
    # cases. Nobody should read a green run here as a parity proof, which is why this says so.
    _unit(s)
    shipped = BUILD / "credits.json"
    if not shipped.exists():
        print("emit: no build to compare against; the parity block did not run")
        return
    want = json.loads(shipped.read_text(encoding="utf-8"))

    # THE STORE IS BUILT FROM THE COMPILER'S ROWS, which is the direction §6 turns on. Reading
    # `data/build` here would prove only that the store round-trips its own input.
    source = {n: json.loads((BUILD / f"{n}.json").read_text(encoding="utf-8"))
              for n in ("series", "works") if (BUILD / f"{n}.json").exists()}
    db, _counts, refused = relational.build(path=":memory:", source=source)
    s.eq(refused, [], "the store takes the compiler's rows with nothing refused")

    got = emit.credits(db, want["generated"])
    s.eq(emit.as_text(got), emit.as_text(want),
         "`credits.json` emitted from the store is what the compiler wrote, byte for byte")

    # AND THE PARTS THAT WOULD BE EASY TO GET ALMOST RIGHT, named so a failure says which.
    s.eq(list(got), list(want), "the keys are in the file's own order")
    s.eq(len(got["credits"]), want["count"], "and the count is of what is actually there")
    roled = [(c, w) for c, v in got["credits"].items()
             for w in (v.get("works") or []) if w.get("roles")]
    s.check(roled, "AN EDGE CARRIES ITS ROLE, which the store held as 4,165 NULLs until §6 read "
                   "`roles` where the loader had asked for `role`")
    s.check(any(v.get("homophones") for v in got["credits"].values()),
            "a ruling that two credits are different people reaches the page from the store")
    s.check(any(v.get("kind") for v in got["credits"].values()),
            "and the registry's finer word for what a credit is, which `shape` cannot carry")

    # ── A DOMAIN MAY NOT BE ITS OWN INPUT, WHICH BYTE EQUALITY CANNOT SEE ─────────────────────
    #
    # The store's credit tables were loaded from `credits.json`, the file this emits. Comparing
    # against a file still on disk proved the emitter and said nothing about where its input came
    # from, so a clean checkout built empty and emitted empty. CI found that; the second time, the
    # merge map alone was still being read from the file and every retired credit address lost its
    # forwarder. This is the assertion that catches both without deleting anything.
    s.check(source and "credits" not in source,
            "the store is built from the compiler's rows with no `credits.json` among them")
    s.check(got["merged"], "A RETIRED IDENTIFIER STILL RESOLVES, which is what a forwarder needs "
                           "and what an empty merge map silently removed from the site")
    s.eq(got["merged"], want["merged"],
         "and the map is the registry's, which is where a merge is actually recorded")

    # ── THE SECOND DOMAIN: `publishers.json` ─────────────────────────────────────────────────
    houses = BUILD / "publishers.json"
    if not houses.exists():
        s.check(False, "the build must be present for this file to be compared against one")
        return
    want_h = json.loads(houses.read_text(encoding="utf-8"))
    got_h = emit.publishers(db, want_h["generated"])
    s.eq(emit.as_text(got_h), emit.as_text(want_h),
         "`publishers.json` emitted from the store is what the compiler wrote, byte for byte")
    s.check(source and "publishers" not in source,
            "and the store was built with no `publishers.json` among its inputs either")

    # WHAT BYTE EQUALITY WOULD HAVE MISSED HERE, and did until each was chased down. The parties
    # were built from an unordered `SELECT id, record`, which SQLite served from the unique index on
    # `record`, so every works list came out in a sequence with nothing to do with the compiler's.
    # A line's years were measured off the BLOCK's dates where `parties` says each folded record
    # states its own. And `imprint.parent` as a foreign key dropped the one parent that resolves to
    # no line, which a publisher page shows.
    first = next(iter(got_h["publishers"].values()))
    s.eq(first["works"][:3], next(iter(want_h["publishers"].values()))["works"][:3],
         "a house's works are in the order its print rows are, not the order a table scan gives")
    s.check(any(l.get("parent") for h in got_h["publishers"].values() for l in h["lines"]),
            "a line inside a line names its parent, including the one that resolves to no line")

    # ── `feed/credit-keys.json`, WHICH IS A TABLE WRITTEN DOWN ───────────────────────────────
    keys = BUILD / "feed" / "credit-keys.json"
    if keys.exists():
        s.eq(emit.as_compact(emit.credit_keys(db)),
             emit.as_compact(json.loads(keys.read_text(encoding="utf-8"))),
             "`feed/credit-keys.json` is `credit_spelling` and comes out of it byte for byte")

    # ── `index.json`: THE COLLAPSE IS ARITHMETIC, THE IDENTITY IS THE STORE'S ────────────────
    idx = BUILD / "index.json"
    if idx.exists():
        want_i = json.loads(idx.read_text(encoding="utf-8"))
        got_i = emit.index(db)
        # NOT BYTE EQUALITY, AND THE REASON IS WORTH MORE THAN THE ASSERTION WOULD BE. `record_credit`
        # is the splitter's division of a creator field, and the splitter answers differently
        # depending on the INTERPUNCT RULINGS, which `build.py` derives from the corpus at run time
        # and holds in memory. A store built here has none, so `るいす・まくられん` divides in two
        # where the compiler kept it whole, and 6 rows differ. docs/GAPS.md carries it.
        s.eq(len(got_i), len(want_i), "the index holds one row per work, as the compiler wrote it")
        s.eq([r["id"] for r in got_i], [r["id"] for r in want_i],
             "in the same order and standing for the same records")
        s.eq([{k: v for k, v in r.items() if k != "ci"} for r in got_i],
             [{k: v for k, v in r.items() if k != "ci"} for r in want_i],
             "and identical in every field but the one the splitter's rulings reach")
        # WHAT THE COMPARISON CAUGHT. `ci` is the people the CREATOR FIELD names in ITS order, and
        # taking `work_credit` in row order reordered 217 lists into the order identifiers were
        # minted in. Then 17 more differed because the field has TWO divisions in this project:
        # `credit_part` holds what a page renders a byline from and `record_credit` holds what the
        # splitter minted against, and `index.json` resolves through the second.
        multi = [r for r in got_i if len(r.get("ci") or []) > 2]
        s.check(multi, "a row naming several people carries them in the field's own order")
        s.eq([r["ci"] for r in got_i if r["id"] == multi[0]["id"]],
             [r["ci"] for r in want_i if r["id"] == multi[0]["id"]],
             "which is the splitter's division and not the renderer's")
        s.check(any(len(r.get("ids") or []) > 1 for r in got_i),
                "AND A WORK COMPILED FROM TWO RECORDS KEEPS BOTH ADDRESSES, because a collapse "
                "that kept one would make the other unresolvable")

    # ── `works.json`: THE RECORD LAYER, ON PARSED EQUALITY ───────────────────────────────────
    #
    # NOT BYTE EQUALITY, AND `emit.works` says why: 11 key orders on the records and 38 on the
    # volumes, each an artefact of the order the compiler merged its sources. Asserting them would
    # assert the merge order. Every key's PRESENCE and every value is asserted instead.
    wf = BUILD / "works.json"
    if wf.exists():
        want_w = json.loads(wf.read_text(encoding="utf-8"))
        got_w = emit.works(db)
        s.eq(got_w["count"], want_w["count"], "one row per catalogue record")
        s.eq([r["work_id"] for r in got_w["works"]], [r["work_id"] for r in want_w["works"]],
             "in the order the compiler wrote them")
        s.eq(sum(len(r["volumes"]) for r in got_w["works"]),
             sum(len(r["volumes"]) for r in want_w["works"]),
             "AND EVERY VOLUME ROW THE RECORDS STATE, which §5f folded four of on the ISBN and had "
             "to stop: a record listing one book twice lists two rows")
        s.eq(got_w["works"], want_w["works"],
             "and every field of every record, parsed")


    # ── ONE NAME RECORD AS THE INTERFACE GETS IT, which `feed/names.json` is 6,000 of ──────────
    #
    # THE FILE IS NOT EMITTED YET and this is the piece it is built out of, so what is asserted is
    # that an entry comes out of the TABLES and says what the record says. The map itself waits on
    # a claim being able to belong to two records, which STORE-PLAN §6 carries.
    # THE RENDERINGS ARE THEIR OWN LOAD, because the compiler cannot hand the map over until it has
    # emitted the two files the map is assembled from. A rebuild reads the shipped one, which is
    # what this does.
    shipped_names = BUILD / "feed" / "names.json"
    if shipped_names.exists():
        relational.renderings(db, json.loads(shipped_names.read_text(encoding="utf-8")))
    got_n = None
    for rid, sid, kind, spelling in db.execute(
            "SELECT id, surface, kind, spelling FROM name_record WHERE kind = 'author'"
            " ORDER BY id"):
        entry = emit._entry(db, rid, sid, kind, spelling)
        if entry and entry.get("reading") and entry.get("romaji"):
            got_n = entry
            break
    s.check(got_n, "a name record renders out of the store")
    s.eq(sorted(got_n["romaji"]), ["double", "macron", "plain"],
         "in the reader's three styles, from `romanisation` and not from a string")
    s.check(got_n.get("reading_basis"),
            "and it says how the reading was arrived at, which is the claim's own basis")
    # ── AND THE WHOLE MAP, ON PARSED EQUALITY ─────────────────────────────────────────────────
    #
    # NOT BYTES, and the reason is the file's own shape: a fact is SHARED between the two keys that
    # reach it, the catalogued spelling and the shown one, so what is written is one object under
    # two keys and the order inside it follows whichever slot was filled first.
    if shipped_names.exists():
        want_n = json.loads(shipped_names.read_text(encoding="utf-8"))
        got_map = emit.names(db, want_n["generated"])
        s.eq(list(got_map), list(want_n), "`feed/names.json` has the sections the compiler wrote")
        for section in ("titles", "authors", "publishers", "imprints", "credit_parts",
                        "floor", "phrases"):
            s.eq(sorted(got_map[section]), sorted(want_n[section]),
                 f"`{section}` is keyed exactly as the file is")
        s.eq(got_map, want_n, "and every entry of every section says what the compiler wrote")

    # ── `series.json`: THE WORK LAYER, ON PARSED EQUALITY ─────────────────────────────────────
    sf = BUILD / "series.json"
    if sf.exists() and shipped_names.exists():
        want_s = json.loads(sf.read_text(encoding="utf-8"))
        got_s = emit.series(db, want_s["generated"])
        s.eq(len(got_s["series"]), len(want_s["series"]), "one row per work")
        s.eq([r["id"] for r in got_s["series"]], [r.get("id") for r in want_s["series"]],
             "in the order the compiler wrote them")
        s.eq(got_s["series"], want_s["series"],
             "and every field of every row, parsed, including the keys that are always there "
             "and sometimes null")
        # THE ONE THING THAT CHANGED, and it is a correction. The shipped map named `w01220` as
        # what `w01234` became and `w01220` was itself retired, so the forwarder pointed at an
        # identifier the corpus no longer holds.
        s.check(all(v not in got_s["merged"] for v in got_s["merged"].values()),
                "A RETIRED IDENTIFIER RESOLVES TO A LIVE ONE, never to another retired one")
        # A DOMAIN MAY NOT BE ITS OWN INPUT, FOURTH TIME, AND THE FIRST A DEPLOY FOUND. The work
        # merge map was read from `series.json`, which this emits, so a clean checkout built an
        # empty map, emitted an empty map, and `pages.forwarders` deleted the stub at all 153
        # retired work addresses. The registry states the merge and is where it is read from.
        s.check(got_s["merged"],
                "A RETIRED WORK ADDRESS STILL RESOLVES, which is what a forwarder needs and what "
                "an empty merge map silently removes from the site")
        s.eq(got_s["merged"], want_s["merged"] | got_s["merged"],
             "and every merge the shipped file knows about is one the registry states")
        s.eq(got_s["thresholds"], want_s["thresholds"],
             "and the thresholds are `facts/serialisation`'s rather than a second copy")

    # ── THE FEED: ONE EMITTER FOR THE WINDOW AND FOR EVERY ARCHIVED MONTH ─────────────────────
    #
    # A row is the same row wherever it is filed, so what differs between the two files is the date
    # filter over them. The archive is re-derived on every build and what is locked is the ROW SET
    # rather than the bytes, which is what lets a name the store has since corrected reach a month
    # that was published before the correction.
    for name in ("current", "2026-07"):
        ff = BUILD / "feed" / f"{name}.json"
        if not ff.exists():
            continue
        want_f = json.loads(ff.read_text(encoding="utf-8"))["releases"]
        got_f = emit.feed(db, [r["id"] for r in want_f])
        s.eq(len(got_f), len(want_f), f"`feed/{name}.json` holds every release the compiler wrote")
        s.eq(got_f, want_f, f"and every field of every row of `feed/{name}.json`, parsed")

    # ── `feed/meta.json`: THE CENSUS, AND WHAT THE RUN SAYS ABOUT ITSELF ──────────────────────
    mf = BUILD / "feed" / "meta.json"
    if mf.exists():
        want_m = json.loads(mf.read_text(encoding="utf-8"))
        # THE STORE IS BUILT FROM THE COMPILER'S ROWS and this test has only the file, so the
        # census is handed in the way `build.py` hands it in. What is proved is the round trip:
        # what the compiler wrote goes into the tables and comes back out of them unchanged.
        censused, _c2, refused_m = relational.build(path=":memory:", source={"meta": want_m})
        s.eq(refused_m, [], "the census loads with nothing refused")
        got_m = emit.meta(censused, want_m["generated"], want_m["window_days"],
                          want_m["archive_from"], want_m["archive_months"],
                          want_m["samples_dropped"])
        s.eq(list(got_m), list(want_m), "`feed/meta.json` has the keys the compiler wrote")
        s.eq(got_m, want_m, "and every one of their values, parsed")
        s.check(got_m["platforms"] and got_m["platforms"][0]["id"] == want_m["platforms"][0]["id"],
                "A CENSUS KEEPS ITS OWN ORDER, which two platforms sharing a rank make "
                "underivable from the numbers in it")

    s.check(not any(emit._entry(db, rid, sid, k, sp)
                    for rid, sid, k, sp in db.execute(
                        "SELECT id, surface, kind, spelling FROM name_record"
                        " WHERE entity = 'notation'")),
            "A NAME WITH A ROLE WELDED ON ANSWERS NOTHING, because the store holds the person "
            "separately and a lookup on the raw field has to reach them")


if __name__ == "__main__":
    sys.exit(testkit.run(main, __file__))
