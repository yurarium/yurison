#!/usr/bin/env python3
"""Chapter lists from client-rendered platforms (REQUIREMENTS §5, §6).

Twenty-five hosts hold their chapter list in JavaScript and serve HTML that contains none of it.
No amount of fetching reaches them, and that had been recorded as a standing decision to make —
"add a browser to the pipeline" — weighed against pixivコミック alone and declined.

It is cheaper than that assessment assumed. Chromium renders a page to DOM from the command line
with `--headless --dump-dom`; there is no Python dependency to add, no driver, no service. マガポケ
returns 33 KB of shell to a fetch and 757 KB of rendered DOM with twenty dated episodes.

This is not the thing refused for pixivコミック's API. That refusal was about claiming to be a
browser in order to pass an access control. Here we ARE a browser, running the page as written and
reading what it chose to display, and still saying who we are in the user agent.

Cost is real and is why this is a separate adapter rather than a fallback inside another: several
seconds and a browser process per page, against milliseconds for a fetch. Renders are cached, and
a platform reachable any other way must not be listed here.

Dates carry `date_basis: rendered` — read from a page the platform drew, which is weaker than a
feed it published and stronger than a pattern matched in markup.

Usage:  releases.py --targets data/coverage/render-targets.yaml --out data/source/webpages \
                    --cache $YURI_CACHE/render-cache --retrieved 2026-08-01
"""
import argparse, datetime, html as _html, json, pathlib, re, subprocess, sys, time, zlib
from collections import Counter

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import checkstate  # noqa: E402
import functools  # noqa: E402
#: Every observation this route writes names it (checkstate.record).
_record = functools.partial(checkstate.record, route="render")
from facts import platform  # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import schedule_text  # noqa: E402
import due  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "recon"))
from extract import (CHAPTERISH, norm_date, try_jsonld, try_markup,  # noqa: E402
                     try_next, try_pairs)

CHECKS = {}
CHROME = None
for c in ("/snap/bin/chromium", "/usr/bin/chromium", "/usr/bin/chromium-browser",
          "/usr/bin/google-chrome"):
    if pathlib.Path(c).exists():
        CHROME = c
        break

UA = "Mozilla/5.0 (compatible; yurarium/0.1; +https://yurarium.github.io/)"
BUDGET_MS = 20000   # pixiv builds its episode list late; 8000 lost ~28 works to timing
PAUSE = 1.0
MIN_EPISODES = 2


#: THE AGE A PAGE NOTHING MAKES DUE MAY REACH is now `due.py`'s floor, and this is the default for a
#: caller that names none. WHAT FOLLOWS IS THE ROTATION IT REPLACED, kept for the reasoning: its
#: claim that a missed chapter is "picked up by the feed adapters" did not hold for pixivコミック or
#: マンガワン, which have no feed we read, and 30 of their chapters reached Updates a week late.
#:
#: HOW LONG A RENDERED PAGE IS WORTH REUSING, weighed against how often this actually runs. At two
#: days, a run three days after the last one re-rendered every page: the cache had been saved, was
#: restored, and every entry in it was stale by a day. That is 24 minutes of browser time thrown
#: away for a chapter list that changes weekly at most. A chapter this misses is picked up by the
#: feed adapters, which are never served stale; what a render supplies is the per-chapter ACCESS
#: state, and a week-old answer to that is worth more than no answer.
RENDER_AGE_DAYS = 7

#: HOW FAR EACH PAGE'S AGE LIMIT IS PULLED IN, so that pages rendered together do not expire
#: together. On 2026-10-20 every page was rendered in one run, 2944 s of a 50-minute step; seven
#: days later every page expired at once and the step timed out with the work half done. Each url
#: now keeps between RENDER_AGE_DAYS - STAGGER_DAYS and RENDER_AGE_DAYS, fixed by its own text, so
#: a batch rendered on one day comes due across four.
STAGGER_DAYS = 3

#: THE WALL-CLOCK SHARE OF STAGE C THIS ROUTE MAY TAKE. Past it, no page is rendered: a page with
#: a cached copy, however old, is read from that, and one without is left for the next run. A week-
#: old chapter list is a smaller loss than a step killed before the routes after it have run.
RENDER_BUDGET_S = 30 * 60


