#!/usr/bin/env python3
"""No work leaves the corpus without a ruling (REQUIREMENTS §4, PERSISTENCE-PLAN step 1).

WHY THIS EXISTS. §4 says a work leaves only by a takedown a person writes, and `build.py` was meant
to hold that by refusing to shrink. Its guard compares with `data/build/works.json`, which the build
writes only when asked, so on an ordinary run it never compared anything. And it compared counts:
a work lost on a day another arrived left the count where it was. きっと、彼女が好きだから shipped
as w03443 and was minted again as w03529, and w03443's page led nowhere for four weeks without
anything noticing.

THIS COMPARES IDENTIFIERS. Every work the last published store holds, and every identifier it
forwards, must still resolve in the new one: to a work it holds, through `superseded` to one it
holds, or to a ruling that took the work out: a scope ruling, or a person withholding it.
Anything else is a loss.

    relational/persistence.py --fetch                 the latest published store, into the baseline path
    relational/persistence.py --check [--prev P] [--store S]
"""
import argparse
import collections
import json
import os
import pathlib
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import relational                                                       # noqa: E402
from facts.worktitle import norm_work                                   # noqa: E402
from facts.namekey import fold                                          # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
#: WHERE THE LAST PUBLISHED STORE IS KEPT for a check run by hand. Under data/cache, which git
#: ignores, because it is a copy of a release and not part of the tree.
BASELINE = ROOT / "data" / "cache" / "published-store.sqlite"
STORE = ROOT / "data" / "relational.db"
#: A SCOPE RULING THAT TAKES A WORK OUT. `review` keeps it, so a work under review that vanished
#: would still be a loss.
OUT = ("out-of-scope",)


def _open(path):
    """Through the store's one opener, which `adapters/lint/onewriter` asks every reader to use."""
    return relational.open_db(path)


def held(db):
    """What a store says about its identifiers: `(works, forwards, ruled_out, withheld)`.

    `works` maps each id to its title, `forwards` maps a retired id to the one it became,
    `ruled_out` is the set a scope ruling took out of the corpus, and `withheld` is the set of
    TITLES a person withheld: `withhold: true` in a content review (`content_flag`) or a per-work
    out-of-scope ruling (`withheld`). Those are keyed by title, as the compile keys them.
    """
    works = dict(db.execute("SELECT id, title FROM work"))
    forwards = {i: w for i, w in db.execute("SELECT id, work FROM superseded WHERE work IS NOT NULL")}
    ruled = {w for (w,) in db.execute(
        f"SELECT work FROM scope_ruling WHERE disposition IN ({','.join('?' * len(OUT))})", OUT)}
    withheld = {t for (t,) in db.execute("SELECT title FROM content_flag WHERE withhold = 1")}
    withheld |= {t for (t,) in db.execute("SELECT title FROM withheld")}
    return works, forwards, ruled, withheld


def resolves(wid, works, forwards, ruled):
    """Whether `wid` reaches a work the store holds, or a ruling that took it out.

    A CHAIN IS FOLLOWED, because a retired id can name another retired id, and a loop is not an
    answer: w01234 forwarded to w01220, which was itself retired, and readers following that
    address landed nowhere.
    """
    seen = set()
    while wid not in seen:
        if wid in works or wid in ruled:
            return True
        seen.add(wid)
        if wid not in forwards:
            return False
        wid = forwards[wid]
    return False


#: WHAT THE SITE LISTS. `emit.series` walks `serialisation`, one row for every work, and the Works tab
#: leaves out a row with neither a chapter nor a print row (`renderSeries` in the site's 20-app.js).
LISTED = ("SELECT s.work FROM serialisation s JOIN work w ON w.id = s.work WHERE (s.chapters > 0"
          " OR EXISTS (SELECT 1 FROM print_row p WHERE p.work = s.work))")


def unserved(prev, new):
    """The works both stores hold that the previous one listed and the new one would not.

    HOLDING A WORK IS NOT SHOWING IT. A row the schema refuses is set aside on an unattended run while
    the rest of the work goes in. With its `serialisation` row or its only print row refused, a work
    was still held, so it was not lost, and no page listed it.
    """
    listed = {i for (i,) in new.execute(LISTED)}
    held_now = {i for (i,) in new.execute("SELECT id FROM work")}
    return {i for (i,) in prev.execute(LISTED)} & held_now - listed


