#!/usr/bin/env python3
"""Whether a licensed storefront marks a series finished.

WHY THIS EXISTS. The dormant list keeps containing works that plainly ended, and every structured
route we have misses them: the antenna drops a series when it stops updating, COMIC FUZ publishes
no status field, and NDL tells us when the volumes stopped but not whether the story did. What was
missing was somebody stating completion about a work nobody is publishing any more.

BOOK☆WALKER states it, in two places, and reading only one of them is how this module spent a
sweep answering None about works that had plainly ended. A finished series carries 【完結】 in front
of its name on its series page, and コンカフェ嬢は恋を着る is that case: dormant here, 【完結】 there.
It also tags the volumes themselves, which is the only signal 惑星クローゼット carries, a series
that ended in 2020 with no 【完結】 in any title. `status` reads the first and `status_from_list`
the second, and the sweep asks for both off one page.

THE COUNTER-CASE WAS TESTED FIRST. きみが死ぬまで恋をしたい updates monthly, and its series page
carries no 完結 anywhere at all, so the marker distinguishes rather than decorates.

WHAT SILENCE MEANS. Nothing. A running series is not marked, and neither is one the shop has not
got round to marking, so an absent 【完結】 is not evidence the work continues. This reports what it
found and declines to invent the opposite, which is why `status` answers `completed` or None.

WHAT KIND OF SOURCE THIS IS. A licensed distributor, so it sells the publisher's edition and takes
the publisher's word about it. Ranked below the platform serialising the work and above an
aggregator: it is a shop describing its own stock, which is a matter of record.
"""
import pathlib
import re
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import population  # noqa: E402
import htmlbits as _htmlbits                                            # noqa: E402
from recon import bookwalker_shelf as _shelf                            # noqa: E402
from recon.bookwalker_shelf import TemplateMoved                        # noqa: E402,F401
from recon import bookwalker_volumes as _volumes                        # noqa: E402

TITLE = _htmlbits.TITLE
FINISHED = "【完結】"


def _fold(s):
    return unicodedata.normalize("NFKC", s or "").replace(" ", "").replace("　", "").lower()


def series_ids(html):
    """Every series the search results list, in the order the shop lists them.

    READ THROUGH THE SHELF'S TILE READER. From December 2026 a result tile names its series only
    in `data-series-id`, with no /series/ link, and this read none: from 2026-11-26 to 2026-12-19
    the sweep filed 36 works as asked having read nothing, and a work filed as asked is not asked
    again for a season. The tile reader raises on a page that states results and yields no tile,
    so a move of that kind fails the ask instead.
    """
    out = []
    for t in _shelf.tiles(html or ""):
        if t["series_id"] and t["series_id"] not in out:
            out.append(t["series_id"])
    return out


def page_title(html):
    m = TITLE.search(html or "")
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


TAG = re.compile(r'/tag/(\d+)/[^"]*"[^>]*>(.*?)</a>', re.S)
FINISHED_TAG = "42"


def tags(html):
    """{tag_id: label} from a series page, first label per id."""
    out = {}
    for m in TAG.finditer(html or ""):
        out.setdefault(m.group(1),
                       re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(2))).strip())
    return out


def status_from_list(html, work_title):
    """`completed` where the volume list is tagged finished, otherwise None.

    WHY THIS EXISTS BESIDE `status`. The shop marks completion two ways and this module read only
    one. 惑星クローゼット carries no 【完結】 in any page title, so `status` answered None about a
    series that ended in 2020, while its `/series/<id>/list/` page tags every volume 完結 and
    summarises them as `完結(4)` on tag 42. The whole dormant sweep ran on the title-only reader,
    so silence there was never the evidence it was taken for.

    THE COUNTER-CASE WAS CHECKED FIRST. きみが死ぬまで恋をしたい, which updates monthly, carries no
    tag 42 at all on the same page, so the tag distinguishes rather than decorates.

    The page still has to name the work asked about, for the reason `status` gives: a marker read
    off somebody else's page is a wrong answer with a citation attached.
    """
    title = page_title(html)
    if not title:
        return None
    if _fold(work_title) not in _fold(title):
        return None
    return "completed" if FINISHED_TAG in tags(html) else None