class OverBudget(Exception):
    """The run's render time is spent and this page has no cached copy to fall back on."""


def max_age(url, days=RENDER_AGE_DAYS, stagger=STAGGER_DAYS):
    """This url's age limit in days: `days`, less a part of `stagger` fixed by the url's text."""
    return days - zlib.crc32(url.encode()) % (stagger + 1)


def cache_file(url, cache):
    """Where a render of `url` is kept. `artwork/covers.py` reads the same name, and its test
    reads the `key =` line below to hold the two together."""
    key = re.sub(r"[^A-Za-z0-9]", "_", url)[-120:]
    return cache / f"{key}.html"


def render(url, cache, max_age_days=None, deadline=None):
    """The page's DOM, from a copy younger than `max_age_days` or from a fresh render.

    `max_age_days` is used as given; with none, the staggered default `max_age(url)` applies.
    """
    f = cache_file(url, cache)
    limit = max_age(url) if max_age_days is None else max_age_days
    if f.exists() and (time.time() - f.stat().st_mtime) / 86400 < limit:
        return f.read_text()
    if deadline is not None and time.time() >= deadline:
        if f.exists():
            return f.read_text()
        raise OverBudget(url)
    if not CHROME:
        sys.exit("no chromium found; this adapter needs a browser binary on the system")
    out = subprocess.run(
        [CHROME, "--headless", "--disable-gpu", "--no-sandbox",
         f"--virtual-time-budget={BUDGET_MS}", f"--user-agent={UA}", "--dump-dom", url],
        capture_output=True, text=True, timeout=120)
    time.sleep(PAUSE)
    html = out.stdout or ""
    if len(html) < 2000:
        return ""
    f.write_text(html)
    return html


# Platforms whose rendered chapter list has a stable structure worth reading directly. The generic
# strategies find a date and a label and nothing else; these carry access per chapter, which is the
# field the free view depends on and which no heuristic can recover.
ACCESS_BADGE = {"free": ["free"], "ticket-free": ["free-timed"], "point": ["purchase"]}

STRUCTURED = {
    # マガポケ: <li class="c-episode-items__item"> … __date, __ttl, and an icon that is either
    # __ico--free or __ico--point with a price on it.
    "magapoke": {
        "item": r'<li class="c-episode-items__item">',
        "date": r'__date">([^<]*)<',
        "title": r'__ttl">([^<]*)<',
        "access": r'__ico--([\w-]+)">([^<]*)<',
    },
    # マンガワン names nothing semantically — the classes are utility soup — but the item container
    # is stable and the badges are plain text: 無料 for free, 先読 for a chapter released early to
    # paying readers (which is why some carry a future date).
    "mangaone": {
        "item": r'<div class="cursor-pointer block border-b-1',
        "date": r'<p class="text-xs text-gray-700[^"]*">(\d{4}/\d{1,2}/\d{1,2})</p>',
        "title": r'<p class="line-clamp-1[^"]*">([^<]*)</p>',
        "free_marker": r'>無料<',
        "advance_marker": r'先読|先行',
    },
}


def enough(eps, structured):
    """Whether a render's rows are a work's chapters: two from a generic extractor, one from the
    platform's own list read by its own markup, which is all a one-shot has."""
    return len(eps) >= (1 if structured else MIN_EPISODES)


