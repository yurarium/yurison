#!/usr/bin/env python3
"""What each title's own pages say about it, read by this project's fetcher, for the naming job.

WHY THIS EXISTS. The job reads a title's pages with its own web fetch, and some platforms refuse
that fetch while answering ours. ヤンマガWeb answered the job with 403 on five runs in a row, and
the job declined 魔女とJK every time because it could not read the synopsis, which the page states
in its description to any polite client. A title whose platform refuses the job was never going to
be named, and nothing said so. This reads each page once, through `net` and within robots.txt, and
hands the job the description the page states, so the job has the synopsis whatever its own fetch
meets.

WHAT IS READ. The page's `og:description`, `description` and `twitter:description`, which a
platform writes for search engines and link previews, so they are the synopsis it publishes about
the work. Identical texts are kept once. A page that refuses us, or that robots.txt keeps us from,
adds nothing, and the job reads the page itself as before.

    describe.py --items items.json [--seconds 180]
"""
import argparse
import html
import json
import os
import pathlib
import re
import sys
import time
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import net                                                                      # noqa: E402
from recon import probe                                                         # noqa: E402

#: A synopsis longer than this is cut, so one page cannot crowd the job's prompt.
LONGEST = 600
#: ONE TRY A PAGE. The job waits on this step, and `net`'s default of five tries with a 40-second
#: timeout lets one hanging host spend minutes per page before anything is named. A page that does
#: not answer at once is read by the job itself, as it was before this step.
ATTEMPTS = 1
#: HOW LONG THE STEP READS, in seconds, before it stops and keeps what it has. The action's own
#: `timeout` is the backstop past this, and a kill there loses only the synopses.
SECONDS = 180

_META = re.compile(r"<meta\b[^>]*>", re.I)
_ATTR = re.compile(r'([a-zA-Z:-]+)\s*=\s*("([^"]*)"|\'([^\']*)\')')
NAMES = ("og:description", "description", "twitter:description")


def descriptions(page):
    """The descriptions a page states in its meta tags, unescaped and in the order of `NAMES`,
    each once."""
    found = {}
    for tag in _META.findall(page or ""):
        attrs = {m[0].lower(): (m[2] if m[1].startswith('"') else m[3]) for m in _ATTR.findall(tag)}
        name = (attrs.get("property") or attrs.get("name") or "").lower()
        text = " ".join(html.unescape(attrs.get("content") or "").split())
        if name in NAMES and text and name not in found:
            found[name] = text
    out = []
    for n in NAMES:
        t = found.get(n)
        if t and t not in out:
            out.append(t[:LONGEST])
    return out


