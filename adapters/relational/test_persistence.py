#!/usr/bin/env python3
"""persistence: no work leaves the corpus without a ruling.

COVERS = ['adapters/relational/persistence.py']
"""
import pathlib
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import persistence as p                                                 # noqa: E402
import testkit                                                          # noqa: E402


def store(works, forwards=(), ruled=()):
    """A store holding only what the comparison reads."""
    db = sqlite3.connect(":memory:")
    db.executescript("CREATE TABLE work (id TEXT PRIMARY KEY, title TEXT);"
                     "CREATE TABLE superseded (id TEXT PRIMARY KEY, work TEXT, credit TEXT,"
                     " publisher TEXT);"
                     "CREATE TABLE scope_ruling (work TEXT PRIMARY KEY, disposition TEXT);"
                     "CREATE TABLE content_flag (title TEXT PRIMARY KEY, withhold INTEGER);"
                     "CREATE TABLE withheld (title TEXT PRIMARY KEY, reason TEXT);"
                     "CREATE TABLE serialisation (work TEXT PRIMARY KEY, chapters INTEGER);"
                     "CREATE TABLE print_row (work TEXT);")
    db.executemany("INSERT INTO work VALUES (?, ?)", works)
    db.executemany("INSERT INTO superseded (id, work) VALUES (?, ?)", forwards)
    db.executemany("INSERT INTO scope_ruling VALUES (?, ?)", ruled)
    db.commit()                     # an open write makes `backup` wait on it for good
    return db


def issues(s):
    """One issue per carried work, opened once, closed when the work is answered for again."""
    pe = p
    carried = [{"work": "w00002", "title": "残る", "last_confirmed": "2026-11-01",
                "carried_since": "2026-12-02"},
               {"work": "w00003", "title": "新しい", "last_confirmed": "2026-11-20",
                "carried_since": "2026-12-03"}]
    got = pe.issue_plan(carried, {"Carried forward: w00002 残る (old spelling)": 11,
                                  "Carried forward: w00001 戻った": 12,
                                  "Source failing: other": 13})
    s.eq([(x["action"], x.get("title") or x.get("number")) for x in got],
         [("open", "Carried forward: w00003 新しい"), ("close", 12)],
         "a carried work with no issue gets one, a work answered for again has its issue closed, "
         "an issue is matched by its work id whatever the title says, and other issues are left")
    s.check("2026-11-20" in got[0]["body"] and "takedown" in got[0]["body"],
            "the issue says when a source last confirmed the work and what a person may decide")
    s.eq(pe.issue_plan([], {}), [], "nothing carried and nothing open is nothing to do")
    db = full("2026-12-02")
    db.execute("INSERT INTO work (id, title) VALUES ('w00007', 'ある作品')")
    db.execute("INSERT INTO work_carried (work, last_confirmed, carried_since)"
               " VALUES ('w00007', '2026-11-01', '2026-12-02')")
    s.eq(pe.carried_works(db), [{"work": "w00007", "title": "ある作品",
                                 "last_confirmed": "2026-11-01", "carried_since": "2026-12-02"}],
         "and the carried works are read from the store")


