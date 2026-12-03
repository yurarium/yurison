#!/usr/bin/env python3
"""The titles the naming job is asked to name, each with only what naming it needs.

WHY THIS EXISTS. The first version of the job handed Claude the repository and a prompt, and it
read CLAUDE.md, the standing instructions and two YAML files of tens of thousands of lines, ran the
build and the gate, and spent 2.5 million input tokens on a dozen names. Naming a title needs the
title, who made it, where to read about it, and what its relatives are already called. This writes
exactly that, and nothing of the project reaches the job but the rules it names by.

WHAT AN ITEM HOLDS. `key`, the title as the store holds it, which is the key the curated file is
written under; `author`; `platforms`; `pages`, the addresses a reader would open; and `related`, up to
three titles already named that share the start of this one or its creator, so a second volume, a
sister series or a companion book is named the way the first was. A volume's own title carries
`volume_of`, the work it is a book of and that work's English, and `volume`, what the record calls
the book.

    items.py [--limit 12] [--out data/build/naming-items.json]
"""
import argparse
import json
import os
import pathlib
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import population                                                       # noqa: E402
from facts import division                                              # noqa: E402

CURATED = pathlib.Path("data/names/curated.yaml")
#: How much of a title two must share before one is offered as the other's relative.
SHARED = 5


def untitled(series, decided):
    """Series rows showing a romanisation that nobody has decided, newest first.

    A KANA TITLE CARRIES NO BASIS AT ALL, and it shows a romanisation as surely as one on `romaji`
    does. Pass 1 settles its reading and leaves the English open on purpose, so the job is the
    only thing that will answer it, and asking for `romaji` alone kept アオバとカノン, shown as
    `Aobatokanon`, out of every batch.
    """
    out = [r for r in series
           if (r.get("work_en") or {}).get("basis") in ("romaji", None)
           and not (r.get("work_en") or {}).get("en") and r.get("work") not in decided]
    return sorted(out, key=lambda r: (str(r.get("latest") or ""), str(r.get("work"))), reverse=True)


def related(title, named, limit=3, kin=()):
    """`[{ja, en}]` for curated titles that share the first `SHARED` characters with `title`, then
    for named titles by the same creator.

    THE CREATOR'S OTHER TITLES, because a companion book abbreviates its series rather than
    repeating it. 愛カラのゆるい本。 shares nothing at its start with 愛していいのは、カラダだけ, which
    it abbreviates, and the first run of the job, not told the series existed, kept the
    abbreviation as "Ai Kara".
    """
    head = str(title)[:SHARED]
    out = []
    if len(head) >= SHARED:
        out = [k for k in named if k != title and str(k).startswith(head)]
    out += [k for k in kin if k != title and k in named and k not in out]
    return [{"ja": k, "en": named[k].get("en")} for k in out if (named[k] or {}).get("en")][:limit]


def undivided(row):
    """The undivided kana reading of a kana title whose words nothing has stated, else None.

    A KANA TITLE IS ITS OWN READING AND STATES NO WORD IN IT, so アオバとカノン romanised as
    `Aobatokanon`. The media-arts catalogue's yomi divides the ones it records (`boundary.fill_titles`);
    a digital-only book or a web serial has no record there, and the job reading the work is what is
    left to say where its words fall.
    """
    we = row.get("work_en") or {}
    rec = {"reading": we.get("reading")}
    return rec["reading"] if row.get("work") and division.wants_boundary(row["work"], rec) else None


def to_divide(series, limit, named=None):
    """Items asking only where a named kana title's words fall, newest first.

    A TITLE WHOSE CURATED ENTRY STATES A READING IS DECIDED, and asking it again cannot change the
    answer. ゆあとさき is kept whole on purpose, and a title the job has said is one word is
    written whole by `integrate`; without this, both would come back every night and hold the
    front of the queue.
    """
    named = named or {}
    rows = [r for r in series if (r.get("work_en") or {}).get("en") and undivided(r)
            and not (named.get(r.get("work")) or {}).get("reading")]
    rows.sort(key=lambda r: (str(r.get("latest") or ""), str(r.get("work"))), reverse=True)
    out = []
    for r in rows[:limit]:
        it = item(r, {})
        it.pop("related", None)
        it["named_as"] = r["work_en"]["en"]
        out.append(it)
    return out


