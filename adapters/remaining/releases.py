#!/usr/bin/env python3
"""Reach the series nothing else reached, one at a time (REQUIREMENTS §5).

The platform adapters work by platform, which is the right shape for the bulk and leaves a residue:
a work whose URL sits in the candidate list on a host with a working adapter, and which the adapter
never fetched anyway. 散らないで菊 is on コミックゼノン, its episode page exposes the series feed,
and the GigaViewer adapter ran over that platform without ever asking for it.

Rather than keep debugging why each platform pass skipped each work, this takes the list of works
we hold nothing for and tries every route we have against each, in order of cost:

  1. GigaViewer  — the episode page links to /atom/series/<id>, which is a dated feed.
  2. comici      — the series page carries series-eplist-item markup with dates.
  3. markup      — a plain fetch, parsed by the proven strategies.
  4. render      — headless chromium, for pages that build their list in JavaScript.

A work is reported unreached only after all four fail, which is a much stronger statement than any
one adapter declining to pick it up.

A HOST WITH AN ADAPTER OF ITS OWN IS LEFT ALONE, from `adapters/dedicated.py`. Those four routes
are heuristics and the dedicated parsers read the platform's own stated fields, so running these
over comic-fuz.com, comic-walker.com or manga.nicovideo.jp put a second, worse answer beside a
good one: お姉さんは女子小学生に興味があります。 was published here with two chapters called
`第１話から読む` and `3話 無料`, the read-from-the-start button and a fragment of ニコニコ's own
`[ 3話 無料 ]` meta line, while 竹コミ's adapter held 64 chapters for it. Those works are reported
as covered elsewhere rather than as unreached, because they are.

Usage:  releases.py --works data/coverage/remaining.yaml --out data/source/webpages \
                    --cache $YURI_CACHE/remaining-cache --retrieved 2026-08-01
"""
import argparse, html as _html, json, pathlib, re, subprocess, sys, time
import urllib.error, urllib.request
from collections import Counter

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import captures  # noqa: E402
import comici  # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "recon"))
from extract import CHAPTERISH, norm_date, try_jsonld, try_markup, try_next, try_pairs  # noqa: E402
from names import credits as _credits  # noqa: E402
import dedicated  # noqa: E402
import textnorm  # noqa: E402
# The per-url age limit, so a batch rendered in one run does not expire in one run.
from render.releases import max_age  # noqa: E402
# A page read for a work must name it: the render route's test of a page, imported, not copied.
from render.releases import _place, names_work, why_not_named  # noqa: E402

UA = "Mozilla/5.0 (compatible; yurarium/0.1; +https://yurarium.github.io/)"
CHROME = next((c for c in ("/snap/bin/chromium", "/usr/bin/chromium",
                           "/usr/bin/chromium-browser", "/usr/bin/google-chrome")
               if pathlib.Path(c).exists()), None)
PAUSE = 1.0
MIN_EPISODES = 1
#: The routes that read chapters off the work's page itself, where only the page's own words say
#: which work it is. GigaViewer and ヤンジャン+ read a feed keyed by the work's id, and comici's
#: list is the series page's own markup.
PAGE_ROUTES = ("markup", "rendered")

#: A CREDIT THE PAGE LABELS AS ONE. `著者：` and `作者：` name the field they hold, which is better
#: evidence than the middle position of a `<title>` and is what a platform writes when its title
#: has no room. Stops at the first tag or line break, so an anchor around the name is fine and a
#: run-on paragraph cannot be swallowed.
#:
#: THE LABEL IS PART OF THE MATCH AND NOT PART OF THE NAME, which is why the group starts after it.
#: `著者：深水たろー` inside an anchor yields 深水たろー, and everything the capture returns still
#: goes through `credits.people_only`, so a label sitting beside something that cannot be a person
#: is refused the same way a title's middle field is.
LABELLED_CREDIT = re.compile(r"(?:著者|作者|漫画|著)\s*[：:]\s*([^<>\n\r]{1,40})")
TODAY = __import__("datetime").date.today().isoformat()

