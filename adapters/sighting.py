#!/usr/bin/env python3
"""How the first-seen ledger identifies a release, REQUIREMENTS §5.

WHAT THE LEDGER IS FOR. A publication date is locked at first sighting and never revised, and a
release published before we heard of it is news on the day it is found rather than on a date months
back where nobody would look. Both need somewhere to remember the sighting, because source files
are snapshots that every adapter overwrites on every run.

WHAT A SIGHTING IS KEYED ON, AND WHY IT STOPPED BEING THE PLATFORM'S NAME. The key was
`work|episode|platform`, on the reasoning that a release whose key changes is a release we have not
seen. That holds for the work and for the chapter. It does not hold for the platform: correcting
WHERE we say a chapter is does not make it a chapter nobody saw. 公爵令嬢の籠絡ミッション was filed
under チャンピオンクロス and read from ヤングチャンピオン, the corrected attribution re-keyed all
four of its chapters, and three June and July rows became sightings of 2026-08-15. They left the
published July archive and arrived in the current window as news, so a reader saw a re-attribution
as a publication.

A CHAPTER'S ADDRESS SURVIVES BOTH. It is the same page whoever read it and whatever we later decide
to call the platform, so the key is the URL and the episode together: some routes give a chapter its
own address and some give the series page, and the address alone collapsed every chapter of a work
into one sighting.

THE MIGRATION IS THE CAREFUL PART, and `carried` is all of it. Every row in the ledger today is
under the old key, so a straight switch would make every release a sighting of the day it ran and
surface the whole corpus as news at once.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "names"))

from facts.worktitle import norm_work                                   # noqa: E402
from crossplatform import leading_number                               # noqa: E402


def legacy_key(row):
    """`work|episode|platform`, the form the ledger was written in until 2026-08-15."""
    return (f"{norm_work(row.get('work') or '')}|{norm_work(row.get('ep') or '')}|"
            f"{row.get('plat_name') or row.get('plat')}")


def key(row):
    """What this release is remembered as: its own address and chapter, or the old form."""
    if row.get("url"):
        return f"url|{row['url']}|{norm_work(row.get('ep') or '')}"
    return legacy_key(row)


def by_episode(ledger):
    """`{episode: [(work, date)]}` over the ledger's old-form keys, for `carried` to search."""
    out = {}
    for k, v in ledger.items():
        if k.startswith("url|") or k.count("|") < 2:
            continue
        work, ep, _plat = k.split("|", 2)
        out.setdefault(ep, []).append((work, v))
    return out


def carried(ledger, row, index=None):
    """The earliest date this chapter was seen under any spelling of its work, or nothing.

    THE PLATFORM IS DROPPED FROM THE MATCH because the platform is what changed. What remains is
    the episode, which must be equal, and the work, which must be one string or a prefix of the
    other: a capture that later gave the full title lengthened it, so the same chapter sits under
    two work spellings with two dates. 公爵令嬢の籠絡ミッション's 第9話① is there truncated and
    seeded on 2026-08-02 and again in full on 2026-08-04, and taking the later one turns a seeded
    row, which the caller treats as unknown, into a sighting that makes a July chapter August news.

    THE EARLIEST OF THEM WINS, for the same reason. The exact old key is one spelling among several
    and it is the one most recently written.

    WHAT IT COSTS, SAID PLAINLY. Where two platforms genuinely carry one chapter, this hands the
    second row the date we first saw the first. That is the right answer to "when did we first see
    this chapter" and it is not the answer to "when did this platform first show it"; the second
    question is what a per-address key answers from now on, and this runs once per row, only while
    the ledger has no address for it.
    """
    work, ep, _plat = legacy_key(row).split("|", 2)
    if not work:
        # AN EMPTY WORK IS NOT A SPELLING OF EVERY WORK. It matched each legacy entry for the episode.
        return None
    seen = (index if index is not None else by_episode(ledger)).get(ep, ())
    got = [v for w, v in seen if w and _same_work(w, work)]
    return min(got) if got else None


#: How long a title must be before a capture could have cut it short. The two truncations the
#: legacy ledger holds are 44 and 45 characters, folded.
TRUNCATED_AT_LEAST = 30


