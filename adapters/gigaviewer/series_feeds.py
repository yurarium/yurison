#!/usr/bin/env python3
"""Per-series Atom feeds on GigaViewer platforms (REQUIREMENTS §5).

A platform's main `/atom` holds roughly the last twenty entries across everything it publishes. On
a large platform that is a window of days, and it competes with itself: 一迅プラス's yuri line has
165 series, so a work updating once a month is almost never in view. The result was 37 unresolved
claims against a platform whose entire yuri catalogue we already held — 大室家 and ゆるゆり among
them, sitting as "a listing site says this updated" for a publisher we watch.

GigaViewer also exposes a feed **per series**, at `/atom/series/<series_id>`, and that one is not
a rolling window: 大室家's returns all 136 episodes with dates. One request per series replaces
guessing from a platform-wide feed.

Finding the series id is the only awkward part. It is not an attribute anywhere on the listing —
it appears solely inside the percent-encoded thumbnail URL next to each entry
(`…series-sub-thumbnail-vertical-with-logo%2F<id>-<hash>`). Fragile, so a run that resolves fewer
ids than MIN_RESOLVED refuses to write rather than quietly returning less.

Dates come from the feed's own `<updated>`, so these are platform-attested, not heuristic. The
episode title is the feed `<title>`; the series title comes from the listing, not from parsing the
episode.

Usage:  series_feeds.py --platform ichicomi --out data/source/gigaviewer \
                        --cache $YURI_CACHE/giga-series-cache --retrieved 2026-08-01
"""
import argparse, datetime, html as _html, json, pathlib, unicodedata, re, sys, time
import urllib.error, urllib.request
from collections import Counter

import yaml
import pathlib as _pl, sys as _sy                                         # noqa: E401,E402
_sy.path.insert(0, str(_pl.Path(__file__).resolve().parents[1]))    # noqa: E402
import htmlbits as _htmlbits                                            # noqa: E402

#: The gigaviewer feed address. Three files matched it; this is the platform's own adapter.
SERIES_FEED = re.compile(r"/atom/series/(\d+)")

UA = "yurarium/0.1 (bibliographic database; +https://yurarium.github.io/)"
PAUSE = 1.2
MIN_RESOLVED = 20

#: Where one series starts on a GigaViewer listing page. `releases.yuri_series` splits on this too
#: and imports it from here, because a boundary two readers of one page each spell for themselves
#: is a boundary they can disagree about (§3), and this is the disagreement that cost 163 works.
SERIES_BLOCK = re.compile(r'(?=<div class="Series_series_)')
#: A series block names itself on the thumbnail anchor and again on each of its two buttons; the id
#: appears once, inside the percent-encoded thumbnail address.
SERIES_NAME = re.compile(r'data-series-name="([^"]+)"')
SERIES_THUMB = re.compile(r'series-sub-thumbnail[^"]*?(?:%2F|/)(\d+)-')
ENTRY = _htmlbits.ATOM_ENTRY


def fetch(url, cache, max_age_days=1):
    key = re.sub(r"[^A-Za-z0-9]", "_", url)[-120:]
    f = cache / f"{key}"
    if f.exists() and (time.time() - f.stat().st_mtime) / 86400 < max_age_days:
        return f.read_text()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            t = r.read().decode("utf-8", "replace")
    finally:
        time.sleep(PAUSE)
    f.write_text(t)
    return t


def norm(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s or "")).lower()