COMICI_BLOCK = re.compile(r'data-e2e="eli"')
COMICI_ROW = re.compile(
    r'data-e2e="eliTitle">([^<]+)<.*?series-eplist-item-meta-date">(\d{4})/(\d{1,2})/(\d{1,2})<',
    re.S)


def fetch(url):
    """`(html, the address the fetch ended at)`, with `("", url)` for a page that did not load."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=35) as r:
            return r.read(3_000_000).decode("utf-8", "replace"), r.geturl()
    except (urllib.error.HTTPError, urllib.error.URLError, OSError):
        return "", url
    finally:
        time.sleep(PAUSE)


def get(url):
    return fetch(url)[0]


def sent_to_a_front_page(asked, landed):
    """The note for a work's address that now opens a site's front page, else None.

    裏サンデー CLOSED AND ITS ADDRESSES WENT ON TO マンガワン. A title it still carries goes to that
    title's viewer; 宙-CHUU-, which マンガワン does not carry, goes to urasunday.com/ and on to
    manga-one.com/. The render read that front page as the work's own and took a chapter from it:
    `第91話` from another work's widget, the site's `マンガワンからの お知らせ` heading, and the
    date of its monthly ranking post, so the "chapter" was new every month. The front page names
    no address of its own, so `why_not_named` cannot tell it from a refusal; the fetch knows where
    it ended, which is what the run's report says.

    ANY HOST'S FRONT PAGE, not only the asked host's, because the move was to another site.
    """
    a, l = _place(asked), _place(landed)
    if not a or not l or not a[1] or l[1]:
        return None
    return f"the address now opens {landed}, a front page, not the work's page"


#: The same window `render/releases.py` uses, and for the same reason: a run that happens every few
#: days re-rendered everything at two days, and this is the more expensive of the two adapters.
RENDER_AGE_DAYS = 7


def render_file(url, cache):
    """Where `render` keeps its copy of `url`'s DOM."""
    return pathlib.Path(cache) / (re.sub(r"[^A-Za-z0-9]", "_", url)[-110:] + ".html")