def refused_row(s):
    """A work whose `serialisation` row the schema refused stays on the site."""
    import emit
    import relational

    def one(offers, ruled=False):
        db = relational.create(":memory:")
        db.execute("INSERT INTO work (id, title) VALUES ('w00007', 'ある作品')")
        for platform, url in offers:
            db.execute("INSERT OR IGNORE INTO platform (name) VALUES (?)", (platform,))
            db.execute("INSERT INTO offer (work, platform, url) VALUES ('w00007', ?, ?)",
                       (platform, url))
        if ruled:
            db.execute("INSERT INTO withheld (title, reason) VALUES ('ある作品', 'ruled')")
        return db

    def served(db):
        return [(r["id"], r["latest"], [x["url"] for x in r["sources"]])
                for r in emit.series(db, "2026-12-24")["series"]]

    a, b = ("甲", "https://a.jp/1"), ("乙", "https://b.jp/1")
    prev = one([a, b])
    prev.execute("INSERT INTO serialisation (work, offer, chapters, latest) SELECT 'w00007', id, 3,"
                 " '2026-12-20' FROM offer WHERE platform = '乙'")
    new = one([("丙", "https://c.jp/1"), a, b])
    # THE LOADER'S OWN INSERT SITE, handed a count the table requires and will not take, so there is
    # no going in without it.
    refused = []
    relational._putter(new, refused, quarantine=True, at="2026-12-24")(
        "INSERT INTO serialisation (work, chapters, latest) VALUES (?,?,?)",
        ("w00007", -1, "2026-12-24"), "serialisation w00007")
    s.eq((len(refused), served(new)), (1, []), "the refused row takes the work off every list")
    s.eq(p.lost(prev, new), [("w00007", "ある作品")], "which the loss check reports")
    s.eq(p.carry(prev, new, "2026-12-24"), [], "its sources answered, so it is not marked carried")
    s.eq(new.execute("SELECT count(*) FROM work_carried").fetchone()[0], 0, "nor recorded as such")
    s.eq(served(new), [("w00007", "2026-12-20", ["https://b.jp/1", "https://c.jp/1",
                                                 "https://a.jp/1"])],
         "it is served with the row last published, drawn from the same offer, beside every offer "
         "this run read")
    s.eq((p.lost(prev, new), new.execute("SELECT count(*) FROM quarantine").fetchone()[0]), ([], 1),
         "nothing is lost, and the refused row is still there to be found")
    moved = one([a])
    p.carry(prev, moved, "2026-12-24")
    s.eq(served(moved), [("w00007", "2026-12-20", ["https://a.jp/1"])],
         "with that offer gone the row is drawn from the first the work has")
    out = one([a], ruled=True)
    s.eq((p.lost(prev, out), p.carry(prev, out, "2026-12-24"), served(out)), ([], [], []),
         "and a work a person withheld is not brought back")
    s.eq(p.lost(new, one([a])), [("w00007", "ある作品")], "the restored row protects it next time too")

    # A WORK KNOWN ONLY IN PRINT is listed by its print row, and has no chapter to be listed by.
    def printed(rows):
        db = one([])
        db.execute("INSERT INTO record (id, work, title) VALUES ('madb:1', 'w00007', 'ある作品')")
        db.execute("INSERT INTO serialisation (work) VALUES ('w00007')")
        for first in rows:
            db.execute("INSERT INTO print_row (work, record, first) VALUES ('w00007', 'madb:1', ?)",
                       (first,))
            db.execute("INSERT INTO print_row_record (print_row, record) VALUES (1, 'madb:1')")
        return db

    book, bare = printed(["2024-03"]), printed([])
    s.eq(p.lost(book, bare), [("w00007", "ある作品")],
         "a work left with no chapter and no print row is on no list, and the check says so")
    s.eq((p.carry(book, bare, "2026-12-24"), p.lost(book, bare)), ([], []), "it is relisted")
    s.eq([(b["first"], b["work_id"]) for r in emit.series(bare, "2026-12-24")["series"]
          for b in r["print"]], [("2024-03", "madb:1")], "by the print row last published")

    # ITS ONLY RECORD GIVEN TO ANOTHER WORK, beside a work missing altogether.
    book.execute("INSERT INTO work (id, title) VALUES ('w00008', '隣')")
    book.execute("INSERT INTO serialisation (work, chapters) VALUES ('w00008', 2)")
    given = printed(["2024-03"])
    given.execute("INSERT INTO work (id, title) VALUES ('w00009', '別の作品')")
    given.execute("INSERT INTO serialisation (work) VALUES ('w00009')")
    given.execute("UPDATE print_row SET work = 'w00009'")
    s.eq((p.carry(book, given, "2026-12-24"), p.lost(book, given),
          given.execute("SELECT work FROM print_row").fetchall()),
         (["w00008"], [("w00007", "ある作品")], [("w00009",)]),
         "whose record it is is left to a person: the loss is named, and the missing work is carried")
    # THE SAME, WITH THE WORK ITSELF GONE: minted again under another id.
    again = one([])
    again.execute("UPDATE work SET id = 'w00009'")
    again.execute("INSERT INTO record (id, work, title) VALUES ('madb:1', 'w00009', 'ある作品')")
    again.execute("INSERT INTO serialisation (work) VALUES ('w00009')")
    again.execute("INSERT INTO print_row (work, record) VALUES ('w00009', 'madb:1')")
    s.eq((p.carry(book, again, "2026-12-24"), p.lost(book, again)),
         (["w00007", "w00008"], [("w00007", "ある作品")]), "both are carried and the first is named")

    # TWO PRINT ROWS, one of them given away; and a folded record given away.
    def two(first_work, folded=False):
        db = printed([])
        db.execute("INSERT INTO work (id, title) VALUES ('w00009', '別の作品')")
        db.execute("INSERT INTO serialisation (work, chapters) VALUES ('w00009', 5)")
        db.execute("INSERT INTO record (id, work, title) VALUES ('madb:2', 'w00007', 'ある作品')")
        if first_work:
            db.execute("INSERT INTO print_row (id, work, record) VALUES (1, ?, 'madb:1')",
                       (first_work,))
            db.execute("INSERT INTO print_row_record (print_row, record) VALUES (1, 'madb:1')")
        return db

    def rows(db):
        return (db.execute("SELECT work, record FROM print_row ORDER BY record").fetchall(),
                db.execute("SELECT p.work, r.record FROM print_row p JOIN print_row_record r"
                           " ON r.print_row = p.id ORDER BY 1, 2").fetchall())

    had = two("w00007")
    had.execute("INSERT INTO print_row (id, work, record) VALUES (2, 'w00007', 'madb:2')")
    left = two("w00009")
    p.carry(had, left, "2026-12-24")
    s.eq((p.lost(had, left), rows(left)[0]), ([], [("w00009", "madb:1"), ("w00007", "madb:2")]),
         "the row nobody else claims lists the work, and the other stays where it was given")
    torn = two(None)
    torn.execute("CREATE TRIGGER no BEFORE INSERT ON print_row_record WHEN NEW.record = 'madb:1'"
                 " BEGIN SELECT RAISE(ABORT, 'no'); END")
    p.carry(had, torn, "2026-12-24")
    s.eq(rows(torn)[0], [("w00007", "madb:2")], "and a row that fails partway leaves nothing of itself")
    run = two("w00007")
    run.execute("INSERT INTO print_row_record (print_row, record) VALUES (1, 'madb:2')")
    taken = two(None)
    taken.execute("INSERT INTO print_row (id, work, record) VALUES (2, 'w00009', 'madb:2')")
    p.carry(run, taken, "2026-12-24")
    s.eq((p.lost(run, taken), rows(taken)), ([], ([("w00007", "madb:1"), ("w00009", "madb:2")],
                                                 [("w00007", "madb:1")])),
         "a record folded into its run and given away is not listed under both")
    # ITS SEAT GOES WITH IT, and the seats of the records that stay are kept.
    seats = [(1, 0, "甲社", "2024-01"), (1, 1, "甲社", "2024-05"), (1, 2, "乙社", None), (1, 3, "丙社", "2024-07")]
    run.executemany("INSERT INTO print_party (print_row, seq, seat, publisher_raw, first)"
                    " VALUES (?, ?, 'publisher', ?, ?)", seats)
    want = [("w00007", "甲社", "2024-01"), ("w00007", "乙社", None), ("w00007", "丙社", "2024-07")]

    def seated(own, *folded, record="madb:3", holds=("madb:2",)):
        """The seats `w00007` has back, with madb:2 given to `w00009`, whose run is of `record`, folds
        in what `holds` names and has these seats."""
        db = two(None)
        db.execute("INSERT INTO print_row (id, work, record) VALUES (2, 'w00009', ?)", (record,))
        db.executemany("INSERT INTO print_row_record (print_row, record) VALUES (2, ?)",
                       [(r,) for r in (record, *holds) if r != "madb:4" or db.execute(
                           "INSERT INTO record (id, work, title) VALUES ('madb:4', 'w00009', 'x')")])
        db.executemany("INSERT INTO print_party (print_row, seq, seat, publisher_raw, first, last)"
                       " VALUES (2, ?, 'publisher', ?, ?, '2026-12')",
                       [(n, *x) for n, x in enumerate((own, *folded))])
        p.carry(run, db, "2026-12-24")
        return db.execute("SELECT r.work, y.publisher_raw, y.first FROM print_party y JOIN print_row r"
                          " ON r.id = y.print_row WHERE r.work = 'w00007' ORDER BY y.seq").fetchall()
    moved, kept = ("甲社", "2024-05"), ("丙社", "2024-07")
    whole = [want[0], ("w00007", *moved), *want[1:]]
    s.eq(seated(moved, record="madb:2", holds=()), want, "and the house counts that book once, its last volume moved")
    s.eq(seated(kept, moved), want,
         "nor twice where the other work folds it in, and that run's own seat is not taken for it")
    s.eq([seated(("丁社", "2020-01"), *x, holds=("madb:2", "madb:4")) for x in ((moved, kept), (("甲社", "2024-06"), kept))],
         [whole, whole], "nor is any taken where another record is folded in beside it, which may be a book that stays")
    s.eq(seated(moved, kept, record="madb:2", holds=("madb:4",)), want,
         "nor, in the record's own run, the seat of a record folded into that")
    s.eq(seated(want[0][1:], record="madb:2", holds=()), whole, "and the seat of this work's own record is never the one taken")
    # FOLDED INTO ONE WORK'S RUN AND SHOWN BY ANOTHER IN BOTH STORES, which nobody moved.
    both = two("w00007")
    both.execute("INSERT INTO print_row (id, work, record) VALUES (2, 'w00009', 'madb:2')")
    both.execute("INSERT INTO print_row_record (print_row, record) VALUES (1, 'madb:2')")
    still = two(None)
    still.execute("INSERT INTO print_row (id, work, record) VALUES (2, 'w00009', 'madb:2')")
    p.carry(both, still, "2026-12-24")
    s.eq((p.lost(both, still), rows(still)[1]), ([], [("w00007", "madb:1"), ("w00007", "madb:2")]),
         "a record both works had before is still both works'")
    inside = two(None)
    inside.execute("INSERT INTO print_row (id, work, record) VALUES (2, 'w00009', 'madb:2')")
    inside.execute("INSERT INTO print_row_record (print_row, record) VALUES (2, 'madb:1')")
    p.carry(two("w00007"), inside, "2026-12-24")
    s.eq(p.lost(two("w00007"), inside), [("w00007", "ある作品")],
         "nor is a record another work's run now folds in")

    # HELD AND SHOWN NOWHERE, on its first run, with no last store to compare it with.
    s.eq((p.unlisted(one([a])), p.unlisted(prev), p.unlisted(printed(["2024-03"]))),
         ([("w00007", "ある作品")], [], []), "a new work no list shows is named")

    # A WORK WHOSE CHAPTERS FELL TO NONE keeps the chapters it was listed by.
    zero = one([b])
    zero.execute("INSERT INTO serialisation (work, chapters) VALUES ('w00007', 0)")
    p.carry(prev, zero, "2026-12-24")
    s.eq(served(zero), [("w00007", "2026-12-20", ["https://b.jp/1"])], "with the row last published")
    # A FAILURE HALFWAY LEAVES THE WORK AS THIS COMPILE HAD IT.
    half = one([b])
    half.execute("INSERT INTO serialisation (work, chapters, latest_ep) VALUES ('w00007', 0, '今')")
    half.execute("CREATE TRIGGER no BEFORE INSERT ON serialisation BEGIN"
                 " SELECT RAISE(ABORT, 'no'); END")
    p.carry(prev, half, "2026-12-24")
    s.eq(half.execute("SELECT chapters, latest_ep FROM serialisation").fetchall(), [(0, "今")],
         "its own row is not deleted for one that could not go in")

    # THE HOUSE ON THE PRINT ROW, by the id it has in the new store or under a corrected name.
    housed = printed(["2024-03"])
    housed.execute("INSERT INTO publisher (id, name) VALUES ('h00001', '甲社')")
    housed.execute("UPDATE print_row SET publisher = 'h00001', publisher_raw = '甲社'")
    housed.execute("INSERT INTO print_party (print_row, publisher, publisher_raw, seat)"
                   " VALUES (1, 'h00001', '甲社', 'publisher')")
    for here, want in (("('h00001', '甲社')", "h00001"), ("('h00001', '甲社改')", "h00001"),
                       ("('h00002', '甲社')", "h00002"), ("('h00003', '乙社')", "h00001")):
        bare = printed([])
        bare.execute(f"INSERT INTO publisher (id, name) VALUES {here}")
        p.carry(housed, bare, "2026-12-24")
        s.eq((p.lost(housed, bare), bare.execute("SELECT publisher FROM print_row").fetchall(),
              bare.execute("SELECT publisher FROM print_party").fetchall()),
             ([], [(want,)], [(want,)]), f"relisted with its publisher where the new store holds {here}")
        s.eq(bare.execute("SELECT work, publisher, seat FROM work_publisher").fetchall(),
             [("w00007", want, "publisher")], "and the store joins it to that publisher")

    # TWO RUNS OF ONE HOUSE, each under a line of its own: the line stated is the one the loader states.
    lined = printed([])
    lined.execute("INSERT INTO publisher (id, name) VALUES ('h00001', '甲社')")
    lined.executemany("INSERT INTO imprint (id, publisher, name) VALUES (?, 'h00001', ?)", [(1, "壱"), (2, "弐")])
    lined.executemany("INSERT INTO print_row (id, work, record) VALUES (?, 'w00007', ?)", [(1, "madb:1"), (2, "madb:2")])
    lined.executemany("INSERT INTO print_party (print_row, publisher, publisher_raw, seat, imprint)"
                      " VALUES (?, 'h00001', '甲社', 'publisher', ?)", [(1, 1), (2, 2)])
    relined = printed([])
    relined.execute("INSERT INTO publisher (id, name) VALUES ('h00001', '甲社')")
    relined.executemany("INSERT INTO imprint (id, publisher, name) VALUES (?, 'h00001', ?)", [(1, "壱"), (2, "弐")])
    p.carry(lined, relined, "2026-12-24")
    s.eq(relined.execute("SELECT imprint FROM work_publisher").fetchall(), [(2,)],
         "and the line it is joined under is chosen over every run")

    # A PRINT ROW THIS SCHEMA NO LONGER ADMITS comes back without the value refused.
    book.execute("PRAGMA ignore_check_constraints = ON")
    book.execute("UPDATE print_row SET first = '2024/3'")
    again = printed([])
    s.eq((p.carry(book, again, "2026-12-24"), p.lost(book, again),
          again.execute("SELECT record, first FROM print_row").fetchall(),
          again.execute("SELECT count(*) FROM print_row_record").fetchone()[0]),
         (["w00008"], [], [("madb:1", None)], 1), "with the records that hang from it")

    # A WORK THAT CANNOT BE RELISTED IS STILL REPORTED, and costs no other its carry.
    stuck = printed([])
    stuck.execute("CREATE TRIGGER no BEFORE INSERT ON print_row BEGIN SELECT RAISE(ABORT, 'no'); END")
    s.eq((p.carry(book, stuck, "2026-12-24"), p.lost(book, stuck)),
         (["w00008"], [("w00007", "ある作品")]), "the loss stands, so the publish is held")

    # THE RENDERING ITS OLD CHAPTER NAME IS SHOWN THROUGH comes back with the row.
    spoken, silent = one([]), one([])
    spoken.execute("INSERT INTO serialisation (work, chapters, latest_ep) VALUES ('w00007', 1,"
                   " '最終話')")
    spoken.execute("INSERT INTO surface (kind, folded) VALUES ('floor', ?)",
                   (p.fold("最終話"),))
    p.carry(spoken, silent, "2026-12-24")
    s.eq(silent.execute("SELECT count(*) FROM surface WHERE kind = 'floor'").fetchone()[0], 1,
         "so an English page does not fall back to Japanese")

    # A ROW THIS SCHEMA NO LONGER ADMITS, published before a check was tightened.
    old = one([b])
    old.execute("PRAGMA ignore_check_constraints = ON")
    old.execute("INSERT INTO serialisation (work, chapters, latest) VALUES ('w00007', 3, 'December')")
    old.execute("INSERT INTO work (id, title) VALUES ('w00008', '隣')")
    old.execute("INSERT INTO serialisation (work, chapters) VALUES ('w00008', 2)")
    now = one([b])
    s.eq((p.carry(old, now, "2026-12-24"), sorted(served(now)), p.lost(old, now)),
         (["w00008"], [("w00007", None, ["https://b.jp/1"]), ("w00008", None, [])], []),
         "comes back without the value refused, and the work missing beside it is carried")