def episodes_structured(html, spec):
    out = []
    for b in re.split(spec["item"], html)[1:]:
        d = re.search(spec["date"], b)
        ti = re.search(spec["title"], b)
        if not (d and ti):
            continue
        date = norm_date(d.group(1))
        title = re.sub(r"\s+", " ", _html.unescape(ti.group(1))).strip()
        if not date or not title:
            continue
        row = {"title": title, "updated": date}
        if spec.get("free_marker"):
            # Presence-based rather than a captured value: the badge either appears or it does not.
            row["access_modes"] = ["free"] if re.search(spec["free_marker"], b) else ["purchase"]
            if spec.get("advance_marker") and re.search(spec["advance_marker"], b):
                row["access_note"] = "released early to paying readers (先読)"
        ico = re.search(spec["access"], b) if spec.get("access") else None
        if ico:
            kind = ico.group(1)
            # Three badges, not two. マガポケ marks a chapter --free, --point with a price, or
            # --ticket-free, which is 作品チケット: readable now, without paying, by spending a ticket
            # the platform hands out. That is free-timed and it is most of the middle of every long
            # series here — 念願の悪役令嬢's 第95話 through 第97話, アイドラトリィ's #42 through #44.
            #
            # It was invisible twice over. The capture was (\w+), and '-' is not a word character,
            # so --ticket-free captured as "ticket"; and anything that was not exactly "free" was
            # called purchase. So the one state that means "you can read this right now" was being
            # recorded as the one that means you cannot.
            row["access_modes"] = ACCESS_BADGE.get(kind, ["purchase"])
            if kind == "point" and ico.group(2).strip():
                row["price"] = ico.group(2).strip()
        out.append(row)
    return out


PX_ANCHOR = re.compile(r'<a href="/viewer/stories/(\d+)">(.*?)</a>', re.S)
# pixiv puts the author in a plain <div> immediately after the work's <h1> — no class, no link.
# author_near_title() cannot see it, which is why 腹割るウチらの秘密ごと! came back without one.
PX_AUTHOR = re.compile(r"<h1[^>]*>[^<]*</h1>\s*<div[^>]*>([^<]{1,30})</div>")
PX_DATE = re.compile(r"更新日[:：]\s*(\d{4})年(\d{1,2})月(\d{1,2})日")
#: The badge pixiv sets beside a recent episode, which says how long ago it went up: 本日UP,
#: 昨日UP, 5日前UP, 3時間前UP. It is a fact about today and not the episode's name, so a title
#: holding it changed every day: 16-① 本日UP became 16-① 1日前UP, and each was a new phrase.
PX_AGE = re.compile(r"^(?:本日|昨日|[0-9０-９]+\s*(?:日|時間|分)前)\s*UP$", re.I)


def episodes_pixiv(html):
    """pixivコミック's episode list, which the generic strategies cannot see.

    Each episode is an <a href="/viewer/stories/<id>"> holding three text nodes: a label, a
    subtitle, and 更新日: 2026年5月8日. The label is usually a bare number — pixiv numbers 1, 2, 3 —
    which is why CHAPTERISH never matched it and why this platform came back with a fraction of its
    chapters. On anthologies the label is the artist instead (漫画：樫風), so it is taken as written
    rather than parsed.

    Access: the rendered list holds exactly the episodes a signed-out reader can open. Checked
    against the four works whose per-episode access was independently known — 3 free of 18, 7 of 7,
    1 of 42, 5 of 10 — and the anchor count matched the free count every time. So membership of
    this list IS the access statement, the same way GigaViewer's ?free_only=1 feed is. It is a
    statement about what is free, and says nothing about the rest, which is why the paid episodes
    are absent here rather than recorded as purchase.
    """
    out, seen = [], set()
    for sid, block in PX_ANCHOR.findall(html):
        d = PX_DATE.search(block)
        if not d:
            continue                       # 最初から読む and other furniture: no date, not an episode
        parts = [x.strip() for x in
                 _html.unescape(re.sub(r"<[^>]+>", "\n", block)).split("\n") if x.strip()]
        # Strip the date fragment rather than dropping the whole node: on some works the subtitle
        # and 更新日 share a text node, and dropping it took the subtitle with it — leaving
        # 怪獣ロマンティクス's chapter as "…別れは出会いのシグナル 更新日:".
        parts = [re.sub(r"\s*更新日.*$", "", x).strip() for x in parts]
        parts = [x for x in parts if x and not PX_AGE.match(x)]
        if not parts or sid in seen:
            continue
        seen.add(sid)
        out.append({"title": " ".join(parts[:2]),
                    "updated": f"{int(d.group(1)):04d}-{int(d.group(2)):02d}-{int(d.group(3)):02d}",
                    "access_modes": ["free"]})
    return out