def series_ids(html):
    """Series name -> id, read off the listing page one series block at a time.

    THE PAIRING WAS OFF BY ONE FOR 163 OF 一迅プラス'S 164 WORKS, and it corrected itself so
    convincingly that the damage was a work nobody could see was gone.

    This scanned the whole page for `data-series-name="..."` followed by the next thumbnail
    address. A series block names itself three times: once on the anchor around the thumbnail, and
    again on the 1話へ and 最新話へ buttons, which sit AFTER the thumbnail. `finditer` yields
    non-overlapping matches, so every match ate its own block's thumbnail and the scan resumed with
    a button's copy of the name, whose next thumbnail belongs to the FOLLOWING series. From the
    second entry on, each name took its neighbour's id.

    What made it survive is that the feed states its own name, so `main` renamed each work to
    whatever series it had actually fetched and the file came out self-consistent. The listing's
    second entry, たゆたう恋の散り際に, had no id left to take: it fell out of the run, and
    `carry_over` kept serving its chapter list from an earlier one.

    Splitting on the block first makes the pairing local, so the buttons cannot reach past their
    own series. First occurrence wins; a listing repeats an entry across carousels and the later
    copies carry the same id.
    """
    out = {}
    for block in SERIES_BLOCK.split(html):
        name, sid = SERIES_NAME.search(block), SERIES_THUMB.search(block)
        if name and sid:
            out.setdefault(name.group(1).strip(), sid.group(1))
    return out


# Two steps, and the order matters. The element first — <title> up to the first '<', so the match
# cannot leave it — and only then the brackets inside it.
#
# It was one pattern before, greedy to the LAST closing bracket, because work titles contain
# brackets of their own: コミックガルド（病弱少女、転生して健康な肉体（最強）を手に入れる…）. A non-greedy
# match stopped at the inner one, so validation silently skipped every work with a bracket in its
# name. But greedy plus re.S let '.' cross '</title>' as well, and the feed's <subtitle> — the
# synopsis — holds brackets too. The match ran to one of those, and 43 rows took as their work name
# a string beginning "ファタールゲーム）</title> <subtitle>田井中せりは1作だけ売れたことのある…".
#
# Every field check passed those rows: they had a chapter, an author, a date and a platform. Only
# reading the list showed it.
# THE BUTTON, NOT THE BANNER. `作品チケット対象です` is a statement about the SERIES and 一迅プラス
# prints it on every chapter page of one, so matching it answered "ticket-readable" for chapters
# that cost points. 映しちゃダメな顔 came out as 19 chapters free on a daily ticket when all 19 are
# point purchases and a reader can open two. `チケットで読む（無料）` is the affordance on the
# chapter itself, which is the only per-chapter evidence of the two.
TICKET_RE = re.compile(r"チケットで読む（無料）")
# A second route to reading a paid chapter for nothing, and one コミックDAYS does not use: the
# platform states the date it becomes free. 一迅プラス shows 「8月13日に無料公開予定」 on a chapter
# that costs 165pt today. That chapter is not a purchase in any sense a reader cares about — it is
# free on a known date — and reading it as one made 一迅プラス 2,422 paid against 468 free.
#
# 少年ジャンプ+, サンデーうぇぶり and webアクション show no such text on the same probe, so this is not
# assumed platform-wide: each work is asked, and a platform that never answers gets nothing.
FREE_ON_RE = re.compile(r"(\d{1,2})月(\d{1,2})日に無料公開予定")
FEED_TITLE = _htmlbits.TITLE
FEED_TITLE_INNER = re.compile(r"[（(](.+)[）)]", re.S)


CLOSERS = {")": "(", "）": "（"}
OPENERS = set(CLOSERS.values())


def last_bracketed(s):
    """The contents of the LAST balanced bracket group, or None.

    Scanned rather than matched, because the shapes are not regular. A greedy
    `[（(](.+)[）)]` spanned from the first opener to the last closer, and on COMIC OGYAAA!! the
    platform's own name contains brackets:

        COMIC OGYAAA!! (コミックオギャー)｜おもしろい、がうまれるところ（あの子は優しすぎる。）

    so 27 series came back named after the platform and its tagline, with the real title trapped
    at the end. A non-greedy pattern fixes those and breaks the other direction instead, on a
    series title that contains brackets of its own: it would return the inner group. Counting
    depth from the end handles both, and needs no guess about which platform is which.
    """
    for i in range(len(s) - 1, -1, -1):
        if s[i] not in CLOSERS:
            continue
        depth = 0
        for j in range(i, -1, -1):
            if s[j] in CLOSERS:
                depth += 1
            elif s[j] in OPENERS:
                depth -= 1
                if depth == 0:
                    return s[j + 1:i]
        return None                      # a closer with no opener: malformed, so nothing is claimed
    return None


