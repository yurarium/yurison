#!/usr/bin/env python3
"""Mint identifiers for print works a retailer shelf admitted, which need no judgement to mint.

WHY THIS EXISTS. The weekly print intake (adapters/stage-print.yaml) brings in works the build
cannot key until somebody mints them: 91 on the first refresh of BOOK☆WALKER's 百合 shelf. Each was
already admitted by `shelfingest.py` on the designation test, and `bwingest.py` has already sent
any title we hold to review instead of writing it, so what is left is a new work standing on one
shop record with a stable id of its own. Minting it is bookkeeping. Handing ninety of them to the
naming job would spend its allowance on nothing it can judge, a dozen at a time.

WHAT IT MINTS, and only this: a row awaiting an identifier that has no web address at all and stands
on print records, anchored on each record as `madb:<record id>`, which is how every print work in
the registry is anchored. A row with a web address is a serialisation somebody has to place, and
stays for the naming job. An anchor another entry already holds is a merge, and is refused.

JOINS FIRST. The MADB routes find print records for serialisations the registry already holds, and
write each finding to a joins file (data/queue/shop-query-joins.yaml and platform-print-joins.yaml)
naming the record and the work. A record a join claims is that work's book run, so it is attached to
the work before anything is minted, through `facts/identity.attach_all`, which takes only joins whose
anchor nobody holds. Minting first gave 33 of release 1.2.21's records an identifier of their own
beside the serialisation they print, and a reader saw each work twice.

AND A TITLE THE CORPUS ALREADY HOLDS IS NOT MINTED. A record no join claims can still be a book the
corpus holds: the 百合姫 imprint route met four 2026 books BOOK☆WALKER already listed, three of
them anthologies, and 骨に願いを、星に呪いを collected from 一迅社's own platform. MADB credits
nobody on an anthology, so no join and no duplicate check could see them. A row whose title folds
to a held work's stays unminted, which keeps it from every reader, and is reported for a person to
join with `identity --attach` or to mint as a different work.

    mint.py [--awaiting data/build/awaiting-identifier.json] [--registry data/identity/works.yaml]
            [--joins data/queue/shop-query-joins.yaml data/queue/platform-print-joins.yaml]
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

JOINS = ["data/queue/shop-query-joins.yaml", "data/queue/platform-print-joins.yaml"]
ID = re.compile(r"^  - id: w(\d+)$", re.M)


def mintable(rows):
    """The awaiting rows this may mint: print records only, no web address."""
    return [r for r in rows or []
            if r.get("records") and not r.get("addresses") and not r.get("platforms")
            and r.get("work")]


def mint(text, rows):
    """`(new registry text, [(id, title)])`. Entries go at the end of `works:`, before `related:`."""
    taken = set(re.findall(r'"(madb:[^"]+)"', text))
    n = max((int(x) for x in ID.findall(text)), default=0)
    block, made = [], []
    for r in rows:
        anchors = [f"madb:{x}" for x in r["records"]]
        if any(a in taken for a in anchors):
            continue
        n += 1
        wid = f"w{n:05d}"
        # `title: null`, as every print work in the registry is: the record names it.
        block.append(f"  - id: {wid}\n    title: null\n"
                     f"    anchors:\n" + "".join(f'      - "{a}"\n' for a in anchors))
        taken.update(anchors)
        made.append((wid, r["work"]))
    if not block:
        return text, []
    at = end_of_works(text)
    return text[:at] + "".join(block) + text[at:], made


def end_of_works(text):
    """Where a new entry goes: the end of `works:`, BEFORE THE RELATED SECTION'S OWN COMMENT.

    `identity.render` writes that comment above `related:`, and an entry inserted at `related:`
    itself lands under it, inside the prose about relations. induct.py did that until 2026-12-20,
    so three web works sat below the comment until the next render moved them back.
    """
    at = text.find("\n\n# Related works.")
    if at >= 0:
        return at + 1
    at = text.find("\nrelated:\n")
    return len(text) if at < 0 else at + 1


def as_attachments(doc, entries, filed=None, unplaced=None):
    """A joins document in the shape `identity.attach_all` takes: `anchor`, `id`, `basis`.

    THE SHOP QUERY WRITES THAT SHAPE ALREADY. The platform route writes what it found instead, the
    serialisation's address and the record, because `identity`'s full pass resolves the address
    against the web population. Here the registry resolves it: the work holding `web:<address>` is
    the serialisation. A lead the capture marked `differs` is not a join, as `identity.chain_joins`
    rules: the bibliography's title for the record names something other than the serialisation.

    AND WHERE THE REGISTRY HOLDS NO SUCH ANCHOR, THE WORK THE STORE FILES THAT PAGE UNDER. A
    GigaViewer work's address is its newest chapter, so the route recorded whichever chapter was
    newest the day it ran, and the registry anchors the work on the chapter it was minted from and
    its series feed. The two met only on the week of the mint: なとりとしずは, #ギャルとギャルの百合
    and 灼熱の魔女様の楽しい温泉領地経営 each had an agreed join and stayed out of every reader's
    reach as unminted print rows, because their joins named a later chapter. `filed` is
    `{address: identifier}` for every chapter and offer the store holds, and it is asked only
    after the registry, which keeps the registry the authority where it has an answer.

    A JOIN THAT LANDS NOWHERE IS SAID, into `unplaced` when one is given, rather than dropped.
    """
    from facts import identity

    if (doc.get("joins") or [{}])[0].get("anchor") or not doc.get("joins"):
        return doc
    held = identity.index(entries)
    out = []
    for j in doc["joins"]:
        if j.get("agreement") == "differs" or not j.get("madb_work_id"):
            continue
        wid = (held.get(identity.web_anchor(j.get("platform_url")))
               or (filed or {}).get(j.get("platform_url")))
        if not wid:
            if unplaced is not None:
                unplaced.append(j)
            continue
        out.append({"anchor": identity.print_anchor(j["madb_work_id"]), "id": wid,
                    "retrieved": str(doc.get("retrieved") or ""),
                    "basis": f"the serialisation's own page at {j['platform_url']} links the shop "
                             f"selling its volumes, the shop states their ISBN, and the national "
                             f"bibliography's record holding that ISBN is this one"})
    return {"joins": out}


def filed_under(releases, series):
    """`{address: identifier}` for every chapter and offer the store files under ONE work.

    AN ADDRESS FILED UNDER SEVERAL WORKS PLACES NOTHING. pixivコミック's work pages are each shared
    by several works the store keeps apart (one serialisation and the one-shots it collects), and a
    join naming one of them would have gone to whichever work was read first. Every work counts
    toward that, a row still waiting for its identifier included: a page it shares with a minted
    work is not that work's alone. Left out, such a join is reported as unplaced and waits for a
    person.
    """
    from facts import identity

    seen = {}
    for r in releases or []:
        if r.get("url"):
            seen.setdefault(r["url"], set()).add(str(r.get("wid") or r.get("work") or ""))
    for w in series or []:
        for u in [w.get("url")] + [x.get("url") for x in (w.get("sources") or [])]:
            if u:
                seen.setdefault(u, set()).add(str(w.get("id") or w.get("work") or ""))
    return {u: next(iter(ids)) for u, ids in seen.items()
            if len(ids) == 1 and identity.ID.fullmatch(next(iter(ids)))}


def titled_like_held(rows, held_titles):
    """`(rows to mint, [(row, held title)])`: a row whose title folds to a held work's is held back."""
    from facts import identity

    held = {}
    for t in held_titles or []:
        held.setdefault(identity.match_key(t), t)
    out, back = [], []
    for r in rows:
        k = identity.match_key(r.get("work"))
        if k and k in held:
            back.append((r, held[k]))
        else:
            out.append(r)
    return out, back