def episodes(html):
    """The rendered DOM is still just markup, so the proven strategies apply unchanged."""
    got = try_jsonld(html) or try_next(html)
    if len(got) < MIN_EPISODES:
        got, _ = try_markup(html)
    if len(got) < MIN_EPISODES:
        # Nested chapter lists, where title and date are not in a common repeated container.
        got = try_pairs(html)
    out, seen = [], set()
    for g in got:
        title = re.sub(r"\s+", " ", g.get("title") or "").strip()
        date = g.get("date")
        if not date or not CHAPTERISH.search(title):
            continue
        # A rendered DOM carries interface text the markup never had — "移動", view counters,
        # like counts — and it lands either side of the chapter label: "移動 【第1話】甘すぎる恋",
        # "16 【最終回(2)】聖夜の天使たち 55 55". Start at a bracket if the label opens with one,
        # otherwise at the chapter marker itself, and cut at the first trailing run of digits.
        m = CHAPTERISH.search(title)
        start = m.start()
        br = title.rfind("【", 0, m.start())
        if br >= 0 and m.start() - br < 12:
            start = br
        label = title[start: m.end() + 40]
        label = re.split(r"\s\d{4}[-/.年]\d{1,2}|\s+\d{2,}(?:\s|$)", label)[0]
        label = label.strip(" 　·・|/-")
        if (label, date) in seen:
            continue
        seen.add((label, date))
        out.append({"title": label, "updated": date})
    return out


# Interface words that can follow a title and are not an author.
#
# TWO MORE ON 2026-09-14, both of them a control that sits where a byline sits on a page that has
# none. 怨霊日和 went quiet on マガポケ in March, its page stopped printing a byline, and this took
# the heading of the recommendations block underneath: 怨霊日和 had shipped as あなたへのオススメ！,
# "recommended for you", against the イマイ悠 the site was already serving. pixivコミック's
# フォローする is the same shape and reaches five works, and the page writes it behind a non-breaking
# space, so the text is unescaped before it is tested or the entity hides it from a prefix match.
_NOT_AUTHOR = re.compile(r"^(UP|NEW|更新|無料|お気に入り|シェア|クリップ|[0-9]|次回|最新話|全話|第|話数"
                         r"|続きを読む|あなたへの|オススメ|おすすめ|フォロー)")


def author_near_title(html, title):
    """The author sits directly under the work title, as text rather than in an attribute.

    マガポケ renders it that way — 「オカルトタイムズ」 then 「いどんち」 on the next line — and every
    pattern that looked for an author-ish class or JSON key found nothing, because there is none.
    Positional, so it is validated: a short line that is not interface furniture, else nothing.
    """
    if not title:
        return None
    body = html[html.find("<body"):]
    body = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body, flags=re.S)
    lines = [l.strip() for l in re.sub(r"<[^>]+>", "\n", body).split("\n") if l.strip()]
    for i, line in enumerate(lines):
        if title in line and len(line) <= len(title) + 4:
            for nxt in lines[i + 1: i + 3]:
                # UNESCAPED AND STRIPPED FIRST. pixivコミック writes `&nbsp;フォローする`, so the
                # entity sat in front of the word and a prefix match never saw it.
                nxt = _html.unescape(nxt).replace("\xa0", " ").strip()
                if 1 <= len(nxt) <= 24 and not _NOT_AUTHOR.match(nxt):
                    return nxt
            return None
    return None


def text_of(html):
    """The DOM as a reader sees it. The schedule is prose on the page, not markup."""
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", html or "", flags=re.S | re.I)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", t)))


def _compact(t):
    import unicodedata
    t = unicodedata.normalize("NFKC", t or "")
    return "".join(ch for ch in t if ch.isalnum())


def names_work(html, title):
    """Whether a rendered page is about the work we asked for, by finding its title on it.

    A REFUSAL RENDERS TOO. Chromium draws CloudFront's 403 page as readily as a work page, and a page
    with no dates on it was recorded as "the platform draws no dates on this page": a finding about
    the platform, made from a page the platform never sent. COMICリュウ was recorded that way four
    times after it closed to us. A page that does not name the work is not a reading of it.

    The opening of the title is enough, because a platform may print a subtitle differently.
    """
    want = _compact(title)
    if not want:
        return False
    return want[:8] in _compact(text_of(html))


