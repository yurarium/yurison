#!/usr/bin/env python3
"""build.py's pure predicates: the ones that decide what a row IS.

COVERS = ['build.py']

build.py is 2,700 lines and its main() resists decomposition for reasons recorded in
adapters/lint/shadowing.py. These functions are the parts that can be reached without it, and they
are the parts that classify: a wrong answer here mislabels a work in the reader's interface rather
than crashing anything, so nothing else would catch it.
"""
import importlib.util
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "adapters"))
import testkit

spec = importlib.util.spec_from_file_location(
    "buildmod", pathlib.Path(__file__).resolve().parent / "build.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


def main(s):
    load_names_degrades_whole(s)
    sources_say_where_they_stand(s)
    a_work_out_of_sight_is_held(s)
    # ── A COMPLETE SERIES DOES NOT MAKE THE TRAILING PLATFORM'S CHAPTER THE FINALE ────────────
    #
    # 彼氏の女友達がぐいぐい来る(私に) is carried to 第20話 on カドコミ, whose capture says
    # `status: finished`, and stands at 第10話 on pixivコミック, which published it later than
    # カドコミ published its last. `completed` and `latest` are both keyed on the work's title with
    # no platform in them, so the newest row by DATE was the trailing platform's back catalogue and
    # a reader was told chapter 10 of 20 was the last one.
    later = b.a_later_chapter_exists
    siblings = [{"ep": "第20話　紗優と真央の話"}, {"ep": "第10話 彼氏の女友達とデート(？)する話①"}]
    s.check(later("第10話 彼氏の女友達とデート(？)する話①", siblings),
            "a work holding a higher-numbered chapter has not ended at the lower one")
    s.check(not later("第20話　紗優と真央の話", siblings),
            "and the highest-numbered chapter it holds is still allowed to be the finale")

    # A ROW WITH NO NUMBER ANSWERS FALSE rather than being suppressed by every numbered sibling.
    # `最終話` carries no number and needs none: it matches FINAL_RE and never reaches this test,
    # and answering True here would have made the guard swallow the finales it is not about.
    s.check(not later("最終話", siblings),
            "an unnumbered instalment is not ruled out by its numbered siblings")
    s.check(not later("第10話", []),
            "and a work with no siblings at all has nothing later than its own chapter")

    # AN ENDED SERIES CAN KEEP PUBLISHING. 付き合ってあげてもいいかな ended at 第133話(最終話) on
    # マンガワン and posted TV-adaptation pieces after it, the newest of which was listed as Final.
    after = b.after_stated_finale
    mo = [{"ep": "第133話(最終話)", "pub": "2026-09-04", "plat": "mangaone"},
          {"ep": "第132話", "pub": "2026-09-04", "plat": "mangaone"}]
    s.check(after({"ep": "重大発表！その3", "pub": "2026-11-05", "plat": "mangaone"}, mo),
            "a release after the platform's stated finale comes after the series")
    s.check(not after({"ep": "第133話(最終話)", "pub": "2026-09-04", "plat": "mangaone"}, mo),
            "the finale is not after itself, nor is anything published the same day")
    s.check(not after({"ep": "第130話", "pub": "2026-11-05", "plat": "pixiv"}, mo),
            "and another platform still running behind is publishing instalments")
    seen = {"https://manga-one.com/viewer/70173": "2026-09-06"}
    s.check(after({"ep": "重大発表！その3", "pub": "2026-11-05", "plat": "mangaone",
                   "url": "https://manga-one.com/viewer/70173"}, [], seen),
            "a finale that has left the page still counts, from the day the ledger saw it")
    s.check(not after({"ep": "第132話", "pub": "2026-09-04", "plat": "mangaone",
                       "url": "https://manga-one.com/viewer/70173"}, [], seen),
            "and the chapters published before it was seen are not after it")
    s.check(not after({"ep": "第1話 恋、しちゃいましょうか…？", "pub": "2026-10-24", "plat": "urasunday-com",
                       "url": "https://urasunday.com/title/603"}, [],
                      {"https://urasunday.com/title/603": "2026-09-07"}, "2026-08-16"),
            "nor is an earlier chapter re-listed with a later date, seen before the finale was")

    # A FIRST CHAPTER LISTED AGAIN IS NOT A START. 裏サンデー re-listed 第1話 of a work that began in
    # 2018; the ledger had seen 第127話 at the same address six weeks before.
    seen1 = b.later_chapter_seen_before
    ura = "https://urasunday.com/title/603"
    idx = {ura: [("第1話恋しちゃいましょうか", "2026-08-16"), ("第127話幸福論", "2026-09-14")]}
    s.check(seen1({"ep": "第1話", "pub": "2026-10-24", "url": ura}, [], idx),
            "chapter 1 dated after a later chapter was seen is a re-listing")
    s.check(not seen1({"ep": "第1話", "pub": "2026-09-01", "url": ura}, [], idx),
            "and one dated before any later chapter was seen may still be a start")
    s.check(not seen1({"ep": "第1話", "pub": "2026-10-24", "url": "https://example.jp/new"}, [], idx),
            "and another work's later chapters say nothing about this one")

    # AN ACCESS CHANGE NAMES WHAT CHANGED. マンガワン's re-dated 第127話 was for purchase.
    s.eq(b.access_change_kind({"access_modes": ["purchase"]})[0], "access-change",
         "a paid chapter listed again is an access change and did not become free")
    s.eq(b.access_change_kind({"access_modes": ["free"]})[0], "became-free",
         "while a free one became free")
    s.eq(b.access_change_kind({"became_free": True, "access_modes": []})[0], "became-free",
         "as did one a platform says flipped")

    # A CHAPTER PUT BACK IS NOT NEW. マンガよもんが's page for 鬼売れアイドルが今日も私を推してくる
    # says Chapter.7 to Chapter.24 have ended, and Chapter.4 to 6 came back on 2026-12-21 for four
    # weeks; the opening chapters have been up since 2025-07-01 with no closing day.
    def W(through, *chs):
        return {"withdrawn_through": through,
                "chapters": [dict({"title": t, "updated": d}, **({"free_until": e} if e else {}))
                             for t, d, e in chs]}
    oni = W("Chapter.24　第12話-２", ("Chapter.6　第３話-２", "2026-12-21", "2027-01-18"),
            ("Chapter.4　第２話-２", "2026-12-21", "2027-01-18"),
            ("Chapter.3　第２話-１", "2025-07-01", None),
            ("Chapter.1　第1巻　第１話-１", "2025-07-01", None))
    s.eq(b.relisted_chapters(oni), {"Chapter.6　第３話-２", "Chapter.4　第２話-２"},
         "chapters before one that has ended, up for a time, were put back; the opening chapters "
         "the platform keeps up are not")
    s.eq(b.relisted_chapters(W("Chapter.24　第12話-２",
                               ("Chapter.4　第２話-２", "2026-12-21", "2027-01-18"),
                               ("Chapter.1　第1巻　第１話-１", "2026-12-21", None))),
         {"Chapter.4　第２話-２"}, "and that holds where the platform re-dates its opening too")
    s.eq(b.relisted_chapters(W(None, ("Chapter.4　第２話-２", "2026-12-21", "2027-01-18"))),
         set(), "a page that says nothing has ended puts nothing back")
    s.eq(b.relisted_chapters(W("Chapter.12　第6話-２",
                               ("Chapter.13　第2巻　第７話-１", "2026-12-21", "2027-02-01"))),
         set(), "a running work's newest chapter is new, though its first 第N is a volume")
    s.eq(b.relisted_chapters(W("Chapter.24　第12話-２",
                               ("Chapter.23　第12話-1", "2026-12-21", "2027-01-18"))),
         {"Chapter.23　第12話-1"}, "a part before the last ended one is put back, by its index")
    s.eq(b.relisted_chapters(W("第12話-1", ("第12話-2", "2026-12-21", "2027-01-18"))),
         set(), "without an index, a part of the last ended chapter is not before it")
    s.eq(b.relisted_chapters(W("第12話", ("番外編", "2026-12-21", "2027-01-18"))),
         set(), "a chapter with no number cannot be shown to come before the ended one")
    s.eq([b.chapter_order("第2巻 第3話", "第5話"), b.chapter_order("Chapter.9", "第2話"),
          b.chapter_order("第2巻 第７話", "第6話")], [-1, None, 1],
         "a volume mark is not the chapter, and an index is compared only with an index")
    s.eq([b.web_chapter_terms({"title": "x"}, {"x"}, False),
          b.web_chapter_terms({"title": "y"}, {"x"}, False),
          b.web_chapter_terms({"title": "y"}, {"x"}, True)],
         [("access-change", False), ("chapter", True), ("oneshot", True)],
         "a chapter put back is an access change that does not advance the story")
    s.eq([b.as_held({"title": "x", "updated": "2026-12-21", "access_modes": ["free"]}, {"x"}),
          b.as_held({"title": "y", "updated": "2025-07-01"}, {"x"})],
         [{"title": "x", "access_modes": ["free"]}, {"title": "y", "updated": "2025-07-01"}],
         "and the work holds it undated, keeping its access")
    # BOTH PASSES ASK. The feed's rows and the work's chapters are read in separate loops of
    # `main`, each of which must take the chapters put back out.
    src = pathlib.Path(b.__file__).read_text(encoding="utf-8")
    s.eq([src.count(" = relisted_chapters(w)"), src.count("web_chapter_terms(c, _put_back"),
          src.count("as_held(c, _returned)")], [2, 1, 1],
         "the Updates rows and the work's chapters both ask which chapters were put back")

    # A §2 REBUTTAL KEEPS THE WORK AND TAKES IT OUT OF THE LISTING. `out` is a source disagreeing
    # with a source; `marginal` is the operator declining to decide. Neither is deletion, and the
    # two are kept apart because they mean different things.
    _reb = b.rebuttals()
    s.check(isinstance(_reb, dict), "rebuttals() reads the file into a map")
    if _reb:
        s.check(set(_reb.values()) <= {"rebutted", "marginal"},
                "a disposition is one of the two the interface knows")
        s.check(all(k.startswith("w") for k in _reb),
                "every entry names a work identifier, so nothing is matched on a title")

    # SKIPPED SLOTS. 休載イラスト is a publisher posting art instead of a chapter. Counted as
    # chapters they inflated 19 works and let a notice become a work's `latest`.
    s.check(b.is_skipped_slot("休載イラスト"), "a hiatus illustration is a skipped slot")
    s.check(b.is_skipped_slot("[休載イラスト11]オトメの帝国"),
            "a numbered hiatus illustration is still a skipped slot")
    s.check(b.is_skipped_slot("休載のお知らせ"), "a hiatus announcement is a skipped slot")
    s.check(b.is_skipped_slot("今週はお休みです"), "a stated weekly break is a skipped slot")

    # The counter-cases that decided the rule. Five of nine お休み matches in the corpus are STORY
    # titles; keying on お休み alone would have filed them all as announcements.
    s.check(not b.is_skipped_slot("第８３話　エリザベートお休み中"),
            "a numbered chapter about a rest is a chapter")
    s.check(not b.is_skipped_slot("第20話 前編　ルイくんのお休み"),
            "a numbered chapter naming a day off is a chapter")
    s.check(not b.is_skipped_slot("#14 #お休みしゅる"), "a hash-numbered chapter is a chapter")
    s.check(not b.is_skipped_slot("第25話　ルイくんの友達がお休みの日"),
            "and again with the number later in the title")
    s.check(not b.is_skipped_slot("第1話"), "an ordinary chapter is not a skipped slot")
    s.check(not b.is_skipped_slot(""), "an empty title is not a skipped slot")
    s.check(not b.is_skipped_slot(None), "None does not raise")


    # ── THE RESOLVER'S ROWS, DROPPED PER CHAPTER RATHER THAN PER WORK ────────────────────────────
    #
    # WHAT A READER SAW. 運命は役に立たない showed "a chapter arrived today" in the works list and
    # nothing at all in the updates feed on 2026-08-16. 花とゆめ+'s own pass read the work's page
    # and returned fourteen chapters ending at 12話; the catch-all resolver read the same page and
    # returned fifteen, ending at 13話 published that morning. Keyed on the WORK, this rule took the
    # dedicated pass covering the work as licence to drop every resolver row for it, including the
    # one chapter that pass had missed. Four chapters were being deleted this way, on four
    # platforms, and nothing counted them because the drop is what the rule is for.
    ADAPTER = {"work": "運命は役に立たない", "plat": "hanayume", "ep": "12話",
               "url": "https://hanayume.com/series/ca4ef0eb47ea3",
               "access_modes": ["purchase"]}
    RESOLVER = {"work": "運命は役に立たない", "plat": "remaining", "ep": "13話",
                "url": "https://hanayume.com/series/ca4ef0eb47ea3", "access_modes": []}
    kept = b.resolver_superseded([ADAPTER, RESOLVER, dict(RESOLVER, ep="12話")])
    s.eq([r["ep"] for r in kept if r["plat"] == "remaining"], ["13話"],
         "a chapter only the resolver saw survives, and its copy of a read chapter does not")
    s.eq(len([r for r in kept if r["plat"] != "remaining"]), 1,
         "and the adapter's own row is never what gets dropped")

    # THE REASON THE RULE EXISTS, UNCHANGED. コミックFUZ's adapter holds every chapter with a price
    # and a free_from date; the resolver held the same chapters dateless-in-substance and labelled
    # with whichever list named the work. Those are the same chapters, so they still go.
    FUZ = [{"work": "一畳間まんきつ暮らし！", "plat": "comicfuz", "ep": f"第{i}話",
            "url": "https://comic-fuz.com/manga/1", "access_modes": ["purchase"]}
           for i in range(1, 5)]
    THIN = [{"work": "一畳間まんきつ暮らし！", "plat": "remaining", "ep": f"第{i}話",
             "url": "https://comic-fuz.com/manga/1", "access_modes": []} for i in range(1, 5)]
    s.eq(len(b.resolver_superseded(FUZ + THIN)), 4,
         "every resolver row for a chapter the adapter read is dropped, as before")

    # AND COVERAGE IS PER HOST. The same work on another platform is another reading, so a resolver
    # row there is not superseded by an adapter that never saw that page.
    ELSEWHERE = dict(RESOLVER, ep="12話", url="https://manga-park.com/title/101442")
    s.eq(len(b.resolver_superseded([ADAPTER, ELSEWHERE])), 2,
         "an adapter on one host does not answer for a chapter on another")

    # A ROW THE ADAPTER READ WITHOUT AN ACCESS STATE STATES NOTHING ABOUT COVERAGE, which is the
    # existing condition and is kept: a sitemap-thin row must not silence the resolver.
    s.eq(len(b.resolver_superseded([dict(ADAPTER, ep="13話", access_modes=[]), RESOLVER])), 2,
         "an adapter row with no access state does not supersede anything")


    # ── TWO ADDRESSES FOR ONE TITLE IN ONE CAPTURE ARE TWO PAGES ───────────────────────────────
    #
    # マガポケ lists 怨霊日和 at title/03125, the 【読み切り版】 short serial, and at title/03338, the
    # serialisation. One capture naming both is the platform listing two pages; one page reached by
    # two address forms is the other case, and it never puts both forms in one capture.
    two = [{"work_title": "怨霊日和", "url": "https://pocket.shonenmagazine.com/title/03125"},
           {"work_title": "怨霊日和", "url": "https://pocket.shonenmagazine.com/title/03338/"},
           {"work_title": "別の作品", "url": "https://pocket.shonenmagazine.com/title/00001"}]
    s.eq(b.same_site_addresses(two),
         {"https://pocket.shonenmagazine.com/title/03125", "https://pocket.shonenmagazine.com/title/03338"},
         "a title one capture lists at two work addresses is split by address")
    one_page = [{"work_title": "怨霊日和", "url": "https://pocket.shonenmagazine.com/title/03125/episode/1"},
                {"work_title": "怨霊日和", "url": "https://pocket.shonenmagazine.com/title/03125?x=1"}]
    s.eq(b.same_site_addresses(one_page), set(),
         "and two forms of one work's address in a capture are still one page")
    s.eq(b.same_site_addresses([
        {"work_title": "最恐呪物令嬢", "url": "https://younganimal.com/series/060a6130e55b2"},
        {"work_title": "最恐呪物令嬢", "url": "https://younganimal.com/episodes/24a3e6bcb998e"}]), set(),
         "nor is a work's series page beside one of its episodes")

    # ── ANYTHING STARTING AT CHAPTER 1 IS THE START OF A RUN ───────────────────────────────────
    s.check(b.starts_a_run([{"title": "第1話"}]), "a lone 第1話 is a launch, not an import")
    s.check(b.starts_a_run([{"title": "第1話"}, {"title": "第2話"}]), "and so is a launch of two")
    s.check(not b.starts_a_run([{"title": f"第{k}話"} for k in range(1, 4)]),
            "three instalments on arrival is a back catalogue, whatever it starts with")
    s.check(not b.starts_a_run([{"title": "第5話"}]), "a run already under way is not starting")
    s.check(not b.starts_a_run([{"title": "読み切り"}]), "an unnumbered chapter says nothing")
    s.check(not b.starts_a_run([{"title": "第1話"}], stated=40),
            "and a first chapter of a run the platform says is forty long is a sample of it")
    s.check(not b.starts_a_run([{"title": "第1話", "date_stamped": True}]),
            "nor is a lone 第1話 on a date its own source reads as an import")

    # ── A WORK'S OWN TITLE AT ONE ADDRESS ───────────────────────────────────────────────────────
    s.eq(b.title_at("https://pocket.shonenmagazine.com/title/03125/episode/433732"),
         "怨霊日和【読み切り版】", "a chapter under the 読み切り版's page takes the page's own title")
    s.eq(b.title_at("https://pocket.shonenmagazine.com/title/03338"), None,
         "and the serialisation, which shares the shorter title, is left as its sources name it")

    # ── A SHORT VERSION FOLLOWED BY ITS SERIALISATION IS DONE ───────────────────────────────────
    def rows():
        return {"w00336": {"work": "怨霊日和", "state": "slow", "latest": "2026-03-11"},
                "w03314": {"work": "怨霊日和", "state": "active", "latest": "2026-10-07"}}
    rel = [{"a": "w00336", "b": "w03314", "precedes": "w00336"}]
    got = rows()
    s.eq(b.mark_continued(got, rel, lambda i: i), 1, "the earlier version is marked")
    s.eq(got["w00336"]["state"], "completed", "a short serial continued as a serialisation is done")
    s.check("w03314" in got["w00336"]["completed_basis"], "and its basis names what it became")
    s.eq(got["w03314"]["state"], "active", "the serialisation itself is left alone")
    got = rows(); got["w00336"]["state"] = "oneshot"
    s.eq(b.mark_continued(got, rel, lambda i: i), 0, "a one-shot is already done and keeps saying so")
    got = rows(); got["w03314"]["latest"] = "2026-03-01"
    s.eq(b.mark_continued(got, rel, lambda i: i), 0,
         "nothing is marked where the later work has not published since the earlier one stopped")
    got = rows()
    s.eq(b.mark_continued(got, [{"a": "w00336", "b": "w03314"}], lambda i: i), 0,
         "and nothing where the registry states no order")

    # ── A CHAPTER ITS PLATFORM HAS WITHDRAWN SAYS SO ──────────────────────────────────────────────
    lists = [{"works": [{"work_title": "なとりとしずは", "chapters": [
        {"title": "第9話 静羽と夢芽", "url": "https://www.sunday-webry.com/episode/9", "withdrawn": True},
        {"title": "10話", "url": "https://www.sunday-webry.com/episode/10",
         "access_modes": ["free"]}]}]}]
    rows = [{"work": "なとりとしずは", "ep": "第9話 静羽と夢芽", "url": "https://www.sunday-webry.com/episode/9"},
            {"work": "なとりとしずは", "ep": "第9話 静羽と夢芽", "url": "https://elsewhere.example/9"},
            {"work": "なとりとしずは", "ep": "第10話 期待", "url": "https://www.sunday-webry.com/episode/10"},
            {"work": "なとりとしずは", "ep": "第9話 静羽と夢芽", "access_modes": ["purchase"]}]
    b.access_from_lists(rows, lists)
    s.eq([r.get("access_modes") for r in rows],
         [["withdrawn"], ["withdrawn"], ["free"], ["purchase"]],
         "the list's state reaches a row with none, by address where the list titles it otherwise, "
         "and a row stating its own access keeps it")

    # ── A FEED CAN LIST AN EPISODE BEFORE IT OPENS ─────────────────────────────────────────────────
    lists = [{"platform": "mangatime-square", "works": [{"work_title": "ニセアイホンアイ", "chapters": [
        {"title": "第4話", "updated": "2026-08-28", "url": "https://m.example/episode/4"},
        {"title": "第5話", "updated": "2026-09-25", "url": "https://m.example/episode/5"}]}]}]
    rows = [{"plat": "mangatime-square", "work": "ニセアイホンアイ", "ep": "第4話", "pub": "2026-08-06",
             "conf": "reported", "url": "https://m.example/episode/4"},
            {"plat": "mangatime-square", "work": "ニセアイホンアイ", "ep": "第6話", "pub": "2026-08-06",
             "conf": "low", "url": "https://m.example/episode/6"},
            {"plat": "mangatime-square", "work": "ニセアイホンアイ", "ep": "第7話", "pub": "2026-08-06",
             "conf": "reported", "url": "https://m.example/episode/7"},
            {"plat": "mangatime-square", "work": "他の作品", "ep": "第1話", "pub": "2026-08-06",
             "conf": "low", "url": "https://m.example/episode/99"}]
    b.against_lists(rows, lists)
    s.eq([(r["ep"], r["pub"]) for r in rows],
         [("第4話", "2026-08-28"), ("第7話", "2026-08-06"), ("第1話", "2026-08-06")],
         "a chapter takes the day it opened, a doubted one the list lacks goes, and the rest stay")

    # ── AN ADAPTER'S MODULE NAME IS NOT A SOURCE'S NAME ──────────────────────────────────────────
    #
    # `sourced_from` is rendered in the work page's "Other data" table, and a pass that reads many
    # hosts is named by the row's own address. Where the address resolves, or where the work runs in
    # exactly one place, that place is the answer.
    s.eq(b.source_named("ichijinsha"), "一迅社", "a pass that reads one site is named for the site")
    s.eq(b.source_named("nicovideo"), "ニコニコ漫画",
         "and so is the episode-list pass, whose file states its source as the module")
    s.eq(b.source_named("comparators", None, {}, ("マガポケ",)), "マガポケ",
         "and a single-platform work says where the pass must have read it")

    # TWO PLATFORMS AND NO ADDRESS IS GENUINELY AMBIGUOUS, and what it may not do is fall back to
    # the module name. 怪獣ロマンティクス runs on マガポケ and pixivコミック and carries one
    # `comparators` row, so nothing can say WHICH comparator claimed it, and the reader was shown
    # the name of the pass. Not guessing which is right; printing the adapter because we cannot is
    # the part `no source a reader sees is an adapter` was failing on.
    s.eq(b.source_named("comparators", None, {}, ("マガポケ", "pixivコミック")),
         "a comparator listing",
         "an unresolvable row says what kind of source it was, not which module fetched it")
    mods = {p.name for p in (pathlib.Path(__file__).resolve().parent / "adapters").iterdir()
            if p.is_dir() and not p.name.startswith(("_", "."))}
    for key in b.GENERIC_ADAPTER:
        s.check(b.GENERIC_ADAPTER[key] not in mods,
                f"what {key!r} falls back to is not itself the name of an adapter")

    # EPISODE NUMBERING drives new-series against new-chapter, and a wrong answer tells a reader to
    # expect a second chapter that does not exist.
    s.eq(b.ep_number("第1話"), 1, "a numbered first chapter")
    s.eq(b.ep_number("第12話"), 12, "a later chapter")
    s.eq(b.ep_number("１２話"), 12, "full-width digits count the same")
    s.eq(b.ep_number("【第24回角川漫画新人大賞】入選"), None,
         "a prize citation is not a chapter number, as stated_chapter_number already says")
    s.eq(b.ep_number("三姉妹の日常 第五話"), 5, "and a kanji chapter number is the one after 第")
    s.check(b.ep_number("読切") is None, "a one-shot has no episode number")
    s.check(b.ep_number("休載イラスト") is None, "a notice has no episode number")

    # WORK NORMALISATION decides identity across platforms. Getting it wrong either splits one work
    # into two rows or merges two works into one.
    s.eq(b.norm_work("ＹＵＲＩ"), b.norm_work("yuri"), "width and case fold together")
    s.eq(b.norm_work("百合 の 花"), b.norm_work("百合の花"), "internal spacing is not identity")
    s.ne(b.norm_work("百合"), b.norm_work("薔薇"), "different works stay distinct")
    s.eq(b.norm_work(None), "", "None normalises rather than raising")

    # EXTRAS ARE CONTENT. おまけ and 番外編 are instalments a reader follows the series for, so they
    # must not be swept in with notices. This is why a completed series can still publish.
    s.check(b.EXTRA_RE.search("おまけの１５話"), "おまけ is an extra")
    s.check(b.EXTRA_RE.search("番外編"), "番外編 is an extra")
    s.check(not b.NON_STORY_RE.search("おまけの１５話"), "an extra is not filed as a notice")

    # FINALES. A series is `completed` on the strength of this, so a false positive retires a
    # running work and a false negative leaves a finished one looking abandoned.
    s.check(b.FINAL_RE.search("最終話"), "最終話 is a finale")
    s.check(b.FINAL_RE.search("最終回"), "最終回 is a finale")
    s.check(not b.FINAL_RE.search("第2話"), "an ordinary chapter is not a finale")

    # PRIZE ENTRIES. 【第28回角川漫画新人大賞】佳作 is a citation where a chapter name goes, and the
    # 28 is the twenty-eighth CONTEST. ep_number read it as a chapter number, so four works were
    # filed as later chapters of series that do not exist.
    s.check(b.is_prize_entry("【第28回角川漫画新人大賞】佳作"), "a bracketed citation is an entry")
    s.check(b.is_prize_entry("カドマンGP受賞作"), "a title that is only an award is an entry")
    s.check(b.is_prize_entry("ライオンと不時着(第17回NC佳作)"),
            "the bracket may sit at the end")

    # The counter-cases, which a keyword list got wrong four times in ten across 11,201 names.
    s.check(not b.is_prize_entry("第11話 2021年12月29日 東京大賞典(GⅠ)"),
            "大賞 inside 大賞典 is a horse race, and the chapter is numbered")
    s.check(not b.is_prize_entry("第23話①：歌唱コンテスト"),
            "a chapter about a singing contest is a chapter")
    s.check(not b.is_prize_entry("第1回 強豪校から来た転校生。最後のコンクールで"),
            "a competition as the story's subject is not a citation")
    s.check(not b.is_prize_entry("第1話"), "an ordinary chapter is not an entry")
    s.check(not b.is_prize_entry(""), "an empty title is not an entry")

    # 回 numbers both contests and chapters, so it must not decide either way. This is why the
    # prize rule uses its own narrower counter rather than CHAPTER_NUM_RE.
    s.check(b.UNAMBIGUOUS_CHAPTER.search("第1話"), "話 counts chapters")
    s.check(not b.UNAMBIGUOUS_CHAPTER.search("第28回"), "回 alone does not")
    s.check(b.CHAPTER_NUM_RE.search("第28回"),
            "while the skipped-slot counter does accept 回, which is why they are separate")

    # TRIAL PREVIEWS. 【試し読み】あんすこ［Are you "mine"？］ is a preview of a printed anthology.
    # The bracketed part is a real work by a real author, so splitting it out is right; what is on
    # the web is a sample, not a serialisation. Keeping only the first half of that put 28 previews
    # in the works list and 13 in the feed.
    got = b.anth_parts('【試し読み】白玉もち［貝合わせ］')
    s.eq(got, ('白玉もち', '貝合わせ', True), "a preview yields author, title, and that it IS one")

    # A 読切 instalment is NOT a preview. Same shape, different marker, and it must keep its place
    # in the feed, or the fix would remove real one-shots along with the samples.
    s.eq(b.anth_parts('【読切】白玉もち［貝合わせ］'), ('白玉もち', '貝合わせ', False),
         "a 読切 instalment is an anthology entry that is not a preview")

    # The other shape a container uses, which carries no marker at all.
    got2 = b.anth_parts('漫画：東雲水生 ある日の話')
    s.check(got2 and got2[0] == '東雲水生', "the author-prefixed shape is read")
    s.check(got2 and got2[2] is False, "and is not a preview")

    s.check(b.anth_parts('第1話') is None, "an ordinary chapter is not an anthology entry")
    s.check(b.anth_parts('') is None, "an empty title is not one")
    s.check(b.anth_parts(None) is None, "None does not raise")

    # A two-part instalment stays one work, or a 読切 in two halves becomes two works.
    two = b.anth_parts('【読切】白玉もち［貝合わせ（前編）］')
    s.eq(two and two[1], '貝合わせ', "a 前編 marker is stripped from the title")

    # Hiatus freshness has to be a real window, or an attested pause either never applies or never
    # decays back to the observed ladder.
    s.check(0 < b.HIATUS_FRESH_DAYS <= 365, "the hiatus window is a sane number of days")

    # FOLDING TITLES TOGETHER. Two spellings of one title must not let iteration order decide
    # which name ships. 彼氏の女友達がぐいぐい来る(私に) is held with both bracket widths, and a
    # curated translation on one of them was dropped on the way to the page by a dict
    # comprehension, with nothing reporting a problem.
    import unicodedata
    fold = lambda t: unicodedata.normalize("NFKC", t or "").replace(" ", "")
    rich = {"en": "Keeps Coming On Strong (At Me)", "basis": "translated"}
    bare = {"basis": "romaji"}
    first = b.fold_map({"来る(私に)": rich, "来る（私に）": bare}, fold)
    second = b.fold_map({"来る（私に）": bare, "来る(私に)": rich}, fold)
    s.eq(first[0], second[0], "the surviving record does not depend on which spelling came first")
    s.eq(first[0]["来る(私に)"]["en"], rich["en"], "and it is the one carrying the English name")
    s.eq(first[1], [("来る(私に)", 1)], "the collision is reported rather than passed over")
    s.eq(b.fold_map({"球詠": bare}, fold)[1], [], "a title held once reports no collision")
    # WHICH RECORD ANSWERS IS `names/fold`'s AND IS TESTED THERE, since STORE-PLAN §6 needed the
    # store to reach the same answer and a rule with two implementations has none. What is asserted
    # here is that the build still asks it, which is what the collision above is about.
    s.eq(b.fold_map({"球詠": bare}, fold)[2], {"球詠": "球詠"},
         "and the fold says whose record the entry it keeps was rendered from")

    # PLATFORM HISTORY. Two file shapes, and the second was silently dropped: a file assembled
    # across platforms leaves the top-level platform_name empty and names it on each work instead,
    # so every work in it keyed on the empty string and matched no claim. 28 claims read as
    # untraced while their evidence sat on disk, one of them in a file called claim-resolved.yaml.
    import tempfile, yaml as _yaml
    with tempfile.TemporaryDirectory() as d:
        one = pathlib.Path(d) / "filewide.yaml"
        one.write_text(_yaml.safe_dump({"platform_name": "COMIC FUZ", "works": [
            {"work_title": "\u7403\u8a60", "chapters": [{"updated": "2026-07-10"},
                                                          {"updated": "2026-07-17"}]}]},
            allow_unicode=True))
        two = pathlib.Path(d) / "mixed.yaml"
        two.write_text(_yaml.safe_dump({"platform_name": "", "works": [
            {"work_title": "A", "platform_name": "\u7af9\u30b3\u30df",
             "chapters": [{"updated": "2026-07-01"}]}]}, allow_unicode=True))
        h = b.load_platform_history([str(one), str(two)])
        s.eq(sorted(h[(b.norm_work("\u7403\u8a60"), b.norm_work("COMIC FUZ"))]),
             ["2026-07-10", "2026-07-17"], "a file naming its platform once is read")
        s.check((b.norm_work("A"), b.norm_work("\u7af9\u30b3\u30df")) in h,
                "and so is a file that names the platform on each work")
        s.eq(b.load_platform_history([]), {}, "no files is an empty history, not a crash")

        # A work in two files keeps the fuller history: the denial branch asks how much we hold,
        # and a thin copy displacing a full one turns a refutable claim back into an open one.
        thin = pathlib.Path(d) / "thin.yaml"
        thin.write_text(_yaml.safe_dump({"platform_name": "COMIC FUZ", "works": [
            {"work_title": "\u7403\u8a60", "chapters": [{"updated": "2026-07-10"}]}]},
            allow_unicode=True))
        for order in ([str(one), str(thin)], [str(thin), str(one)]):
            got = b.load_platform_history(order)[(b.norm_work("\u7403\u8a60"),
                                                  b.norm_work("COMIC FUZ"))]
            s.eq(len(got), 2, "the fuller history survives whichever file is read first")

    # WHAT REACHES THE READER AS NOTHING, AND WHY. A row with no chapters is not always a gap in
    # our fetching: 44 of them were finished states wearing the same face, sitting in the web list
    # as work somebody might go and do. Each kind is decided by data rather than by a title.
    import tempfile, yaml as _yaml
    with tempfile.TemporaryDirectory() as d:
        kf = pathlib.Path(d) / "chapters.yaml"
        kf.write_text(_yaml.safe_dump({"works": [
            {"work_title": "shelf", "status": "unknown", "chapters": []},
            {"work_title": "running", "status": "ongoing", "chapters": []},
        ]}, allow_unicode=True))
        src = pathlib.Path(d) / "src"; src.mkdir()
        (src / "a.yaml").write_text(_yaml.safe_dump({"works": [
            {"work_title": "taster", "chapters": [
                {"title": "\u3010\u8a66\u3057\u8aad\u307f\u3011\u767d\u7389\u3082\u3061"
                          "\uff3b\u8c9d\u5408\u308f\u305b\uff3d"}]},
            {"work_title": "collection", "chapters": [
                {"title": "\u6f2b\u753b\uff1a\u72ac\u4e95\u3042\u3086 \u541b\u306f\u5149(\u524d\u7de8)"}]},
            {"work_title": "ordinary", "chapters": [{"title": "\u7b2c1\u8a71"}]},
        ]}, allow_unicode=True))
        K = {"platform": "\u30ab\u30c9\u30b3\u30df"}
        rows = [{"work": "shelf", "chapters": 0, "sources": [K]},
                {"work": "running", "chapters": 0, "sources": [K]},
                {"work": "elsewhere", "chapters": 0, "sources": [K, {"platform": "\u7af9\u30b3\u30df"}]},
                {"work": "taster", "chapters": 0, "sources": [{"platform": "P"}]},
                {"work": "collection", "chapters": 0, "sources": [{"platform": "P"}]},
                {"work": "ordinary", "chapters": 0, "sources": [{"platform": "P"}]},
                {"work": "shelf", "chapters": 9, "sources": [K]}]
        got = b.set_aside(rows, str(kf), str(src))
        s.check("shop listing" in (got.get("shelf") or ""),
                "a カドコミ listing with no episodes and no status is set aside, and says why")
        s.check("running" not in got, "a work the platform says it is serialising is not")
        s.check("elsewhere" not in got,
                "nor one we hold anywhere else: the claim is about what WE hold")
        s.check("\u8a66\u3057\u8aad\u307f" in (got.get("taster") or ""),
                "an anthology that is samples throughout is set aside as one")
        s.check("own authors" in (got.get("collection") or ""),
                "and one whose stories are filed under their own authors, separately")
        s.check("ordinary" not in got,
                "a work with ordinary chapters we simply failed to attach is left alone, "
                "because that IS a gap in our fetching")
        s.eq(b.set_aside([], str(kf), str(src)), {}, "no works is an empty answer, not a crash")

    # A BASIS MUST EXPLAIN THE STATE BEING PUBLISHED. `state` is read off the best row and these
    # used to take the first basis any row carried, so はなにあらし published `active`, its last
    # chapter a month old, above a sentence saying no chapter had appeared for 2946 days: one
    # platform holds 169 chapters ending last month, another holds 3 ending in 2018.
    best = {"state": "active", "state_basis": None}
    rows = [best, {"state": "dormant", "state_basis": "silent for 2946 days"}]
    s.eq(b._basis_of(best, rows, "state_basis"), None,
         "a basis from a row that disagrees about the state is not borrowed")
    agrees = [best, {"state": "active", "state_basis": "a chapter last month"}]
    s.eq(b._basis_of(best, agrees, "state_basis"), "a chapter last month",
         "one from a row that agrees is")
    own = {"state": "active", "state_basis": "its own reason"}
    s.eq(b._basis_of(own, [own] + rows, "state_basis"), "its own reason",
         "and the row's own basis wins over any other")
    s.eq(b._basis_of({"state": "slow"}, [], "completed_basis"), None,
         "no rows is no basis, not a crash")

    # SILENCE IS NOT TESTIMONY. Import stamps are found per file by spotting a run of instalments
    # sharing a timestamp, so a file holding one chapter of a work cannot see one and never reports
    # one. Reading that inability as an observation let sitemap-magapoke.yaml, holding a single
    # chapter of ハロー、メランコリック！ at 2021-11-11, overturn the stamp two files holding all 40
    # chapters agreed on. The work read `dormant` off the day the publisher loaded it, and showed
    # 【track1】, its first chapter, as its newest.
    # HOW LONG A WORK IS AND WHEN IT LAST PUBLISHED ARE TWO QUESTIONS. The row chosen to answer the
    # second is chosen for its dates, and the source with the best dates is routinely not the one
    # holding the most chapters. ナメられたくないナメカワさん published as 29 chapters because
    # コミックDAYS watched its run end, while 一迅プラス holds all 77.
    s.eq(b.best_known_length([{"chapters": 29}, {"chapters": 77}]), 77,
         "the work is as long as the best-informed source says")
    s.eq(b.best_known_length([{"chapters": 121}, {"chapters": 14}]), 121,
         "and sources are never summed, because they describe one story")
    s.eq(b.best_known_length([]), 0, "no rows, no length")
    s.eq(b.best_known_length([{}]), 0, "and a row with no count contributes none")

    s.check(not b.can_testify([{"title": "第1話", "updated": "2021-11-11"}]),
            "one chapter cannot tell an import from a publication")
    s.check(not b.can_testify([{"updated": "2021-11-11"}] * 40),
            "and neither can forty that all share one date, which is the signature itself")
    s.check(b.can_testify([{"updated": "2021-11-11"}, {"updated": "2021-11-18"}]),
            "two distinct dates is a source that watched something happen")
    s.check(not b.can_testify([]), "no chapters, nothing to say")
    s.check(not b.can_testify([{"title": "第1話"}, {"title": "第2話"}]),
            "and chapters carrying no date at all say nothing either")

    # Aliases resolve one work written two ways, and leave everything else alone.
    s.eq(b.work_alias("念願の悪役令嬢(ラスボス)の身体を手に入れたぞ!"),
         "念願の悪役令嬢の身体を手に入れたぞ!",
         "マガポケ's ruby gloss in the title names the work コミックDAYS carries without it")
    s.eq(b.work_alias("超深宇宙より愛をこめて【読み切り版】"), "超深宇宙より愛をこめて【読み切り版】",
         "a one-shot beside its serialisation is NOT the same work and is not aliased")
    s.eq(b.work_alias("citrus+"), "citrus+", "and a sequel keeps its own title")
    # A PLATFORM'S DATE FOR A WHOLE WORK IS FILED WHERE IT IS ASKED FOR. ニコニコ漫画 spells it
    # 鈴木りつ短編集考幻学入門 and the row reads it under the canonical 鈴木りつ短編集.
    s.eq(b.work_level_key("鈴木りつ短編集考幻学入門", "ニコニコ漫画"),
         b.work_level_key("鈴木りつ短編集", "ニコニコ漫画"),
         "an aliased spelling and its canonical title file one work-level date")
    s.check(b.work_level_key("鈴木りつ短編集", "ニコニコ漫画") != b.work_level_key("鈴木りつ短編集", "カドコミ"),
            "and one platform's date is not another's")

    # THE FOOTER CITES THE RELEASE THE RECORDS STATE, compared as a version and not as text.
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        for name, tag in (("a", "1.2.9"), ("b", "1.2.21"), ("c", None)):
            (pathlib.Path(d) / f"{name}.yaml").write_text(
                f'source_version: "{tag}"\n' if tag else "source: madb\n")
        s.eq(b.madb_release(sorted(str(p) for p in pathlib.Path(d).iterdir())), "1.2.21",
             "the newest release any record states, 1.2.21 above 1.2.9")
    s.eq(b.madb_release([]), None, "and none where no record states one")

    # A PARTIAL LISTING READ AFTER A CLAIM MAY SAY WE LOOKED, and never says more.
    s.check(b.quiet_listing((["2026-09-07"], "2026-10-31"), "2026-10-08"),
            "a listing read after the claim, showing nothing near it, is a look that found nothing")
    s.check(not b.quiet_listing((["2026-10-06"], "2026-10-31"), "2026-10-08"),
            "while a chapter within a week of the claim is not silence")
    s.check(not b.quiet_listing((["2026-09-07"], "2026-10-01"), "2026-10-08"),
            "and a listing read before the claim cannot speak to it")
    s.check(not b.quiet_listing(None, "2026-10-08"), "and no listing is no look")
    import tempfile as _tf
    _d = pathlib.Path(_tf.mkdtemp()) / "works.yaml"
    _d.write_text("platform_name: ニコニコ漫画\nretrieved: 2026-10-31\nworks:\n"
                  "  - work_title: ささやくように恋を唄う\n"
                  "    url: https://manga.nicovideo.jp/comic/56012\n"
                  "    updated: '2021-12-16'\n    chapters:\n      - title: 第1話\n",
                  encoding="utf-8")
    _got = b.load_partial_listings([str(_d)])
    s.eq(list(_got.values()), [(["2021-12-16"], "2026-10-31")],
         "a work's own last-update date counts where its chapters carry none, with the day read")

    # A ROW WHOSE NEWEST CHAPTER IS NO ANCHOR JOINS ITS WORK BY THE FEED IT WAS READ FROM.
    reg = {"web:https://comic-seasons.com/atom/series/1": "w03271",
           "web:https://comic-seasons.com/episode/9": "w00391"}
    serial = {"url": "https://comic-seasons.com/episode/5",
              "feed_url": "https://comic-seasons.com/atom/series/1"}
    s.eq(b.group_identity(serial, reg), "w03271",
         "a serial whose 番外編 the registry has never seen is still the work its feed anchors")
    s.eq(b.group_identity(dict(serial, url="https://comic-seasons.com/episode/9"), reg), "w00391",
         "and a headline the registry knows answers first")
    s.eq(b.group_identity({"url": "https://comic-seasons.com/episode/5"}, reg), None,
         "and a row neither address resolves keeps no identifier")

    # AN UNDATED WORK STILL SAYS WHERE, which is what DEFINITIONS §6's scope test actually asks.
    # This returned `venue: None` on 1,209 records whose sources all named a publisher.
    fp = b.undated_publication({"venue": "ナンバーナイン", "date_basis": "no-print-edition"})
    s.eq(fp["venue"], "ナンバーナイン", "the venue the source stated survives having no date")
    # AND THE COUNTRY IS EMPTY UNLESS SOMETHING ATTESTS IT. This asserted "JP", against a line that
    # read `base.get("first_publication_country") or "JP"`, so the test could only ever agree with
    # the constant. §6 makes this field the inclusion test and the sources here catalogue the
    # Japanese EDITION, which is the one thing that cannot tell a translation from an original.
    s.eq(fp["country"], None, "the country is empty where the caller establishes none")
    s.eq(fp["country_basis"], "japanese-edition-catalogued",
         "and the record says the scope test has not run rather than pretending it passed")
    s.eq(fp["date"], None, "the date stays null rather than being filled from anything nearby")
    s.eq(fp["date_basis"], "no-print-edition", "and the record says which silence it is in")
    s.eq(fp["venue_type"], "digital-imprint", "typed from the basis, not guessed from the venue")
    s.eq("Digital-only" in fp["note"], True, "with the sentence that explains the term")

    # THE FOUR SILENCES ARE FOUR ANSWERS. Flattening them to one is what this replaced: a work on a
    # print imprint that dates its other books is unresolved, and a digital-only label is finished
    # work. Only the second is complete as it stands, and the field is how anyone tells them apart.
    # It can still gain a print date, by a capture finding a printing that did not exist when the
    # row was written, which is a different event from resolving a gap.
    s.ne(b.undated_publication({"date_basis": "no-print-date-stated"})["note"], fp["note"],
         "an unexplained silence does not read as an explained one")
    s.eq(b.undated_publication({"date_basis": "no-print-date-stated"})["venue_type"], "imprint",
         "and it claims no format it has not established")

    # A source that said nothing about why still has to say that much.
    bare = b.undated_publication({"publisher": "某社"})
    s.eq(bare["date_basis"], "no-date-attested", "no stated reason is itself the stated reason")
    s.eq(bare["venue"], "某社", "and the publisher answers for the venue where nothing else does")
    s.eq(bare["venue_type"], None, "with no venue type, because nothing established one")
    s.eq(b.undated_publication({})["venue"], None,
         "a record naming nobody gets null rather than an empty string pretending to be a venue")

    # A MULTI-CREDIT AUTHOR LINE IS COMPOSED FROM THE PARTS, and the composition decides whether
    # 41 works showed their author in Japanese on an English page. 彼女のカノジョと不純な初恋 is the
    # reported one: Akeo is in the name store as an already-Latin name with no reading and no
    # romanisation, correctly, and being found there skipped the fallback that handles exactly
    # that. The romanisation styles were then intersected across the credits, came out empty, and
    # the whole field shipped with no `romaji` at all.
    _fold = lambda x: x                                                          # noqa: E731
    LATIN_STORE = {"basis": "stated", "en": "Akeo", "script": "latin", "verified": True}
    HANAMIYA = {"reading": "ハナミヤ ミィ", "en": "Mee Hanamiya", "reading_basis": "stated",
                "romaji": {"macron": "Mii Hanamiya", "double": "Mii Hanamiya",
                           "plain": "Mii Hanamiya"}}
    SHIOKOJI = {"reading": "シオコウジ", "reading_basis": "stated",
                "romaji": {"macron": "Shiokōji", "double": "Shiokouji", "plain": "Shiokoji"}}
    store = {"Akeo": LATIN_STORE, "花宮みぃ": HANAMIYA, "塩こうじ": SHIOKOJI}
    got = b.credits_en("Akeo / 花宮みぃ / 塩こうじ", store, {}, _fold)
    s.check(got is not None, "the reported field composes rather than returning nothing")
    s.eq(sorted(got.get("romaji") or {}), ["double", "macron", "plain"],
         "with all three romanisation styles, which is what the page reads")
    s.eq(got["romaji"]["macron"], "Akeo / Mii Hanamiya / Shiokōji",
         "the Latin credit stands as its own romanisation beside two romanised ones")
    s.eq(got["reading"], "Akeo / ハナミヤ ミィ / シオコウジ",
         "and the reading no longer opens with an empty part where Akeo belongs")

    # The counter-case that decided which field the Latin form comes from. 花宮みぃ has an English
    # name and no romanisation would be a different fact: `en` is a TRANSLATION, and putting it
    # where the sound of the name goes would print a licensor's wording as a romanisation.
    s.check(b.credits_en("花宮みぃ / 塩こうじ",
                         {"花宮みぃ": {"en": "Mee Hanamiya", "basis": "romaji"},
                          "塩こうじ": SHIOKOJI}, {}, _fold) is None,
            "a Japanese credit with an English name and no reading composes nothing")

    # ALL OF THEM OR NONE, which is the rule that already existed and now actually holds. A
    # partial rendering is worse than none: the interface prefers author_en where it exists, so
    # emitting one without a romanisation suppresses the fallback to the Japanese.
    s.check(b.credits_en("花宮みぃ / 未知の人", {"花宮みぃ": HANAMIYA}, {}, _fold) is None,
            "one unresolvable credit stops the whole field")

    # The fallback that always worked, pinned so the fix cannot be read as replacing it.
    s.eq(b.credits_en("Ｍａｇｐｉｅ / 塩こうじ", {"塩こうじ": SHIOKOJI}, {},
                      _fold)["romaji"]["plain"],
         "Magpie / Shiokoji", "a full-width Latin credit absent from the store still folds")
    s.check(b.credits_en("塩こうじ", {"塩こうじ": SHIOKOJI}, {}, _fold) is None,
            "and a field naming one person is not a composition at all")

    shelf_citations(s)
    state_claims(s)
    series_addresses(s)


def shelf_citations(s):
    """WHERE A SHELF CLAIM CAN BE CHECKED, which for 1,900 rows was nowhere.

    A comparator entry named the shop and stated no address, so the only BOOK☆WALKER link near the
    evidence table pointed at the shop's page for the book. That page carries no 百合 filing, an
    operator followed it and concluded the entry was wrong, and they were reading our citation
    correctly. These pin that the address emitted is the SHELF's.
    """
    # THE PAGE GOES BACK INTO THE LISTING ADDRESS. The captures state the listing with page=1 and
    # record which page each work was read from, so the citation is built by substitution.
    s.eq(b.shelf_page_url("https://bookwalker.jp/tag/14/?qcat=2&order=title&page=1", 27),
         "https://bookwalker.jp/tag/14/?qcat=2&order=title&page=27",
         "the page the work was read on replaces the one the capture wrote")
    s.eq(b.shelf_page_url("https://bookwalker.jp/tag/14/?wa=1&page=1", 3),
         "https://bookwalker.jp/tag/14/?wa=1&page=3",
         "and the second listing keeps its own filter")
    s.eq(b.shelf_page_url("https://www.cmoa.jp/search/genre/37/", 4),
         "https://www.cmoa.jp/search/genre/37/?page=4",
         "a listing with no query gains one")
    # THE COUNTER-CASE THAT DECIDES THE RULE. Page 1 of a shelf a work is not on is the same fault
    # as the book's own page: a citation that invites a check and then fails it.
    s.eq(b.shelf_page_url("https://bookwalker.jp/tag/14/?page=1", None),
         "https://bookwalker.jp/tag/14/?page=1",
         "no page number stated leaves the address exactly as captured")
    s.eq(b.shelf_page_url("", 3), None, "and no listing address is no address")

    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        cap = pathlib.Path(tmp) / "shelf.yaml"
        cap.write_text(
            "source_url: https://bookwalker.jp/tag/14/\n"
            "shop_tag: 百合\n"
            "listings:\n"
            "  manga:\n"
            "    url: \"https://bookwalker.jp/tag/14/?qcat=2&order=title&page=1\"\n"
            "items:\n"
            "  - listing: manga\n"
            "    id: \"abc\"\n"
            "    page: 27\n"
            "  - listing: manga\n"
            "    id: \"nopage\"\n")
        cites = b.shelf_citations({"bookwalker.jp": str(cap),
                                   "gone.example": str(pathlib.Path(tmp) / "absent.yaml")})
        s.eq(sorted(cites), ["bookwalker.jp"], "a capture that is not on disk contributes nothing")
        s.eq(cites["bookwalker.jp"]["url"], "https://bookwalker.jp/tag/14/",
             "the shelf address is the capture's own source_url")
        s.eq(cites["bookwalker.jp"]["pages"]["abc"][0], 27, "and each item carries its page")
        s.check("nopage" not in cites["bookwalker.jp"]["pages"],
                "an item the capture stated no page for gets none invented")

        entry = {"comparator": "bookwalker.jp", "shelf": "tag 14 (百合)", "retrieved": "2026-08-05"}
        cited = b.cite_shelf(entry, cites, "abc")
        s.eq(cited["url"], "https://bookwalker.jp/tag/14/?qcat=2&order=title&page=27",
             "a work the capture placed on a page cites that page of the shelf")
        s.eq(cited["page"], 27, "and the number is on the entry, not only inside the URL")
        s.check("bookwalker.jp/de" not in cited["url"] and "/series/" not in cited["url"],
                "never the shop's page for the book, which is what the operator was sent to")
        s.check(entry.get("url") is None, "the stored entry is not mutated")

        # THE COUNTER-CASES. Both are addresses nobody read, and inventing either is the fault.
        s.eq(b.cite_shelf(entry, cites, "unknown-id")["url"], "https://bookwalker.jp/tag/14/",
             "a work the capture does not list cites the shelf without a page")
        s.check("page" not in b.cite_shelf(entry, cites, "unknown-id"),
                "and states no page it cannot support")
        other = {"comparator": "yurinavi.com", "shelf": "百合", "retrieved": "2026-08-05"}
        s.check("url" not in b.cite_shelf(other, cites),
                "a comparator with no capture gains no url")


def state_claims(s):
    """WHAT THE PLATFORM SAYS, as a row instead of half a sentence.

    `state_basis` welded a source's claim to our own coverage, as in "no chapter for 2 days in what
    we hold, but the platform still marks the serialisation as running", so the page could render
    it only as a loose paragraph. Our half is `age_days`; this is the source's half.
    """
    rows = [{"platform": "カドコミ", "url": "https://comic-walker.com/detail/A",
             "retrieved": "2026-08-06", "state_claim": {"says": "running", "term": "ongoing"}},
            {"platform": "comici", "url": "https://comici.jp/b",
             "retrieved": "2026-08-05", "state_claim": {"says": "completed", "term": "完結"}},
            {"platform": "ニコニコ漫画", "url": "https://x.jp/c", "retrieved": "2026-08-05"}]
    got = b.state_claim_rows(rows)
    s.eq(len(got), 2, "a platform that states nothing produces no row")
    s.eq(got[0]["source"], "comici", "the stronger claim leads, whatever order the rows arrived in")
    s.eq(got[0]["term"], "完結", "the platform's own word is quoted rather than translated")
    s.eq(got[0]["says"], "completed", "beside our reading of it, which is the thing the page sorts")
    s.eq(got[1]["term"], "ongoing",
         "and カドコミ's English value stays English, because it is what the field said")
    s.eq(sorted(got[0]), ["read", "says", "source", "term", "url"],
         "the shape an evidence row has: who said it, what they said, and when it was read")
    s.eq(got[0]["read"], "2026-08-05", "the day that platform was read, not the day of the build")

    # THE COUNTER-CASE. A row with no address must not gain an empty one, which would render as a
    # link to nowhere in the same cell the evidence table links its read date from.
    bare = b.state_claim_rows([{"platform": "comici", "retrieved": "2026-08-05",
                                "state_claim": {"says": "completed", "term": "完結"}}])
    s.check("url" not in bare[0], "no address means no address field")
    s.eq(b.state_claim_rows([]), [], "no rows, no claims")


def series_addresses(s):
    """A ROW'S ADDRESS IS ITS NEWEST CHAPTER'S, so on GigaViewer it moves when the work publishes.

    The work-level addresses were captured and attached to the identifiers the works already answer
    to; what was left was for build.py to put one on the row. See docs/GAPS.md §21.
    """
    doc = {"record_type": "stable_address", "joins": [
        {"url": "https://comic-days.com/episode/1",
         "anchor": "web:https://comic-days.com/atom/series/9"},
        {"url": "https://comic-days.com/episode/1",
         "anchor": "web:https://comic-days.com/series/9/first_episode"},
        {"url": "https://ichijin-plus.com/episode/2",
         "anchor": "web:https://ichijin-plus.com/atom/series/7"},
    ]}
    got = b.work_level_addresses([doc])
    s.eq(got["https://comic-days.com/episode/1"],
         "https://comic-days.com/series/9/first_episode",
         "the reader address wins where the capture established one")
    # 一迅プラス, コミックガルド, MAGCOMI and webアクション serve no reader route, and two of them
    # answer it with a 200 carrying their front page. The feed is the shape every host has.
    s.eq(got["https://ichijin-plus.com/episode/2"],
         "https://ichijin-plus.com/atom/series/7",
         "and the feed address stands where the host serves no reader address")
    s.eq(len(got), 2, "one address per row, not one per anchor")
    s.eq(b.work_level_addresses([]), {}, "an absent capture is an empty answer, not a crash")

    # THE COUNTER-CASE THAT DECIDED THE GLOB. `data/queue/address-moved.yaml` sits under the same
    # filename prefix and attaches ANOTHER CHAPTER address, which is exactly what this field must
    # never hold: it would replace an address that moves with a second address that also moves.
    s.eq(b.work_level_addresses([{"record_type": "print_web_join", "joins": [
             {"url": "https://comic-days.com/episode/1",
              "anchor": "web:https://ichijin-plus.com/episode/5"}]}]),
         {}, "a repair capture is not a work-level address capture and is not read as one")

    # THE COUNTER-CASE. Falling back to the row's own address would put a chapter address in a
    # field whose whole purpose is to hold one that does not move.
    s.eq(b.series_address({"url": "https://comic-days.com/episode/3"}, got), None,
         "a row nothing has read an address for gets none")
    s.eq(b.series_address({"url": "https://comic-days.com/episode/3",
                           "feed_url": "https://comic-days.com/atom/series/4"}, got),
         "https://comic-days.com/atom/series/4",
         "the feed the row already holds answers where the capture has not reached it")
    s.eq(b.series_address({"url": "https://comic-fuz.com/manga/2474"}, got), None,
         "a row whose own address is already the work's needs no second copy of it")

    # THE PUBLISHER MAP THE INTERFACE READS. It ships inside feed/names.json now, and app.js looks
    # a name up by the string it has after stripping the cataloguing. The map is keyed BOTH ways
    # so a disagreement between the two normalisers costs a lookup the other key still answers.
    _pub_store = {"講談社": {"en": "Kodansha", "basis": "official-jp"},
                  "コミック百合姫": {"en": "Comic Yuri Hime", "basis": "official-jp"},
                  "百合コレ": {}}
    _rows = [{"print": [{"publisher": "[頒布]講談社", "imprint": "IDコミックス／Yuri-hime comics"},
                        {"publisher": "講談社 (発売)", "imprint": "百合コレ"},
                        {"publisher": "", "imprint": ""}]}]
    _map = b.publisher_map(_pub_store, {}, _rows)
    s.eq(_map.get("講談社", {}).get("en"), "Kodansha",
         "the name the interface asks with is a key")
    s.eq(_map.get("[頒布]講談社", {}).get("en"), "Kodansha",
         "and so is the catalogued string the cataloguing was stripped from")
    s.eq(_map.get("講談社 (発売)", {}).get("en"), "Kodansha",
         "a trailing distributor note is stripped to the same name")
    s.eq(_map.get("コミック百合姫", {}).get("en"), "Comic Yuri Hime",
         "an imprint spelled another way reaches its own entry")
    # THE COUNTER-CASES. A store record with no `en` is a name nobody has sourced, and §6 says it
    # renders as the Japanese it is; putting a key in the map with nothing behind it would make
    # the interface print an empty publisher instead.
    s.check("百合コレ" not in _map, "a store record with no English name ships no key")
    s.check("" not in _map, "an empty publisher field contributes no key")
    # A HOUSE WITH NO ENGLISH NAME IS STILL A HOUSE WITH AN ADDRESS, and this used to assert the
    # opposite. The map holds what could be RENDERED, which is the right rule for a rendering and
    # the wrong one for a link: 27 of the 164 houses have no English at all, so keying the
    # identifier off a rendering would have made exactly the smaller publishers unreachable, and
    # those are the ones a publisher page says most about. An entry carrying an id and no `en`
    # renders as the Japanese it always did.
    _bare = b.publisher_map({}, {}, _rows)
    s.check(all(not v.get("en") for v in _bare.values()),
            "an empty store renders no English for anybody")
    s.check(all(v.get("id") for v in _bare.values()),
            "and every key it does hold is there to carry an address")
    s.eq(b.publisher_map(_pub_store, {}, []), {}, "no rows map nothing")
    s.eq(_map.get("講談社", {}).get("basis"), "official-jp",
         "the basis travels with the name, so the interface can say whose name it is")

    # THE AUTHOR MAP ANSWERS WHERE THE PUBLISHER STORE CANNOT, because a work self-published
    # through a shop names its own author as its publisher and that name is already spelt once.
    # The map is keyed folded, which is how build.py holds it.
    _selfpub = b.publisher_map({}, {"嵩乃朔": {"romaji": {"macron": "Takano Saku"},
                                               "basis": "romaji"}},
                               [{"print": [{"publisher": "嵩乃朔", "imprint": "嵩乃朔"}]}])
    s.eq(_selfpub.get("嵩乃朔", {}).get("en"), "Takano Saku",
         "a self-publishing author is spelt once, by the store that already spells them")
    # ── THE PRINT BLOCK CARRIES BOTH PARTIES ───────────────────────────────────────────────────
    #
    # MADB writes `["[発売]講談社", "一迅社"]` and the source layer separates them. The block below
    # is what the interface reads, so the separation only holds if it survives this far: while it
    # did not, the volumes section and the evidence table each named 講談社 as the publisher of 132
    # works 一迅社 published, and agreed with each other while doing it.
    _rec = {"work_id": "C1", "publisher": "一迅社", "distributor": "講談社",
            "imprint": "Yurihime comics", "volume_count": 7, "last_published": "2024-06",
            "marketing_label": "yuri", "first_publication": {"date": "2022-01"}}
    _blk = b._print_block(_rec)
    s.eq(_blk["publisher"], "一迅社", "the publisher reaches the interface as the publisher")
    s.eq(_blk["distributor"], "講談社", "and the distributor as the distributor")
    s.eq(_blk["first"], "2022-01", "with the date the work was first published")
    # NEITHER FIELD IS WRITTEN EMPTY. A key present and blank is a fact stated about nobody, and
    # the interface would have to tell that apart from a field it has never been given.
    _plain = b._print_block({"work_id": "C2", "publisher": "太田出版", "imprint": "F×COMICS"})
    s.check("distributor" not in _plain, "a work nobody distributed carries no distributor key")
    s.check("publisher_basis" not in _plain, "and a named publisher needs no reason for a gap")
    # AND WHERE MADB NAMED ONLY A DISTRIBUTOR, the reason travels with the empty name.
    _gap = b._print_block({"work_id": "C3", "publisher": "", "publisher_basis": "not-stated",
                            "distributor": "講談社", "imprint": ""})
    s.eq(_gap["publisher_basis"], "not-stated", "an unnamed publisher says which kind of unnamed")
    s.eq(_gap["distributor"], "講談社", "beside the party MADB did name")

    # ── AND THE SHOP THAT ADMITTED THE WORK CAN BE REACHED FROM IT ─────────────────────────────
    #
    # `_shop_address` read a shop address out of `marketing_label_basis`, guarded on the one shop
    # whose records store the label's page and the shop's page at one URL. コミックシーモア
    # admitted 256 works, holds a page for every one of them, and 230 shipped rows could not reach
    # it. The guard was right about the fault it was written for and wrong about where the address
    # lives, so both halves are pinned here.
    s.eq(b._shop_address({"shop_url": "https://bookwalker.jp/de1/"}),
         "https://bookwalker.jp/de1/", "a record the shop supplied states its own address")
    s.eq(b._shop_address({"admitted_by": [{"comparator": "cmoa.jp",
                                           "shop_url": "https://www.cmoa.jp/title/1132/"}]}),
         "https://www.cmoa.jp/title/1132/",
         "and a bibliographic record admitted on a shelf carries the shop's page on the admission")
    # THE COUNTER-CASE THE OLD GUARD EXISTED FOR, and it has to keep passing: a record from the
    # national bibliography states its label's basis and no retailer sells anything here. Reading
    # that field put mediaarts-db.artmuseums.go.jp under a heading reading "Sold at" on 824 works.
    s.eq(b._shop_address({"marketing_label_basis": {
             "source": "madb", "url": "https://mediaarts-db.artmuseums.go.jp/id/C1"}}), None,
         "a catalogue's own page is not a shop, however much it looks like an address")
    s.eq(b._shop_address({"admitted_by": [{"comparator": "cmoa.jp"}]}), None,
         "and an admission that names no page produces no link rather than a guessed one")
    s.eq(b._print_block({"work_id": "C4", "admitted_by": [
             {"comparator": "cmoa.jp", "shop_url": "https://www.cmoa.jp/title/1132/"}]})["shop_url"],
         "https://www.cmoa.jp/title/1132/", "and the block a reader is given carries it")

    # ── A CREDIT LINE COMPOSED FROM THE STORE, AND THE ROLE BRACKET THAT USED TO FREEZE ONE ────
    #
    # `[著]安田剛助` was left as the analyser first wrote it, because the splitter peels the 著 off
    # and rebuilding from the parts alone would have dropped it. So the job survived and the name
    # did not: openBD stated ヤスダ コウスケ and the field went on reading `Cho Yasuda Takesuke`
    # while 安田剛助 on its own read `Yasuda Kōsuke`.
    _store = {"安田剛助": {"romaji": {"macron": "Yasuda Kōsuke"}, "en": "Kōsuke Yasuda"},
              "文尾文": {"romaji": {"macron": "Fumio Aya"}}}
    # The floor as feed/names.json ships it: keyed by the fold, spelling the runs the store does
    # not answer for. 著 is one of those. It names the job somebody did, so no name store holds it.
    _floor = {"著": "Cho", "編": "Hen", "安田剛助": "Yasuda Takesuke", "文尾文": "Bunbi Bun"}
    s.eq(b._recompose_credit("安田剛助", "Yasuda Takesuke", _store, {}, _floor), "Yasuda Kōsuke",
         "a bare name is composed from the store and not from the analyser's phrase")
    s.eq(b._recompose_credit("[著]安田剛助", "[ Cho ] Yasuda Takesuke", _store, {}, _floor),
         "[Cho]Yasuda Kōsuke",
         "and the same name inside a role bracket keeps the job and gets the current spelling")
    s.eq(b._recompose_credit("安田剛助 / 文尾文", "Yasuda Takesuke, Bunbi Bun", _store, {}, _floor),
         "Yasuda Kōsuke, Fumio Aya", "a line of two is composed from both records")
    # THE PHRASE MAP HOLDS TITLES AND CHAPTER NAMES TOO, and the splitter finds a name-shaped run
    # in plenty of them. Rewriting one would put a romanisation of part of a title in a map the
    # interface reads as a rendering of the whole of it, so the division has to account for the
    # whole field before anything is recomposed.
    s.eq(b._recompose_credit("100日後に咲く安田剛助（MFC）", "100 Nichigo ni Saku (MFC)",
                             _store, {}, _floor),
         "100 Nichigo ni Saku (MFC)",
         "a title the division cannot account for is left as the analyser wrote it")
    # AND WHERE THE STORE HAS NOTHING, THE PHRASE STANDS. Half a line composed and half romanised
    # whole reads as neither.
    s.eq(b._recompose_credit("[著]未知の人", "[ Cho ] Michi no Hito", _store, {}, _floor),
         "[ Cho ] Michi no Hito", "a person with no rendering leaves the phrase alone")
    # A ROLE THE FLOOR CANNOT SPELL IS NOT GUESSED AT EITHER. `_floored` answers None and the
    # phrase stands, rather than a hole appearing where the bracket was.
    s.eq(b._recompose_credit("[監修]安田剛助", "[ Kanshū ] Yasuda Takesuke", _store, {}, _floor),
         "[ Kanshū ] Yasuda Takesuke", "a job the floor does not spell leaves the phrase alone")
    s.eq(b._floored("[著]", _floor), "[Cho]", "the floor spells the notation around a name")
    s.eq(b._floored("[監修]", _floor), None, "and answers nothing for a run it does not hold")

    # ── THE BAR THE FLOOR RAISED, AND THE COUNTER-CASE THAT DECIDES WHERE IT APPLIES ───────────
    #
    # A line used to be left alone where any one person in it had no store record, and 60 of the
    # 70 fields in that state were held back by somebody ALREADY IN LATIN. `Magpie` has no record
    # because a Latin pen name is not a transliteration of anything, so no reading was ever going
    # to arrive and the residue was not going to fall. `divided` says the build has already ruled
    # this string a credit field, and there each person is spelt by the store, by their own Latin,
    # or by the floor, which is the order kari/app.js reads them in.
    _div = {"あとき": {"romaji": {"macron": "Atoki"}}}
    _dfloor = {"あとき": "Atoki", "水之江めがね": "Mizunoe Megane"}
    s.eq(b._recompose_credit("あとき / Magpie", "A Toki, Magpie", _div, {}, _dfloor, True),
         "Atoki, Magpie",
         "a person already in Latin no longer holds back the store's spelling of the rest")
    s.eq(b._recompose_credit("あとき / Ｍａｇｐｉｅ", "A Toki, Magpie", _div, {}, _dfloor, True),
         "Atoki, Magpie", "and a cataloguer's full-width typing of that name is folded, not read")
    s.eq(b._recompose_credit("あとき / 水之江めがね", "A Toki, Mizunoe Megane", _div, {}, _dfloor,
                             True),
         "Atoki, Mizunoe Megane", "a person the store has nothing for is spelt from the floor")
    # THE COUNTER-CASE, AND IT IS WHY `divided` EXISTS. This map holds chapter names and collection
    # titles beside credit lines, and the splitter finds name-shaped runs in plenty of them. With
    # the floor answering for anything, `月はタピオカみたいに` came back `Tsuki Wa Tapioka Mitaini`
    # with the particle capitalised and `特別編4` lost its translation. 1,573 of them changed.
    s.eq(b._recompose_credit("あとき / 水之江めがね", "A Toki, Mizunoe Megane", _div, {}, _dfloor),
         "A Toki, Mizunoe Megane",
         "and a string the build did not rule a credit field keeps the analyser's phrase")
    # AND A NAME NOTHING CAN SPELL STILL STOPS THE LINE, so a hole never reaches the map.
    s.eq(b._recompose_credit("あとき / 未知の人", "A Toki, Michi no Hito", _div, {}, _dfloor, True),
         "A Toki, Michi no Hito", "a name the floor has never spelled leaves the phrase alone")
    # THE KEY IS THE FOLD, WHICH IS HOW `credit_parts` IS RESOLVED. This function was handed the
    # raw-keyed store while the division beside it was resolved against the folded one, so a person
    # the splitter names 王月 よう and the store files 王月よう missed here and hit there.
    s.eq(b._person_shown("王月 よう", {"王月よう": {"romaji": {"macron": "Ōzuki Yō"}}}, {}),
         "Ōzuki Yō", "the store is asked with the key credit_parts is keyed on")

    # A JOB THE WORK STATES AND THE BYLINE DOES NOT, given to the byline's people and to nobody's name.
    def given(*rows, byline="甲 / 乙"):
        div = {"甲/乙": {"p": [{"n": "甲"}, {"n": "乙"}]}, "雪子": {"p": [{"n": "雪子"}]},
               "丙/丁(絵)": {"p": [{"n": "丙"}, {"n": "丁", "r": "絵"}]}, "戊/ほか": {"p": [{"n": "戊"}, {"etc": 1}]}}
        n = b.roles_from_works(div, [{"author": byline, "credits": [{"name": k, "role": v} for k, v in r.items()]}
                                     for r in rows])
        return n, [p.get("r") for p in div[b._namekey.fold(byline)]["p"]]
    s.eq([given({"甲": "原作", "乙": "作画"}), given({"甲": "原作", "乙": "作画"}, {}, {"甲": "原作", "乙": None}),
          given({"甲": "原作"}, {"甲": "作画"})],
         [(1, ["原作", "作画"]), (1, ["原作", None]), (0, [None, None])],
         "a byline several works share says a job all those with credits state")
    s.eq([given({"戊": "漫画"}, {}, byline="戊 / ほか"), given({"戊": "漫画"}, byline="戊 / ほか")],
         [(0, [None, None]), (1, ["漫画", None])], "the words for people not named are nobody, and hold no job")
    s.eq([given({"雪子": "他著"}, {}, byline="雪子"), given({"雪子": "編"}, {"雪子": "編"}, byline="雪子"),
          given({"丙": "原作"}, byline="丙 / 丁(絵)")],
         [(0, [None]), (1, ["編"]), (0, [None, "絵"])],
         "one name alone says one only where every work states it, and a byline stating a job is left as it is")

    edition_names(s)
    print_runs(s)
    volume_designations(s)
    volume_merge(s)
    import_dated(s)
    oneshot_sentences(s)
    one_story(s)
    newest_sighting_first(s)
    s.eq([r["n"] for r in b.one_source_per_address([
        {"platform": "P", "url": "u", "chapters": 1, "n": "a"},
        {"platform": "P", "url": "u", "chapters": 3, "n": "b"},
        {"platform": "Q", "url": "u", "chapters": 1, "n": "c"}])], ["b", "c"],
         "one source per platform and address, the fuller; another platform at it stays")


def volume_merge(s):
    """One volume list per print run, however many catalogues describe it.

    TWO CATALOGUES DESCRIBING ONE BOOK WERE TWO ROWS. MADB holds MURCIÉLAGO's volume 1 as `2014-04`
    with an ISBN and BOOK☆WALKER holds it as `2014-04-25` without one, and the page drew both under
    two headings. 20 works were in that state over 73 volume numbers.
    """
    _rec = lambda wid, vols, **kw: dict(                                           # noqa: E731
        {"work_id": wid, "title": {"ja": "作品"}, "sources": ["madb"],
         "volume_count": len(vols), "volumes": vols}, **kw)

    # ── ONE FACT AT TWO PRECISIONS IS ONE VOLUME ──────────────────────────────────────────────
    mad = _rec("C1", [{"number": "1", "isbn": "9784757542907", "published": "2014-04"},
                      {"number": "2", "isbn": "9784757542914", "published": "2014-04"}])
    bw = _rec("bw1", [{"number": "1", "published": "2014-04-25"},
                      {"number": "2", "published": "2014-04-25"},
                      {"number": "3", "published": "2014-09-25"}], sources=["bookwalker"])
    s.eq(b.merge_volumes([mad, bw]), 1, "one further record folded into the run")
    s.eq(len(mad["volumes"]), 3, "and the run is three volumes, not five")
    s.eq(bw["volumes"], [], "the record that did not lead carries none, so the gather returns one "
                            "list without the interface having to know a merge happened")
    s.eq(bw["volume_count"], 0, "and counts none, so the block above cannot take the larger of two "
                                "numbers describing one run")
    s.eq(mad["volumes"][0]["published"], "2014-04-25",
         "THE FINER DATE IS TAKEN, which is `isbndate.resolve` and is not decided again here")
    s.eq(mad["volumes"][0]["isbn"], "9784757542907", "with the ISBN only one catalogue states")
    s.eq(mad["volume_count"], 3, "and the count follows the numbering, every row of it numbered")

    # ── A DATE THAT DISAGREES IS A DIFFERENT BOOK ─────────────────────────────────────────────
    #
    # 君と綴るうたかた numbers a volume 6 in 2024-03 and another in 2025-01-13, with its own ISBN.
    # A second printing, which a string comparison cannot choose between, so both rows stand.
    one = _rec("C1", [{"number": "6", "isbn": "9784758026604", "published": "2024-03"},
                      {"number": "6", "isbn": "9784758028301", "published": "2025-01-13"}])
    b.merge_volumes([one])
    s.eq(len(one["volumes"]), 2, "a second printing years later is not folded into the first")

    # ── AND THE SAME NUMBER ON THE SAME DAY IS ONE VOLUME IN TWO EDITIONS ─────────────────────
    #
    # ささやくように恋を唄う holds volumes 9 to 12 twice with different ISBNs and the same date: a
    # standard and a special edition MADB gives no way to tell apart. `kari/app.js` folded these
    # and no longer does, because this is the same question asked of one record instead of two.
    two = _rec("C1", [{"number": "9", "isbn": "AAA", "published": "2021-06"},
                      {"number": "9", "isbn": "BBB", "published": "2021-06"}])
    b.merge_volumes([two])
    s.eq(len(two["volumes"]), 1, "two editions of one volume are one row")
    s.eq(two["volumes"][0]["editions"], ["AAA", "BBB"], "carrying both ISBNs, which is what the "
                                                        "reader is owed and what MADB cannot rank")

    # ── WHERE THE NUMBERING IS INCOMPLETE, A ROW COUNT IS NOT A LENGTH ────────────────────────
    #
    # 白き乙女の人狼 is five BOOK☆WALKER products with one number among them beside three numbered
    # MADB volumes. Nothing can say whether an unnumbered row IS one of the numbered ones, so
    # counting rows made the work eight volumes long where both catalogues say five.
    part = _rec("C1", [{"number": "1", "published": "2022-11"}], volume_count=3)
    loose = _rec("bw1", [{"published": "2022-11-30"}, {"published": "2023-05-31"}],
                 sources=["bookwalker"], volume_count=5)
    b.merge_volumes([part, loose])
    s.eq(part["volume_count"], 5,
         "the largest count a record states about itself stands where the numbering is incomplete")

    # ── AND A RECORD THAT NUMBERS NOTHING AND HOLDS SEVERAL IS ITS OWN RUN ────────────────────
    issues = _rec("bw1", [{"designation": "2017年1月号"}, {"designation": "2017年2月号"}],
                  sources=["bookwalker"])
    numbered = _rec("C1", [{"number": "1"}, {"number": "2"}])
    s.eq([[r["work_id"] for r in g] for g in b.print_runs([numbered, issues])],
         [["C1"], ["bw1"]],
         "so コミック百合姫's issues are never folded into a numbered run they cannot reconcile with")


def volume_designations(s):
    """The build still asks `facts/volumenumber/number` for it. §12.

    THE RULE MOVED AND ITS TEST WENT WITH IT. Twenty spellings of `volume 1` are asserted in
    `facts/volumenumber/test_number.py`, where exercising them costs no compiler at all. What is
    left here is that this module still asks, which is what a delegate can get wrong.
    """
    s.eq(b.volume_number({"number": "創刊号"}), 1,
         "the inaugural issue is the first one, so it sorts and counts as 1")
    s.eq(b.volume_number({"number": "上"}), None, "and 上 designates a half rather than numbering it")


def print_runs(s):
    """One book run drawn as one run, and a reissue still drawn as two.

    THIS IS THE CASE THAT WAS WRONG. MADB files a run under a second heading whenever the spine
    changes, so 捏造トラップ holds volumes 1, 2, 3 and 5 and 捏造トラップ : NTR holds 4 and 6.
    Identity joined them and the index counted six, and the work page still drew `4 volumes from
    2015` above `2 volumes from 2017`: a work split at a volume the catalogue merely filed
    elsewhere. Every case below is a real pair of records.

    AND THE COUNTER-CASE FIRST, because the split display is right for the case it was written for.
    """
    # ── THE COUNTER-CASE: A REISSUE STAYS TWO RUNS ────────────────────────────────────────────
    #
    # citrus is a ten volume run and a four volume 2015 reissue. Their numbering OVERLAPS, which is
    # what a reissue looks like from the catalogue, and folding them gave `vol. 1, vol. 1, vol. 2,
    # vol. 2` in one list. Tested before the merge, so a rule that merged everything fails here.
    _run = lambda wid, ja, nums, src="madb", **kw: dict(                           # noqa: E731
        {"work_id": wid, "title": {"ja": ja}, "volume_count": len(nums), "sources": [src],
         "volumes": [{"number": n} for n in nums]}, **kw)
    _citrus = [_run("C1", "citrus", ["1", "2", "3", "4"], first_publication={"date": "2013-03"}),
               _run("C2", "citrus", ["1", "2", "3", "4"], first_publication={"date": "2015-08"})]
    s.eq([[r["work_id"] for r in g] for g in b.print_runs(_citrus)], [["C1"], ["C2"]],
         "a reissue numbering the same volumes again is a run of its own")

    # AND THE SAME OVERLAP ACROSS TWO CATALOGUES MEANS THE OPPOSITE THING. MADB and BOOK☆WALKER
    # both hold MURCIÉLAGO volume 1 from スクウェア・エニックス in April 2014: one run described
    # twice. Merging it was tried on 2026-08-12 and withdrawn, because the two catalogues date one
    # book at two precisions and the fold drew a 52 row list, `vol. 1 April 2014` beside
    # `vol. 1 25 Apr 2014`. `merge_volumes` reconciles the volumes before this runs, so the reason
    # for the withdrawal is gone: the catalogue contradicting ITSELF is what means a second edition.
    _mur = [_run("C338361", "MURCIELAGO", ["1", "2", "3"]),
            _run("bw-15279", "MURCIÉLAGO -ムルシエラゴ-", ["1", "2", "3", "4"], src="bookwalker")]
    s.eq(len(b.print_runs(_mur)), 1,
         "two catalogues numbering the same volumes are one run, reconciled volume by volume")

    # ── AND THE CASE UNDER TEST: COMPLEMENTARY NUMBERING IS ONE RUN ───────────────────────────
    _ntr = [_run("C360665", "捏造トラップ", ["1", "2", "3", "5"],
                 first_publication={"date": "2015-07"}, publisher="一迅社",
                 imprint="百合姫コミックス", marketing_label="yuri"),
            _run("madb-t-de1410efb48e", "捏造トラップ : NTR", ["4", "6"],
                 first_publication={"date": "2017-05"}, publisher="一迅社",
                 distributor="講談社", imprint="")]
    _groups = b.print_runs(_ntr)
    s.eq(len(_groups), 1, "two headings holding volumes 1,2,3,5 and 4,6 are ONE run of one book")
    _blk = b.merged_print_block(_groups[0])
    s.eq(_blk["volumes"], 6, "six volumes, which is the count of DISTINCT numbers and not the sum")
    s.eq(_blk["first"], "2015-07", "dated from the earliest printing in the run")
    s.eq(_blk["work_id"], "C360665", "named for the record that speaks for the work")
    s.eq(_blk["work_ids"], ["C360665", "madb-t-de1410efb48e"],
         "AND CARRYING BOTH IDENTIFIERS; the volume list is drawn by matching works.json on these, "
         "so an id dropped here drops volumes 4 and 6 off the page")
    s.eq(_blk["distributor"], "講談社",
         "a field the primary record does not state is taken from the record that does")
    s.eq(_blk["imprint"], "百合姫コミックス", "and one the primary DOES state is its own")

    # THE SUM WOULD HAVE BEEN 5 HERE TOO. スクールゾーン runs 1 to 3 under one heading and 4 to 5
    # under `School zone = スクールゾーン`, where the sum and the union agree.
    _sz = [_run("C1", "スクールゾーン", ["1", "2", "3"]),
           _run("C2", "School zone = スクールゾーン", ["4", "5"])]
    s.eq(b.merged_print_block(b.print_runs(_sz)[0])["volumes"], 5,
         "1 to 3 and 4 to 5 is a run of five")

    # A NUMBER IS A NUMBER WHATEVER THE PADDING. 紅殻のパンドラ is numbered `01` to `21` and its
    # GHOST URN continuation `22` to `25`, so a text comparison would call a reissue numbered `04`
    # a continuation of a run holding `4` and fold a second printing into the first.
    _pad = [_run("C1", "紅殻のパンドラ", ["01", "02", "03"]),
            _run("C2", "紅殻のパンドラ", ["04", "05"])]
    s.eq(b.merged_print_block(b.print_runs(_pad)[0])["volumes"], 5,
         "padded and plain numbering continue one another")
    _reissue = [_run("C1", "作品", ["1", "2", "3"]), _run("C2", "作品", ["01", "02", "03"])]
    s.eq(len(b.print_runs(_reissue)), 2, "and a padded REPRINT of the same volumes is a run apart")

    # WHICH RECORD SPEAKS FOR THE RUN IS `print_precedence`, THE ORDER THE ROW'S TITLE COMES FROM.
    # An English edition sorting first would otherwise name a run of a Japanese work, which is the
    # fault that put `Day In, Day Out` on 明けても暮れても.
    _en = [_run("bw-1", "Day In, Day Out【English Ver.】", ["1"]),
           _run("bw-2", "明けても暮れても", ["2"])]
    s.eq(b.merged_print_block(b.print_runs(_en)[0])["work_id"], "bw-2",
         "the work's own language names the run, whatever the identifiers sort like")

    # A RECORD THAT NUMBERS NOTHING MAKES NO CLAIM THAT CAN CONFLICT, so it joins rather than
    # standing alone as an unnumbered heading beside a numbered one.
    _bare = [_run("C1", "作品", ["1", "2"]), dict(_run("C2", "作品", []), volume_count=1)]
    s.eq(len(b.print_runs(_bare)), 1, "an unnumbered record joins the run it was filed under")
    s.eq(b.merged_print_block(b.print_runs(_bare)[0])["volumes"], 2,
         "and cannot be counted into it, so the largest stated count stands")

    # ONE RECORD IS UNCHANGED APART FROM THE LIST OF IDENTIFIERS, which every reader now goes
    # through. This is the 470 print rows that were never in question.
    _one = b.merged_print_block([_ntr[0]])
    s.eq(_one["volumes"], 4, "a lone record still states its own count")
    s.eq(_one["work_ids"], ["C360665"], "and answers the id question with a list of one")


def edition_names(s):
    """An edition takes the English of the work it is an edition of, in both directions.

    THIS SHIPPED WITH NO TEST, which is how the asymmetry below survived: the graft stripped the
    edition and looked the bare form up against keys nobody had stripped.
    """
    import unicodedata

    def fold(x):
        return unicodedata.normalize("NFKC", str(x)).replace(" ", "").lower()

    def graft(work, store):
        by_fold = {fold(k): v for k, v in store.items()}
        return b._inherit_edition_name(work, {}, store, by_fold, fold)

    named = {"球詠": {"en": "Tamayomi", "basis": "romaji"}}
    s.eq(graft("球詠【単話版】", named)["en"], "Tamayomi (single chapters)",
         "an edition takes its work's English and says which edition it is")
    s.eq(graft("球詠【単話版】", named)["en_of_edition_from"], "球詠",
         "and records the title it took it from, so a count can tell the two apart")
    s.eq(graft("球詠", named), {}, "the plain title itself is left alone")

    # THE OTHER DIRECTION, because a name belongs to the work and not to whichever record holds it.
    only_edition = {"心の声が漏れやすいメイドさん【単話版】":
                    {"en": "The Maid Whose Thoughts Slip Out (single chapters)", "basis": "translated"}}
    got = graft("心の声が漏れやすいメイドさん", only_edition)
    s.eq(got["en"], "The Maid Whose Thoughts Slip Out",
         "a plain title takes an edition's name with that edition's own marker removed")

    # BOTH SIDES STRIPPED THE SAME WAY. `without_edition_apparatus` takes the genre tag off as well
    # as the marker, so an edition reduced to a form its own base never had and went looking for it.
    # The base is written 【百合】 and all, and the two could not meet.
    tagged = {"LatteComiコミックアンソロジー【百合】":
              {"en": "LatteComi Comic Anthology: Yuri", "basis": "translated"}}
    s.eq(graft("LatteComi コミックアンソロジー【百合】（単話版）", tagged)["en"],
         "LatteComi Comic Anthology: Yuri (single chapters)",
         "an edition meets a base that carries a tag the stripper also removes")

    # AND A WORK NOBODY HAS NAMED GRAFTS NOTHING, rather than an empty string a reader would meet.
    s.eq(graft("球詠【単話版】", {"球詠": {"basis": "romaji"}}), {},
         "a base with no English of its own hands none across")
    s.eq(graft("知らない作品【単話版】", named), {}, "and a work with no base at all is left alone")



def import_dated(s):
    """A chapter dated on an import day is not an update, on whichever path it reached the feed."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        src = pathlib.Path(d, "webpages")
        src.mkdir()
        chapters = "".join(f'      - {{title: "第{k}話", updated: 2026-09-17}}\n' for k in range(1, 13))
        (src / "ryu.yaml").write_text(
            "platform: comic-ryu\nplatform_name: COMICリュウ\nworks:\n"
            "  - work_title: 私の魂を食べて下さい!\n    chapters:\n" + chapters, encoding="utf-8")
        stamped = b.import_stamps(d)
    s.check((b.norm_work("私の魂を食べて下さい!"), "2026-09-17", "COMICリュウ") in stamped,
            "twelve chapters on one day are an import on that platform")
    rel = [{"work": "私の魂を食べて下さい!", "pub": "2026-09-17", "plat_name": "COMICリュウライブ",
            "type": "chapter"},
           {"work": "私の魂を食べて下さい!", "pub": "2026-09-17", "plat_name": "BOOK☆WALKER",
            "type": "chapter"},
           {"work": "私の魂を食べて下さい!", "pub": "2026-09-17", "plat_name": "COMICリュウ",
            "type": "access-change"}]
    kept = b.without_imports(rel, stamped)
    s.eq([(r["plat_name"], r["type"]) for r in kept],
         [("BOOK☆WALKER", "chapter"), ("COMICリュウ", "access-change")],
         "dropped on its own platform under any spelling of it; another platform and an access "
         "change stay")



def newest_sighting_first(s):
    """Within a day, the rows a later run added come first, and a row with no minute last."""
    s.eq(b.sighting_minute("2026-12-20", "2026-12-20T12:07"), "2026-12-20T12:07",
         "a sighting held to the minute sorts by its minute")
    s.eq(b.sighting_minute("2026-12-19", "2026-12-20T00:37"), None,
         "a minute of another day is dropped, the sighting having been carried to an earlier one")
    s.eq(b.sighting_minute("2026-12-18", None), None, "a sighting older than the minute map has none")
    s.eq(b.sighting_minute(None, "2026-12-20T12:07"), None, "no sighting, no minute")
    rows = [{"id": "noon", "feed_date": "2026-12-19", "seen_at": "2026-12-19T12:07"},
            {"id": "today", "feed_date": "2026-12-20", "seen_at": "2026-12-20T12:07"},
            {"id": "old", "feed_date": "2026-12-19", "seen_at": None},
            {"id": "night", "feed_date": "2026-12-19", "seen_at": "2026-12-20T00:37"},
            {"id": "none", "feed_date": "2026-12-19"}]
    s.eq([r["id"] for r in sorted(rows, key=b.feed_order, reverse=True)],
         ["today", "night", "noon", "old", "none"],
         "days newest first, inside a day the latest sighting at the top, and the rest as they were")
    # BOTH SORTS USE THE KEY. main() is not run here, so the wiring is read from the source.
    src = pathlib.Path(__file__).resolve().parent.joinpath("build.py").read_text(encoding="utf-8")
    s.check(src.count("releases.sort(key=feed_order, reverse=True)") == 2
            and 'releases.sort(key=lambda r: r["feed_date"]' not in src,
            "every sort of the feed orders within a day by sighting")
    s.check("    now_at = _dating.now_minute()\n" in src and src.count("now_minute()") == 1,
            "main reads the clock once, and hands that reading to `sight`")
    sights(s)


def sights(s):
    """`sight`: what a release's first sighting is dated, and when it carries a minute."""
    import sighting
    ledger = {"url|https://x/e/old|1": "2026-12-01",
              "url|https://x/e/kept|2": "2026-12-19",
              "遠い作品|第3話|旧": "2026-11-02"}
    ledger_at = {"url|https://x/e/kept|2": "2026-12-19T08:40"}
    rows = [{"url": "https://x/e/new", "ep": "1", "work": "新作"},
            {"url": "https://x/e/old", "ep": "1", "work": "前作"},
            {"url": "https://x/e/kept", "ep": "2", "work": "前作"},
            {"url": "https://x/e/moved", "ep": "第3話", "work": "遠い作品"}]
    # A RUN AT 00:03 IN JAPAN, just past midnight: the day is the minute's own day.
    new, carried = b.sight(rows, ledger, ledger_at, "2026-12-21T00:03",
                           sighting.by_episode(ledger), sighting.by_address(ledger),
                           lambda u: None, {}, lambda r: [])
    s.eq((new, carried), (1, 1), "one release is new and one carries the day its old key held")
    s.eq(ledger["url|https://x/e/new|1"], "2026-12-21", "a new sighting is dated the minute's day")
    s.eq(rows[0]["seen_at"], "2026-12-21T00:03", "and keeps that minute, so it tops its day")
    s.eq(rows[1]["seen_at"], None, "a sighting older than the minute map has no minute")
    s.eq(rows[2]["seen_at"], "2026-12-19T08:40", "one already held keeps the minute it was given")
    s.eq((ledger["url|https://x/e/moved|第3話"], rows[3]["seen_at"]), ("2026-11-02", None),
         "a release carried from its old key keeps that day, and no minute of today's")


def one_story(s):
    """A 読切 row speaks for its work where the work is one story, not one piece of a series."""
    def L(*ts, work="作品"):
        return {"work": work, "chapters_list": [{"title": t} for t in ts], "chapters": len(ts)}
    speaks = b.oneshot_speaks_for_work
    s.check(speaks(L("読切", "お知らせ", "連載告知")), "a 読切 with notices beside it is one story")
    s.check(speaks(L("読み切り", "連載予告イラスト！")), "and so is one with artwork")
    s.check(not speaks(L("百合な出会い", "大臣の受難", "(読み切り漫画）暖かい仮面"),
                       {"(読み切り漫画）暖かい仮面"}),
            "a 読切 among other pieces is one of a series, as 魔王城の様子がおかしい is")
    s.check(not speaks(L("Vol.1", "Vol.2", work="横槍メンゴ新作読切シリーズ"), {"Vol.1", "Vol.2"}),
            "a title that calls itself a series of 読切 is a series")
    s.check(speaks(L("前編", "後編")), "a story in parts is one story")
    s.check(not speaks(L("第5話 前編", "第5話 後編")),
            "but a numbered chapter split in two is half an instalment of a serial")
    for a, z in (("#3 前編", "#3 後編"), ("第三話 前編", "第三話 後編"), ("Chapter 3 前編", "Chapter 3 後編"),
                 ("＃２（前編）", "＃２（後編）")):
        s.check(not speaks(L(a, z)), f"and so is {a}, however the number is written")
    for a, z in (("前編（全2話）", "後編（全2話）"), ("1話完結 前編", "1話完結 後編"),
                 ("第一印象 前編", "第一印象 後編"), ("第2部 前編", "第2部 後編")):
        s.check(speaks(L(a, z)), f"but a count, a word or a part is no chapter number: {a}")
    s.check(not speaks(L("第三回 前編", "第三回 後編")), "while 第三回 is one")
    s.check(not speaks(L("", "", ""), {""}), "and an untitled row is marked nothing")
    s.check(speaks(L("出会い", "別れ", "再会"), {"出会い", "別れ", "再会"}),
            "a short run the platform marks 読切 throughout is the platform's one-shot")
    s.check(speaks(L("第1話", "第2話", work="魔法使いの作庭/よみきり")),
            "and so is one whose own title says 読切")
    s.check(speaks({"chapters": 1}) and not speaks({"chapters": 39}),
            "a row with no list answers from its count")

    # THE CATALOGUE PATH AGREES. A work whose own title says 読切 is one at any length, ruled by
    # the owner on 2026-12-20; it stopped at a second chapter.
    why = b.catalogue_oneshot_why
    two = {"chapters": [{"title": "ガラスノキック"}, {"title": "ガラスノキック 後編"}]}
    s.eq(why(two, "ガラスノキック/読み切り", "p", False, set()), "work-title-marked",
         "a title saying 読切 decides at two chapters")
    s.eq(why({"chapters": [{"title": f"第{i}話"} for i in range(1, 6)]}, "作品/読み切り", "p", True,
             set()), "work-title-marked", "and at five, partly held")
    s.eq(why({"chapters": [{"title": "Vol.1"}, {"title": "Vol.2"}]}, "新作読切シリーズ", "p", False,
             set()), None, "but a title calling itself a シリーズ is a series, as on the feed path")
    s.eq(why({"chapters": [{"title": "第1話"}, {"title": "第2話"}]}, "作品", "p", False, set()),
         None, "and an unmarked title with numbered chapters is nothing")
    s.eq(why({"is_oneshot": True, "chapters": [{"title": "読切"}]}, "作品/読み切り", "p", False, set()),
         "platform-confirmed", "a platform's own word comes first, before every other route")
    s.eq(why({"chapters": [{"title": "読切 前編"}, {"title": "読切 後編"}]}, "作品", "p", False,
             set()), "every-chapter-marked", "then every chapter marked")
    one = {"chapters": [{"title": "作品", "content_id": "yomikiri-01"}]}
    s.eq(why(one, "作品", "p", False, set()), "id-marked", "then an id marked yomikiri")
    s.eq(why(one, "作品", "p", True, set()), None, "but not where we hold part of the work")


def oneshot_sentences(s):
    """The reason a row is a one-shot names its platform, and each sentence is in its language."""
    en, ja, inferred = b.oneshot_basis("platform-convention", "BOOK☆WALKER")
    s.check(en.startswith("BOOK☆WALKER titles") and ja.startswith("BOOK☆WALKERは"),
            "a named platform is in both sentences")
    s.check(inferred is False, "and the convention is the platform's, not our reading")
    en, ja, _i = b.oneshot_basis("platform-convention", None)
    s.check(en.startswith("the platform titles"), "with none named, the English says the platform")
    s.check("the platform" not in ja and ja.startswith("掲載サイトは"),
            "and the Japanese says it in Japanese: 106 rows read 'the platformは'")


    # A SHOP'S 単話 DO NOT SPEAK FOR A WORK A WEB PLATFORM SERIALISES, however long the run.
    shop = {"url": "https://bookwalker.jp/series/188653/", "chapters": 133, "latest": "2025-04-17"}
    web = {"url": "https://manga-one.com/viewer/70173", "chapters": 9, "latest": "2026-10-30"}
    stamped = dict(web, dates_imported=True, chapters=40)
    s.eq(sorted([shop, web], key=b.primary_order, reverse=True)[0], web,
         "マンガワン's nine chapters head the work, not BOOK☆WALKER's 133")
    s.eq(sorted([shop], key=b.primary_order, reverse=True)[0], shop,
         "and a work sold only by the chapter is still headed by its shop")
    s.eq(sorted([stamped, web], key=b.primary_order, reverse=True)[0], web,
         "while among web rows a run of import stamps still loses to one that was watched")


    # ONE CHAPTER AT ONE ADDRESS IS ONE ROW, whatever each route calls its work.
    url = "https://tonarinoyj.jp/episode/12207421984447306235"
    feed = {"work": "燕のあやかし画帳", "ep": "[特別読切] 燕のあやかし画帳", "url": url,
            "plat": "tonarinoyj", "plat_name": "となりのヤングジャンプ", "pub": "2026-11-06"}
    page = dict(feed, work="[特別読切] 燕のあやかし画帳")
    s.check(set(b.chapter_keys(feed)) & set(b.chapter_keys(page)),
            "the feed's row and the confirmation's row for 燕のあやかし画帳 share a key")
    s.check(not set(b.chapter_keys(feed)) & set(b.chapter_keys(dict(feed, ep="第2話"))),
            "while a second chapter at the same address is a second row")
    s.check(not set(b.chapter_keys(dict(feed, url=""))) & set(b.chapter_keys(dict(page, url=""))),
            "and with no address, two names for the work are still two rows")
    s.check(not set(b.chapter_keys(dict(feed, ep="", pub="2026-11-01")))
            & set(b.chapter_keys(dict(feed, ep="", pub="2026-11-06"))),
            "a row naming no chapter is told apart by its day")


    # TWO BOOKS WITH NO NUMBER AND NO NAME ARE CALLED WHAT THEIR ISBN IS PUBLISHED AS.
    q = b.name_volumes([{"isbn": "9784823600289", "published": "2020-03"},
                        {"isbn": "9784823600272", "published": "2020-03"}], "Qualia", {},
                       {"9784823600272": "Qualia -Envy-", "9784823600289": "Qualia -Jealousy-"})
    s.eq([v.get("designation") for v in q], ["Jealousy", "Envy"],
         "Qualia's two books are told apart by the names the shop sells them under")
    k = b.name_volumes([{"isbn": "9784758022217"}, {"isbn": "9784758022224"}], "クダンノフォークロア",
                       {"9784758022217": "クダンノフォークロア",
                        "9784758022224": "クダンノフォークロア 特装版"},
                       {"9784758022224": "別の名前"})
    s.eq([v.get("designation") for v in k], [None, "特装版"],
         "the publisher's catalogue is asked first, and a book printed under the work's own title"
         " needs no name beside it")
    n = b.name_volumes([{"isbn": "1"}, {"isbn": "2"}], "Mr.マロウブルー", {},
                       {"1": "Mr.マロウブルー【第１巻】", "2": "Mr.マロウブルー【第２巻】"})
    s.eq([(v.get("number"), v.get("number_n")) for v in n], [("1", 1), ("2", 2)],
         "a name stating a number gives the volume its number")
    one = b.name_volumes([{"isbn": "1"}, {"isbn": "2", "number": "2"}], "X", {}, {"1": "X -A-"})
    s.check("designation" not in one[0], "a lone unnamed book is not told apart from anything")
    held = b.name_volumes([{"isbn": "1", "designation": "上"}, {"isbn": "2"}, {"isbn": "3"}], "X",
                          {}, {"1": "X -A-", "2": "X -B-"})
    s.eq([v.get("designation") for v in held], ["上", "B", None],
         "a record's own name is never replaced, and an ISBN nobody names stays as it was")


def a_work_out_of_sight_is_held(s):
    """PERSISTENCE-PLAN §5b: a work no platform has shown us for two weeks, held at the last look."""
    import datetime
    today = datetime.date(2026, 12, 2)
    def held(*a):
        """The function as the build calls it, with the one look the case names as its list."""
        return b.held_at_last_look(*a[:6], [a[6]], a[7])
    s.eq(held("slow", "x", "y", "2026-08-01", "2026-08-01", [], "2026-11-25", today), None,
         "a work a platform answered within two weeks is computed as before")
    s.eq(held("completed", "x", "y", "2026-08-01", "2026-08-01", [], "2026-10-22", today), None,
         "and an ending is a statement no look changes")
    s.eq(held("dormant", "no chapter for 400 days, and nothing states it has ended", "400日間…",
              "2025-10-01", "2025-10-01", [], "2026-10-22", today),
         ("dormant", "no chapter for 400 days, and nothing states it has ended; not checked since "
                     "2026-10-22", "400日間…。2026-10-22以降は未確認"),
         "where the held state is the work's own, its sentence is kept and says the count stopped")
    s.eq(held("slow", "reviewed and found still running: 連載中", None, "2026-08-01", "2026-08-01",
              [], "2026-10-22", today)[1],
         "reviewed and found still running: 連載中; not checked since 2026-10-22",
         "a reviewer's verdict is kept whole")
    s.eq(held("dormant", "reviewed and found still running: 連載中", None, "2025-11-01",
              "2025-11-01", [], "2026-10-01", today)[:2],
         ("slow", "the newest chapter we hold is from 2025-11-01, and no platform has been read "
                  "since 2026-10-01; reviewed and found still running: 連載中"),
         "and kept where the held state's sentence replaces the rest")
    rev = {"basis": "連載は続いている。", "basis_en": "The run continues."}
    s.eq(b.reviewed_running(rev),
         ("reviewed and found still running: The run continues.", "確認済み、連載継続中：連載は続いている。"),
         "a review that found a work running speaks English on the English page and Japanese beside it")
    s.eq(b.reviewed_running({"basis": "連載中"}), ("reviewed and found still running: 連載中", None),
         "and one with no English keeps its Japanese where it always was")
    s.eq(held("slow", "x", "連載は続いている。", "2026-08-01", "2026-08-01", [], "2026-10-22",
              today)[2], "連載は続いている。2026-10-22以降は未確認",
         "a basis ending in 。 joins the held sentence with one stop")
    s.check(held("dormant", b.reviewed_running(rev)[0], None, "2025-11-01", "2025-11-01", [],
                 "2026-10-01", today)[1].endswith(b.reviewed_running(rev)[0]),
            "the verdict is written with the spelling the hold looks for")
    en, ja = b.reviewed_running(rev)
    s.eq(held("dormant", en, ja, "2025-11-01", "2025-11-01", [], "2026-10-01", today)[2],
         "最新話は2025-11-01で、2026-10-01以降はどのプラットフォームも未確認。確認済み、連載継続中：連載は続いている",
         "and the Japanese keeps it too, one stop between the two sentences")
    s.eq(held("dormant", en, ja, "2025-12-01", "2025-12-01", ["2026-01-10", "2026-02-10"],
              "2026-03-01", today)[2],
         "最新話以降2回続けて休載があり、直近の休載は2026-02-10。2026-03-01以降は未確認。確認済み、連載継続中：連載は続いている",
         "where a hiatus replaces the sentence as well")
    s.eq(held("dormant", "no chapter for 400 days", "x日間", "2025-11-01", "2025-11-01", [],
              "2026-10-01", today)[2], "最新話は2025-11-01で、2026-10-01以降はどのプラットフォームも未確認",
         "while a sentence that was no review carries nothing over")
    # EVERY STATE SENTENCE IS WRITTEN IN BOTH LANGUAGES AT ONCE. 61 works had English and no
    # Japanese on 2026-12-20, each from a place that replaced the English and left the Japanese out.
    for name, (en, ja) in (("hiatus", b.hiatus_basis(2, "2026-12-01")),
                           ("behind", b.behind_basis(47, 9)),
                           ("imported", b.IMPORTED_BASIS),
                           ("quiet", b.quiet_basis(12, "2026-12-08")),
                           ("today", b.quiet_basis(0, "2026-12-20"))):
        s.check(bool(en) and bool(ja), f"the {name} sentence has both languages")
    s.check("12日間" in b.quiet_basis(12, "2026-12-08")[1] and "2026-12-08" in b.quiet_basis(12, "2026-12-08")[1],
            "and the Japanese states the same count and date as the English")
    s.check("47話" in b.behind_basis(47, 9)[1] and "9話" in b.behind_basis(47, 9)[1],
            "the count behind is stated in both")
    s.check("0 day" not in b.quiet_basis(0, "2026-12-20")[0],
            "a chapter that arrived today is not 'no chapter for 0 days'")
    s.eq(held("slow", "no chapter for 123 days", "123日間", "2026-08-01", "2026-08-01", [],
              "2026-09-01", today),
         ("active", "the newest chapter we hold is from 2026-08-01, and no platform has been read "
                    "since 2026-09-01", "最新話は2026-08-01で、2026-09-01以降はどのプラットフォームも未確認"),
         "silence after the last look does not age the work, and the sentence names the look "
         "with no count to correct")
    s.eq(held("dormant", "x", None, "2026-07-01", "2026-07-01", ["2026-08-01", "2026-09-01"],
              "2026-09-20", today)[0], "hiatus",
         "two fresh notices at the last look hold a hiatus that today's count would have let lapse")
    s.eq(held("hiatus", "2 skipped", None, "2026-07-10", "2026-07-01", ["2026-08-01", "2026-09-01"],
              "2026-09-20", today), ("hiatus", "2 skipped; not checked since 2026-09-20", None),
         "and another platform's later date does not end it")
    s.eq(held("hiatus", "2 skipped", None, "2025-12-01", "2025-12-01", ["2026-01-10", "2026-02-10"],
              "2026-10-22", today)[0], "slow",
         "a notice stale at the last look lapses to the age at that look")
    s.eq(held("active", "a chapter arrived today, and nothing states it has ended", None,
              "2026-10-22", "2026-10-22", [], "2026-10-22", today)[0], "active",
         "a chapter on the day of the last look is active, held")
    s.eq(b.held_at_last_look("slow", "x", None, "2026-08-01", "2026-08-01", [],
                             ["2026-10-05", "2026-11"], today)[0:2],
         ("slow", "x; not checked since 2026-10-05"),
         "a look of month precision is set aside before the newest is taken, as the emitter does")
    s.eq(b._ser.held_since("slow", "2026-08-01", ["2026-08-02"], ""), None,
         "and a build day nobody knows holds nothing")
    s.eq(held("slow", "x", None, "2026-08-01", "2026-08-01", [], True, today), None,
         "and a look that is not a date holds nothing")
    # main() is not run here, so the wiring is read from the source: the newest look across the
    # work's rows decides, and the held sentences are published in both fields.
    src = pathlib.Path(__file__).resolve().parent.joinpath("build.py").read_text(encoding="utf-8")
    s.check('_looks = [r.get("retrieved") for r in one_source_per_address(rows)]' in src
            and "_held_work = held_at_last_look(" in src
            and '_state_basis if _state != best["state"] or _held_work' in src
            and '"state_basis_ja": (_held_ja if _held_work' in src
            and 'if _state in ("active", "slow") and not _held_work else None' in src,
            "the work's newest look decides, the held sentences are what is published, and a held "
            "work projects no next chapter")


def sources_say_where_they_stand(s):
    """PERSISTENCE-PLAN step 5: each source's standing, and the day it was last confirmed."""
    import datetime
    today = datetime.date(2026, 12, 2)
    checks = {"Ｐ|作品": {"result": "blocked", "since": "2026-10-22", "last_checked": "2026-12-01"},
              "P|消えた": {"result": "missing", "since": "2026-11-20", "nights": 12,
                          "last_checked": "2026-12-01"}}
    s.eq(b.source_standing(checks, {}, {}, "P", "作品", today), ("refused", "2026-10-22"),
         "an address refusing us is refused since its first night, found through the title fold")
    s.eq(b.source_standing(checks, {}, {}, "P", "消えた", today), ("withdrawn", "2026-11-20"),
         "twelve nights of the platform saying it is gone withdraw the work")
    s.eq(b.source_standing({}, {}, {b.norm_work("裏サンデー"): "2026-12-02"}, "裏サンデー", "x", today),
         ("withdrawn", "2026-12-02"), "the owner's closure ruling withdraws at once")
    s.eq(b.source_standing({}, {"Q": {"refused_since": "2026-10-22", "last_reached": "2026-10-01"}},
                           {}, "Q", "x", today), ("refused", "2026-10-22"),
         "a platform closed to us as a whole refuses each of its works")
    s.eq(b.source_standing({}, {}, {}, "R", "x", today), (None, None), "and nothing known says nothing")
    s.eq(b.source_standing({}, {}, {b.norm_work("P"): "2027-01-31"}, "P", "x", today), (None, None),
         "a closure ruled for a later day is not one yet")
    s.eq(b.source_standing({"Q|y": {"result": "ok", "last_reached": "2026-09-01",
                                    "last_checked": "2026-09-01"}},
                           {"Q": {"refused_since": "2026-10-22", "last_reached": "2026-10-01"}},
                           {}, "Q", "y", today), ("refused", "2026-10-22"),
         "and a platform refusing us since a later day outranks an address last answered before it")

    # WHEN A ROW WAS LAST READ: its own date, else its file's; `read: true` is not a date.
    import datetime as _dt
    doc = {"retrieved": "2026-12-02"}
    s.eq([b.read_on(w, doc) for w in ({"read": "2026-11-06"}, {"read": _dt.date(2026, 11, 6)},
                                      {"read": True}, {})],
         ["2026-11-06", "2026-11-06", "2026-12-02", "2026-12-02"],
         "a carried row's own read day, as text or a date, and the file's day otherwise")
    # AND THE INGEST TAKES IT FROM THERE, where an offer's `retrieved` is decided. main() is not
    # run here, so the wiring is read from the source: a second copy of the rule would be the fault.
    src = pathlib.Path(__file__).resolve().parent.joinpath("build.py").read_text(encoding="utf-8")
    s.check("_readon = read_on(w, _d)" in src and 'str(_d.get("retrieved") or "")[:10]\n' not in src,
            "the platform's last-read day of a row is read through read_on and nowhere else")


def load_names_degrades_whole(s):
    """With kana unimportable, load_names returns the three empty maps its caller unpacks."""
    held = sys.modules.get("kana")
    sys.modules["kana"] = None
    try:
        got = b.load_names()
    finally:
        if held is None:
            sys.modules.pop("kana", None)
        else:
            sys.modules["kana"] = held
    s.eq(got, ({}, {}, {}), "the fallback returns three maps, as the normal path does")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "build"))