def feed_series_name(xml):
    """The feed states which series it is: 一迅プラス（大室家）. Used to verify the id we paired."""
    m = FEED_TITLE.search(xml)
    if not m:
        return None
    inner = last_bracketed(m.group(1))
    return inner.strip() if inner else None


JST = datetime.timezone(datetime.timedelta(hours=9))


from facts import dating as _dating                                          # noqa: E402
#: `facts/dating` owns this; the name is kept for callers that ask this module.
jst_date = _dating.jst_date


def episodes(xml):
    out = []
    for b in ENTRY.findall(xml):
        t = re.search(r"<title>([^<]*)</title>", b)
        u = re.search(r"<updated>([^<]*)</updated>", b)
        l = re.search(r'<link href="([^"]+)"', b)
        free = re.search(r"<giga:freeTermStartDate>([^<]*)<", b)
        if not (t and u):
            continue
        # Atom escapes the episode title, so 【試し読み】あんすこ［Are you &quot;mine&quot;？］ arrives
        # encoded. Decoded here, at parse, so the writer quotes it correctly — decoding it later,
        # in the written file, produces a bare " inside a quoted scalar and invalid YAML.
        # Every entry carries <author><name>; it was simply never read, which is most of why
        # 64% of attested releases had no author.
        au = re.search(r"<author>\s*<name>([^<]*)</name>", b, re.S)
        out.append({"title": _html.unescape(t.group(1).strip()), "updated": jst_date(u.group(1)),
                    "url": l.group(1) if l else "",
                    "author": _html.unescape(au.group(1).strip()) if au else None,
                    "free_from": free.group(1)[:10] if free else None})
    return out


#: An episode page does not change once published, so its facts are read once a season.
CITATION_AGE = 90
#: THE PRIZE CITATION, which `htmlbits` reads for every platform that writes one.
citation = _htmlbits.citation
#: WHAT A GIGAVIEWER EPISODE PAGE STATES ABOUT ITS SERIES in the page data it embeds. `series_ongoing`
#: is 1 for a serial still running and 0 otherwise, a finished serial and a one-shot alike. It is
#: recorded and not trusted on its own: OUR FEEL's 明日の空を見る人よ carries a 1 and nothing else says
#: it is a serial, which the owner read on 2026-10-18 as bad data, so it decides nothing about a work
#: and serves only `id_conventions.py` in choosing which ids to sample. `content_id` is the
#: platform's own id for the episode: コミック アース・スター writes `harumegu_yomikiri`, and
#: くらげバンチ gives a one-shot a bare slug where every serial chapter carries its number.
ONGOING = re.compile(r'&quot;series_ongoing&quot;:\s*(\d)|"series_ongoing":\s*(\d)')
CONTENT_ID = re.compile(r'&quot;content_id&quot;:\s*&quot;([^&]*)&quot;|"content_id":\s*"([^"]*)"')


def page_facts(html):
    """`{citation, ongoing, content_id}` an episode page states, each only where it states it."""
    out = {}
    cited = citation(html)
    if cited:
        out["citation"] = cited
    m = ONGOING.search(html or "")
    if m and (m.group(1) or m.group(2)) == "1":
        out["ongoing"] = True
    m = CONTENT_ID.search(html or "")
    if m and (m.group(1) or m.group(2)):
        out["content_id"] = m.group(1) or m.group(2)
    return out


def js(v):
    return json.dumps(v, ensure_ascii=False)