#: A product page on BOOK☆WALKER, which is what a series list links each volume to.
PRODUCT = re.compile(r'href="(https://bookwalker\.jp/de[0-9a-f-]+/)"')
#: The shop's own word that this is the newest volume, in the product page's title.
NEWEST = "【最新刊】"
OG_DESCRIPTION = re.compile(r'<meta property="og:description" content="([^"]*)"')
#: Where the description says the series ended. 完結 is read only where nothing beside it narrows
#: it to an arc: 第一部完結 and 学園編完結 end a part, 未完結 says the opposite, and 完結編 names a
#: final arc that can run several volumes. 最終巻 and 完結巻 name the volume itself as the last.
ENDED = re.compile(r"(?<![部編章未])完結(?!編)|最終巻")


def latest_volume(list_html):
    """The first product the series list links, which is the newest: the list opens 最新刊から."""
    m = PRODUCT.search(list_html or "")
    return m.group(1) if m else None


def blurb_completed(product_html, work_title):
    """`completed` where the NEWEST volume's own description says the series ended, else None.

    THE SHOP'S DESCRIPTION OF ITS LAST VOLUME. 女だから、とパーティを追放されたので伝説の魔女と最強
    タッグを組みました carries neither 【完結】 nor the 完結 tag, and its sixth volume, titled
    【最新刊】, says 堂々完結 in the shop's own description; the owner pointed to it on 2026-10-15.
    Most series end on a stated last volume, and this is where a shop states it.

    ONLY THE NEWEST, AND ONLY ABOUT THIS WORK. A volume not titled 【最新刊】 may describe an arc
    that ended mid-run, and a page not naming the work is somebody else's. The sentence itself is
    not kept: a shop's description is copyrighted (REQUIREMENTS §2), and what is recorded is the
    fact and the page that states it.
    """
    title = page_title(product_html)
    if not title or NEWEST not in title or _fold(work_title) not in _fold(title):
        return None
    m = OG_DESCRIPTION.search(product_html or "")
    return "completed" if m and ENDED.search(m.group(1)) else None


def status(html, work_title):
    """`completed` where the shop marks this series finished, otherwise None.

    The page title has to name the work we asked about. A search for one title routinely returns a
    different series, and a marker read off somebody else's page is worse than no answer: it is a
    wrong one with a citation attached.
    """
    title = page_title(html)
    if not title:
        return None
    stem = title.split(" - ")[0]
    if _fold(work_title) not in _fold(stem):
        return None
    return "completed" if FINISHED in stem else None


def _asked(entry):
    """`(date, volumes)` from a `checked` entry, which older runs wrote as a bare date."""
    if isinstance(entry, dict):
        return str(entry.get("on") or entry.get(True) or ""), entry.get("volumes")
    return (str(entry), None) if entry else ("", None)


def plan(works, checked, today, limit, volumes=None, every_days=182):
    """The works to ask this run: a work is asked once, and again only when it may have changed.

    THE SWEEP RAN ONCE, and then the first fix ran it over the whole quiet population every month,
    which the owner ruled too much on 2026-10-15: volumes come out occasionally if at all, and the
    shop's answer cannot change without one. So a work is asked when it first rests on silence,
    again when the corpus holds more of its volumes than it did at the last asking, since a 完結巻 is
    a new volume, and otherwise twice a year at most. Never-asked works come first.
    """
    import datetime as _dt
    due = []
    for w in works:
        last, had = _asked((checked or {}).get(w["work"]))
        now = (volumes or {}).get(w["work"])
        if last:
            try:
                age = (_dt.date.fromisoformat(today) - _dt.date.fromisoformat(last)).days
            except ValueError:
                age = every_days
            grew = now is not None and had is not None and now > had
            if age < every_days and not grew:
                continue
        due.append((last, w))
    due.sort(key=lambda x: x[0])
    return [w for _, w in due[:limit]]


def search(get, work):
    """The shop's search page for `work`, or "" where the shop stocks nothing by that name.

    A SEARCH WITH NO RESULTS ANSWERS 404, with an ordinary results page in the body. The pass read
    that as a failure, so the work was never marked asked and came first in the queue again the
    next run: the same twelve works the shop does not carry were asked every run and reported as
    twelve errors, while the step said ok. An empty page is what no results means here; any other
    refusal is still an error.

    MANGA ONLY (`qcat=2`), as the shop query asks. Unfiltered, the shop ranks a light novel ahead of
    the manga it spun off from: the search for やがて君になる opens on 佐伯沙弥香について (電撃文庫),
    whose title contains the work's, so its completion could have been cited for the manga.
    """
    import urllib.error, urllib.parse                                     # noqa: PLC0415
    try:
        return get("https://bookwalker.jp/search/?word=" + urllib.parse.quote(work) + "&qcat=2")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return ""
        raise