def item(row, named, kin=()):
    """One title as the job sees it; `kin` is the other titles by its creator."""
    sources = row.get("sources") or []
    pages = [str(s.get("url")) for s in sources if s.get("url")]
    for u in (row.get("series_url"), row.get("url")):
        if u and u not in pages:
            pages.insert(0, u)
    # A BOOK HAS NO WEB SOURCE, and its shop's page is the one that describes it.
    for p in row.get("print") or []:
        u = p.get("shop_url")
        if u and u not in pages:
            pages.append(u)
    out = {"key": row.get("work"), "author": row.get("author") or "",
           "platforms": sorted({str(s.get("platform")) for s in sources if s.get("platform")}),
           "pages": pages[:4], "related": related(row.get("work"), named, kin=kin)}
    if undivided(row):
        out["reading"] = undivided(row)
    return out


def volume_items(series, records, named, limit):
    """One item for each volume subtitle nobody has named yet, newest book first.

    A BOOK'S OWN TITLE INSIDE A WORK, named the way a work's title is and kept in the same file.
    考幻学入門 is the first of 鈴木りつ短編集's two collections, and its English belongs beside the
    work's: `volume_of` hands over the work's title and the English it shows, so the book is named
    to sit under it rather than as a title on its own. One subtitle shared by two books is asked
    about once, because the curated file keys on the string.
    """
    of_record = {rec: row for row in series for p in (row.get("print") or [])
                 for rec in (p.get("work_ids") or [])}
    seen, found = set(), []
    for r in records:
        row = of_record.get(r.get("work_id"))
        if not row:
            continue
        for v in r.get("volumes") or []:
            sub = v.get("subtitle")
            if not sub or sub in named or sub in seen:
                continue
            seen.add(sub)
            found.append((str(v.get("published") or v.get("delivered") or ""), sub, row, r, v))
    found.sort(key=lambda f: (f[0], f[1]), reverse=True)
    out = []
    for _, sub, row, r, v in found[:limit]:
        pages = [p.get("shop_url") for p in (row.get("print") or [])
                 if r.get("work_id") in (p.get("work_ids") or []) and p.get("shop_url")]
        out.append({"key": sub, "author": row.get("author") or "", "platforms": [],
                    "pages": pages[:4], "related": related(sub, named),
                    "volume_of": {"ja": row.get("work"),
                                  "en": (row.get("work_en") or {}).get("en")},
                    "volume": v.get("designation") or v.get("number")})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--divide", type=int, default=12,
                    help="named kana titles asked only where their words fall")
    ap.add_argument("--out", default="data/build/naming-items.json")
    a = ap.parse_args(argv)

    named = (yaml.safe_load(CURATED.read_text(encoding="utf-8")) or {}).get("titles") or {}
    series = population.series(None)
    by = {}
    for r in series:
        if r.get("author"):
            by.setdefault(r["author"], []).append(r.get("work"))
    rows = untitled(series, set(named))[:a.limit]
    items = [item(r, named, by.get(r.get("author")) or ()) for r in rows]
    # WORKS FIRST, AND A VOLUME'S OWN TITLE WITH WHAT IS LEFT. A work showing a romanisation is on
    # every page that lists it; a volume's subtitle is on its work's page alone.
    if len(items) < a.limit:
        items += volume_items(series, population.records(None), named, a.limit - len(items))
    # AND THE WORDS OF TITLES ALREADY NAMED, which is a short question about a title the job need
    # not name, so it has an allowance of its own rather than a share of the names'.
    items += to_divide(series, a.divide, named)
    pathlib.Path(a.out).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} title(s) to name -> {a.out}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"work={'yes' if items else 'no'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