def lost(prev, new, listed=True):
    """`[(id, title)]` for each identifier the previous store answered for and the new one does not.

    A WORK HELD AND NOT LISTED IS LOST TO A READER, so `unserved` counts here too, except where
    `listed` is False and the question is only whether each identifier resolves.

    THE PREVIOUS STORE'S FORWARDS COUNT TOO. An id it already forwarded was published once, as
    a page that sends a reader on, and has to keep doing so.
    """
    p_works, p_forwards, _, _ = held(prev)
    n_works, n_forwards, n_ruled, n_withheld = held(new)
    # A WORK A PERSON WITHHELD HAS LEFT BY A RULING. Its title is what the ruling names, so a work
    # the previous store held under a title the new store withholds is answered for; carrying it
    # forward would undo the decision (REQUIREMENTS §4: persistence does not override a takedown).
    # FOLDED AS THE COMPILE FOLDS, by `facts/worktitle.norm_work`: build.py drops a work whose
    # folded title the register names, so a platform's spelling (width, spacing, punctuation) that
    # differs from the register's is still the withheld work.
    folded = {norm_work(t) for t in n_withheld}
    ruled = n_ruled | {i for i, t in p_works.items() if norm_work(t) in folded}
    asked = dict(p_works)
    for old, became in p_forwards.items():
        asked.setdefault(old, p_works.get(became, ""))

    def ends(wid):
        """The work a previous id finally reached through the previous store's forwards."""
        seen = set()
        while wid in p_forwards and wid not in seen:
            seen.add(wid)
            wid = p_forwards[wid]
        return wid

    # AN ID FORWARDED TO A WORK THAT LEFT BY A RULING LEFT WITH IT. The new store cannot forward to
    # a work it no longer holds, so the retired id would read as lost, and the carry, which is all
    # or nothing, would fail on it and carry nothing else.
    unseen = unserved(prev, new) - ruled if listed else set()
    return sorted((i, t) for i, t in asked.items() if i in unseen
                  or not resolves(i, n_works, n_forwards, ruled) and ends(i) not in ruled)


def unlisted(db):
    """`[(id, title)]` for each work the store holds and no list shows.

    A WORK NEW TO THE STORE HAS NOTHING TO COMPARE WITH. `lost` asks what the last published store
    listed, so a work whose row was refused on its first run was held, shown nowhere, and named by
    nothing for as long as the fault lasted.
    """
    return db.execute(f"SELECT id, title FROM work WHERE id NOT IN ({LISTED}) ORDER BY id").fetchall()


def _fks(db):
    """`{child: [(parent, [(child_col, parent_col)])]}`, read from the schema itself."""
    out = collections.defaultdict(list)
    for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'"):
        groups, parents = collections.defaultdict(list), {}
        for row in db.execute(f"PRAGMA foreign_key_list({t})"):
            groups[row[0]].append((row[3], row[4]))
            parents[row[0]] = row[2]
        out[t] = [(parents[i], cols) for i, cols in groups.items()]
    return out


def _rows(db, sql, args=()):
    cur = db.execute(sql, args)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def _where(cols):
    return " AND ".join(f"{c} IS ?" for c in cols)