class OddPage(Exception):
    """One series' list or volume page this reader could not read.

    NOT TemplateMoved, which stops the run: these pages differ per work, and one odd page is that
    series, as `recon/bookwalker_volumes.py` counts a moved list per series. Counted as a failed
    ask, so the run's floor in `healthy` is what notices the page moving for every series. A 話・連載
    list is not odd: it links no volume and is read as an answer, as that pass reads it.
    """


def ask(get, w, today):
    """The completion row for one work, or None where the shop marks nothing finished.

    Only the first search result is read. A shop's search ranks by relevance, and walking further
    down it to find a 完結 anywhere is how you end up citing a different series. The volume list
    carries both of the series' own markers, the 【完結】 a title may hold and the 完結 tag the
    volumes carry; its first product is the newest volume.

    Raises what the fetch raises, TemplateMoved where the search page plainly holds results and
    none could be read, and OddPage where the series' list or its newest volume's page cannot be
    read (a 話・連載 list, which links no volume, is read). A caller marks a work asked only when this returns.
    """
    ids = series_ids(search(get, w["work"]))
    if not ids:
        return None
    html = get(f"https://bookwalker.jp/series/{ids[0]}/list/")
    # THE LIST AND PRODUCT PAGES ARE CHECKED, not only the search. A list or product page in a new
    # template would answer None through these regexes, the answer a running series gives, and the
    # work would be filed as asked having been read by nothing. A series list has a title and links
    # at least one volume unless it is a 話・連載 list, and a product page has a title. WHAT THIS
    # CANNOT SEE: a redesign that keeps those and moves the completion marks themselves (the tag
    # link, 【最新刊】, the description), which still reads as a running series.
    if not page_title(html):
        raise OddPage(f"series {ids[0]}'s list has no title")
    marker, volume = None, None
    if status(html, w["work"]) == "completed":
        marker = "title"
    elif status_from_list(html, w["work"]) == "completed":
        marker = "volume-tag"
    else:
        volume = latest_volume(html)
        if not volume:
            # A 話・連載 SERIES LISTS CHAPTERS, NOT VOLUMES, so there is no product page to read and
            # nothing on its list marked it finished: the answer a running series gives.
            if _volumes.warensai(html, ids[0]):
                return None
            raise OddPage(f"series {ids[0]}'s list links no volume")
        product = get(volume)
        if not page_title(product):
            raise OddPage(f"the product page {volume} has no title")
        if blurb_completed(product, w["work"]) == "completed":
            marker = "latest-volume"
    if not marker:
        return None
    return {"work": w["work"], "series": ids[0], "title": page_title(html), "marker": marker,
            "volume": volume if marker == "latest-volume" else None,
            "latest_chapter": w.get("latest"), "found": today}


def healthy(asked, failed):
    """Whether a run's asks went through often enough for its answers to be written.

    THE SWEEP HAD NO FLOOR. Each failed ask was printed and skipped, so a run in which the shop
    refused everything rewrote the file unchanged and the step said ok. Half is the line: a few
    works the search cannot reach are ordinary, and most of a batch failing is the host.
    """
    return not asked or failed * 2 <= asked