#: WHAT A REFUSAL SAYS. CloudFront's 403 page, comici's 「現在、一部の通信環境からのアクセスを制限して
#: おります」 and LINEマンガ's 「本サービスは日本国内でのみご利用いただけます」.
REFUSED = ("The request could not be satisfied", "403 ERROR", "403 Forbidden", "Access Denied",
           "アクセスを制限", "国内でのみ")

#: WHAT A PLATFORM'S OWN PAGE SAYS WHEN THE ADDRESS LEADS NOWHERE. pixivコミック and マンガワン both
#: draw 「お探しのページは見つかりませんでした」, and マンガワン adds that the listing period may have
#: ended.
NOT_THERE = ("見つかりませんでした", "ページが見つかりません", "掲載期間が終了", "404 Not Found",
             "Page Not Found")


def _place(url):
    """`(host without www., path without its trailing slash)`, for comparing two addresses."""
    m = re.match(r"https?://([^/?#]+)([^?#]*)", url or "")
    if not m:
        return None
    return m.group(1).lower().removeprefix("www."), m.group(2).rstrip("/")


def says_it_is(html):
    """The address the page gives for itself: its canonical link, or failing that its og:url."""
    for pat in (r'<link[^>]*rel="canonical"[^>]*href="([^"]+)"',
                r'<link[^>]*href="([^"]+)"[^>]*rel="canonical"',
                r'<meta[^>]*property="og:url"[^>]*content="([^"]+)"'):
        m = re.search(pat, html or "")
        if m:
            return _html.unescape(m.group(1))
    return None


def above(asked, said):
    """Whether `said` is a page above `asked` on the same site: its front page or a listing."""
    a, s = _place(asked), _place(said)
    if not a or not s or a[0] != s[0] or a[1] == s[1]:
        return False
    return a[1].startswith(s[1] + "/")


def why_not_named(html, url):
    """`(result, note)` for a rendered page that does not name the work we asked for.

    NOT EVERY SUCH PAGE IS A REFUSAL. When `names_work` came in on 2026-11-03 everything it caught
    was recorded `blocked`, "not shown to us", and of the sixteen it caught that week five were.
    Seven pixivコミック works and a マンガワン one rendered the platform's own page saying the address
    leads nowhere, and both マンガボックス readers had been sent on to the reader's listing, which
    names itself as that page. A work the platform took down is a fact about the platform; a
    refusal is a fact about us. Of the five refusals, ドリコミ+ reads through Tokyo, and the four
    COMICリュウ series pages now go on to the COMICリュウライブ front page.

    A PAGE SAYING NOTHING OF WHY stays `blocked`, the reading `names_work` was written for.
    """
    text = text_of(html)
    if any(m in text for m in REFUSED):
        return "blocked", "rendered; the platform refused the page"
    if any(m in text for m in NOT_THERE):
        return "missing", "rendered; the platform's page says this address leads nowhere"
    said = says_it_is(html)
    if above(url, said):
        return "missing", f"rendered; the address now opens {said}, not the work's page"
    return "blocked", "rendered; the page does not name this work, so it was not shown to us"


def not_named(checks, plat_name, target, html, cache):
    """Record a rendered page that does not name the work, and say which kind it was.

    A REFUSAL IS ASKED AGAIN. ドリコミ+ refused us from outside Japan, the refusal was cached, and on
    2026-11-05 the first run through Tokyo read that copy instead of the page the route now
    reaches. A refusal can lift, so the next run asks again. A page saying the work is gone is
    kept for its week like any other render.
    """
    result, note = why_not_named(html, target["url"])
    _record(checks, plat_name, target.get("title") or "", result, note=note)
    if result == "blocked":
        cache_file(target["url"], cache).unlink(missing_ok=True)
        return "refused"
    return "not there"