def attach(text, joins, filed=None):
    """`(registry text, attached, refused, unplaced)` once every join in `joins` has been applied.

    Written back through `identity.render` in the registry's own order and under its own
    `generated` date, so a run with nothing to attach gives the text back unchanged.
    """
    import yaml
    from facts import identity

    doc = yaml.safe_load(text) or {}
    entries, attached, refused, unplaced = doc.get("works") or [], 0, [], []
    for j in joins:
        entries, n, r = identity.attach_all(entries, as_attachments(j, entries, filed, unplaced))
        attached, refused = attached + n, refused + r
    if not attached:
        return text, 0, refused, unplaced
    return (identity.render(entries, doc.get("related") or [], today=str(doc.get("generated")),
                            keep_order=True), attached, refused, unplaced)


def main(argv=None):
    import yaml

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--awaiting", default="data/build/awaiting-identifier.json")
    ap.add_argument("--registry", default="data/identity/works.yaml")
    ap.add_argument("--joins", nargs="*", default=JOINS)
    a = ap.parse_args(argv)
    src = pathlib.Path(a.awaiting)
    rows = json.loads(src.read_text(encoding="utf-8")).get("works") or [] if src.exists() else []
    reg = pathlib.Path(a.registry)
    before = reg.read_text(encoding="utf-8")
    joins = [yaml.safe_load(pathlib.Path(f).read_text()) or {} for f in a.joins
             if pathlib.Path(f).exists()]
    import population
    try:
        filed = filed_under(population.releases(), population.series())
    except (Exception, SystemExit) as e:                                    # noqa: BLE001
        # WITHOUT THE STORE A JOIN NAMING A LATER CHAPTER CANNOT BE PLACED, and says so below as
        # unplaced; the registry's own anchors still place the rest.
        print(f"no store to place joins by chapter ({type(e).__name__}); the registry alone places them")
        filed = {}
    text, attached, refused, unplaced = attach(before, joins, filed)
    print(f"{attached} print record(s) attached to a work already held, from {len(joins)} "
          f"joins file(s)")
    if unplaced:
        print(f"  {len(unplaced)} agreed join(s) name a page no one work holds: "
              + ", ".join(sorted({str(j.get('platform_url')) for j in unplaced})[:3]))
    # A REFUSAL IS A JOIN WHOSE RECORD ANOTHER WORK HOLDS, which is a merge and a person's call.
    # Counted rather than listed: every one is refused again each week until it is decided.
    if refused:
        print(f"  {len(refused)} join(s) refused; `identity --attachments` lists them")
    try:
        held_titles = population.titles()
    except Exception as e:                                                  # noqa: BLE001
        # NO STORE, NO MINTING: without the held titles a duplicate cannot be told from a new work.
        print(f"no held titles to compare against ({type(e).__name__}); nothing minted")
        held_titles, rows = [], []
    rows, back = titled_like_held(mintable(rows), held_titles)
    for r, t in back:
        print(f"  HELD {r['work']}: the corpus holds 「{t}」; join it or mint it by hand")
    text, made = mint(text, rows)
    if text != before:
        reg.write_text(text, encoding="utf-8")
    print(f"{len(made)} print work(s) minted of {len(rows)} awaiting"
          + (f": {made[0][0]} to {made[-1][0]}" if made else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