def permitted(url, rules):
    """Whether robots.txt lets us read `url`; `rules` is `{host: [disallowed paths]}`.

    IN BOTH SPELLINGS. The page is sent percent-encoded (`encoded`), and a robots.txt may write a
    rule either way, so a rule matching the address as sent or as read refuses it.
    """
    def path(u):
        parts = urllib.parse.urlsplit(u)
        return (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    dis = rules.get(urllib.parse.urlsplit(url).netloc) or []
    return all(probe.allowed(p, dis)
               for p in {path(encoded(url)), urllib.parse.unquote(path(url))})


def describe(items, read, rules, done=lambda: False):
    """`items` with `synopsis`, `[{url, text}]`, added where a page states one.

    `read(url)` returns the page's text or None; `rules` is `{host: [disallowed paths]}`; `done()`
    says the time allowed has run out, and what was read by then is kept. An item asking only where
    a named title's words fall (`named_as`) is left as it is, because it is not being named.

    A TEXT TWO TITLES SHARE ON ONE HOST IS THE SITE'S, NOT EITHER WORK'S. A page that serves its
    platform's own blurb on every route would otherwise be handed to the job as each work's
    synopsis, so such a text is dropped from both.
    """
    for it in items:
        if it.get("named_as"):
            continue
        seen, out = set(), []
        for url in it.get("pages") or []:
            if done():
                break
            if not permitted(url, rules):
                continue
            for text in descriptions(read(url)):
                if text not in seen:
                    seen.add(text)
                    out.append({"url": url, "text": text})
        if out:
            it["synopsis"] = out
    owners = {}
    for i, it in enumerate(items):
        for syn in it.get("synopsis") or []:
            owners.setdefault((urllib.parse.urlsplit(syn["url"]).netloc, syn["text"]), set()).add(i)
    shared = {k for k, who in owners.items() if len(who) > 1}
    for it in items:
        if it.get("synopsis"):
            kept = [x for x in it["synopsis"]
                    if (urllib.parse.urlsplit(x["url"]).netloc, x["text"]) not in shared]
            if kept:
                it["synopsis"] = kept
            else:
                del it["synopsis"]
    return items


def reader(fetch, clock, deadline):
    """`(read, done)` for `describe`, over `fetch(url)` returning a `net.Result`.

    A PAGE THAT MOVED ELSEWHERE IS NOT THE PAGE ASKED FOR. A work taken down and redirected to its
    platform's top page would give the platform's blurb, credited to the work's address, so a page
    redirected off itself (`same_page`) states nothing here. A HOST THAT FAILS ONCE IS NOT ASKED AGAIN in this run, so one host that
    hangs spends one timeout and not one for every page it holds. `done()` is true once `clock()`
    passes `deadline`.
    """
    failed = set()

    def read(url):
        host = urllib.parse.urlsplit(url).netloc
        if host in failed:
            return None
        url = encoded(url)
        r = fetch(url)
        if r is None or net.is_refusal(r):
            # ONLY A HOST THAT DID NOT ANSWER, OR ASKED US TO WAIT, IS CLOSED. Any other status is
            # the host answering about one page, and its other pages may still be read.
            if r is None or r.status is None or r.status in net.RETRY:
                failed.add(host)
            return None
        return r.text if not r.moved or same_page(url, r.moved) else None

    return read, (lambda: clock() >= deadline)


def same_page(asked, final):
    """Whether a redirect from `asked` to `final` still lands on the page asked for.

    ヤンマガWeb sends an episode's address to its viewer, `/comics/魔女とJK/<id>` to
    `/viewer/comics/魔女とJK/<id>`, which is the same page. A work taken down and sent to the top
    page or a listing is not, and nor is `/oyasumi/index.html` sent to `/index.html`, though the
    last segment survives. So the redirect must keep the host, end with the whole asked path, and
    keep the query where the asked address had one, since a query can be what names the page.
    """
    a, f = urllib.parse.urlsplit(asked), urllib.parse.urlsplit(final)
    path = a.path.rstrip("/")
    return (a.netloc == f.netloc and bool(path) and f.path.rstrip("/").endswith(path)
            and (not a.query or a.query == f.query))


def encoded(url):
    """`url` with anything outside ASCII percent-encoded, which urllib will not send as it is."""
    return urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%~")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--items", required=True)
    ap.add_argument("--seconds", type=float, default=SECONDS,
                    help="stop reading after this long, and keep what was read")
    a = ap.parse_args(argv)
    path = pathlib.Path(a.items)
    items = json.loads(path.read_text(encoding="utf-8"))
    deadline = time.monotonic() + a.seconds
    hosts = {urllib.parse.urlsplit(u).netloc for it in items if not it.get("named_as")
             for u in it.get("pages") or []}
    # A ROBOTS.TXT NOT READ IN TIME IS NOT PERMISSION, so its host is read as refusing everything.
    rules = {h: (["/"] if time.monotonic() >= deadline else probe.robots_rules(h)["disallow"])
             for h in sorted(hosts) if h}
    # NO CACHE. `net` files a redirected page under the address asked for, and a copy served back
    # from there no longer says it moved, so `same_page` could not refuse it on a later run.
    read, done = reader(lambda u: net.fetch(u, None, attempts=ATTEMPTS), time.monotonic, deadline)
    describe(items, read, rules, done)
    # WRITTEN WHOLE OR NOT AT ALL, so a kill during the write leaves items.py's file as it was.
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)
    told = [it["key"] for it in items if it.get("synopsis")]
    asked = [it["key"] for it in items if not it.get("named_as")]
    print(f"synopsis read for {len(told)} of {len(asked)} title(s) to name"
          + (" before the time allowed ran out" if done() else ""))
    for k in asked:
        if k not in told:
            print(f"  no synopsis: {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