class _Copier:
    """Copies rows from one store into another, by what identifies them and never by their number.

    A ROW IS FOUND BY ITS NATURAL KEY, `relational.natural_key`, the same identity the store's own
    reconcile writes against. An INTEGER primary key is handed out by insertion order, so the number
    a row had in the previous store addresses some other row in this one: a carried
    `serialisation.offer` was linked to another work's offer in review, and every key still held.
    So each reference is followed to the row it named in the previous store, that row is found here
    by its natural key or copied, and the reference is rewritten to the number it has here.

    EACH ROW IS PLACED ONCE, whether it was reached from below as something a row names or from
    above while descending, so an offer copied up for a serialisation is not inserted again when
    the descent reaches it.
    """

    def __init__(self, prev, new, carrying):
        self.prev, self.new, self.carrying = prev, new, set(carrying)
        self.fks = _fks(new)
        self.children = collections.defaultdict(list)
        for child, lst in self.fks.items():
            for parent, cols in lst:
                self.children[parent].append((child, cols))
        self.prev_tables = {t for (t,) in prev.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        self.placed, self.descended = {}, set()
        # WHAT ALWAYS BELONGS TO SOME WORK: `work`, and every table whose rows must name it, directly
        # or through such a table, by a reference that cannot be empty. `names` and `superseded`
        # are NOT among them: each row there names a work OR a credit OR a publisher, and a row
        # naming a credit is about the credit. Whether a row is about a work is asked of the row,
        # by `about_a_work`, since a table cannot answer it for those two.
        notnull = {t: {r[1] for r in new.execute(f"PRAGMA table_info({t})") if r[3]}
                   for t in self.fks}
        self.owned = {"work"}
        while True:
            more = {c for c, lst in self.fks.items() if c not in self.owned
                    and any(parent in self.owned and all(cc in notnull[c] for cc, _ in cols)
                            for parent, cols in lst)}
            if not more:
                break
            self.owned |= more
        self.copied = collections.Counter()
        self._meta = {}

    def meta(self, table):
        """`(columns here, rowid column or None, natural key less the rowid column)`."""
        if table not in self._meta:
            info = list(self.new.execute(f"PRAGMA table_info({table})"))
            pk = [r[1] for r in sorted((r for r in info if r[5]), key=lambda r: r[5])]
            ipk = pk[0] if relational._is_rowid_alias(self.new, table, info, pk) else None
            key = [c for c in relational.natural_key(self.new, table) if c != ipk]
            self._meta[table] = ({r[1] for r in info}, ipk, key)
        return self._meta[table]

    def about_a_work(self, table, prow):
        """Whether this row of `prev` is about a particular work: one of its references that is
        filled in names `work` or a table whose rows always belong to one."""
        return table in self.owned or any(
            parent in self.owned and all(prow.get(c) is not None for c, _ in cols)
            for parent, cols in self.fks.get(table, []))

    def place(self, table, prow, descend):
        """The row `prow` of `prev` as it stands in `new`, copying it there where it is absent.
        None where it names another work this store does not hold, which is then not brought."""
        memo = (table, tuple(sorted(prow.items())))
        if memo in self.placed:
            here = self.placed[memo]
            # PLACED ONCE, DESCENDED ONCE, AND THE TWO ARE SEPARATE. A carried work reached first as
            # what another carried work's relation names was placed bare; when its own turn came the
            # memo answered and its releases, offers and names were never copied.
            if descend and here is not None and (memo, False) not in self.descended:
                self.descend(table, prow, memo)
            return here
        cols, ipk, key = self.meta(table)
        row = {k: v for k, v in prow.items() if k in cols}
        for parent, pairs in self.fks.get(table, []):
            vals = [prow.get(c) for c, _ in pairs]
            if any(v is None for v in vals) or parent not in self.prev_tables:
                continue
            found = _rows(self.prev, f"SELECT * FROM {parent} WHERE {_where([p for _, p in pairs])}",
                          vals)
            if not found:
                raise LookupError(f"{table} names {parent} {vals}, which the previous store lacks")
            if parent == "work" and found[0]["id"] not in self.carrying and not self.new.execute(
                    "SELECT 1 FROM work WHERE id = ?", (found[0]["id"],)).fetchone():
                # ANOTHER WORK THE NEW STORE DOES NOT HOLD is not copied up as a parent: a work is
                # carried whole, with its own rows, or not at all.
                self.placed[memo] = None
                return None
            there = self.place(parent, found[0], descend=False)
            if there is None:
                self.placed[memo] = None
                return None
            for c, p in pairs:
                row[c] = there[p]
        here = None
        if key:
            hit = _rows(self.new, f"SELECT * FROM {table} WHERE {_where(key)}",
                        [row.get(c) for c in key])
            here = hit[0] if hit else None
        if here is None and table not in self.owned and row.get("id") and ipk != "id" \
                and "id" in cols:
            # THE SAME ID UNDER A CORRECTED NAME. A publisher is found by its name, and one renamed
            # since the last store is the same house: inserted again it is refused by its own id.
            hit = _rows(self.new, f"SELECT * FROM {table} WHERE id = ?", (row["id"],))
            here = hit[0] if hit else None
        if here is None:
            # ONLY THE COLUMNS AN INSERT MAY NAME. A composite key can run through a GENERATED
            # column (`surface.wants`), which the rewrite above fills and an INSERT refuses.
            fresh = {k: v for k, v in row.items() if k != ipk and k in cols}
            names = list(fresh)
            cur = self.new.execute(f"INSERT INTO {table} ({','.join(names)}) VALUES "
                                   f"({','.join('?' * len(names))})", [fresh[n] for n in names])
            self.copied[table] += 1
            inserted = True
            if ipk:
                here = _rows(self.new, f"SELECT * FROM {table} WHERE {ipk} = ?", (cur.lastrowid,))[0]
            else:
                look = key or names
                here = _rows(self.new, f"SELECT * FROM {table} WHERE {_where(look)}",
                             [fresh.get(c) for c in look])[0]
        else:
            inserted = False
            if table != "work" and self.about_a_work(table, prow):
                # A ROW ABOUT SOME WORK THAT THIS STORE ALREADY HOLDS BELONGS TO A WORK IT KEEPS.
                # Several of these tables are keyed without the work (`record` by its catalogue id,
                # `volume` by record and number, `work_anchor` by address), so a record the compile
                # moved to another work is found here under that work. Adopting it would copy the
                # old rows under it, a volume the compile dropped among them, attached to the
                # carried work. It is left to the work that holds it, and nothing below it is copied.
                self.placed[memo] = None
                return None
        self.placed[memo] = here
        if descend:
            self.descend(table, prow, memo)
        elif inserted:
            # A ROW BROUGHT IN BECAUSE A CARRIED WORK NAMES IT, a credit or a name's surface no other
            # work in this store still names, comes with what is said about it: its spellings, its
            # readings and romanisations, its division. Copied bare, the carried work's people were
            # drawn in Japanese where the last store had romanised them. Only rows about the thing
            # itself follow it; a row tying it to another work (`work_credit`, `record_credit`) is in
            # `owned` and stays out, since this compile dropped that tie for a reason.
            self.descend(table, prow, memo, about_itself=True)
        return here

    def bring_renderings(self, works, kinds=("floor", "phrase")):
        """Bring each `floor` and `phrase` surface the new store lacks that the carried works'
        text uses, as a whole string or as a run inside one, each keyed by `namekey.fold`."""
        if "surface" not in self.prev_tables or "surface" not in self.fks:
            return
        texts = []
        for table in self.prev_tables:
            cols = [r[1] for r in self.prev.execute(f"PRAGMA table_info({table})")]
            if "work" not in cols:
                continue
            ph = ",".join("?" * len(works))
            for row in self.prev.execute(f"SELECT * FROM {table} WHERE work IN ({ph})", works):
                texts.extend(fold(v) for v in row if isinstance(v, str) and v)
        hay = "\x00".join(texts)
        kph = ",".join("?" * len(kinds))
        have = set(self.new.execute(f"SELECT kind, folded FROM surface WHERE kind IN ({kph})", kinds))
        for row in _rows(self.prev, f"SELECT * FROM surface WHERE kind IN ({kph})", kinds):
            if (row["kind"], row["folded"]) not in have and row["folded"] and row["folded"] in hay:
                self.place("surface", row, descend=False)

    def descend(self, table, prow, memo, about_itself=False):
        """Copy every row of `prev` that hangs from `prow`; with `about_itself`, only those rows that
        belong to no work, each of which brings what is said about it in turn."""
        # THE TWO DESCENTS ARE KEPT APART: a carried work first reached as a parent gets the light
        # one, and must still get the whole one when its own turn comes.
        if (memo, about_itself) in self.descended:
            return
        self.descended.add((memo, about_itself))
        for child, pairs in self.children.get(table, []):
            if child == table or child not in self.prev_tables:
                continue
            if about_itself and child in self.owned:
                continue
            vals = [prow.get(p) for _, p in pairs]
            for crow in _rows(self.prev, f"SELECT * FROM {child} WHERE "
                                         f"{_where([c for c, _ in pairs])}", vals):
                # A ROW TYING THIS CREDIT OR SURFACE TO ANOTHER WORK stays out; a row about the
                # thing itself (its own `names` entry, a forward from its old id) comes with it.
                if about_itself and self.about_a_work(child, crow):
                    continue
                self.place(child, crow, descend=not about_itself)


def relist(prev, new, wid, today):
    """Give `wid`, which `new` holds and would not list, back what `prev` listed it by.

    ONLY THAT. Everything else this compile read of the work stands. The `serialisation` row comes back
    where it is missing or has lost the chapters it had, drawn from the same offer where the work
    still has it and otherwise from the first it has now, which is the one the loader would have
    chosen. Where that does not list the work, its print rows come back with what hangs from them.
    """
    row = _rows(prev, "SELECT * FROM serialisation WHERE work = ?", (wid,))[0]
    here = new.execute("SELECT 1 FROM serialisation WHERE work = ?", (wid,)).fetchone()
    if row["chapters"] or not here:
        was = _rows(prev, "SELECT platform, url FROM offer WHERE id = ?", (row["offer"],))
        now = _rows(new, "SELECT id, platform, url FROM offer WHERE work = ? ORDER BY id", (wid,))
        same = [o for o in now
                if was and (o["platform"], o["url"]) == (was[0]["platform"], was[0]["url"])]
        row["offer"] = next((o["id"] for o in same + now), None)
        cols = {r[1] for r in new.execute("PRAGMA table_info(serialisation)")}
        names = [c for c in row if c in cols]
        new.execute("DELETE FROM serialisation WHERE work = ?", (wid,))
        # A VALUE THIS SCHEMA NO LONGER ADMITS IS LEFT OUT, as the loader leaves one out, so a check
        # tightened since the last store does not cost every other work its carry.
        if not relational._putter(new, [], quarantine=True, at=str(today)[:10])(
            f"INSERT INTO serialisation ({','.join(names)}) VALUES ({','.join('?' * len(names))})",
            [row[c] for c in names], f"serialisation {wid}, as last published"):
            raise LookupError("its serialisation row was refused")
    if new.execute(LISTED + " AND s.work = ?", (wid,)).fetchone():
        return
    # EACH PRINT ROW ON ITS OWN, since one is enough to list the work.
    failed = []
    for block in _rows(prev, "SELECT * FROM print_row WHERE work = ? ORDER BY id", (wid,)):
        new.execute("SAVEPOINT relist_print")
        try:
            _relist_print(prev, new, wid, block, today)
        except (sqlite3.Error, LookupError) as e:
            new.execute("ROLLBACK TO relist_print")
            failed.append(f"{type(e).__name__}: {e}")
        new.execute("RELEASE relist_print")
    # AND `work_publisher`, which the loader derives from the same seats before any of this runs. Once,
    # over every row, since the imprint it states is chosen among them all.
    relational.house_edges(new, relational._putter(new, [], quarantine=True, at=str(today)[:10]), wid)
    if not new.execute(LISTED + " AND s.work = ?", (wid,)).fetchone():
        raise LookupError("; ".join(failed) or "the last store holds nothing that would list it")


def _given_away(prev, new, wid, record):
    """Whether `new` lists `record` under another work that did not list it in `prev`. A record can be
    folded into one work's run and shown by another, which both stores say and nobody moved."""
    sql = ("SELECT work FROM print_row WHERE record = ? UNION SELECT p.work FROM print_row p"
           " JOIN print_row_record r ON r.print_row = p.id WHERE r.record = ?")
    now, was = ({w for (w,) in db.execute(sql, (record, record))} for db in (new, prev))
    return bool(now - was - {wid})


def _relist_print(prev, new, wid, block, today):
    """Give `wid` back one print row `prev` listed it by, with what hangs from it.

    A RECORD THIS COMPILE GAVE TO ANOTHER WORK STAYS THERE. Which of the two it belongs to, or whether
    they are one work, is a person's to say, so this work stays unlisted, `lost` names it, and the
    publish is held until a merge or a ruling answers.
    """
    if _given_away(prev, new, wid, block["record"]):
        raise LookupError(f"its record {block['record']} is listed under another work")
    copier = _Copier(prev, new, [wid])
    # THE HOUSE BY THE ID IT HAS HERE.
    row = dict(block)
    for house in _rows(prev, "SELECT * FROM publisher WHERE id = ?", (row["publisher"],)):
        row["publisher"] = copier.place("publisher", house, descend=False)["id"]
    names = [c for c in block if c != "id" and c in copier.meta("print_row")[0]]
    if not relational._putter(new, [], quarantine=True, at=str(today)[:10])(
            f"INSERT INTO print_row ({','.join(names)}) VALUES ({','.join('?' * len(names))})",
            [row[c] for c in names], f"print_row {block['record']}, as last published"):
        raise LookupError(f"its print row {block['record']} was refused")
    memo = ("print_row", tuple(sorted(block.items())))
    copier.placed[memo] = _rows(new, "SELECT * FROM print_row WHERE record = ?",
                                (block["record"],))[0]
    copier.descend("print_row", block, memo)
    here = copier.placed[memo]["id"]
    # A SEAT NAMES NO RECORD, so the folded record's is the one that says what the record's seat says
    # where it is now: the same house and line from the same month. Left, a house's page counted the
    # book under both works. NOT ITS LAST MONTH, which moves whenever the run gains a volume. In
    # another work's run it is known only where nothing else is folded in, and is otherwise left: a
    # book counted twice is better than one missing from its house.
    said = "y.seat, y.publisher_raw, y.imprint_raw, y.first"
    for (record,) in new.execute("SELECT record FROM print_row_record WHERE print_row = ?",
                                 (here,)).fetchall():
        if _given_away(prev, new, wid, record):
            new.execute("DELETE FROM print_row_record WHERE print_row = ? AND record = ?",
                        (here, record))
            seats = new.execute(
                f"SELECT DISTINCT {said} FROM print_party y JOIN print_row w ON w.id = y.print_row"
                " WHERE y.seq = 0 AND w.record = ?1 OR y.seq > 0 AND w.record <> ?1 AND w.id <> ?2 AND"
                " (SELECT group_concat(r.record) FROM print_row_record r"
                "  WHERE r.print_row = w.id AND r.record <> w.record) = ?1", (record, here)).fetchall()
            for seat in seats:
                new.execute("DELETE FROM print_party WHERE id = (SELECT min(id) FROM print_party y"
                            f" WHERE print_row = ? AND seq > 0 AND ({said}) IS (?,?,?,?))",
                            (here, *seat))


def carry(prev, new, today):
    """Carry into `new` every work and forward `prev` answered for and `new` does not.

    Returns the ids carried. Each carried work gains a `work_carried` row unless it brought its own
    from `prev`, which it does when it was already being carried: `last_confirmed` is then the day
    a source last answered for it, kept however many runs carry it.

    A WORK HELD AND NOT LISTED IS GIVEN BACK WHAT LISTED IT (`relist`) and is not among the ids
    returned: its sources did answer, so it is not marked as carried. Where a refused row was the
    cause it stays in the store's quarantine, which is where somebody finds the fault.

    ALL OR NOTHING. A failure partway left a half-copied work behind in review: its `work` row
    answered the loss check, nothing counted it as carried, and the publish went out with it. The
    copy runs inside a savepoint and a failure rolls every row of it back before raising.
    """
    gone = [i for i, _t in lost(prev, new)]
    if not gone:
        return []
    p_works = {i for (i,) in prev.execute("SELECT id FROM work")}
    partial = sorted(unserved(prev, new) & set(gone))
    gone = [i for i in gone if i not in partial]
    as_work = [i for i in gone if i in p_works]
    stamp = dict(prev.execute("SELECT key, value FROM store_stamp"))
    confirmed = str(stamp.get("generated") or today)[:10]
    new.execute("SAVEPOINT carry_forward")
    try:
        for wid in partial:
            # ON ITS OWN, so a work that cannot be relisted costs no other work its carry. It stays
            # unlisted, `lost` goes on naming it, and the check that follows holds the publish.
            new.execute("SAVEPOINT relist_one")
            try:
                relist(prev, new, wid, today)
            except (sqlite3.Error, LookupError) as e:
                new.execute("ROLLBACK TO relist_one")
                print(f"could not relist {wid}: {type(e).__name__}: {e}")
            new.execute("RELEASE relist_one")
        copier = _Copier(prev, new, as_work)
        for wid in as_work:
            for row in _rows(prev, "SELECT * FROM work WHERE id = ?", (wid,)):
                copier.place("work", row, descend=True)
            new.execute("INSERT OR IGNORE INTO work_carried (work, last_confirmed, carried_since)"
                        " VALUES (?, ?, ?)", (wid, confirmed, str(today)[:10]))
        # AND THE RENDERINGS ITS STRINGS ARE SHOWN THROUGH. A chapter name or a credit string is
        # rendered by a `floor` or `phrase` surface keyed by its fold, which no row of the work
        # names by key, so the descent cannot reach it. This compile built its floor from the works
        # it holds, so a string only a carried work used has none, and the site would draw its
        # Japanese. Every such surface the new store lacks whose key occurs in the carried works'
        # own text is brought, with its romanisations.
        if as_work + partial:
            copier.bring_renderings(as_work + partial)
        # A FORWARD THE NEW STORE DROPPED, to a work it still holds or has just carried: the
        # address was published and has to keep sending a reader on.
        for fid in [i for i in gone if i not in p_works]:
            for row in _rows(prev, "SELECT * FROM superseded WHERE id = ?", (fid,)):
                copier.place("superseded", row, descend=False)
        # ONLY AN ID THAT DOES NOT RESOLVE FAILS THE CARRY. A work left unlisted is one nothing here could
        # repair; it holds the publish through `lost`, and undoing the others would not help it.
        still = [i for i, _t in lost(prev, new, listed=False)]
        if still:
            raise RuntimeError(f"carried {len(gone)} and {len(still)} still do not resolve: "
                               f"{still[:5]}")
    except BaseException:
        new.execute("ROLLBACK TO carry_forward")
        new.execute("RELEASE carry_forward")
        raise
    new.execute("RELEASE carry_forward")
    unlisted = unserved(prev, new)
    back = [i for i in partial if i not in unlisted]
    if back:
        print(f"::warning::kept on the site: {len(back)} work(s) this compile would not have listed, "
              f"by the rows last published: {', '.join(back[:8])}"
              f"{' and more' if len(back) > 8 else ''}")
    return gone


def repo_slug():
    """`owner/name` of this repository, for asking GitHub for its releases: the runner's own
    `GITHUB_REPOSITORY` where there is one, else the origin remote."""
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"],
                         capture_output=True, text=True, check=True).stdout.strip()
    tail = url.split(":")[-1] if "://" not in url else url.split("/", 3)[-1]
    return tail.removesuffix(".git").strip("/")