def carry_over(path, series_ids):
    """Works already in the file that this run did not resolve, so a partial run keeps them.

    A run's targets come from the listing page or from --candidates, and both can be narrower than
    what the file already holds: probing 26 dormant works rewrote comic-days from 109 series to 13
    and tonarinoyj from 84 to 2. Keyed on series_id, because that is what a feed is fetched by.

    A series this run resolved is replaced, because a fresh feed beats an old one. A series it did
    not resolve is kept, because not fetching a feed is not a finding about the work.
    """
    f = pathlib.Path(path)
    if not f.exists():
        return []
    old = yaml.safe_load(f.read_text()) or {}
    keep = []
    for w in (old.get("works") or []):
        if str(w.get("series_id")) in {str(x) for x in series_ids}:
            continue
        w = dict(w, episodes=w.get("chapters") or [])
        w.pop("chapters", None)
        w.pop("chapter_count", None)
        keep.append(w)
    return keep


def held_series(path):
    """`{work title: series id}` for every series the platform's file already holds."""
    f = pathlib.Path(path)
    if not f.exists():
        return {}
    old = yaml.safe_load(f.read_text()) or {}
    return {str(w.get("work_title")): str(w.get("series_id"))
            for w in old.get("works") or [] if w.get("work_title") and w.get("series_id")}


def with_held(found, held):
    """`found`, plus every held series it does not already reach, so a held series is re-read.

    WHAT CARRY_OVER COULD NOT DO. A series is resolved only from the listing page or the
    candidates, and a held work that leaves both is never fetched again. `carry_over` keeps it,
    rightly, since not fetching a feed is not a finding about the work, but it keeps it as it was:
    笑顔のたえない職場です。 was resolved once in July, has never been on Web漫画アンテナ's 百合 tag,
    and its entry was rewritten unchanged every run since, stopping at 第120話 of 2026-07-25 in a
    file stamped with each day's date, while the series' own feed had reached 第123話.

    A name already found keeps the series it was found with, since a fresh resolution beats a
    remembered one, and a series already reached under another name is not fetched twice.
    """
    out = dict(found)
    reached = set(out.values())
    for name, sid in held.items():
        if name not in out and sid not in reached:
            out[name] = sid
            reached.add(sid)
    return out