def _same_work(a, b):
    """Whether two folded work spellings are one work: equal, or one a truncation of the other.

    A PREFIX IS A TRUNCATION ONLY WHEN THE SHORTER IS LONG ENOUGH TO HAVE BEEN CUT. Any prefix
    counted, so a new work whose title begins with an old one's, 半熟女子2 after 半熟女子, took
    the old work's sighting dates for its 第1話 and 第2話 and was filed months back, never as news.
    """
    if a == b:
        return True
    short, long_ = sorted((a, b), key=len)
    return len(short) >= TRUNCATED_AT_LEAST and long_.startswith(short)


def by_address(ledger):
    """`{address: [(episode, date)]}` over the ledger's address keys, for `renamed` to search."""
    out = {}
    for k, v in ledger.items():
        if not k.startswith("url|"):
            continue
        url, _, ep = k[4:].rpartition("|")
        out.setdefault(url, []).append((ep, v))
    return out


def finale_seen(index, is_final):
    """`{address: date}`: the earliest day a chapter `is_final` names the last was seen there.

    A RENDERED PAGE SHOWS A WINDOW, and a finale leaves it while the work goes on posting extras.
    付き合ってあげてもいいかな's 第133話(最終話) was seen on マンガワン on 2026-09-06 and was gone from
    the page by November; the ledger is the record that keeps it.
    """
    out = {}
    for url, eps in (index or {}).items():
        days = [str(d)[:10] for ep, d in eps if is_final(ep)]
        if days:
            out[url] = min(days)
    return out


def _subtitled(a, b):
    """Whether `b` is `a` with something added after it that does not extend a number."""
    return bool(a and b and a != b and b.startswith(a) and not b[len(a)].isdigit())


def _renumbered(a, b):
    """Whether `a` and `b` are one name with its chapter number written two ways.

    THE GRAMMAR IS `crossplatform`'s, which the merge reads too, so the two never disagree about
    how a number may be written: 第9話, #9, その9, Episode 9.

    THE SAME NUMBER, THE SAME PART AND THE SAME WORDS AFTER IT. The ledger's names are folded, so ③
    arrives as 3 and (1) as 1, and a number alone would make 第61話2 and 第61話3 one chapter on an
    address a whole series shares. Everything after the number has to match, which keeps those
    apart. And where both name a unit they name the same one: 第1章 is an arc and 第1話 an episode.
    """
    la, lb = leading_number(a), leading_number(b)
    return bool(a != b and la and lb and la[:2] == lb[:2]
                and (not la[2] or not lb[2] or la[2] == lb[2]) and la[3] == lb[3])


def renamed(ledger, row, index=None):
    """The earliest date this chapter was seen at its own address under a shorter or longer name.

    A PLATFORM THAT ADDS A SUBTITLE HAS NOT PUBLISHED A CHAPTER. カドコミ listed 死神さんと昇天ごはん's
    chapters as 第1話 and 第2話 in October and as 第1話 ソラとナデシコ and 第2話 日が暮れて途方に暮れて on
    9 November. The key holds the name, so the renamed chapters were sightings of the 9th, and the
    late-find rule put a work we had followed for a month at the top of Updates as new.

    ONLY A NAME THE OTHER CONTINUES, and not into a number. Some routes give every chapter the
    series page as its address, where 第1話 and 第1話② are two chapters and 25 and 256 are not one;
    an empty name, which a work-level row carries, matches nothing.
    """
    if not row.get("url"):
        return None
    ep = norm_work(row.get("ep") or "")
    held = (index if index is not None else by_address(ledger)).get(row["url"], ())
    got = [v for e, v in held if _subtitled(e, ep) or _subtitled(ep, e)]
    return min(got) if got else None


def renumbered(ledger, row, index=None):
    """The earliest date this chapter was seen at its own address with its number written otherwise.

    A PLATFORM THAT REWRITES ITS NUMBERING HAS NOT PUBLISHED A CHAPTER. COMIC OGYAAA!! listed
    壊していいよ、すいかちゃん's ninth chapter as 第9話「かっこよすぎてどうしよう」 on 16 October and as
    EPISODE 9「かっこよすぎてどうしよう」 on 27 November, at the same address, and the chapter went to
    the top of Updates as a late find. `renamed` reads a name that gains words and not one whose
    number changes its form, so it found nothing. `_renumbered` says what counts.
    """
    if not row.get("url"):
        return None
    ep = norm_work(row.get("ep") or "")
    held = (index if index is not None else by_address(ledger)).get(row["url"], ())
    got = [v for e, v in held if _renumbered(e, ep)]
    return min(got) if got else None