#: HOW LONG A CALL TO GITHUB MAY TAKE, in seconds. A stalled download in the update run would
#: otherwise wait for the job's own limit and cost the night's commit and publish with it.
ASK_S, DOWNLOAD_S = 60, 300


def _gh(*args, timeout=ASK_S):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True,
                          timeout=timeout).stdout


def is_ancestor(sha, head="HEAD"):
    """Whether commit `sha` is in `head`'s history. Raises where git cannot say.

    A COMMIT THE CLONE DOES NOT HOLD IS NOT IN ITS HISTORY. A runner fetches the pushed ref alone,
    so a store published after a branch was cut names a commit the clone has never seen, and git
    answers that with an error rather than a no. Asked first, so the search goes on to the store
    the branch does descend from.
    """
    held = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{sha}^{{commit}}"],
                          capture_output=True, text=True, timeout=ASK_S)
    if held.returncode != 0:
        return False
    r = subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", sha, head],
                       capture_output=True, text=True, timeout=ASK_S)
    if r.returncode in (0, 1):
        return r.returncode == 0
    raise RuntimeError(f"git cannot say whether {sha[:12]} is in {head}'s history: "
                       f"{r.stderr.strip() or r.returncode}")


def baseline_tag(head="HEAD", limit=30):
    """The newest published store made from a commit in `head`'s history.

    NOT SIMPLY THE NEWEST. A tree older than the last nightly publish, a branch cut before it or
    a re-run of an old commit, never held the works that publish minted, and judged against it
    every one reads as lost. The store its own history published is the one it must answer for.
    """
    repo = repo_slug()
    tags = json.loads(_gh("release", "list", "--repo", repo, "--limit", str(limit),
                          "--json", "tagName,createdAt"))
    for t in sorted(tags, key=lambda t: t["createdAt"], reverse=True):
        sha = _gh("api", f"repos/{repo}/commits/{t['tagName']}", "--jq", ".sha").strip()
        if is_ancestor(sha, head):
            return t["tagName"]
    raise RuntimeError(f"none of the last {limit} published stores was made from a commit this "
                       "clone holds in its history; a shallow clone may need more depth")