def bad_values(s):
    """A value the schema refuses costs that value, in the rows a work is listed through."""
    import relational
    sql = "INSERT INTO serialisation (work, chapters, latest, first) VALUES (?,?,?,?)"
    row = ("w00007", 4, "2026/12/24", "last year")
    for unattended in (False, True):
        db, refused = relational.create(":memory:"), []
        put = relational._putter(db, refused, quarantine=unattended, at="2026-12-24")
        db.execute("INSERT INTO platform (name) VALUES ('甲')")
        work = "INSERT OR IGNORE INTO work (id, title, first_publication) VALUES (?,?,?)"
        s.eq((put(work, ("w00007", "ある作品", "2026-12"), "work"),
              put(work, ("w00007", "ある作品", "2026-12"), "work"), refused), (True, True, []),
             "a work and the same work again are both taken, and nothing is refused")
        s.eq((put(sql, row, "ser"),
              db.execute("SELECT chapters, latest, first FROM serialisation").fetchall()),
             (True, [(4, None, None)]) if unattended else (False, []),
             "unattended the row goes in without its two bad dates; attended it is refused whole")
        s.eq(put(work, ("w00008", "隣", "soon"), "work w00008"), unattended,
             "a work's own bad date is a refusal, though the insert ignores duplicates")
        s.eq(put(work, ("w00009", "", None), "work w00009"), False, "a title is required")
        s.eq([w for w, _e in refused], ["ser", "work w00008", "work w00009"], "each counted once")
        s.eq((put(work, ("w12", "短い", None), "work w12"),
              db.execute("SELECT count(*) FROM work WHERE id IS NULL").fetchone()[0]), (False, 0),
             "a malformed id is refused, and never stored as no id at all")
        s.eq(db.execute("SELECT count(*) FROM quarantine").fetchone()[0], 4 if unattended else 0,
             "and quarantined as it arrived, on the unattended run")
        # A BAD VALUE AFTER A GOOD ONE: the good one is kept, though leaving it out was tried first.
        s.eq((put("INSERT INTO offer (work, platform, url, latest, retrieved) VALUES (?,?,?,?,?)",
                  ("w00007", "甲", "https://a.jp/1", "2026-12-01", "today"), "offer"),
              db.execute("SELECT latest, retrieved FROM offer").fetchall()),
             (True, [("2026-12-01", None)]) if unattended else (False, []),
             "only the value refused is left out")
        # A VALUE THE TABLE REQUIRES falls to the table's default where it has one.
        s.eq((put("INSERT INTO offer (work, platform, url, instalments, free, latest) VALUES (?,?,?,?,?,?)",
                  ("w00007", "甲", "https://a.jp/2", 7, None, "soon"), "offer 2"),
              put("INSERT INTO offer (work, platform, url, instalments, partial) VALUES (?,?,?,?,?)",
                  ("w00007", "甲", "https://a.jp/3", -1, 5), "offer 3"),
              db.execute("SELECT instalments, free, latest, partial FROM offer WHERE url > 'https://a.jp/1'"
                         " ORDER BY url").fetchall()),
             (True, True, [(7, 0, None, 0), (0, 0, None, 0)]) if unattended
             else (False, False, []), "so the work keeps its link to the platform")
        s.eq(put("INSERT INTO serialisation (work, chapters) VALUES (?,?)", ("w00008", -1), "ser 2"), False,
             "and not on the row whose default is no chapters: the carry has the last good one")
        s.eq(put("INSERT INTO print_row (work, record, first) VALUES (?,?,?)",
                 ("w00007", "madb:1", "2024/3"), "print"), unattended, "a print row likewise")
        if unattended:
            s.eq(db.execute("SELECT record FROM print_row WHERE id = last_insert_rowid()").fetchall(),
                 [("madb:1",)], "and the row id the caller reads is the print row's")


