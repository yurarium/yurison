#!/usr/bin/env python3
"""マンガよもんが — chapters, author and access from the work page (REQUIREMENTS §5).

Recorded until now as "in maintenance, unverifiable". The maintenance was real and it is over, but
that reason had also been standing in for a second one: the generic adapter reached this host and
took only dates from it, so the rows arrived with neither an author nor an access state.

The work page is server-rendered and states all three plainly:

    <div class="episode-list" data-episode_no="15">
      <div class="update-date">2026/07/07</div>
      <div class="episode-name">Chapter.15 第14話</div>
      <div class="publish-end-date">2026/08/18に公開終了</div>

and, next to the synopsis, 漫画：栗崎きんぐ.

Access comes from publish-end-date, which is the platform saying how long the chapter stays up. An
episode still inside its window is free; one whose window has closed is gone rather than
purchasable, and is recorded as such by simply not being listed any more — so what this reads is
always the live set.

Do not take 無料 from this site's branding. It calls itself ぶんか社の無料マンガサイト and the word
appears only in the meta description; there is no per-chapter 無料 badge anywhere in the markup. The
window is the platform's actual statement about access, and the branding is not evidence.

Usage:  releases.py --works data/source/webpages/generic-www-yomonga-com.yaml \
                    --out data/source/webpages --retrieved 2026-08-02
"""
import argparse, datetime as dt, html as _html, json, pathlib, re, sys, time
import urllib.error, urllib.request

import yaml

UA = "Mozilla/5.0 (compatible; yurarium/0.1; +https://yurarium.github.io/)"
PAUSE = 1.0
PLATFORM = "yomonga"
MIN_WORKS = 3

EPISODE = re.compile(
    r'class="episode-list"[^>]*>(.*?)(?=<div class="episode-list"|<footer|\Z)', re.S)
UPDATED = re.compile(r'class="update-date">\s*(\d{4})/(\d{1,2})/(\d{1,2})')
NAME = re.compile(r'class="episode-name">\s*([^<]+?)\s*<')
ENDS = re.compile(r'class="publish-end-date">\s*(\d{4})/(\d{1,2})/(\d{1,2})')
# THE CHAPTERS THE PAGE SAYS HAVE ENDED, in its own words above the list:
#     <span>Chapter.7　第４話-１〜Chapter.24　第12話-２の公開は終了しました。</span>
# A range or a single chapter. The last one named is the furthest the work had run on this platform.
WITHDRAWN = re.compile(r'<span>\s*([^<]*?)\s*の公開は終了しました')
# 漫画：<name>, allowing markup between the label and the name. The name must be plain text with no
# quote or dot in it: the same pattern matches 漫画家募集_520x80-1.png in a banner's filename, and a
# file name is not an author.
AUTHOR = re.compile(r'(?:漫画|作画|著者|原作)\s*[：:]\s*(?:</?[^>]+>\s*)*([^<>"\'./\s][^<>"\'.]{0,17})')


sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import captures as _captures  # noqa: E402

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=35) as r:
            return r.read(3_000_000).decode("utf-8", "replace")
    except (urllib.error.HTTPError, urllib.error.URLError, OSError):
        return ""
    finally:
        time.sleep(PAUSE)


def author(html):
    for m in AUTHOR.finditer(html):
        name = _html.unescape(m.group(1)).strip()
        if name and not re.search(r"募集|バナー|banner", name):
            return name
    return None


def withdrawn(html):
    """`(notice, through)`: the page's statement of which chapters have ended, and the last chapter
    it names, or `(None, None)`.

    鬼売れアイドルが今日も私を推してくる lists Chapter.1 to Chapter.6 and says Chapter.7 to
    Chapter.24 have ended, so its run went to Chapter.24 whatever the list shows. On 2026-12-21 the
    platform put Chapter.4 to 6 back for four weeks, dated that day; the notice is what says they
    are old.
    """
    m = WITHDRAWN.search(html or "")
    if not m:
        return None, None
    notice = _html.unescape(m.group(1)).strip()
    return notice, re.split(r"\s*[〜～~]\s*", notice)[-1].strip() or None


#: Words that say a run of chapters HAS ended, however the sentence is put together. One that says when
#: something will end, or links to a page about it, is no such notice.
ENDED = re.compile(r"(?:公開|掲載|配信|閲覧|無料)[^<>。]{0,12}"
                   r"(?:(?:終了|停止)(?:し(?:まし)?た|いたしました|致しました|しております|して[いお]ります"
                   r"|しています|[とに]なりました|済)|終わりました)")


def unread_notice(html):
    """A sentence saying something has ended that `WITHDRAWN` does not read, or None.

    THE NOTICE REWORDED IS A RULE SWITCHED OFF, in silence: old chapters put back would be listed as
    new ones again. Each episode's own closing day (に公開終了) is not such a sentence.
    """
    if WITHDRAWN.search(html or ""):
        return None
    text = re.sub(r"<(script|style|head)\b.*?</\1>|<!--.*?-->|class=\"publish-end-date[^>]*>[^<]*", "",
                  html or "", flags=re.S)
    m = ENDED.search(text)
    if not m:
        return None
    around = re.sub(r"<[^>]*>?|^[^<>]*>", " ", text[max(0, m.start() - 60):m.end() + 12])
    return re.sub(r"\s+", " ", _html.unescape(around)).strip()