def render(url, cache):
    f = render_file(url, cache)
    if f.exists() and (time.time() - f.stat().st_mtime) / 86400 < max_age(url, RENDER_AGE_DAYS):
        return f.read_text()
    if not CHROME:
        return ""
    try:
        out = subprocess.run(
            [CHROME, "--headless", "--disable-gpu", "--no-sandbox",
             "--virtual-time-budget=9000", f"--user-agent={UA}", "--dump-dom", url],
            capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return ""
    time.sleep(PAUSE)
    h = out.stdout or ""
    if len(h) > 2000:
        f.write_text(h)
    return h


DIAG = {}


def from_giga(html, page_url):
    """The host comes from the page we fetched, not from the link. Some installs write the feed
    link relative (/atom/series/<id>), and requiring the absolute form meant the route silently
    declined on コミックゼノン and 一迅プラス — pages whose feed link I had checked by hand."""
    m = re.search(r"/atom/series/(\d+)", html)
    if not m:
        return []
    base = re.match(r"https?://([^/]+)", page_url)
    if not base:
        return []
    base = base.group(1)
    xml = get(f"https://{base}/atom/series/{m.group(1)}")
    if xml and "<entry>" not in xml:
        # The feed exists and lists nothing. 散らないで菊 is a コミックゼノン漫画大賞 entry whose
        # series feed carries a title and no episodes. Not our failure to reach it — the platform
        # publishes no episode list for it.
        ti = re.search(r"<title>([^<]*)</title>", xml)
        DIAG[page_url] = f"platform's series feed is empty ({ti.group(1) if ti else 'no title'})"
    # The free-only variant of the same feed gives per-chapter access, and every entry carries its
    # author — both were being discarded, which is why works rescued by this adapter arrived with a
    # date and nothing else.
    try:
        free_ids = set(re.findall(r'<link href="([^"]+)"/>',
                                  get(f"https://{base}/atom/series/{m.group(1)}?free_only=1")))
    except Exception:                                              # noqa: BLE001
        free_ids = set()
    out = []
    for b in re.findall(r"<entry>(.*?)</entry>", xml, re.S):
        t = re.search(r"<title>([^<]*)</title>", b)
        u = re.search(r"<updated>([^<]*)</updated>", b)
        l = re.search(r'<link href="([^"]+)"', b)
        au = re.search(r"<author>\s*<name>([^<]*)</name>", b, re.S)
        if t and u:
            row = {"title": _html.unescape(t.group(1).strip()), "updated": u.group(1)[:10]}
            if au:
                _a = _html.unescape(au.group(1).strip())
                if _credits.is_a_person(_a):
                    row["author"] = _a
            if free_ids and l:
                row["access_modes"] = ["free"] if l.group(1) in free_ids else ["purchase"]
            out.append(row)
    return out


def from_comici(html, page_url=""):
    """Delegated to adapters/comici.py — one engine, one parser. This adapter used to hold
    the only correct reading of comici's three access states and its range navigation,
    which is precisely why the fix never reached the eight platforms read elsewhere."""
    return comici.chapters(html, page_url, get)



#: ヤンジャン+ SERVES ITS CHAPTER LIST FROM ITS OWN API. The page is a Nuxt shell: the list a reader
#: sees is fetched from `webapi.ynjn.jp`, so every route that reads markup found nothing and the
#: work fell through to the one-shot heuristic. `横槍メンゴ新作読切シリーズ` shipped as one untitled
#: 読み切り while the platform lists Vol.1 and Vol.2, both free, and the project owner read both.
YNJN_TITLE = re.compile(r"^https?://ynjn\.jp/title/(\d+)")
YNJN_API = "https://webapi.ynjn.jp/title/{tid}/episode"


def from_ynjn(page_url, fetch=None):
    """The platform's own episode list for a ヤンジャン+ work, or nothing where it is not one.

    THE PLATFORM'S OWN WORDS BEAT A PATTERN IN A PAGE, which is why this is worth a route of its
    own rather than a rendered DOM: the API states the chapter's name, whether it costs anything,
    and how many there are. What it does NOT state is a date, and this invents none. A chapter with
    no date is filed at the day it was first seen, which `build.py` locks and REQUIREMENTS §5 is
    about. The magazine issues the blurb names are a print fact and are not a web release date.
    """
    m = YNJN_TITLE.match(str(page_url or ""))
    if not m:
        return []
    raw = (fetch or get)(YNJN_API.format(tid=m.group(1)))
    if not raw:
        return []
    try:
        doc = json.loads(raw)
    except ValueError:
        return []
    got = ((doc.get("data") or {}).get("episodes")) or []
    out = []
    for e in got:
        name = re.sub(r"\s+", " ", str(e.get("name") or "")).strip()
        if not name:
            continue
        free = str(e.get("reading_condition") or "").endswith("FREE") or not e.get("cost")
        out.append({"title": name, "updated": TODAY, "read": True,
                    "access_modes": ["free"] if free else ["purchase"]})
    return out


def from_generic(html, title=None):
    got = try_jsonld(html) or try_next(html)
    if len(got) < 2:
        got, _ = try_markup(html)
    if len(got) < 2:
        got = try_pairs(html)
    out, seen = [], set()
    for g in got:
        t = re.sub(r"\s+", " ", g.get("title") or "").strip()
        d = g.get("date")
        if not d or not CHAPTERISH.search(t):
            continue
        if g.get("exact"):
            # try_markup read this off the element the page names as the chapter's title, so it is
            # the label rather than a run of text to be cut down. Trimming it would take a real
            # subtitle with the furniture.
            lab = t
        else:
            m = CHAPTERISH.search(t)
            lab = re.split(r"\s\d{4}[-/.年]|\s+\d{2,}(?:\s|$)",
                           t[m.start(): m.end() + 40])[0].strip()
            # Rendered pages put the date's own label next to the chapter, and the generic
            # extractor swept it into the title: "第1話 ぐっすん！…別れは出会いのシグナル 更新日:".
            # Strip that and the other furniture words that sit in the same position.
            lab = re.sub(r"\s*(更新日|公開日|配信日|更新)\s*[:：]?\s*$", "", lab).strip()
        # A date in the future is 公開予定 — announced, not published. コミックFUZ carries these months
        # ahead, and one arrived here as しゅがー・みーつ・がーる! "updating" on 2026-08-25.
        if d > TODAY:
            continue
        if lab and (lab, d) not in seen:
            seen.add((lab, d))
            out.append({"title": lab, "updated": d})
    return out or from_oneshot(html, title)


# A work the platform marks as a one-shot. 読み切り is the word and 読切 is the same word written
# short. It reaches us as the label on the button that opens the thing, きら星ポータル's page
# offering 読み切りを読む and nothing else, so the match is anywhere on the page.
ONESHOT = re.compile(r"読\s*み?\s*切り?")

#: A DATE WITH A CLOCK ON IT. ヤンジャン+ renders `"2026-08-15 20:56:30"` in its page state, which
#: is when the page was served. Its presence is what tells a page that states nothing about dates
#: from one that states only the time it was built.
STAMP = re.compile(r"\d{4}[-/.年]\s*\d{1,2}[-/.月]\s*\d{1,2}\s*日?\s*[T ]\s*\d{1,2}:")


#: A date inside a `<time>` element, which is a page labelling its own date.
TIME = re.compile(r"<time\b[^>]*>\s*(\d{4}[-/.年]\s*\d{1,2}[-/.月]\s*\d{1,2})\s*日?\s*</time>")

#: How much of a work's title, folded, a page must carry to be taken as that work's page.
NAMED = 6


def names(html, title):
    """Whether the page carries the start of `title`, both folded the way titles are compared."""
    head = textnorm.norm(title or "").replace(" ", "")[:NAMED]
    return bool(head) and head in textnorm.norm(_html.unescape(html or "")).replace(" ", "")


def from_oneshot(html, title=None):
    """The single release of a work whose page states one date and marks itself a one-shot.

    THE EXTRACTORS WANT A CHAPTER-SHAPED LABEL before they will keep a date, and a 読み切り offers
    none: きら星ポータル's page for ツイてるギャルとミエてる陰キャ offers a 読み切りを読む button
    beside 2026年6月17日
    and no 第N話 anywhere, so a date the platform states plainly was thrown away and the work read
    as having no dated chapter list.

    A ONE-SHOT IS ONE CHAPTER, so the work-level date is that chapter's, and the platform's 更新 is
    its release. The project owner ruled this on 2026-08-10 for exactly this shape.

    NARROW ON PURPOSE. It runs only where the ordinary extractors found nothing, the page says it is
    a one-shot, and the page states exactly one date. Two dates mean the page is telling us
    something this cannot read, and a page with a chapter list never reaches here.
    """
    if not ONESHOT.search(html):
        return []
    # AND THE PAGE HAS TO BE THE WORK'S. comicブースト's content/01340001 stopped serving Cry for
    # the Moon and returned the site's own page, which carries 読み切り in its navigation and a
    # served-at stamp, so this minted a one-shot dated the day it was read and the feed showed a
    # years-old story as new on 2026-10-16 and again on the 18th. A page that does not name the
    # work says nothing about it, and the work is reported unreached so the moved address is seen.
    if title and not names(html, title):
        return []
    # A DATE WITH A CLOCK ON IT IS A TIMESTAMP, AND A READER PAID FOR THIS ONE. ヤンジャン+ renders
    # `"2026-08-15 20:56:30"` in its page state, which is when the page was served: this took it as
    # a publication date, so 横槍メンゴ新作読切シリーズ was dated 2026-08-10 on the tenth and
    # 2026-08-15 on the fifteenth and appeared under 更新 as a new one-shot every single day. The
    # project owner found it there.
    #
    # THE DISTINCTION IS THE PAGE'S OWN. A date a platform publishes beside a work is written as a
    # date: きら星ポータル prints 2026年6月17日 next to the button, which is the case this exists
    # for. A machine stamp carries hours, minutes and seconds, and nothing that means publication
    # on these pages does.
    # `(?!\d)` BEFORE THE CLOCK TEST, or the day is simply matched shorter. Without it the engine
    # backtracks off the refused `2026-08-15 20:56:30` and takes `2026-08-1`, which normalises to
    # the first of the month: a wrong date rather than no date, which is worse than what it fixed.
    # A DATE THE PAGE MARKS UP AS A TIME, where there is exactly one, is the page's own and is
    # taken first. フラコミlike! writes the one-shot's date as `<time>2025/02/17</time>` and embeds
    # other titles' data beside it, one of them `"lastUpdatedAt":"2026/10/19"`, so counting every
    # date on the page found two and dropped セカンドバレンタイン and 戻らない季節。 from the catalogue.
    timed = {norm_date(m) for m in TIME.findall(html)} - {None}
    timed = {d for d in timed if d <= TODAY}
    if len(timed) == 1:
        return [{"title": "読み切り", "updated": timed.pop(), "oneshot": True}]
    found = {norm_date(m) for m in
             re.findall(r"\d{4}[-/.年]\s*\d{1,2}[-/.月]\s*\d{1,2}(?!\d)(?!\s*日?\s*\d{1,2}:)",
                        html)}
    # MIDNIGHT ON THE DOT IS A DATE WRITTEN AS A TIMESTAMP, not the time a page was served.
    # ちゃおプラス states メイドはお嬢様と笑いたい。 as `2023-01-25 00:00:00`, the only date on its
    # page, and refusing it with the stamps dated the one-shot the day we read it, so a story from
    # January 2023 reached the feed as new on 2026-10-18. A served-at stamp carries the hour it was
    # served, as ヤンジャン+'s `20:56:30` does, and is still refused.
    found |= {norm_date(m) for m in
              re.findall(r"(\d{4}[-/.]\d{1,2}[-/.]\d{1,2})[T ]00:00(?::00)?(?!\d)", html)}
    dates = sorted(d for d in found if d and d <= TODAY)
    if len(dates) > 1:
        return []
    if dates:
        return [{"title": "読み切り", "updated": dates[0], "oneshot": True}]
    # ── A PAGE WHOSE ONLY DATE IS A MACHINE STAMP ────────────────────────────────────────────
    #
    # REFUSING THE STAMP TOOK THE WORK WITH IT, which is worse than the fault it fixed: ヤンジャン+
    # serves 横槍メンゴ新作読切シリーズ, a reader can open it, and dropping its only chapter dropped
    # the work out of the catalogue and left a curated title naming nothing.
    #
    # SO THE DAY WE READ IT IS WHAT THERE IS, and only where the page showed a date-shaped string
    # this refused. A page carrying no date at all still yields nothing: 読み切り appears in
    # navigation and in a list of other people's one-shots, and minting a release from the word
    # alone would invent one on every page that mentions the form. `date_basis: heuristic` says
    # what this is, and `build.py` holds it at the day the first-seen ledger recorded so it cannot
    # walk forward with the calendar.
    if not STAMP.search(html):
        return []
    return [{"title": "読み切り", "updated": TODAY, "oneshot": True, "read": True}]


def carried(path, urls, done=None, root=None, registry=None):
    """The rows this file already holds for targets that failed this run, in the run's shape.

    A WORK THIS ROUTE FAILED TO READ WAS DROPPED FROM THE FILE. バトル・ウィッチーズ is held only
    through 新都社's page, read here by rendering, and on 2026-11-20 the render returned nothing.
    The writer replaced the file with what the run reached, so the work left the corpus and its
    curated English was left naming a title nothing held. Failing to read a page is not a finding
    about it, which is the rule `webpages/releases.carry_over` already follows.

    A TARGET THAT FAILED, AND A WORK NO LONGER ASKED ABOUT. `urls` is the addresses this run tried
    and could not read. `done`, where given, is the addresses it read; any other row the file holds
    left the target list or was skipped for a dedicated adapter, and it is let go only where
    another capture holds the same work (`captures.held_elsewhere`), since carrying it then would
    put a second, older answer beside that one. Otherwise this file may be the work's last record
    (PERSISTENCE-PLAN step 3).

    AND IT KEEPS THE DAY IT WAS READ, as `read`, so a carried row does not sit under the file's
    newer `retrieved` looking freshly read.
    """
    p = pathlib.Path(path)
    if not p.exists():
        return []
    old = yaml.safe_load(p.read_text()) or {}
    urls = set(urls)
    keep, held = [], None
    root, registry = root or captures.SOURCES, registry or captures.REGISTRY
    for w in old.get("works") or []:
        if w.get("url") not in urls:
            if done is None or w.get("url") in done:
                continue
            held = captures.holders(root, registry) if held is None else held
            if captures.held_elsewhere(p, w.get("url"), root, registry, _held=held):
                continue
        # A READING NEVER CHECKED FOR THE WORK'S NAME IS KEPT AND LEFT UNMARKED. It may be a
        # reading of some other page, as 宙-CHUU-'s was, and it may be the only record of a work
        # whose page has gone. Which it is, REQUIREMENTS §4 leaves to a person: the row is carried
        # without `named`, and check.py's `a page read for a work named it` names it at check-in.
        eps = []
        for c in w.get("chapters") or []:
            e = {k: v for k, v in c.items() if k != "date_basis"}
            if c.get("date_basis") == "read":
                e["read"] = True
            eps.append(e)
        keep.append({"work_title": w.get("work_title"), "url": w.get("url"),
                     "platform": w.get("platform_name"), "route": w.get("route"),
                     "author": w.get("author"), "episodes": eps, "named": w.get("named"),
                     "read": str(w.get("read") or old.get("retrieved") or "")[:10] or None})
    return keep


def js(v):
    return json.dumps(v, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--works", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--retrieved", required=True)
    ap.add_argument("--name", default="remaining",
                    help="output basename; the claim-resolution queue writes a separate file so it "
                         "does not overwrite the works this adapter was originally built for")
    a = ap.parse_args()

    cache = pathlib.Path(a.cache).expanduser()
    cache.mkdir(parents=True, exist_ok=True)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    rows, how, failed, unread = [], Counter(), [], []
    asked = (yaml.safe_load(open(a.works)) or {}).get("works") or []
    # NOTHING HERE WRITES TO THE CHECK LEDGER (PERSISTENCE-PLAN §5a). `fetch` answers a 403, a 404
    # and a timeout alike with an empty page, so this route cannot tell a refusal from a
    # withdrawal, and the render route already records the pages the two share.
    for w in asked:
        url = w.get("url")
        if not url:
            failed.append((w.get("title"), "no URL"))
            continue
        host = dedicated.covers(url)
        if host:
            failed.append((w.get("title"),
                           f"{host} is covered by a dedicated adapter, so it is not re-read here"))
            continue
        html, landed = fetch(url)
        eps, route, page_author = [], None, None
        if html:
            # comici states the author in the page title as "作品 - 作者 | プラットフォーム", the same
            # place the webpages adapter reads it. This route was ignoring it, so works rescued here
            # arrived without one while the same platform's other works had theirs.
            # THE MIDDLE FIELD IS NOT ALWAYS THE AUTHOR. Where a platform puts its newest chapter
            # there instead, this read it as a credit: 平良深姉妹はどっちもヤんでる was published
            # crediting `金子ある / #1(1)`, and #1(1) sits in that platform's own feed as a chapter.
            # A capture that cannot be somebody's name is dropped and the work keeps the credit it
            # already had.
            # ASKED OF EACH CREDIT IN THE FIELD, NOT OF THE FIELD. ゼノンプラス writes
            # `作品 - 作者 / 読切 作品 | プラットフォーム`, so the middle holds the artist and the
            # work's own episode label. `is_a_person` refuses `読切 画家の肖像` and accepts the pair,
            # because every refusal it makes anchors at the start of the string and the string
            # opens with a real name. Two rows shipped with the work's title inside the byline.
            _au = re.search(r"<title>[^<|]*?\s+-\s+([^<|]+?)\s*\|", html)
            if _au:
                _cand = _html.unescape(_au.group(1).strip())
                page_author = _credits.people_only(_cand)
            if not page_author:
                # A CREDIT THE PAGE LABELS, where the title states none. The rule above needs a
                # `|` to anchor on and きら星ポータル writes `作品 / 誌名 - サイト`, so
                # ツイてるギャルとミエてる陰キャ arrived with an empty author while its page says
                # `著者：深水たろー` twice over, once in an anchor to the site's own author page and
                # once in the copyright line. A label is better evidence than a position in a title
                # anyway: it says which field this is rather than leaving it to be inferred.
                _lab = LABELLED_CREDIT.search(html)
                if _lab:
                    page_author = _credits.people_only(_html.unescape(_lab.group(1).strip()))
            for name, fn in (("gigaviewer", lambda h: from_giga(h, url)),
                             ("comici", lambda h: from_comici(h, url)),
                             # THE PLATFORM'S OWN LIST, ASKED BEFORE THE PATTERNS. It needs no
                             # markup, so it is tried against the URL rather than the page.
                             ("ynjn", lambda _h: from_ynjn(url)),
                             ("markup", lambda h: from_generic(h, w.get("title")))):
                eps = fn(html)
                if len(eps) >= MIN_EPISODES:
                    route = name
                    break
        page = html
        if not eps:
            rh = render(url, cache)
            if rh:
                eps = from_generic(rh, w.get("title"))
                route = "rendered" if eps else None
                page = rh
        if eps and route in PAGE_ROUTES and not names_work(page, w.get("title")):
            # A PAGE THAT DOES NOT NAME THE WORK IS NOT A READING OF IT (see
            # `sent_to_a_front_page`). It is a failure to read, and the work's last reading is
            # carried as on any other; one never checked for the work's name is carried unmarked,
            # for check.py to name at check-in (see `carried`).
            # NOT LET GO ON ONE SIGHTING, even of a page saying the work is gone: one night's
            # maintenance page says the same, and net.py holds that only a run of such answers is
            # evidence. This route counts no run, so a work gone for good is carried, under its
            # last `read:`, until someone retires the target; the run's report lists it each night.
            note = why_not_named(page, url)[1]
            # WHERE THE FETCH ENDED SAYS WHICH PAGE IT WAS, and only says it: a redirect can be one
            # night's cookie wall, so it is reported and decides nothing.
            note = (html and sent_to_a_front_page(url, landed)) or note
            failed.append((w.get("title"), note))
            unread.append(url)
            # AND IT IS ASKED AGAIN, as the render route's `not_named` asks a refusal again: a
            # cached copy would be read in place of the page for the rest of its week.
            render_file(url, cache).unlink(missing_ok=True)
            continue
        if not eps:
            if page and not names_work(page, w.get("title")):
                # Asked again too, where nothing on the page read as a chapter.
                render_file(url, cache).unlink(missing_ok=True)
            failed.append((w.get("title"),
                           DIAG.get(url) or ("page did not load" if not html else
                                             "no route yielded a dated chapter list")))
            unread.append(url)
            continue
        how[route] += 1
        if page_author:
            for e in eps:
                e.setdefault("author", page_author)
        rows.append({"work_title": w.get("title"), "url": url, "platform": w.get("platform"),
                     "route": route, "author": page_author, "episodes": eps,
                     "named": route in PAGE_ROUTES})

    # Everything this run tried and could not read, written back as it was. See carried.
    # AN EMPTY TARGET LIST IS A FAILURE UPSTREAM, not a list of works let go (see the writer).
    kept = carried(out / f"{a.name}.yaml", unread,
                   done={r["url"] for r in rows} if asked else None)
    rows += kept
    # WRITTEN WHEREVER A FILE IS ALREADY HELD, even with nothing in it, so a row this run let go
    # leaves the file rather than standing in a file nothing rewrote. NOT WHEN NOTHING WAS ASKED:
    # an empty target list is a failure upstream, and would otherwise let every row go.
    if rows or (asked and (out / f"{a.name}.yaml").exists()):
        L = ["# Series reached individually after every platform pass had left them out.",
             "#",
             "# Four routes tried per work, cheapest first: the GigaViewer per-series feed linked",
             "# from an episode page, comici's series-eplist markup, a plain fetch parsed by the",
             "# usual strategies, and finally a rendered DOM. The route used is recorded per work.",
             "#",
             "# No genre label is established here (DEFINITIONS §4).",
             "source: webpages", f"platform: {a.name}", "platform_name: \"\"",
             f"retrieved: {a.retrieved}", "record_type: web_work_chapters",
             "identification_mode: discovery-candidate", "works:" if rows else "works: []"]
        for r in rows:
            L.append(f"  - work_title: {js(r['work_title'])}")
            if r.get("author"):
                L.append(f"    author: {js(r['author'])}")
            L.append(f"    url: {js(r['url'])}")
            if r.get("platform"):
                L.append(f"    platform_name: {js(r['platform'])}")
            L.append(f"    route: {js(r['route'])}")
            if r.get("named"):
                # THE PAGE NAMED THE WORK, checked by `names_work`. check.py refuses a row read off
                # a page without it.
                L.append("    named: true")
            if r.get("read"):
                L.append(f"    read: {js(r['read'])}")
            L.append(f"    chapter_count: {len(r['episodes'])}")
            L.append("    chapters:")
            for e in r["episodes"]:
                L.append(f"      - title: {js(e['title'])}")
                L.append(f"        updated: {e['updated']}")
                if e.get("author"):
                    L.append(f"        author: {js(e['author'])}")
                if e.get("access_modes"):
                    L.append(f"        access_modes: {js(e['access_modes'])}")
                if e.get("access_note"):
                    L.append(f"        access_note: {js(e['access_note'])}")
                # THE ROUTE IS WHAT DECIDES HOW GOOD THE DATE IS. `ynjn` states a chapter list and
                # no dates at all, so its rows carry the day they were read, which is the same
                # standing as a date matched as a pattern and is said the same way.
                # `read` WHERE THE DATE IS THE DAY WE READ THE PAGE, and the page stated none:
                # ヤンジャン+'s list, and a one-shot whose page shows only a served-at stamp. It is
                # held at the first sighting downstream and shown as that, never as a publication.
                if e.get("read"):
                    L.append("        date_basis: read")
                elif r["route"] in ("markup", "rendered", "ynjn"):
                    L.append(f"        date_basis: "
                             f"{'rendered' if r['route'] == 'rendered' else 'heuristic'}")
        L.append("")
        (out / f"{a.name}.yaml").write_text("\n".join(L))

    print(f"works attempted : {len(rows) - len(kept) + len(failed)}")
    print(f"reached         : {len(rows) - len(kept)}  {dict(how)}")
    if kept:
        print(f"carried         : {len(kept)} kept from their last reading")
    if failed:
        print(f"unreached       : {len(failed)}")
        for t, r in failed:
            print(f"    - {str(t)[:34]:36} {r}")


if __name__ == "__main__":
    main()