def main(s):
    issues(s)
    refused_row(s)
    bad_values(s)
    carrying(s)
    carrying_by_identity(s)
    prev = store([("w00001", "残る"), ("w00002", "合わさる"), ("w03443", "きっと、彼女が好きだから"),
                  ("w00004", "外れる"), ("w00005", "見直す")],
                 forwards=[("w00009", "w00001")])
    # w03443 AS IT WAS: minted again under another id, and not marked as the same work.
    new = store([("w00001", "残る"), ("w00003", "合わさった先"), ("w03529", "きっと、彼女が好きだから")],
                forwards=[("w00002", "w00003"), ("w00009", "w00001")],
                ruled=[("w00004", "out-of-scope"), ("w00005", "review")])
    s.eq(p.lost(prev, new), [("w00005", "見直す"), ("w03443", "きっと、彼女が好きだから")],
         "a work minted again under another id is lost, and so is one only under review; a merge, "
         "a scope ruling and a work still held are not")
    s.eq(p.lost(store([("w00001", "a")], forwards=[("w00009", "w00001")]), store([("w00002", "b")])),
         [("w00001", "a"), ("w00009", "a")],
         "an id the last store forwarded was published, and has to keep resolving")
    s.check(p.resolves("w1", {"w3": ""}, {"w1": "w2", "w2": "w3"}, set()),
            "a chain of retired ids is followed to the work it reaches")
    s.check(not p.resolves("w1", {}, {"w1": "w2", "w2": "w1"}, set()),
            "and a loop reaches nothing")

    with tempfile.TemporaryDirectory() as d:
        s.raises(FileNotFoundError, lambda: p.check(pathlib.Path(d) / "absent.sqlite",
                                                    pathlib.Path(d) / "absent.sqlite"),
                 "a comparison with no baseline has not passed")
        a, b = pathlib.Path(d) / "prev.sqlite", pathlib.Path(d) / "new.sqlite"
        for path, db in ((a, prev), (b, new)):
            out = sqlite3.connect(path)
            db.backup(out)
            out.close()
        s.eq(len(p.check(a, b)), 2, "and the files are read as the rows were")
        s.eq(p.main(["--check", "--prev", str(a), "--store", str(b)]), 1,
             "the command fails where a work is lost")
        s.eq(p.main(["--check", "--prev", str(b), "--store", str(b)]), 0, "and passes where none is")
        s.eq(p.main(["--check", "--prev", str(pathlib.Path(d) / "absent.sqlite"), "--store", str(b)]),
             1, "and fails, saying why, where there is nothing to compare with")

    # THE BASELINE IS THE STORE THIS TREE'S HISTORY PUBLISHED, not simply the newest one.
    import json
    import subprocess
    with tempfile.TemporaryDirectory() as d:
        g = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, text=True,
                                      check=True).stdout.strip()
        g("init", "-q")
        g("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q",
          "--allow-empty", "-m", "a")
        first = g("rev-parse", "HEAD")
        g("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q",
          "--allow-empty", "-m", "b")
        g("checkout", "-q", "-b", "side", first)
        g("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q",
          "--allow-empty", "-m", "c")
        later = g("rev-parse", "master") if g("branch", "--list", "master") else g("rev-parse", "main")
        real_root, real_gh, real_slug = p.ROOT, p._gh, p.repo_slug
        p.ROOT, p.repo_slug = pathlib.Path(d), (lambda: "o/r")
        tags = {"store-new": (later, "2026-12-02T04:00:00Z"), "store-old": (first, "2026-12-01T04:00:00Z")}
        def gh(*args, timeout=None):
            if args[:2] == ("release", "list"):
                return json.dumps([{"tagName": k, "createdAt": v[1]} for k, v in tags.items()])
            return tags[args[1].rsplit("/", 1)[1]][0] + "\n"
        p._gh = gh
        try:
            s.check(p.is_ancestor(first) and not p.is_ancestor(later),
                    "a commit in the tree's history is its ancestor, and one only on another line is not")
            s.eq(p.baseline_tag(), "store-old",
                 "a tree that never held the newest store's works is compared with the store it descends from")
            s.check(not p.is_ancestor("0" * 40),
                    "a commit the clone does not hold, as a runner's clone does not hold a later "
                    "publish, is not in its history")
            tags["store-unseen"] = ("1" * 40, "2026-12-03T04:00:00Z")
            s.eq(p.baseline_tag(), "store-old",
                 "so a newer store from a commit the clone never fetched is passed over, not an error")
        finally:
            p.ROOT, p._gh, p.repo_slug = real_root, real_gh, real_slug