def fetch(to=BASELINE, head="HEAD"):
    """Download the store this tree's history last published to `to`. Raises where it cannot."""
    tag = baseline_tag(head)
    with tempfile.TemporaryDirectory() as d:
        _gh("release", "download", tag, "--repo", repo_slug(), "--pattern", "corpus.sqlite",
            "-D", d, timeout=DOWNLOAD_S)
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(pathlib.Path(d, "corpus.sqlite")), str(to))
    return tag


def check(prev_path=BASELINE, store_path=STORE):
    """`[(id, title)]` lost between the two stores. Raises FileNotFoundError where either is
    missing: a comparison that could not be made has not passed (REVIEW-RUBRIC R3)."""
    for p in (prev_path, store_path):
        if not pathlib.Path(p).exists():
            raise FileNotFoundError(f"{p} is not there; `adapters/relational/persistence.py --fetch` gets the "
                                    "last published store")
    with _open(prev_path) as prev, _open(store_path) as new:
        return lost(prev, new)


#: THE ISSUES THAT ASK A PERSON ABOUT A CARRIED WORK (PERSISTENCE-PLAN step 6, decision B).
LABEL = "carried-forward"
TITLE = "Carried forward: {work} {title}"
_TITLE_WORK = re.compile(r"^Carried forward: (w\d+)\b")