def carry_over(path, rows):
    """Fold this run's rows into whatever the file already holds, keyed on URL.

    WHY THIS EXISTS. --limit-per-host bounds what one run costs, and the writer replaced the whole
    file with just that window. pixivコミック has 131 targets and a limit of 40, so a run kept the
    40 it happened to reach and silently dropped the other 91: the file went from 103 works and 446
    chapters to 35 and 155, and 13 claims that had been attested became untraced again. The limit
    is right; overwriting is what was wrong.

    A work read this time replaces its earlier entry, because a fresh reading of the same page is
    better evidence than an old one. A work not reached this time is kept as it was, because not
    looking at a page is not the same as finding nothing on it.
    """
    keep = []
    if path.exists():
        old = yaml.safe_load(path.read_text()) or {}
        fresh = {w["url"] for w in rows if w.get("url")}
        # EACH KEPT WORK SAYS WHEN IT WAS READ, so a carried row cannot pass for a fresh one.
        keep = [dict(w, read=str(w.get("read") or old.get("retrieved") or ""))
                for w in (old.get("works") or []) if w.get("url") not in fresh]
    return keep

def js(v):
    return json.dumps(v, ensure_ascii=False)


def rendered_platforms(spec):
    """The target list's platforms this route renders: every one not marked `own_adapter`.

    A PLATFORM WITH ITS OWN ADAPTER IS NOT RENDERED AS WELL. ガンガンONLINE's section is here
    because `adapters/ganganonline/releases.py` selects its works out of this file, and this route
    went on rendering the same section beside it. Its visible chapter strip reads the page's
    "start from chapter 1" link into the 作品インフォメーション block, so `rendered-ganganonline.yaml`
    held a 第1話-1 for four works, dated each day it was read, and on 2026-10-14 スライム倒して300年
    reached the feed with a new first chapter it does not have. The adapter reads the page's own
    embedded state and has none of that.
    """
    return [p for p in (spec or {}).get("platforms") or [] if not p.get("own_adapter")]


def works_to_render(plat, not_works, limit):
    """The platform's targets, less any the register records as not a work, up to `limit`.

    THE REGISTER HAS ALREADY DECIDED. ゆりひめ@ピクシブ is pixivコミック's channel for コミック百合姫,
    listed under `not_works` with its address, and it stayed a target here because the target list
    was written by hand before that entry and `targets.py` only adds. Its page is titled pixiv百合姫
    and lists eighty-five works, so it named no work and was recorded as a refusal.
    """
    return [w for w in plat.get("works") or [] if w.get("url") not in not_works][:limit]


def render_order(want, limits):
    """The works due today first, then the rest, each group in the order it came.

    THE DUE ONES SPEND THE BUDGET FIRST. Rendering stops when `RENDER_BUDGET_S` is spent, and a
    page left over is read from its old copy, so the pages a chapter is expected on must not be
    the ones left over.
    """
    return sorted(want, key=lambda t: limits[t["url"]][0] != due.DUE_AGE)


def limit_for(url, plan):
    """The copy age `render` is given: a due page's own, or its floor staggered by its address."""
    days, _why = plan
    return days if days == due.DUE_AGE else max_age(url, days)


def prior_capture(path):
    """The works the platform's last capture held, or none where there is no capture yet."""
    p = pathlib.Path(path)
    return ((yaml.safe_load(p.read_text()) or {}).get("works") or []) if p.exists() else []


def stated_schedules(works):
    """`{url: stated_schedule}` for the captured works whose pages stated one."""
    return {w["url"]: w["stated_schedule"] for w in works
            if w.get("url") and w.get("stated_schedule")}