SCHEMA = """
    CREATE TABLE serialisation (work TEXT PRIMARY KEY REFERENCES work(id), chapters INTEGER);
    CREATE TABLE print_row (id INTEGER PRIMARY KEY, work TEXT REFERENCES work(id));
PRAGMA foreign_keys = ON;
CREATE TABLE work (id TEXT PRIMARY KEY, title TEXT);
CREATE TABLE superseded (id TEXT PRIMARY KEY, work TEXT REFERENCES work(id) ON DELETE CASCADE,
                         credit TEXT, publisher TEXT);
CREATE TABLE scope_ruling (work TEXT PRIMARY KEY, disposition TEXT);
CREATE TABLE content_flag (title TEXT PRIMARY KEY, withhold INTEGER);
CREATE TABLE withheld (title TEXT PRIMARY KEY, reason TEXT);
CREATE TABLE store_stamp (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE credit (id TEXT PRIMARY KEY, name TEXT);
CREATE TABLE work_credit (work TEXT REFERENCES work(id) ON DELETE CASCADE,
                          credit TEXT REFERENCES credit(id), PRIMARY KEY (work, credit));
CREATE TABLE work_relation (a TEXT REFERENCES work(id) ON DELETE CASCADE,
                            b TEXT REFERENCES work(id) ON DELETE CASCADE, PRIMARY KEY (a, b));
CREATE TABLE release (id INTEGER PRIMARY KEY, work TEXT REFERENCES work(id) ON DELETE CASCADE,
                      ep TEXT);
CREATE TABLE release_access_mode (release INTEGER REFERENCES release(id) ON DELETE CASCADE,
                                  mode TEXT, PRIMARY KEY (release, mode));
CREATE TABLE work_carried (work TEXT PRIMARY KEY REFERENCES work(id) ON DELETE CASCADE,
                           last_confirmed TEXT NOT NULL, carried_since TEXT NOT NULL);
"""


