#!/usr/bin/env python3
"""sighting: what the first-seen ledger remembers a release as, and how the old form migrates.

COVERS = ['adapters/sighting.py']

WHY THE MIGRATION IS THE SUBJECT. Changing a ledger key is changing what the pipeline believes it
has already seen, and getting it wrong in either direction reaches a reader the next morning: too
strict and every release becomes a sighting of today, so the whole corpus surfaces as news at once;
too loose and a genuine late discovery is filed months back where nobody looks. The cases here are
the three the corpus actually holds, and each is named.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sighting                                                         # noqa: E402
import testkit                                                          # noqa: E402

COVERS = ["adapters/sighting.py"]

#: The work whose four chapters this was written for, as the ledger holds it: under a truncated
#: title seeded on 2026-08-02, under the full title on 2026-08-04, and under both spellings of the
#: platform, because the attribution was corrected from チャンピオンクロス to ヤングチャンピオン.
LEDGER = {
    "公爵令嬢の籠絡ミッション魔王との政略結婚が人類最後の切り札ですって魔王が女の子の場合はどう|第9話1|チャンピオンクロス": "2026-08-02",
    "公爵令嬢の籠絡ミッション魔王との政略結婚が人類最後の切り札ですって魔王が女の子の場合はどうすればいいのですか|第9話1|チャンピオンクロス": "2026-08-04",
    "公爵令嬢の籠絡ミッション魔王との政略結婚が人類最後の切り札ですって魔王が女の子の場合はどうすればいいのですか|第9話1|ヤングチャンピオン": "2026-08-04",
    "あの子とふたりで|第11話|COMIC OGYAAA!!": "2026-08-03",
    "あの子とふたりで|第11話|コミックオギャー!!": "2026-08-02",
    "べつの作品|第1話|どこか": "2026-07-20",
}

ROW = {"work": "公爵令嬢の籠絡ミッション～魔王との政略結婚が、人類最後の切り札です！…って、魔王が女の子の場合はどうすればいいのですか！？～",
       "ep": "第9話①", "plat_name": "ヤングチャンピオン",
       "url": "https://youngchampion.jp/series/86c1162f34a04"}


def finales(s):
    import re
    idx = sighting.by_address({
        "url|https://manga-one.com/viewer/70173|第132話": "2026-09-06",
        "url|https://manga-one.com/viewer/70173|第133話最終話": "2026-09-06",
        "url|https://manga-one.com/viewer/70173|重大発表その3": "2026-11-09",
        "url|https://example.jp/series/1|第5話": "2026-10-01"})
    got = sighting.finale_seen(idx, lambda ep: bool(re.search("最終話", ep)))
    s.eq(got, {"https://manga-one.com/viewer/70173": "2026-09-06"},
         "an address remembers the day its finale was seen, and one with no finale is absent")


def main(s):
    renames(s)
    renumbers(s)
    copies(s)
    merged_copies(s)
    finales(s)
    # ── WHAT A RELEASE IS REMEMBERED AS ───────────────────────────────────────────────────────
    s.eq(sighting.key(ROW), "url|https://youngchampion.jp/series/86c1162f34a04|第9話1",
         "a release is remembered by its address and its chapter")

    # THE EPISODE IS PART OF IT WHATEVER THE ADDRESS IS. Some routes give a chapter its own URL and
    # some give the series page; keyed on the address alone, every chapter of a work collapsed into
    # one sighting and three of the four then had none.
    other = dict(ROW, ep="第9話②")
    s.ne(sighting.key(ROW), sighting.key(other),
         "two chapters sharing a series address are two sightings")

    # AND THE PLATFORM IS NOT IN IT, which is the whole change: the same page under a corrected
    # attribution is the same page.
    s.eq(sighting.key(dict(ROW, plat_name="チャンピオンクロス")), sighting.key(ROW),
         "correcting where we say a chapter is does not make it a chapter nobody saw")

    # A ROW WITH NO ADDRESS KEEPS THE OLD FORM, because there is nothing better to use.
    s.eq(sighting.key({"work": "あ", "ep": "第1話", "plat_name": "P"}), "あ|第1話|P",
         "a release with no address of its own is keyed as it always was")

    # ── THE CARRY ACROSS ──────────────────────────────────────────────────────────────────────
    #
    # THE EARLIEST UNDER ANY SPELLING. The exact old key holds 2026-08-04 and the same chapter sits
    # under a shorter title at 2026-08-02, which is the seed date the caller treats as unknown.
    # Taking the later one made a July chapter August news and moved it out of the July archive.
    s.eq(sighting.carried(LEDGER, ROW), "2026-08-02",
         "the earliest sighting of this chapter under any spelling of its work")
    s.eq(sighting.carried(LEDGER, dict(ROW, plat_name="チャンピオンクロス")), "2026-08-02",
         "and the platform is not part of the match, being the field that changed")

    # ONE PLATFORM UNDER TWO SPELLINGS is the same platform, and the ledger holds both.
    ogyaaa = {"work": "あの子とふたりで", "ep": "第11話", "plat_name": "COMIC OGYAAA!!",
              "url": "https://comic-ogyaaa.com/episode/12207421983966745358"}
    s.eq(sighting.carried(LEDGER, ogyaaa), "2026-08-02",
         "a chapter seen under both spellings of one platform was seen on the earlier day")

    # A CHAPTER NOBODY HAS SEEN CARRIES NOTHING, which is what makes it a new sighting rather than
    # a silently back-dated one.
    s.eq(sighting.carried(LEDGER, {"work": "知らない作品", "ep": "第1話", "plat_name": "P"}), None,
         "an unseen chapter carries no date")
    s.eq(sighting.carried(LEDGER, {"work": "あの子とふたりで", "ep": "第99話",
                                   "plat_name": "COMIC OGYAAA!!"}), None,
         "and a chapter of a known work that is itself new carries none either")

    # THE EPISODE MUST MATCH EXACTLY, or every chapter of a work would inherit the first one's date.
    s.eq(sighting.carried(LEDGER, {"work": "べつの作品", "ep": "第2話", "plat_name": "どこか"}), None,
         "a different chapter is a different sighting")

    # A WORK WHOSE TITLE IS A PREFIX OF ANOTHER'S IS NOT THAT WORK. Any prefix used to match, which
    # this test pinned as a cost: 半熟女子2 took 半熟女子's dates and its chapters were filed months
    # back. A prefix now counts only where the shorter is long enough to have been cut by a capture.
    s.eq(sighting.carried({"半熟女子|第1話|P": "2026-08-02"},
                          {"work": "半熟女子2", "ep": "第1話", "plat_name": "Q"}), None,
         "a sequel whose title extends the first work's does not take its dates")
    long_ = "公爵令嬢の籠絡ミッション魔王との政略結婚が人類最後の切り札ですって魔王が女の子の場合はどう"
    s.eq(sighting.carried({f"{long_}|第1話|P": "2026-01-01"},
                          {"work": long_ + "すればいいのですか", "ep": "第1話", "plat_name": "Q"}),
         "2026-01-01", "while a title a capture cut short still matches its full spelling")
    s.eq(sighting.carried({"あ|第1話|P": "2026-01-01"}, {"work": "", "ep": "第1話", "plat_name": "Q"}),
         None, "and an empty work matches nothing")

    # ── THE INDEX IS THE SAME ANSWER, PRECOMPUTED ─────────────────────────────────────────────
    index = sighting.by_episode(LEDGER)
    s.eq(sighting.carried(LEDGER, ROW, index), sighting.carried(LEDGER, ROW),
         "an index handed in answers as the one built here would")
    s.check("第9話1" in index and "url|" not in "".join(index),
            "and it is built from the old-form keys alone, the new form needing no search")



def renames(s):
    """A chapter renamed at its own address is the chapter already seen."""
    ep1 = "https://comic-walker.com/detail/KC_021305_S/episodes/KC_0213050000200011_E"
    ledger = {f"url|{ep1}|第1話": "2026-10-15",
              f"url|{ep1}|第1話ソラとナデシコ": "2026-11-09",
              "url|https://comic.pixiv.net/works/9380|25": "2026-08-02",
              "url|https://championcross.jp/series/x|": "2026-11-04"}
    row = {"url": ep1, "ep": "第1話 ソラとナデシコ"}
    s.eq(sighting.renamed(ledger, row), "2026-10-15",
         "死神さんと昇天ごはん's 第1話, given its subtitle on 9 November, was seen on 15 October")
    s.check(sighting.renamed(ledger, {"url": ep1, "ep": "第1話"}) >= ledger[f"url|{ep1}|第1話"],
            "the chapter under its first name finds nothing earlier than its own day")
    s.eq(sighting.renamed(ledger, {"url": "https://comic.pixiv.net/works/9380", "ep": "256日前up"}),
         None, "a name that extends a number is another chapter on a shared address")
    s.eq(sighting.renamed(ledger, {"url": "https://championcross.jp/series/x", "ep": "第18話"}), None,
         "an empty name, a work-level row's, matches no chapter")
    s.eq(sighting.renamed(ledger, {"ep": "第1話 ソラとナデシコ"}), None, "a row with no address has none")
    s.eq(sighting.renamed(ledger, {"url": "https://other/e/1", "ep": "第1話ソラとナデシコ"}), None,
         "and a name at another address is another chapter")


def copies(s):
    # ステラ・ステップ's Step.15② was seen on pixiv on 2026-10-28 and its キミコミ copy, which had no
    # sighting of its own, became a late find of 2026-11-25 when pixiv stopped listing it.
    kimi, pixiv = "https://kimicomi.com/series/8acb58b98ca8f", "https://comic.pixiv.net/works/10790"
    ledger = {
        f"url|{pixiv}|step152光の向こうへ": "2026-10-28",
        f"url|{pixiv}|step151光の向こうへ": "2026-10-14",
        f"url|{kimi}|step152": "2026-11-25",
        "url|https://other.example/x|step152": "2026-09-01",
        "ステラステップ|step152|どこか": "2026-08-01",
    }
    works = {kimi: "w00008", pixiv: "w00008", "https://other.example/x": "w09999"}
    idx = sighting.by_work(ledger, works.get)
    s.eq(sorted(idx), ["w00008", "w09999"], "the ledger's addresses are grouped by the work they belong to")
    row = {"url": kimi, "ep": "Step.15②"}
    s.eq(sighting.elsewhere(row, "w00008", idx), "2026-10-28",
         "a chapter seen on another platform of the same work was seen on that day")
    s.eq(sighting.elsewhere({"url": kimi, "ep": "Step.15"}, "w00008", idx), None,
         "a name that continues into a number is another chapter")
    s.eq(sighting.elsewhere({"url": kimi, "ep": "Step.16①"}, "w00008", idx), None,
         "a chapter no other address holds finds nothing")
    s.check("2026-09-01" < sighting.elsewhere(row, "w00008", idx),
            "and another work's earlier step152 is not this chapter")
    s.eq(sighting.elsewhere(row, None, idx), None, "an address the registry does not know finds nothing")
    s.eq(sighting.elsewhere({"url": kimi, "ep": ""}, "w00008", idx), None,
         "an empty name, a work-level row's, matches nothing")
    s.eq(sighting.elsewhere({"url": pixiv, "ep": "Step.15② 光の向こうへ"}, "w00008",
                            sighting.by_work({f"url|{pixiv}|step152光の向こうへ": "2026-10-28"}, works.get)),
         None, "its own address is `renamed`'s question, not this one's")



def renumbers(s):
    """A chapter whose number is written another way at its own address was seen already."""
    ogy = "https://comic-ogyaaa.com/episode/12207421984374790241"
    series = "https://takecomic.jp/series/86c1162f34a04"
    ledger = {f"url|{ogy}|第9話かっこよすぎてどうしよう": "2026-10-16",
              f"url|{ogy}|episode9かっこよすぎてどうしよう": "2026-11-27",
              f"url|{series}|第61話2": "2026-11-14",
              f"url|{series}|第25話": "2026-08-02"}
    s.eq(sighting.renumbered(ledger, {"url": ogy, "ep": "EPISODE 9「かっこよすぎてどうしよう」"}),
         "2026-10-16", "すいかちゃん's EPISODE 9 was seen on 16 October as 第9話")
    s.eq(sighting.renumbered(ledger, {"url": series, "ep": "第61話③"}), None,
         "the next part of a chapter on an address the series shares is another chapter")
    s.eq(sighting.renumbered(ledger, {"url": series, "ep": "256日前up"}), None,
         "a number that continues is another number")
    s.eq(sighting.renumbered(ledger, {"url": series, "ep": "Episode 25"}), "2026-08-02",
         "a bare chapter renumbered is the same chapter")
    s.eq(sighting.renumbered(ledger, {"url": "https://other/e/9", "ep": "episode9かっこよすぎてどうしよう"}),
         None, "and a name at another address is another chapter")
    s.eq(sighting.renumbered(ledger, {"ep": "第9話"}), None, "a row with no address has none")
    s.eq(sighting.renumbered({f"url|{series}|その9": "2026-08-02"}, {"url": series, "ep": "第9話"}),
         "2026-08-02", "その9 is the merge's ninth chapter too, so it is here")
    s.eq(sighting.renumbered({f"url|{series}|第1章": "2026-08-02"}, {"url": series, "ep": "第1話"}),
         None, "an arc and an episode with one number are two things")


def merged_copies(s):
    """A chapter the merge put with a same-named copy elsewhere was seen when the copy was."""
    ichi = {"url": "https://ichicomi.com/episode/12207421984514053355", "ep": "第41話",
            "work": "今日はカノジョがいないから", "plat_name": "一迅プラス"}
    pocket = dict(ichi, url="https://pocket.shonenmagazine.com/episode/41", plat_name="マガポケ")
    route = dict(ichi, url="https://ichicomi.com/title/123:第41話", plat_name="一迅プラス")
    days = dict(ichi, url="https://comic-days.com/episode/12207421984421587282",
                ep="第41話 「仲戯」(1)", plat_name="コミックDAYS")
    days2 = dict(days, url="https://comic-days.com/episode/12207421984421587288",
                 ep="第41話 「仲戯」(2)")
    old = {"url": "", "ep": "第41話", "work": "今日はカノジョがいないから", "plat_name": "旧名"}
    unseen = dict(pocket, url="https://pocket.shonenmagazine.com/episode/unseen")
    ledger = {sighting.key(pocket): "2026-11-18", sighting.key(route): "2026-11-17",
              sighting.key(days): "2026-11-10", sighting.key(days2): "2026-11-19",
              sighting.legacy_key(old): "2026-11-16"}
    s.eq(sighting.merged(ledger, ichi, [pocket]), "2026-11-18",
         "the same chapter under the same name on another platform was seen that day")
    s.eq(sighting.merged(ledger, ichi, [pocket, route]), "2026-11-17",
         "and through another capture route on the same platform, the earliest of them")
    s.eq(sighting.merged(ledger, ichi, [old]), "2026-11-16",
         "a copy remembered under the old key counts")
    moved = dict(pocket, url="https://pocket.shonenmagazine.com/episode/moved")
    s.eq(sighting.merged({sighting.legacy_key(moved): "2026-11-15"}, ichi, [moved]), "2026-11-15",
         "and one with an address, sighted before the ledger keyed on addresses")
    s.eq(sighting.merged(ledger, ichi, [unseen]), None, "a copy never sighted carries nothing")
    s.eq(sighting.merged(ledger, ichi, []), None, "a chapter on one platform has no copies to ask")

    # A BUCKET IS NOT PROOF. The merge keys a whole chapter and its parts alike, and the parts of
    # one chapter alike; none of them is another's copy here.
    s.eq(sighting.merged(ledger, ichi, [days]), None, "a platform's part is not the whole chapter")
    s.eq(sighting.merged(ledger, days2, [days]), None, "nor is one part another")
    s.eq(sighting.merged(ledger, days, [ichi]), None, "nor the whole a part")

    # AN EMPTY NAME ANSWERS NOTHING. The merge keys every empty episode of a work alike, so two
    # sitemap rows of different chapters share a bucket and must not share a date.
    a = {"url": "https://a.example/s/1", "ep": "", "work": "w", "plat_name": "p"}
    b = {"url": "https://a.example/s/2", "ep": "", "work": "w", "plat_name": "p"}
    s.eq(sighting.merged({sighting.key(a): "2026-12-01"}, b, [a]), None,
         "a row with no episode borrows no date from another with none")

    # THE COPIES ARE THE OTHER ROWS IN THE BUCKET, never the row itself.
    bucket = {"sources": [{"_r": ichi}, {"_r": pocket}, {"_r": None}, {}]}
    s.eq(sighting.copies_in(ichi, bucket), [pocket], "a row's copies are the others in its bucket")
    s.eq(sighting.copies_in(ichi, None), [], "and a row the merge did not see has none")

    # ONLY WHILE THE SIGHTING'S MONTH IS OPEN. A closed month is published, and moving a row out of
    # it shows the row twice.
    open_ = dict(ledger, **{sighting.key(ichi): "2026-12-04"})
    s.eq(sighting.open_month_carry(open_, ichi, "2026-12-04", [pocket]), "2026-11-18",
         "a sighting of this month takes its copy's earlier date")
    ogy = "https://comic-ogyaaa.com/episode/9"
    renum = {f"url|{ogy}|第9話かっこよすぎてどうしよう": "2026-12-01",
             f"url|{ogy}|episode9かっこよすぎてどうしよう": "2026-12-04"}
    s.eq(sighting.open_month_carry(renum, {"url": ogy, "ep": "EPISODE 9「かっこよすぎてどうしよう」"},
                                   "2026-12-04", []), "2026-12-01",
         "and so does a chapter whose number was written another way")
    shut = dict(ledger, **{sighting.key(ichi): "2026-11-27"})
    s.eq(sighting.open_month_carry(shut, ichi, "2026-12-04", [pocket]), None,
         "a sighting in a closed month is left where it was published")


if __name__ == "__main__":
    sys.exit(testkit.run(main, __file__))