def assign_access(eps, free_ids, _ticketed, _free_on, unanswered):
    """Set each episode's `access_modes` from the free-only feed and the page probes.

    `_ticketed(url)` answers True, False, or None where the page did not answer, and `_free_on(url)`
    a date or None; `unanswered` is the list the probes record their failures in. Where any probe
    went unanswered, the paid chapters are left with no access stated. Mutates `eps`.
    """
    if free_ids is not None:
        paid = [e for e in eps if e.get("url") and e["url"] not in free_ids]
        first_ticketed = len(paid)          # index of the oldest run that IS ticketed
        if paid:
            if _ticketed(paid[0]["url"]):
                first_ticketed = 0          # even the newest is ticketed
            elif not _ticketed(paid[-1]["url"]):
                first_ticketed = len(paid)  # none of them are
            else:
                lo, hi = 0, len(paid) - 1   # paid[lo] not ticketed, paid[hi] ticketed
                while hi - lo > 1:
                    mid = (lo + hi) // 2
                    if _ticketed(paid[mid]["url"]):
                        hi = mid
                    else:
                        lo = mid
                first_ticketed = hi
        ticket_urls = {e["url"] for e in paid[first_ticketed:]}
        # Does this platform schedule its paid chapters to become free? Ask the ends, as with
        # the ticket probe — a work is usually uniform in this, and a platform that does not do
        # it at all answers no on the first chapter and costs one request.
        scheduled = {}
        for probe in ([paid[0], paid[-1]] if len(paid) > 1 else paid[:1]):
            got = _free_on(probe["url"])
            if got:
                scheduled[probe["url"]] = got
        # THE SCHEDULED TEST RUNS FIRST, and this is why.
        #
        # `作品チケット対象です` is a statement about the SERIES and 一迅プラス prints it on every
        # chapter page, so the ticket probe answered yes for chapters that cost money.
        # 映しちゃダメな顔 came out as 19 chapters readable on a daily ticket where a reader can
        # open two, and 第21話 among them states 「8月6日に無料公開予定」, which is the platform
        # saying outright that it is not free yet.
        #
        # A chapter naming a date it BECOMES free is not free now, whatever banner shares the
        # page with it. So that test is asked first and the ticket test gets what it does not
        # answer. Ordering, not a new probe: both answers were already fetched.
        for e in eps:
            if e.get("url") in free_ids:
                e["access_modes"] = ["free"]
            elif unanswered:
                continue
            elif scheduled.get(e.get("url")):
                e["access_modes"] = ["purchase"]
                e["free_from"] = scheduled[e["url"]]
                e["access_note"] = ("先行 — costs money now; the platform states a date it "
                                    "becomes free")
            elif e.get("url") in ticket_urls:
                e["access_modes"] = ["free-timed"]
            elif scheduled:
                # PAID NOW, free on a stated date — which is `purchase`, not `free-timed`.
                #
                # I got this wrong when I added it. `free-timed` in this project means readable
                # RIGHT NOW at no cost, merely rate-limited: a ticket, a daily charge. A chapter
                # showing 「2026年08月07日に無料公開予定」 also shows 80pt and 購入して読む, and its
                # own data layer says can_read: false. Filing it as free-timed made the interface
                # tell a reader that every chapter of ゆりゆりぱにっく was readable at no cost when
                # 18 of its 24 cost 80pt each.
                #
                # The distinction is the one FUZ already draws between チャージ and 先行, and it
                # is the only one that matters at the moment someone decides what to open.
                e["access_modes"] = ["purchase"]
                if scheduled.get(e.get("url")):
                    e["free_from"] = scheduled[e["url"]]
                e["access_note"] = "先行 — costs money now; the platform states a date it becomes free"
            else:
                e["access_modes"] = ["purchase"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--retrieved", required=True)
    ap.add_argument("--limit", type=int, default=400)
    ap.add_argument("--candidates", help="Tier C candidate list, for platforms with no listing page")
    a = ap.parse_args()

    reg = yaml.safe_load(open("adapters/gigaviewer/platforms.yaml"))["platforms"]
    p = next((x for x in reg if x["id"] == a.platform), None)
    if not p:
        sys.exit(f"platform '{a.platform}' not in the GigaViewer registry")
    pages = p.get("series_pages") or []
    if not pages and not a.candidates:
        sys.exit(f"'{a.platform}' declares no series_pages and no --candidates given")

    cache = pathlib.Path(a.cache).expanduser()
    cache.mkdir(parents=True, exist_ok=True)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    found = {}
    for page in pages:
        found.update(series_ids(fetch(page["url"], cache)))

    # Platforms with no yuri listing page of their own — most of GigaViewer — still expose the
    # series id on every episode page, as the link to that series' own feed. So a work named by a
    # Tier C yardstick is resolvable from the episode URL the yardstick already gives us: one fetch
    # to learn the series id, then the series feed. That is the same two requests per work as the
    # listing route, without needing the platform to publish a genre listing at all.
    if a.candidates and len(found) < a.limit:
        src = yaml.safe_load(open(a.candidates)) or {}
        seen = set()
        for w in src.get("candidates") or []:
            for u in [w.get("url", "")] + (w.get("urls") or []):
                if not u or p["host"] not in u or "/episode/" not in u or u in seen:
                    continue
                seen.add(u)
                if (w.get("title") or "") in found:
                    break
                try:
                    h = fetch(u, cache)
                except (urllib.error.HTTPError, urllib.error.URLError, OSError):
                    break
                m = re.search(r"/atom/series/(\d+)", h)
                if m:
                    # Use the candidate's title. Parsing the page title assumed a "work - author |"
                    # shape, and コミックオギャー!! writes 『あの子とふたりで。』第1話 - 作者 |, so the
                    # EPISODE title was being stored as the work — every such work then failed to
                    # match anything and stayed unattested. The yardstick's title is the work's.
                    found[w.get("title") or u] = m.group(1)
                break

    # EVERY SERIES ALREADY HELD IS READ AGAIN, after the candidates so it cannot crowd them out of
    # the limit. See `with_held`.
    found = with_held(found, held_series(out / f"{p['id']}-series-feeds.yaml"))

    floor = MIN_RESOLVED if not a.candidates else 1
    if len(found) < floor:
        sys.exit(f"HEALTH: resolved {len(found)} series ids (< {floor}). The listing markup "
                 "or the thumbnail URL shape may have changed. Refusing to write.")

    works, failed, misattributed = [], [], 0
    for name, sid in list(found.items())[: a.limit]:
        try:
            xml = fetch(f"https://{p['host']}/atom/series/{sid}", cache)
        except (urllib.error.HTTPError, urllib.error.URLError, OSError) as e:
            failed.append((name, type(e).__name__))
            continue
        # The series id is read from a thumbnail URL near the name on the listing page, which is
        # positional and therefore fallible: 夕子先輩は育てられない was paired with the id of
        # 亜澄ちゃんと胡蝶ちゃん, its neighbour, and took on that work's six chapters. The feed says
        # which series it actually is, so the pairing is checked rather than trusted, and the
        # feed's own name wins.
        stated = feed_series_name(xml)
        if stated and norm(stated) != norm(name):
            misattributed += 1
            name = stated
        eps = episodes(xml)
        # A SERIES OF ONE EPISODE MAY BE A PRIZE ENTRY THE TITLE DOES NOT ADMIT, and the page says
        # so where the feed cannot: the Atom entry repeats the title and nothing else. One request
        # per such series, cached for CITATION_AGE days.
        if len(eps) == 1 and eps[0].get("url"):
            try:
                eps[0].update(page_facts(fetch(eps[0]["url"], cache, max_age_days=CITATION_AGE)))
            except (urllib.error.HTTPError, urllib.error.URLError, OSError):
                pass
        # The series feed has a free-only variant, advertised on the platform's own pages as
        # 「Atom (無料話のみ)」. The difference between the two IS the access data, stated by the
        # publisher rather than inferred from a badge — and far better than giga:freeTermStartDate,
        # which appears only while a chapter sits inside a limited free window and says nothing
        # about the rest. One extra request per series.
        try:
            free_xml = fetch(f"https://{p['host']}/atom/series/{sid}?free_only=1", cache)
            free_ids = {e["url"] for e in episodes(free_xml) if e.get("url")}
        except (urllib.error.HTTPError, urllib.error.URLError, OSError):
            free_ids = None
        # free_only=1 means UNCONDITIONALLY free. A chapter outside it may still be readable at no
        # cost with a 作品チケット — コミックDAYS shows 「作品チケットで読む（無料）」 on exactly such
        # chapters — and this project counts rate-limited free as free (free-timed), because it is
        # free to a reader willing to wait. Marking those purchase would understate the free view.
        #
        # Ticket eligibility is NOT a property of the work. This used to probe one paid chapter and
        # apply the answer to all of them, on the stated assumption that 「この作品は作品チケット対象
        # です」 describes the series. It does not: on 雨夜の月 the newest paid chapter 第５０−２話 is
        # coin-only while 第３０−２話 and 第１３−１話 are both ticket-readable. Eligibility OPENS WITH
        # AGE, so a work has a boundary, and one probe on one side of it mislabels everything on the
        # other — here, ninety chapters called free-timed when the newest is simply paywalled.
        #
        # The feed is newest-first and eligibility is monotonic in age, so the boundary is found by
        # bisection: about seven probes for ninety chapters instead of one wrong answer or ninety
        # right ones. The two ends are probed first, which also catches a work that is uniformly one
        # or the other without any search at all.
        # A PROBE THAT DID NOT ANSWER IS NOT A NO. `_page` turned a fetch error into "", so a
        # failed probe read as "not ticket-readable" and "no scheduled date", and the bisection
        # filed free-timed chapters as purchase with no note. A failed probe is recorded, and the
        # paid chapters of that work are left with no access stated (§5): absence, not a guess.
        unanswered = []

        def _page(url):
            try:
                return fetch(url, cache)
            except (urllib.error.HTTPError, urllib.error.URLError, OSError):
                unanswered.append(url)
                return None

        def _ticketed(url):
            page = _page(url)
            return None if page is None else bool(TICKET_RE.search(page))

        def _free_on(url):
            """The date the platform says this chapter stops costing anything, if it says one."""
            m = FREE_ON_RE.search(_page(url) or "")
            if not m:
                return None
            mth, day = int(m.group(1)), int(m.group(2))
            yr = datetime.date.today().year
            d = datetime.date(yr, mth, day)
            # A month earlier than today means next year, not eight months ago.
            if d < datetime.date.today() - datetime.timedelta(days=180):
                d = datetime.date(yr + 1, mth, day)
            return d.isoformat()

        assign_access(eps, free_ids, _ticketed, _free_on, unanswered)
        if unanswered:
            failed.append((name, f"{len(unanswered)} access probe(s) unanswered"))
        if eps:
            works.append({"work_title": name, "series_id": sid, "episodes": eps})

    if not works:
        sys.exit("HEALTH: no series returned episodes. Refusing to write.")

    resolved_now = len(works)
    # Everything this run did not resolve, written back unchanged. See carry_over.
    works += carry_over(out / f"{p['id']}-series-feeds.yaml", [w["series_id"] for w in works])

    L = [f"# {p['name']} — per-series Atom feeds, one per work.",
         "#",
         "# The platform-wide /atom holds about twenty entries across everything it publishes,",
         "# which on a platform with 165 yuri series is a window of days. Per-series feeds are not",
         "# a rolling window — 大室家's returns all 136 of its episodes — so a work updating monthly",
         "# is caught rather than missed.",
         "#",
         "# Dates are the feed's own <updated>: platform-attested, not inferred.",
         "source: gigaviewer", f"platform: {p['id']}", f"platform_name: {js(p['name'])}",
         f"publisher: {js(p.get('publisher', ''))}", f"retrieved: {a.retrieved}",
         "record_type: web_work_chapters", "identification_mode: platform-genre",
         f"series_resolved: {resolved_now}", f"series_held: {len(works)}", "works:"]
    for w in works:
        L.append(f"  - work_title: {js(w['work_title'])}")
        L.append(f"    series_id: {js(w['series_id'])}")
        L.append(f"    url: {js('https://' + p['host'] + '/atom/series/' + w['series_id'])}")
        L.append(f"    chapter_count: {len(w['episodes'])}")
        L.append("    chapters:")
        for e in w["episodes"]:
            L.append(f"      - title: {js(e['title'])}")
            L.append(f"        updated: {e['updated']}")
            if e.get("citation"):
                L.append(f"        citation: {js(e['citation'])}")
            if e.get("ongoing"):
                L.append("        ongoing: true")
            if e.get("content_id"):
                L.append(f"        content_id: {js(e['content_id'])}")
            if e.get("author"):
                L.append(f"        author: {js(e['author'])}")
            if e.get("url"):
                L.append(f"        url: {js(e['url'])}")
            if e.get("free_from"):
                L.append(f"        free_from: {e['free_from']}")
            if e.get("access_modes"):
                L.append(f"        access_modes: {js(e['access_modes'])}")
    L.append("")
    (out / f"{p['id']}-series-feeds.yaml").write_text("\n".join(L))

    eps = sum(len(w["episodes"]) for w in works)
    if misattributed:
        print(f"MISATTRIBUTED       : {misattributed} — the listing paired a name with another "
              f"work's series id; corrected from each feed's own title")
    print(f"series ids resolved : {len(found)}")
    print(f"series with episodes: {len(works)}")
    print(f"episodes            : {eps}")
    if failed:
        print(f"failed              : {len(failed)}  {Counter(r for _, r in failed).most_common(3)}")
    print(f"written             : {out}/{p['id']}-series-feeds.yaml")


if __name__ == "__main__":
    main()