def full(generated):
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    db.execute("INSERT INTO store_stamp VALUES ('generated', ?)", (generated,))
    return db


def carrying(s):
    """A work no source answers for is carried forward whole (PERSISTENCE-PLAN step 6)."""
    prev = full("2026-12-01")
    prev.executescript("""
        INSERT INTO work VALUES ('w00001', '残る'), ('w00002', '消えた'), ('w00003', '隣');
        INSERT INTO credit VALUES ('c00001', '作者');
        INSERT INTO work_credit VALUES ('w00002', 'c00001');
        INSERT INTO work_relation VALUES ('w00002', 'w00003');
        INSERT INTO release VALUES (7, 'w00002', '第1話'), (8, 'w00002', '第2話');
        INSERT INTO release_access_mode VALUES (7, 'free'), (8, 'purchase');
        INSERT INTO superseded (id, work) VALUES ('w00009', 'w00001');
    """)
    new = full("2026-12-02")
    # RELEASE 7 ALREADY ADDRESSES ANOTHER ROW HERE, so the carried one must be numbered afresh.
    new.executescript("""
        INSERT INTO work VALUES ('w00001', '残る');
        INSERT INTO release VALUES (7, 'w00001', '別の話');
    """)
    got = p.carry(prev, new, "2026-12-02")
    s.eq(sorted(got), ["w00002", "w00003", "w00009"],
         "every work and forward the last store answered for and this one does not is carried")
    s.eq(new.execute("SELECT ep FROM release WHERE work = 'w00002' ORDER BY ep").fetchall(),
         [("第1話",), ("第2話",)], "with its releases")
    s.eq(new.execute("SELECT ep FROM release WHERE id = 7").fetchone(), ("別の話",),
         "and a release number this store already uses is left to its own row")
    s.eq(sorted(new.execute("SELECT r.ep, m.mode FROM release_access_mode m JOIN release r "
                            "ON r.id = m.release WHERE r.work = 'w00002'").fetchall()),
         [("第1話", "free"), ("第2話", "purchase")],
         "and the rows below a renumbered release follow it to its new number")
    s.eq(new.execute("SELECT name FROM credit").fetchall(), [("作者",)],
         "a credit the new store lacks is brought with the work that names it")
    s.eq(new.execute("SELECT work, last_confirmed, carried_since FROM work_carried ORDER BY work")
         .fetchall(), [("w00002", "2026-12-01", "2026-12-02"), ("w00003", "2026-12-01", "2026-12-02")],
         "each is marked as carried, confirmed on the last store's date")
    s.eq(new.execute("PRAGMA foreign_key_check").fetchall(), [], "and nothing it brings dangles")
    s.eq(p.lost(prev, new), [], "after which nothing the last store held is lost")

    # A SECOND NIGHT. The store carried last night is the baseline now, and the dates stay put.
    tonight = full("2026-12-03")
    tonight.execute("INSERT INTO work VALUES ('w00001', '残る')")
    p.carry(new, tonight, "2026-12-03")
    s.eq(tonight.execute("SELECT work, last_confirmed, carried_since FROM work_carried "
                         "WHERE work = 'w00002'").fetchone(), ("w00002", "2026-12-01", "2026-12-02"),
         "a work carried again keeps the day a source last answered for it")

    # A WORK A PERSON WITHHELD is not carried back. The ruling names its title, as the compile does.
    for table, row in (("content_flag", ("消えた", 1)), ("withheld", ("消えた", "out of scope"))):
        kept = full("2026-12-02")
        kept.execute("INSERT INTO work VALUES ('w00001', '残る')")
        kept.execute(f"INSERT INTO {table} VALUES (?, ?)", row)
        s.eq((p.lost(prev, kept), sorted(p.carry(prev, kept, "2026-12-02"))),
             ([("w00003", "隣"), ("w00009", "残る")], ["w00003", "w00009"]),
             f"a work withheld in `{table}` is neither lost nor carried, while the rest still are")

    # TWO RELATED WORKS LOST TOGETHER, the shape of a takedown: the second is reached first through
    # the first one's relation, and must still come back with its own rows.
    pair = full("2026-12-01")
    pair.executescript("""
        INSERT INTO work VALUES ('w00010', 'あ'), ('w00011', 'い');
        INSERT INTO work_relation VALUES ('w00010', 'w00011');
        INSERT INTO release VALUES (1, 'w00011', '第1話'), (2, 'w00011', '第2話');
    """)
    empty = full("2026-12-02")
    p.carry(pair, empty, "2026-12-02")
    s.eq(empty.execute("SELECT count(*) FROM release WHERE work = 'w00011'").fetchone()[0], 2,
         "a carried work first reached through another's relation still brings its own rows")

    # A WITHHOLDING SPELLED AS THE REGISTER SPELLS IT, beside a stored title the platform spelled
    # otherwise: the compile folds both, and so must the check.
    wide = full("2026-12-01")
    wide.execute("INSERT INTO work VALUES ('w00020', 'ささやくように 恋を唄う！')")
    held_back = full("2026-12-02")
    held_back.execute("INSERT INTO content_flag VALUES ('ささやくように恋を唄う!', 1)")
    s.eq(p.lost(wide, held_back), [],
         "a work withheld under another spelling of its title is still withheld")

    # A RELEASE THE COMPILE GAVE TO ANOTHER WORK stays with that work. `release` is keyed by number
    # here, so give the test table a natural key without the work, as `record` and `volume` have.
    moved = full("2026-12-01")
    moved.executescript("""
        CREATE UNIQUE INDEX release_ep ON release (ep);
        INSERT INTO work VALUES ('w00040', '移った先'), ('w00041', '消えた');
        INSERT INTO release VALUES (1, 'w00041', '共有の話'), (2, 'w00041', '自分の話');
        INSERT INTO release_access_mode VALUES (1, 'free');
    """)
    keeps = full("2026-12-02")
    keeps.executescript("""
        CREATE UNIQUE INDEX release_ep ON release (ep);
        INSERT INTO work VALUES ('w00040', '移った先');
        INSERT INTO release VALUES (5, 'w00040', '共有の話');
    """)
    p.carry(moved, keeps, "2026-12-02")
    s.eq(sorted(keeps.execute("SELECT work, ep FROM release").fetchall()),
         [("w00040", "共有の話"), ("w00041", "自分の話")],
         "a row the compile moved to a work it holds stays with that work; the carried work brings "
         "only its own")
    s.eq(keeps.execute("SELECT count(*) FROM release_access_mode").fetchone()[0], 0,
         "and nothing of the old row is copied under the row the other work holds")

    # AN ID FORWARDED TO A WITHHELD WORK left with it, and does not stop the rest being carried.
    merged = full("2026-12-01")
    merged.executescript("""
        INSERT INTO work VALUES ('w00030', '取り下げ'), ('w00031', '消えた');
        INSERT INTO superseded (id, work) VALUES ('w00039', 'w00030');
    """)
    ruled = full("2026-12-02")
    ruled.execute("INSERT INTO content_flag VALUES ('取り下げ', 1)")
    s.eq((p.lost(merged, ruled), p.carry(merged, ruled, "2026-12-02")),
         ([("w00031", "消えた")], ["w00031"]),
         "an id forwarded to a withheld work is not lost, and the unrelated loss is still carried")

    # A RELATION TO ANOTHER WORK THE STORE LACKS is left out rather than bringing that work in.
    solo = full("2026-12-02")
    solo.execute("INSERT INTO work VALUES ('w00003', '隣')")
    lone = full("2026-12-01")
    lone.executescript("""INSERT INTO work VALUES ('w00002', '消えた'), ('w00004', '外');
                          INSERT INTO work_relation VALUES ('w00002', 'w00004');
                          INSERT INTO scope_ruling VALUES ('w00004', 'out-of-scope');""")
    solo.execute("INSERT INTO scope_ruling VALUES ('w00004', 'out-of-scope')")
    p.carry(lone, solo, "2026-12-02")
    s.eq((solo.execute("SELECT count(*) FROM work_relation").fetchone()[0],
          solo.execute("SELECT id FROM work ORDER BY id").fetchall()),
         (0, [("w00002",), ("w00003",)]),
         "a work ruled out is not brought back through a relation to a carried one")