def with_last_notice(work, last, day=None):
    """The work, with the notice its page last gave where today's gives none.

    HOW FAR THE RUN HAD GONE STAYS TRUE. Chapter.24 ended whether or not the page still says so, and
    it is what tells an old chapter put back from a new one. `day` is when the last capture was read,
    and the notice keeps the day it was last seen on the page.
    """
    if work.get("withdrawn") or not (last or {}).get("withdrawn_through"):
        return work
    return dict(work, withdrawn=last["withdrawn"], withdrawn_through=last["withdrawn_through"],
                withdrawn_read=last.get("withdrawn_read") or last.get("read") or day)


def episodes(html, today):
    out = []
    for block in EPISODE.findall(html):
        d, n = UPDATED.search(block), NAME.search(block)
        if not (d and n):
            continue
        e = ENDS.search(block)
        row = {"title": _html.unescape(n.group(1)).strip(),
               "updated": f"{int(d.group(1)):04d}-{int(d.group(2)):02d}-{int(d.group(3)):02d}"}
        if e:
            end = dt.date(int(e.group(1)), int(e.group(2)), int(e.group(3)))
            row["access_modes"] = ["free"] if end >= today else ["purchase"]
            row["free_until"] = end.isoformat()
        else:
            row["access_modes"] = ["free"]      # listed with a 読む button and no stated end
        out.append(row)
    return out


def js(v):
    return json.dumps(v, ensure_ascii=False)


def work_lines(w):
    """The capture's lines for one work, carrying the page's notice of ended chapters, which
    `build.relisted_chapters` reads."""
    L = [f"  - work_title: {js(w['work_title'])}"]
    if w.get("author"):
        L.append(f"    author: {js(w['author'])}")
    L.append(f"    url: {js(w['url'])}")
    if w.get("read"):
        L.append(f"    read: {js(w['read'])}")
    if w.get("withdrawn"):
        L.append(f"    withdrawn: {js(w['withdrawn'])}")
        L.append(f"    withdrawn_through: {js(w['withdrawn_through'])}")
    if w.get("withdrawn_read"):
        L.append(f"    withdrawn_read: {js(str(w['withdrawn_read']))}")
    L.append(f"    chapter_count: {len(w['episodes'])}")
    L.append("    chapters:")
    for e in w["episodes"]:
        L.append(f"      - title: {js(e['title'])}")
        L.append(f"        updated: {e['updated']}")
        L.append(f"        access_modes: {js(e['access_modes'])}")
        if e.get("free_until"):
            L.append(f"        free_until: {e['free_until']}")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--works", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--retrieved", required=True)
    a = ap.parse_args()

    today = dt.date.fromisoformat(a.retrieved)
    src = yaml.safe_load(open(a.works)) or {}
    held = pathlib.Path(a.out) / f"{PLATFORM}.yaml"
    was = (yaml.safe_load(held.read_text(encoding="utf-8")) or {}) if held.exists() else {}
    last = {w.get("url"): w for w in was.get("works") or []}
    works, failed, reworded = [], [], []
    for w in src.get("works") or []:
        html = get(w.get("url"))
        if not html or "メンテナンス" in html[:4000]:
            failed.append((w.get("work_title"), "page unavailable" if not html else "maintenance"))
            continue
        eps = episodes(html, today)
        if not eps:
            failed.append((w.get("work_title"), "no episode-list blocks on the page"))
            continue
        notice, through = withdrawn(html)
        if said := unread_notice(html):
            reworded.append((w.get("work_title"), said))
        works.append(with_last_notice({"work_title": w.get("work_title"), "author": author(html),
                      "url": w.get("url"), "episodes": eps,
                      "withdrawn": notice, "withdrawn_through": through}, last.get(w.get("url")),
                                      was.get("retrieved")))

    for title, said in reworded:
        print(f"::warning title=ヨモンガ notice not read::{title}: {said}")
    if len(works) < MIN_WORKS:
        sys.exit(f"only {len(works)} works resolved (minimum {MIN_WORKS}); not writing")
    # THE WORKS THIS RUN DID NOT REACH KEEP THEIR LAST ANSWER, each marked with the day it was read.
    kept = _captures.carried_works(pathlib.Path(a.out) / f"{PLATFORM}.yaml",
                                   {w["url"] for w in works},
                                   wanted={w.get("url") for w in src.get("works") or []})
    works += kept

    L = ["# マンガよもんが — chapters, author and access from the work page's own markup.",
         "#",
         "# The page is server-rendered: each episode is an episode-list block carrying update-date,",
         "# episode-name and, where the chapter is time-limited, publish-end-date. The author sits",
         "# beside the synopsis as 漫画：<name>.",
         "#",
         "# Access is the window, not the branding. The site calls itself ぶんか社の無料マンガサイト and",
         "# the word 無料 appears nowhere except its meta description — there is no per-chapter badge,",
         "# so the stated end date is the only thing the platform actually says about access.",
         "#",
         "# No genre label is established here (DEFINITIONS §4).",
         "source: webpages", f"platform: {PLATFORM}", "platform_name: \"マンガよもんが\"",
         "publisher: \"ぶんか社\"", f"retrieved: {a.retrieved}",
         "record_type: web_work_chapters", "identification_mode: discovery-candidate",
         "date_basis: platform-stated", "date_confidence: reported", "works:"]
    for w in works:
        L += work_lines(w)
    L.append("")
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    (pathlib.Path(a.out) / f"{PLATFORM}.yaml").write_text("\n".join(L))

    n = sum(len(w["episodes"]) for w in works)
    print(f"works resolved : {len(works)}")
    print(f"chapters       : {n}")
    print(f"with author    : {sum(1 for w in works if w.get('author'))} of {len(works)}; "
          f"{len(kept)} carried from their last read")
    if failed:
        print(f"unresolved     : {len(failed)}")
        for t, r in failed:
            print(f"    - {str(t)[:30]:32} {r}")


if __name__ == "__main__":
    main()