def carried_works(db):
    """`[{work, title, last_confirmed, carried_since}]` for every work the store carries forward."""
    return [{"work": w, "title": t, "last_confirmed": lc, "carried_since": cs}
            for w, t, lc, cs in db.execute(
                "SELECT c.work, w.title, c.last_confirmed, c.carried_since FROM work_carried c"
                " JOIN work w ON w.id = c.work ORDER BY c.work")]


def issue_plan(carried, open_issues):
    """The issue actions that make the open `carried-forward` issues match the carried works.

    ONE ISSUE PER WORK SO CARRIED, so a person can tell a real withdrawal, which wants a takedown
    record, from a pipeline fault, which wants fixing. The decision is made here and tested; `sync`
    applies it. `open_issues` is `{title: number}`, matched to a work by the id in its title, since
    a work's title may be spelled again. An issue whose work is no longer carried is closed: a
    source answers for it again, or a person ruled on it.
    """
    want = {c["work"]: c for c in carried}
    have = {}
    for title, number in open_issues.items():
        m = _TITLE_WORK.match(title)
        if m:
            have[m.group(1)] = number
    out = []
    for wid, c in sorted(want.items()):
        if wid in have:
            continue
        out.append({"action": "open", "title": TITLE.format(work=wid, title=c["title"]),
                    "body": (f"{c['title']} ({wid}) is in no capture any more and was carried "
                             f"forward from the last published store on {c['carried_since']}. "
                             f"A source last confirmed it on {c['last_confirmed']}.\n\n"
                             "Nothing was lost: the work is published as it last stood. Somebody "
                             "is owed one of two answers. If its platform withdrew it or the work "
                             "is out of scope, record that (a takedown, a scope ruling or a merge) "
                             "and the carry stops. If a route stopped reading it, that route is the "
                             "fault to fix. This issue closes itself when a source answers for the "
                             "work again or a ruling covers it.")})
    for wid, number in sorted(have.items()):
        if wid not in want:
            out.append({"action": "close", "number": number, "work": wid,
                        "body": "No longer carried forward: a source answers for this work again, "
                                "or a ruling covers it."})
    return out