def main(argv=None):
    """Ask the shop about works whose state rests on silence, a batch a run."""
    import argparse, json, pathlib, time, urllib.parse, urllib.request
    from facts import dating                                             # noqa: PLC0415
    import yaml

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    # THE STORE BY DEFAULT AND A FILE ONLY WHEN ASKED, §13. It defaulted to a build artefact, so
    # the pass needed a compile it never declared and died on a fresh runner that had none.
    ap.add_argument("--series", default=None,
                    help="read the population from this series.json instead of from the store")
    ap.add_argument("--out", default="data/coverage/bookwalker-completion.yaml")
    ap.add_argument("--states", nargs="+", default=["dormant", "slow", "unknown"])
    ap.add_argument("--limit", type=int, default=60)
    ap.add_argument("--pause", type=float, default=2.5)
    a = ap.parse_args(argv)

    def get(url):
        req = urllib.request.Request(url, headers={"User-Agent": _shelf.UA})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        finally:
            time.sleep(a.pause)

    out = pathlib.Path(a.out)
    prior = (yaml.safe_load(out.read_text()) or {}) if out.exists() else {}
    rows = {r["work"]: r for r in prior.get("works") or [] if r.get("work")}
    checked = dict(prior.get("checked") or {})
    # JAPAN'S DAY, as every date this repository writes. The runner's clock is UTC.
    today = str(dating.today())

    works, seen = [], set()
    for st in a.states:
        for w in population.works_in_state(st, a.series):
            if w["work"] not in seen:
                seen.add(w["work"])
                works.append(w)
    try:
        held = population.volumes_held() if not a.series else {}
    except Exception:                                                       # noqa: BLE001
        held = {}
    todo = plan(works, checked, today, a.limit, held)
    print(f"{len(works)} works rest on silence; asking {len(todo)} this run")
    # ROBOTS IS ASKED BEFORE THE FIRST REQUEST, as every other reader of this shop asks it.
    from recon import probe                                              # noqa: PLC0415
    rules = probe.robots_rules("bookwalker.jp")
    for path in ("/search/?word=x&qcat=2", "/series/1/list/",
                 "/de00000000-0000-0000-0000-000000000000/"):
        if rules["present"] and not probe.allowed(path, rules["disallow"]):
            print(f"Refusing to fetch: robots.txt disallows {path} for User-agent: *.")
            return 1

    found, failed = 0, 0
    for w in todo:
        try:
            row = ask(get, w, today)
        except TemplateMoved as e:
            # A MOVED TEMPLATE IS THE SITE, not this work: every later ask would fail the same way,
            # so the run stops and writes nothing rather than spending its batch on errors.
            print(f"HEALTH: {e}. Not writing.")
            return 1
        except Exception as e:                                              # noqa: BLE001
            failed += 1
            print(f"  skip {w['work'][:22]}: {type(e).__name__}: {e}")
            continue
        checked[w["work"]] = {"on": today, "volumes": held.get(w["work"])}
        if row:
            found += 1
            rows[w["work"]] = row
    if not healthy(len(todo), failed):
        print(f"HEALTH: {failed} of {len(todo)} asks failed, more than half. Not writing.")
        return 1

    js = lambda v: json.dumps(v, ensure_ascii=False)                        # noqa: E731
    L = ["# Works BOOK☆WALKER marks finished, for works whose state here rests on silence.",
         "#",
         "# A licensed distributor selling the publisher's edition, so this is a shop describing",
         "# its own stock: 【完結】 in the series title, the 完結 tag on its volumes, or its newest",
         "# volume's own description saying the series ended. An absent marker is recorded nowhere",
         "# but `checked`, because a running series and one the shop has not marked look identical.",
         "source: bookwalker.jp", "role: completion-claim", "source_kind: licensor",
         f"retrieved: {today}", "works:"]
    for r in sorted(rows.values(), key=lambda x: x["work"]):
        L.append(f"  - work: {js(r['work'])}")
        L.append(f"    url: {js(r.get('url') or 'https://bookwalker.jp/series/' + str(r.get('series')) + '/')}")
        L.append(f"    shop_title: {js(str(r.get('title') or r.get('shop_title') or '').split(' - ')[0])}")
        L.append(f"    marker: {js(r.get('marker'))}")
        if r.get("volume"):
            L.append(f"    volume: {js(r['volume'])}")
        L.append(f"    latest_chapter: {js(r.get('latest_chapter'))}")
        if r.get("found"):
            L.append(f"    found: {js(str(r['found']))}")
    L.append("checked:")
    for k in sorted(checked):
        on, vols = _asked(checked[k])
        # `"on"` QUOTED: YAML reads a bare `on` as the boolean true.
        L.append(f'  {js(str(k))}: {{"on": {js(on)}, "volumes": {js(vols)}}}')
    L.append("")
    out.write_text("\n".join(L))
    print(f"{found} of {len(todo)} asked are marked finished; {len(rows)} in all -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