def work_lines(w):
    """One work as the capture writes it, whether this run rendered it or carried it."""
    L = [f"  - work_title: {js(w.get('work_title', ''))}"]
    if w.get("author"):
        L.append(f"    author: {js(w['author'])}")
    L.append(f"    url: {js(w.get('url', ''))}")
    if w.get("read"):
        L.append(f"    read: {js(w['read'])}")
    if w.get("stated_schedule"):
        L.append("    stated_schedule:")
        for k2, v2 in sorted(w["stated_schedule"].items()):
            L.append(f"      {k2}: {js(v2)}")
    L.append(f"    chapter_count: {len(w['episodes'])}")
    L.append("    chapters:")
    for e in w["episodes"]:
        L.append(f"      - title: {js(e.get('title', ''))}")
        L.append(f"        updated: {e.get('updated')}")
        if e.get("access_modes"):
            L.append(f"        access_modes: {js(e['access_modes'])}")
        if e.get("price"):
            L.append(f"        access_note: {js('point price ' + e['price'])}")
        elif e.get("access_note"):
            L.append(f"        access_note: {js(e['access_note'])}")
        L.append(f"        date_basis: {e.get('date_basis', 'rendered')}")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--retrieved", required=True)
    ap.add_argument("--limit-per-host", type=int, default=40)
    a = ap.parse_args()

    # Loaded once for the whole run; a per-work save would rewrite the file 188 times.
    global CHECKS
    CHECKS = checkstate.load()
    cache = pathlib.Path(a.cache).expanduser()
    cache.mkdir(parents=True, exist_ok=True)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    spec = yaml.safe_load(open(a.targets)) or {}
    not_works = platform.not_works()
    deadline = time.time() + RENDER_BUDGET_S
    history = due.load_history()
    today = datetime.date.fromisoformat(str(a.retrieved)[:10])
    for plat in rendered_platforms(spec):
        rows, failed = [], Counter()
        # WHAT THE LAST CAPTURE KNEW, before this run replaces it: the dates it held, which are the
        # history for a page carried over unread, and what each page said about its own schedule.
        prior = prior_capture(out / f"rendered-{plat['id']}.yaml")
        stated = stated_schedules(prior)
        for w in prior:
            due.remember(history, w.get("url"), [c.get("updated") for c in w.get("chapters") or []])
        want = works_to_render(plat, not_works, None)
        plans = {t["url"]: due.age_limit(history.get(t["url"]), stated.get(t["url"]), today)
                 for t in want}
        want = render_order(want, plans)[:a.limit_per_host]
        n_due = sum(1 for t in want if plans[t["url"]][0] == due.DUE_AGE)
        # SAYING WHAT IT IS DOING, because this stage was silent for 24 minutes. A browser render is
        # ten seconds and this walks a hundred of them, so a run that has hung and a run that is
        # working looked exactly alike from outside: one line per platform, before the work starts.
        print(f"{plat.get('name') or plat.get('platform') or '?':22} {len(want)} work(s), "
              f"{n_due} due today and rendered fresh; the rest reuse a copy younger than "
              f"their floor", flush=True)
        for t in want:
            if plans[t["url"]][0] == due.DUE_AGE:
                print(f"    due  {str(t.get('title') or t['url'])[:30]:32} {plans[t['url']][1]}",
                      flush=True)
            try:
                html = render(t["url"], cache, max_age_days=limit_for(t["url"], plans[t["url"]]),
                              deadline=deadline)
            except subprocess.TimeoutExpired:
                failed["timeout"] += 1
                continue
            except OverBudget:
                failed["left for the next run"] += 1
                continue
            if not html:
                failed['empty render'] += 1
                # Chromium ran the page and it produced nothing. Recorded as a look, because it is one:
                # a claim on this work is not waiting for somebody to go and check. AS A FAULT, NOT A
                # REFUSAL: a crash or a timeout gives the same nothing (R44), and a refusal is read
                # as `refused` on the status page from its first night.
                _record(CHECKS, plat['name'], t.get('title') or '', 'error',
                                  note='rendered; the page yielded no DOM to read')
                continue
            spec = STRUCTURED.get(plat["id"])
            structured = False
            if plat["id"] == "pixivcomic":
                # No generic fallback here. A pixiv work with one chapter is an ordinary new
                # serialisation, and falling through to the generic extractor on that basis is what
                # gave 怪獣ロマンティクス a chapter called "300話以上✨】無料でたっぷり読める人気作品を…"
                # — a promotional banner, scraped because the real parser had "too few" rows.
                eps = episodes_pixiv(html)
            else:
                eps = episodes_structured(html, spec) if spec else []
                # ONE ROW IS ENOUGH FROM THE PLATFORM'S OWN LIST. The floor below is there for the
                # generic extractors, which find a date beside a label anywhere on a page. A
                # structured parse reads the platform's episode list by its own markup, and a
                # one-shot lists one episode: アマデウス, 太刀んぼ キルコ and ソシャゲのお姉ちゃん
                # each parsed as free, under the date マンガワン states, and were thrown away for
                # being one, so the remaining pass held them with no access and the day it read them.
                structured = len(eps) >= 1
                if not structured:
                    eps = episodes(html)
            if enough(eps, structured):
                due.remember(history, t["url"], [e.get("updated") for e in eps])
                row = {"work_title": t.get("title"), "url": t["url"], "episodes": eps}
                au = None
                if plat["id"] == "pixivcomic":
                    m_au = PX_AUTHOR.search(html)
                    au = m_au.group(1).strip() if m_au else None
                au = au or author_near_title(html, t.get("title"))
                if au:
                    row["author"] = au
                # WHAT THE PAGE SAYS ABOUT ITSELF. Read from the same DOM as the episodes, because
                # it is the answer to the question the episode dates only hint at: this platform
                # shows a rolling window of free chapters, so a run that looks stopped may simply
                # be one whose free window has moved on. See render/schedule_text.py.
                sched = schedule_text.read(text_of(html), a.retrieved)
                if sched:
                    row["stated_schedule"] = sched
                rows.append(row)
                # A SUCCESSFUL READ IS THE THING WORTH RECORDING, and only failures were. The
                # ledger holds `last_checked`, the scheduler of the day sorted by how long ago that
                # was, and a work with no row at all returned None, which sorted FIRST. So every
                # work we read cleanly looked maximally stale and every work that failed looked
                # freshly seen. アイ・ヘイ・チュー published on 2026-08-07, was read without trouble,
                # and was still listed overdue on the 8th because success left no trace.
                _record(CHECKS, plat['name'], t.get('title') or '', 'ok',
                                  note=f'rendered; {len(eps)} episode(s) read')
            elif not names_work(html, t.get("title")):
                failed[not_named(CHECKS, plat['name'], t, html, cache)] += 1
            else:
                failed['no dated chapters'] += 1
                # A FINDING, not a failure. The page rendered and the platform drew no dates on it,
                # so a reader on the site cannot see when a chapter appeared either. Recorded, or a
                # claim against this work reads as one nobody has looked at.
                _record(CHECKS, plat['name'], t.get('title') or '', 'empty',
                                  note='rendered; the platform draws no dates on this page')

        if not rows:
            print(f"{plat['name'][:20]:22} nothing parsed  {dict(failed)}")
            continue
        L = [f"# {plat['name']} — chapters read from a RENDERED page.",
             "#",
             "# This platform serves a shell and builds its chapter list in JavaScript, so a fetch",
             "# returns nothing to parse. The page is rendered with headless chromium and the DOM",
             "# it produced is read — the platform's own page, as it chose to draw it.",
             "#",
             "# date_basis: rendered — weaker than a feed the platform published, stronger than a",
             "# pattern matched in static markup. No genre label is established here (§4).",
             "source: webpages", f"platform: {plat['id']}", f"platform_name: {js(plat['name'])}",
             f"publisher: {js(plat.get('publisher', ''))}", f"retrieved: {a.retrieved}",
             "record_type: web_work_chapters", "identification_mode: discovery-candidate",
             "date_basis: rendered", "date_confidence: reported", "works:"]
        # ONE ROW WRITER FOR A FRESH WORK AND A CARRIED ONE. The carried branch was a second copy
        # that left out `stated_schedule`, so one run in which a work was carried rather than
        # re-rendered erased its stated cadence, the strongest evidence `due` has for it.
        for w in rows:
            L += work_lines(w)
        # Everything this run did not reach, written back unchanged. See carry_over.
        path = out / f"rendered-{plat['id']}.yaml"
        kept = carry_over(path, [{"url": w["url"]} for w in rows])
        for w in kept:
            L += work_lines(dict(w, episodes=w.get("chapters") or []))
        L.append("")
        path.write_text("\n".join(L))
        n = sum(len(w["episodes"]) for w in rows)
        print(f"{plat['name'][:20]:22} works={len(rows):3} chapters={n:4}"
              f"{f'  (+{len(kept)} carried over)' if kept else ''}"
              f"{('  ' + str(dict(failed))) if failed else ''}")

    checkstate.save(CHECKS)
    due.save_history(history)


if __name__ == "__main__":
    main()