def sync(store_path=STORE):
    """Apply `issue_plan` with gh. The one part of this that touches the network."""
    with _open(store_path) as db:
        carried = carried_works(db)
    got = json.loads(_gh("issue", "list", "--label", LABEL, "--state", "open",
                         "--json", "number,title", "--limit", "500") or "[]")
    actions = issue_plan(carried, {i["title"]: i["number"] for i in got})
    try:
        _gh("label", "create", LABEL, "--color", "0E8A16",
            "--description", "a work no source answers for, carried forward until somebody rules")
    except subprocess.CalledProcessError:
        pass                                    # it exists already
    for x in actions:
        if x["action"] == "open":
            _gh("issue", "create", "--title", x["title"], "--body", x["body"], "--label", LABEL)
        else:
            _gh("issue", "close", str(x["number"]), "--comment", x["body"])
        print(f"  {x['action']:5} {x.get('title') or x['work']}")
    print(f"{len(carried)} work(s) carried forward; {len(actions)} issue action(s)")
    return actions


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--issues", choices=("plan", "sync"),
                    help="the carried-forward issues: print what would be opened with none open, "
                         "or compare with the open ones and apply it with gh")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--prev", default=str(BASELINE))
    ap.add_argument("--store", default=str(STORE))
    ap.add_argument("--json", action="store_true", help="print the losses as JSON")
    a = ap.parse_args(argv)
    if a.issues == "plan":
        # OFFLINE, SO AGAINST NO OPEN ISSUES: what `sync` would open on a repository with none. It
        # asks GitHub nothing and so cannot show the closes.
        with _open(a.store) as db:
            print("# as if no carried-forward issue were open; `sync` compares with the open ones")
            print(json.dumps(issue_plan(carried_works(db), {}), ensure_ascii=False, indent=1))
        return 0
    if a.issues == "sync":
        sync(a.store)
        return 0
    if a.fetch:
        print(f"fetched {fetch(pathlib.Path(a.prev))} into {a.prev}")
    if a.check:
        try:
            gone = check(a.prev, a.store)
        except FileNotFoundError as e:
            print(f"no comparison was made: {e}", file=sys.stderr)
            return 1
        if a.json:
            print(json.dumps([{"id": i, "title": t} for i, t in gone], ensure_ascii=False))
        for i, t in gone:
            print(f"lost: {i} {t}", file=sys.stderr)
        print(f"{len(gone)} work(s) the last published store answered for are not answered for now",
              file=sys.stderr)
        return 1 if gone else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