SHAPES = """
PRAGMA foreign_keys = ON;
CREATE TABLE work (id TEXT PRIMARY KEY, title TEXT);
CREATE TABLE superseded (id TEXT PRIMARY KEY, work TEXT REFERENCES work(id), credit TEXT,
                         publisher TEXT);
CREATE TABLE scope_ruling (work TEXT PRIMARY KEY, disposition TEXT);
CREATE TABLE content_flag (title TEXT PRIMARY KEY, withhold INTEGER);
CREATE TABLE withheld (title TEXT PRIMARY KEY, reason TEXT);
CREATE TABLE store_stamp (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE work_carried (work TEXT PRIMARY KEY REFERENCES work(id) ON DELETE CASCADE,
                           last_confirmed TEXT NOT NULL, carried_since TEXT NOT NULL);
-- A SIBLING BY NUMBER: `serialisation` names an `offer` of the same work by its rowid, and sorts
-- before it, so the descent reaches the serialisation first.
CREATE TABLE serialisation (work TEXT REFERENCES work(id) ON DELETE CASCADE,
                            offer INTEGER REFERENCES offer(id),
                            chapters INTEGER GENERATED ALWAYS AS (0) VIRTUAL,
                            PRIMARY KEY (work, offer));
CREATE TABLE print_row (id INTEGER PRIMARY KEY, work TEXT REFERENCES work(id) ON DELETE CASCADE);
CREATE TABLE offer (id INTEGER PRIMARY KEY, work TEXT REFERENCES work(id) ON DELETE CASCADE,
                    url TEXT, UNIQUE (work, url));
-- A SHARED ROW BY A TWO-COLUMN KEY: a name's surface, numbered by insertion and found by
-- (kind, folded), which several works can name.
CREATE TABLE surface (id INTEGER PRIMARY KEY, kind TEXT, folded TEXT, alias_of INTEGER,
                      retired INTEGER NOT NULL DEFAULT 0,
                      wants INTEGER GENERATED ALWAYS AS (0) VIRTUAL,
                      UNIQUE (kind, folded), UNIQUE (id, kind), UNIQUE (id, retired, kind),
                      FOREIGN KEY (alias_of, wants, kind) REFERENCES surface (id, retired, kind));
CREATE TABLE release (id INTEGER PRIMARY KEY, work TEXT REFERENCES work(id) ON DELETE CASCADE,
                      ep TEXT);
CREATE TABLE names (work TEXT REFERENCES work(id) ON DELETE CASCADE, surface INTEGER,
                    kind TEXT, FOREIGN KEY (surface, kind) REFERENCES surface(id, kind),
                    PRIMARY KEY (work, surface));
-- WHAT IS SAID ABOUT A NAME, belonging to no work: a surface's romanisation.
CREATE TABLE romanisation (surface INTEGER PRIMARY KEY REFERENCES surface(id), romaji TEXT);
-- A CREDIT, its spelling, and the rows tying it to works.
CREATE TABLE credit (id TEXT PRIMARY KEY);
CREATE TABLE credit_spelling (credit TEXT REFERENCES credit(id), spelling TEXT,
                              PRIMARY KEY (credit, spelling));
CREATE TABLE work_credit (work TEXT NOT NULL REFERENCES work(id) ON DELETE CASCADE,
                          credit TEXT REFERENCES credit(id), PRIMARY KEY (work, credit));
-- ROWS ABOUT A WORK OR A CREDIT, ONE OR THE OTHER: a forward from an old id.
CREATE TABLE credit_forward (id TEXT PRIMARY KEY, work TEXT REFERENCES work(id),
                             credit TEXT REFERENCES credit(id));
"""


def shapes(generated):
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.executescript(SHAPES)
    db.execute("INSERT INTO store_stamp VALUES ('generated', ?)", (generated,))
    return db