def by_work(ledger, work_of):
    """`{work: [(address, episode, date)]}` over the ledger's address keys, for `elsewhere`.

    `work_of(address)` names the work an address belongs to, or None. The ledger holds addresses
    and no works, so the registry is what says two addresses are one work's.
    """
    out = {}
    for url, eps in by_address(ledger).items():
        w = work_of(url)
        if w:
            out.setdefault(w, []).extend((url, e, v) for e, v in eps)
    return out


def elsewhere(row, work, index):
    """The earliest date this chapter was seen at another address of the same work, or nothing.

    A COPY ON ANOTHER PLATFORM IS THE SAME CHAPTER. ステラ・ステップ runs on キミコミ and on
    pixivコミック, and its Step.15② was seen on pixiv on 2026-10-28 and stood for both copies in the
    feed. When pixiv's page stopped listing it on 2026-11-24, the キミコミ copy became the feed's
    row, its address had no sighting of its own, and a chapter reported four weeks earlier went to
    the top of Updates as a late find.

    THE SAME NAME, OR ONE NAME THE OTHER CONTINUES, which is `renamed`'s rule: pixiv writes
    `Step.15② 光の向こうへ` where キミコミ writes `Step.15②`. A name that continues into a number
    is another chapter, and an empty name, a work-level row's, matches nothing.

    `work` is the registry's identifier for this row's address and `index` is `by_work`. What it
    costs is `carried`'s cost: the answer is when we first saw the chapter, not when this platform
    first showed it.
    """
    ep = norm_work(row.get("ep") or "")
    if not work or not ep or not row.get("url"):
        return None
    got = [v for url, e, v in (index or {}).get(work, ())
           if url != row["url"] and (e == ep or _subtitled(e, ep) or _subtitled(ep, e))]
    return min(got) if got else None


def merged(ledger, row, copies):
    """The earliest date another copy of this chapter, under the same name, was seen, or nothing.

    THE MERGE SAYS WHICH ROWS ARE COPIES. `crossplatform.merge_releases` puts a chapter's copies on
    several platforms, or through several capture routes, in one bucket, and the feed shows one of
    them. When the copy shown changes, the new one's address has no sighting of its own and the
    chapter would reach the top of Updates as a late find. `elsewhere` cannot answer this, because
    it asks the work registry which work an address belongs to, and the registry holds series
    addresses, not the chapter addresses these copies carry.

    THE SAME NAME ONLY, because a bucket is not proof: the merge keys a chapter by `episode_key`,
    which puts 第41話 「仲戯」(1) and (2) together, and an empty episode alike for a whole work. A
    whole chapter and a platform's parts of it (一迅プラス's 第41話 against コミックDAYS's
    第41話 「仲戯」(1)) are left alone: telling a part from an extra or an arc by its name did not
    settle, and that is its own piece of work. AN EMPTY NAME ANSWERS NOTHING, as in every rule
    here. What it costs is `carried`'s cost: the answer is when we first saw the chapter, not when
    this platform first showed it.
    """
    mine = norm_work(row.get("ep") or "")
    got = [ledger[k] for c in copies or () if mine and norm_work(c.get("ep") or "") == mine
           for k in (key(c), legacy_key(c)) if k in ledger]
    return min(got) if got else None


def copies_in(row, bucket):
    """The other release rows the merge put in `row`'s bucket: `merge_releases`'s `sources`."""
    return [x["_r"] for x in (bucket or {}).get("sources") or ()
            if x.get("_r") is not None and x["_r"] is not row]


def open_month_carry(ledger, row, today, copies, index=None):
    """The earliest date `renumbered` or `merged` finds for `row`, while its month is open.

    A CLOSED MONTH IS PUBLISHED, and the site keeps every row it has published, so a sighting moved
    out of one shows its row twice: where it was, and where the earlier date now files it. These two
    answers apply only to a sighting in `today`'s month. `renamed` and `elsewhere` are older and
    apply in any month.
    """
    held = ledger.get(key(row))
    if held is None or str(held)[:7] < str(today)[:7]:
        return None
    got = [d for d in (renumbered(ledger, row, index), merged(ledger, row, copies)) if d]
    return min(got) if got else None