def carrying_by_identity(s):
    """A carried row is linked to what it named, found by what identifies it, never by its number."""
    prev = shapes("2026-12-01")
    prev.executescript("""
        INSERT INTO work VALUES ('w00002', '消えた');
        INSERT INTO offer VALUES (1, 'w00002', 'https://x.jp/a');
        INSERT INTO serialisation VALUES ('w00002', 1);
        INSERT INTO surface (id, kind, folded) VALUES (1, 'title', 'きえた'), (2, 'title', 'ほか');
        INSERT INTO names VALUES ('w00002', 1, 'title');
    """)
    # A FRESH COMPILE NUMBERS FROM 1, so offer 1 and surface 1 are other rows here, and the surface
    # the carried work names already exists under another number.
    new = shapes("2026-12-02")
    new.executescript("""
        INSERT INTO work VALUES ('w00001', '残る');
        INSERT INTO offer VALUES (1, 'w00001', 'https://x.jp/z');
        INSERT INTO surface (id, kind, folded) VALUES (1, 'title', 'のこる'), (5, 'title', 'きえた');
    """)
    p.carry(prev, new, "2026-12-02")
    s.eq(new.execute("SELECT o.work, o.url FROM serialisation s JOIN offer o ON o.id = s.offer "
                     "WHERE s.work = 'w00002'").fetchall(), [("w00002", "https://x.jp/a")],
         "a serialisation is linked to its own work's offer, not to the row that holds its old number")
    s.eq(new.execute("SELECT count(*) FROM offer WHERE work = 'w00002'").fetchone()[0], 1,
         "and that offer is copied once, though both the serialisation and the descent reach it")
    s.eq(new.execute("SELECT s.folded FROM names n JOIN surface s ON s.id = n.surface "
                     "WHERE n.work = 'w00002'").fetchall(), [("きえた",)],
         "a name is linked to the surface this store already holds for it, by kind and spelling")
    s.eq(new.execute("SELECT count(*) FROM surface WHERE folded = 'きえた'").fetchone()[0], 1,
         "and no second copy of that surface is made")
    s.eq(new.execute("PRAGMA foreign_key_check").fetchall(), [], "and nothing dangles")

    # A CREDIT AND A SURFACE ONLY THE CARRIED WORK NAMED come with what is said about them, and not
    # with their ties to other works this compile holds without them.
    prev2 = shapes("2026-12-01")
    prev2.executescript("""
        INSERT INTO work VALUES ('w00002', '消えた'), ('w00001', '残る');
        INSERT INTO surface (id, kind, folded) VALUES (3, 'author', 'ひとり');
        INSERT INTO romanisation VALUES (3, 'Hitori');
        INSERT INTO names VALUES ('w00002', 3, 'author');
        INSERT INTO credit VALUES ('c00009');
        INSERT INTO credit_spelling VALUES ('c00009', 'ひとり');
        INSERT INTO work_credit VALUES ('w00002', 'c00009'), ('w00001', 'c00009');
        INSERT INTO credit_forward VALUES ('c00008', NULL, 'c00009');
    """)
    new2 = shapes("2026-12-02")
    new2.execute("INSERT INTO work VALUES ('w00001', '残る')")
    p.carry(prev2, new2, "2026-12-02")
    s.eq(new2.execute("SELECT r.romaji FROM names n JOIN romanisation r ON r.surface = n.surface "
                      "WHERE n.work = 'w00002'").fetchall(), [("Hitori",)],
         "a name surface brought for a carried work brings its romanisation")
    s.eq(new2.execute("SELECT spelling FROM credit_spelling").fetchall(), [("ひとり",)],
         "and a credit brings its spelling")
    s.eq(new2.execute("SELECT work FROM work_credit ORDER BY work").fetchall(), [("w00002",)],
         "but not its tie to a work this compile holds without it")
    s.eq(new2.execute("SELECT id, credit FROM credit_forward").fetchall(), [("c00008", "c00009")],
         "and a row about the credit, in a table whose other rows are about works, comes with it")

    # A NAME STANDING FOR ANOTHER, whose key runs through a generated column; and THE RENDERING of
    # a chapter name only the carried work used, which no row names by key.
    prev3 = shapes("2026-12-01")
    prev3.executescript("""
        INSERT INTO work VALUES ('w00002', '消えた');
        INSERT INTO surface (id, kind, folded) VALUES (1, 'title', 'もと');
        INSERT INTO surface (id, kind, folded, alias_of) VALUES (2, 'title', 'べつめい', 1);
        INSERT INTO names VALUES ('w00002', 2, 'title');
        INSERT INTO release VALUES (1, 'w00002', '第1話 はじまり の 日');
        INSERT INTO surface (id, kind, folded) VALUES (3, 'floor', 'はじまりの日'),
                                                      (4, 'floor', 'ほかの話');
        INSERT INTO romanisation VALUES (3, 'Hajimari no Hi'), (4, 'Hoka');
    """)
    new3 = shapes("2026-12-02")
    p.carry(prev3, new3, "2026-12-02")
    s.eq(new3.execute("SELECT a.folded FROM surface s JOIN surface a ON a.id = s.alias_of "
                      "WHERE s.folded = 'べつめい'").fetchall(), [("もと",)],
         "a name standing for another is carried with what it stands for")
    s.eq(new3.execute("SELECT s.folded, r.romaji FROM surface s JOIN romanisation r "
                      "ON r.surface = s.id WHERE s.kind = 'floor'").fetchall(),
         [("はじまりの日", "Hajimari no Hi")],
         "and the rendering of a run inside its chapter name comes too, but not one it never used")

    # ALL OR NOTHING. A row naming something the previous store does not hold fails the carry, and
    # nothing of it is left behind to answer the loss check on its own.
    broken = shapes("2026-12-01")
    broken.executescript("""
        PRAGMA foreign_keys = OFF;
        INSERT INTO work VALUES ('w00003', '壊れた');
        INSERT INTO offer VALUES (1, 'w00003', 'https://x.jp/b');
        INSERT INTO serialisation VALUES ('w00003', 9);
    """)
    after = shapes("2026-12-02")
    s.raises(LookupError, lambda: p.carry(broken, after, "2026-12-02"),
             "a carry that cannot be completed raises")
    s.eq((after.execute("SELECT count(*) FROM work").fetchone()[0],
          after.execute("SELECT count(*) FROM offer").fetchone()[0],
          after.execute("SELECT count(*) FROM work_carried").fetchone()[0]),
         (0, 0, 0), "and every row it had copied is rolled back")
    s.eq(p.lost(broken, after), [("w00003", "壊れた")], "so the loss is still reported")


if __name__ == "__main__":
    sys.exit(testkit.run(main, __file__))
