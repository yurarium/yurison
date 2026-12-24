#!/usr/bin/env python3
"""bwingest.py: a shop that states no ISBN, joined on a title and reviewed after."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import bwingest as bw  # noqa: E402
import testkit  # noqa: E402

COVERS = ["adapters/bwingest.py", "data/identity/distinct-titles.yaml"]


def work(**kw):
    base = {"shop_id": "u1", "url": "https://bookwalker.jp/de-u1/", "publisher": "一迅社",
            "imprint": "百合姫コミックス", "authors": ["袴田めら"], "completed": True,
            "first_publication": {"venue": "一迅社", "date_basis": "no-print-edition"},
            "volumes": [
                {"title": "初恋姉妹 1", "series_title": "初恋姉妹", "printed": "2014-02-14",
                 "delivered": "2016-08-01"},
                {"title": "初恋姉妹 2", "series_title": "初恋姉妹", "delivered": "2016-08-01"}]}
    base.update(kw)
    return base


def main(s):
    r = bw.record(work(), "2026-08-06")
    s.eq(r["retrieved"], "2026-08-06", "a record carries the day its own volumes were read")
    s.eq(r["title"], "初恋姉妹", "the series name is the work's title where the shop groups it")
    s.eq(r["volume_count"], 2, "with as many volumes as the shop showed")
    s.eq([v["number"] for v in r["volumes"]], ["1", "2"],
         "numbered as the shop's own product titles number them")
    s.eq(r["first_published"], "2014-02-14",
         "dated by the print edition the file was made from, which is a publication of the work")

    # THE DELIVERY DATE IS NEVER THE PUBLICATION DATE. It is the day the shop began selling a file
    # and runs years late on a back catalogue: 2016 for a 2014 book, above.
    s.eq(r["volumes"][0]["delivered"], "2016-08-01", "recorded, because it is a fact about the shop")
    s.eq(r["volumes"][1].get("published"), None, "and never promoted where no print date is stated")

    undated = bw.record(work(volumes=[{"title": "x", "series_title": "x", "delivered": "2020-01-01"}]),
                        "2026-08-06")
    s.eq(undated["first_published"], None, "a work the shop never dates is undated")
    s.eq(undated["date_basis"], "no-print-edition", "and says why, rather than borrowing a date")

    # A SINGLE VOLUME IS ITS OWN TITLE. 528 rows have no series grouping because the work is one
    # book, and its volume title is the work's name.
    one = bw.record(work(volumes=[{"title": "結婚するってよ", "series_title": None}]), "2026-08-06")
    s.eq(one["title"], "結婚するってよ", "a lone volume's title is the work's title")
    s.eq(one["volumes"][0]["number"], None, "and it carries no volume number, having no siblings")

    # A multi-volume work with no series name loses the number from the title, not from the words.
    two = bw.record(work(volumes=[{"title": "ふたりの話 1", "series_title": None},
                                  {"title": "ふたりの話 2", "series_title": None}]), "2026-08-06")
    s.eq(two["title"], "ふたりの話", "a volume number is stripped from a borrowed title")

    # A SHOP HOLDING ONE VOLUME STILL NUMBERS IT, and stripping only where there were siblings sent
    # `うどみょん１` to the works list with the number in its name. The shop stocks one volume of a
    # doujin, so the sibling test could never fire on exactly the works that needed it.
    lone = bw.record(work(volumes=[{"title": "うどみょん１", "series_title": None}]), "2026-08-06")
    s.eq(lone["title"], "うどみょん", "a lone volume's number is not part of the work's name either")

    # AND WHAT SITS BEFORE THE NUMBER IS WHAT SAYS WHETHER IT IS ONE. Seven of the nine single
    # volumes ending in a digit are ギロチン銀座's 再録集, where the number counts re-collections and
    # belongs to that word. Stripping by shape alone renames every one of them.
    kept = bw.record(work(volumes=[{"title": "乙女ホリック 再録集4", "series_title": None}]), "2026-08-06")
    s.eq(kept["title"], "乙女ホリック 再録集4", "a number a counter word governs stays in the title")
    s.eq(bw.without_volume_number("ガチ恋カウント2.9"), "ガチ恋カウント2.9",
         "and a digit inside a number is not a volume")
    s.eq(bw.without_volume_number("百合姫 第3巻"), "百合姫", "第 and 巻 around it are still a volume")
    s.eq(bw.without_volume_number("2"), "2", "a title that is only a number keeps it, having no other")

    # A HALF-WIDTH DIGIT GLUED TO A NAME IS THE NAME. These are the counter-cases that stop the rule
    # from being "ends in a digit", and every one of them is a shipped row.
    for name in ("魔法少女201", "あやめ14", "Smile0", "P-0004", "ラブフェロモンNo.5",
                 "百合姫表紙集 2011-2025", "小学生百合2019", "百合癖シチュ100"):
        s.eq(bw.without_volume_number(name), name, f"{name} keeps the number that is its name")

    # AND A SENTENCE-FINAL MARK MARKS ONE OFF, which is what tells `ふぉーおぶあかいんど！2` from
    # `あやめ14`: both are one volume with a half-width digit and only one has a boundary.
    s.eq(bw.without_volume_number("ふぉーおぶあかいんど！2"), "ふぉーおぶあかいんど！",
         "a number after ！ is a volume, and the mark stays with the name")

    # NOTHING CAPTURED IS NOT A WORK WITHOUT A NAME. 284 rows read no volumes at all.
    s.eq(bw.record(work(volumes=[]), "2026-08-06"), None,
         "a work the capture could not open is skipped rather than invented")

    # THE EDITION LABEL IS NOT PART OF THE NAME. BOOK☆WALKER writes it into the volume title on
    # 771 of 2,093 works, and leaving it there put a Latin imprint inside a Japanese reading:
    # ヒメチャン ワ オモイ オンナ （fuz コミックス）.
    s.eq(bw.strip_imprint("雪解けとアガパンサス（電撃コミックスNEXT）"),
         ("雪解けとアガパンサス", "電撃コミックスNEXT"), "the label comes off and is kept as the imprint")
    s.eq(bw.strip_imprint("ふつうの話")[0], "ふつうの話", "a title without one is untouched")
    # THE RECORD ANSWERS THE QUESTION ABOUT ITSELF. A word list caught 電撃コミックスNEXT and missed
    # ナンバーナイン, 百合コレ and orSiS, which are publishers and imprints carrying no such word.
    s.eq(bw.strip_imprint("黒の世界は白墨に染まる（orSiS）", "ぶんか社", "orSiS"),
         ("黒の世界は白墨に染まる", "orSiS"), "a bracket holding this record's own imprint is a label")
    s.eq(bw.strip_imprint("私が殺しました（ナンバーナイン）", "ナンバーナイン", None),
         ("私が殺しました", "ナンバーナイン"), "and so is one holding its own publisher")
    s.eq(bw.strip_imprint("白き乙女の人狼（ウェアウルフ）", "竹書房", "バンブーコミックス")[0],
         "白き乙女の人狼（ウェアウルフ）", "a reading gloss belongs to the title and stays")
    s.eq(bw.strip_imprint("彼氏の女友達がぐいぐい来る（私に）", "一迅社", "百合姫")[0],
         "彼氏の女友達がぐいぐい来る（私に）", "and so does a bracket the author wrote")
    s.eq(bw.strip_imprint("わたしが恋人になれるわけないじゃん（※ムリじゃなかった!?）")[0],
         "わたしが恋人になれるわけないじゃん（※ムリじゃなかった!?）",
         "and a bracket that is part of the title is not an edition label")
    lab = bw.record(work(imprint=None, volumes=[{"title": "作品名（百合姫コミックス）",
                                                 "series_title": "作品名（百合姫コミックス）"}]),
                    "2026-08-06")
    s.eq((lab["title"], lab["imprint"]), ("作品名", "百合姫コミックス"),
         "so a record takes the imprint from the title where the shop states none")

    # WHAT A SHOP SELLS ONE CHAPTER AT A TIME IS NOT A SET OF VOLUMES.
    # ── A POSITION IN A LISTING IS NOT A VOLUME NUMBER ────────────────────────────────────────
    #
    # THE FAULT THIS REPLACED, in the record it was found on. BOOK☆WALKER sells 32 products under
    # MURCIÉLAGO: 29 volumes and 3 free samples of volumes already in the list. The number was the
    # item's index, so the corpus published a 29 volume series as 32 volumes, invented volumes 30,
    # 31 and 32, and put every date after the second sample beside the wrong number.
    mur = bw.record(work(
        title="MURCIÉLAGO -ムルシエラゴ-",
        volumes=[{"title": "MURCIELAGO -ムルシエラゴ- 1巻", "series_title": "MURCIÉLAGO -ムルシエラゴ-",
                  "printed": "2014-04-25"},
                 {"title": "MURCIÉLAGO -ムルシエラゴ- 1巻【無料お試し版】",
                  "series_title": "MURCIÉLAGO -ムルシエラゴ-", "delivered": "2026-07-22"},
                 {"title": "MURCIELAGO -ムルシエラゴ- 2巻", "series_title": "MURCIÉLAGO -ムルシエラゴ-",
                  "printed": "2014-04-25"},
                 {"title": "【最新刊】MURCIÉLAGO -ムルシエラゴ- 29巻",
                  "series_title": "MURCIÉLAGO -ムルシエラゴ-", "delivered": "2026-07-24"}]),
        "2026-08-06")
    s.eq([v["number"] for v in mur["volumes"]], ["1", "2", "29"],
         "the shop's own numbers, and the free sample is not among them")
    s.eq(mur["volume_count"], 3,
         "SO THE COUNT IS OF VOLUMES AND NOT OF PRODUCTS; counting items gave 32 for a work with 29")
    s.check(all("お試し版" not in v["title"] for v in mur["volumes"]),
            "a free sample is dropped the way 単話 is, because the question is how long the work is")

    # AND THE LISTING IS NOT IN VOLUME ORDER, which is the half of the fault the samples hide.
    # パロスの剣 lists its newest volume first, so volume 3 went out as volume 1.
    par = bw.record(work(title="パロスの剣", volumes=[
        {"title": "【最新刊】パロスの剣　3巻", "series_title": "パロスの剣", "printed": "2016-01-01"},
        {"title": "パロスの剣　1巻", "series_title": "パロスの剣", "printed": "2014-01-01"},
        {"title": "パロスの剣　2巻", "series_title": "パロスの剣", "printed": "2015-01-01"}]),
        "2026-08-06")
    s.eq([v["number"] for v in par["volumes"]], ["3", "1", "2"],
         "each volume keeps the number its own title states, whatever order the shop listed it in")
    s.eq([v["published"] for v in par["volumes"]], ["2016-01-01", "2014-01-01", "2015-01-01"],
         "so a date stays beside the volume it belongs to")

    # A SERIES FILED UNDER ITS IMPRINT still names its volumes without it, and the two have to meet:
    # 3,634 of 4,792 rows miss where the imprint is left on the series title.
    imp = bw.record(work(title="さかさまロリポップ", imprint="まんがタイムKRコミックス", volumes=[
        {"title": "さかさまロリポップ　１巻",
         "series_title": "さかさまロリポップ（まんがタイムKRコミックス）", "printed": "2015-01-01"},
        {"title": "さかさまロリポップ　２巻",
         "series_title": "さかさまロリポップ（まんがタイムKRコミックス）", "printed": "2016-01-01"}]),
        "2026-08-06")
    s.eq([v["number"] for v in imp["volumes"]], ["1", "2"],
         "the imprint comes off the series name before the volume titles are read against it")

    # AND WHAT THE SHOP DOES NOT NUMBER IS NOT NUMBERED. `百合シリーズ` is a shop umbrella over
    # differently named books, and giving them 1, 2, 3 would assert a run that does not exist.
    umb = bw.record(work(title="百合シリーズ", volumes=[
        {"title": "ドSさんはヤキモチちゃんが大好き", "series_title": "百合シリーズ"},
        {"title": "ヤキモチちゃんとドSさんのラブらいふ", "series_title": "百合シリーズ"}]),
        "2026-08-06")
    s.eq([v["number"] for v in umb["volumes"]], [None, None],
         "a work the shop numbers nowhere carries no numbers")
    s.eq(umb["volume_count"], 2,
         "and the count falls back on how many items there are, which is all that can be said")

    # ── WHAT A RECORD SAYS ABOUT AN INSTALMENT THAT IS NOT A NUMBER ───────────────────────────
    #
    # コミック百合姫's page read `Volumes 119` above `119 with no date and nothing else recorded`,
    # over 117 issues whose own names and delivery dates were in the record the whole time. An
    # issue is designated by its cover date, which is a LABEL: the magazine has run
    # `Vol. 7 Winter 2007` quarterly, then bimonthly, then unnumbered, and only now monthly, so
    # nothing is derived from one. Ruled by the project owner 2026-08-12.
    mag = bw.record(work(title="コミック百合姫", volumes=[
        {"title": "コミック百合姫 2017年1月号[雑誌]", "series_title": "コミック百合姫",
         "delivered": "2016-11-18"},
        {"title": "【最新刊】コミック百合姫 2026年9月号[雑誌]", "series_title": "コミック百合姫",
         "delivered": "2026-07-16"}]), "2026-08-06")
    s.eq([v["number"] for v in mag["volumes"]], [None, None],
         "an issue named by its cover date states no volume number")
    s.eq([v["designation"] for v in mag["volumes"]], ["2017年1月号", "2026年9月号"],
         "AND WHAT IT IS CALLED IS CARRIED WHOLE, which is the only thing 119 rows had")
    s.check(mag["periodical"],
            "the shop's own `[雑誌]` says what these are, so a page need not call them volumes")

    # AND `創刊号` IS A POSITION SAID IN WORDS, not a label. ガレット runs No.2 to No.37 with its
    # inaugural issue as the only row the shop leaves unnumbered.
    gal = bw.record(work(title="ガレット", volumes=[
        {"title": "ガレット 創刊号", "series_title": "ガレット", "printed": "2018-04-15"},
        {"title": "ガレット No.2", "series_title": "ガレット", "printed": "2018-04-15"}]),
        "2026-08-06")
    s.eq([v["number"] for v in gal["volumes"]], ["創刊号", "2"],
         "the shop's own word is kept, so the number a record states is always in its own title")
    s.check(not gal.get("periodical"),
            "ガレット is a magazine and carries no `[雑誌]`, so nothing here marks it one")
    s.check("designation" not in gal["volumes"][0],
            "and a row that states a number needs no label beside it")

    # A PRODUCT THAT IS THE WORK SAYS NOTHING THE WORK'S TITLE DOES NOT, so nothing is invented to
    # put on the row. What such a row has is the day the shop began selling it.
    one = bw.record(work(title="淡影の甘露", volumes=[
        {"title": "淡影の甘露", "series_title": "淡影の甘露", "delivered": "2019-03-01"}]),
        "2026-08-06")
    s.check("designation" not in one["volumes"][0], "a lone volume that is the work is not labelled")
    s.eq(one["volumes"][0]["delivered"], "2019-03-01", "and carries the shop's own date")

    # STORIES SOLD UNDER THEIR ANTHOLOGY'S NAME ARE TOLD APART BY THEIR OWN, and only where needed.
    s_ = "恋愛ショートアンソロジーコミック"
    two = bw.volumes_of(work(volumes=[
        {"title": f"たとえばこんな恋愛様式　{s_}", "series_title": s_, "delivered": "2021-09-24"},
        {"title": f"好きになったらだめな人　{s_}", "series_title": s_, "delivered": "2021-09-29"}]), s_)
    s.eq([v.get("designation") for v in two], ["たとえばこんな恋愛様式", "好きになったらだめな人"],
         "two stories that would read as the anthology twice are each called by name")
    lone = bw.volumes_of(work(volumes=[
        {"title": "奏　青春バンド百合アンソロジー", "series_title": "青春バンド百合アンソロジー",
         "delivered": "2023-01-01"},
        {"title": "青春バンド百合アンソロジー 2", "series_title": "青春バンド百合アンソロジー"}]),
        "青春バンド百合アンソロジー")
    s.check("designation" not in lone[0],
            "while a book whose title merely runs longer than its series name is left as it was")

    # 付き合ってあげてもいいかな【単話】 lists 133 items, numbered （１） to （133） by the shop
    # itself, and calling them 第1巻 to 第133巻 says the work is 133 volumes long.
    s.check(bw.chapterwise("付き合ってあげてもいいかな【単話】"), "単話 is sold one chapter at a time")
    s.check(bw.chapterwise("女子校だからセーフ【単話版】"), "and so is 単話版")
    s.check(bw.chapterwise("ある話【分冊版】"), "and 分冊版, a volume split into parts sold apart")
    s.check(not bw.chapterwise("ふつうの単行本"), "an ordinary volume release is not")
    ch = bw.record(work(volumes=[{"title": "話【単話】（1）", "series_title": "話【単話】"},
                                 {"title": "話【単話】（2）", "series_title": "話【単話】"}]),
                   "2026-08-06")
    s.eq(ch["volume_count"], 0, "so it counts no volumes")
    s.eq(ch["volumes"], [], "and lists none, because it has none")
    s.eq(ch["chapter_count"], 2, "the items are counted as what they are")
    s.eq(len(ch["chapters"]), 2, "and kept, so their dates are not lost")

    # 単話 ARE CHAPTERS, and reach the build as one: the writer dropped them, so the dates were
    # read and lost. Each item is called what the shop numbers it and dated by its delivery.
    tw = bw.record(work(title="付き合ってあげてもいいかな【単話】", completed="completed", volumes=[
        {"title": "付き合ってあげてもいいかな【単話】（２）", "series_title": "付き合ってあげてもいいかな【単話】",
         "delivered": "2019-01-18"},
        {"title": "付き合ってあげてもいいかな【単話】（１）", "series_title": "付き合ってあげてもいいかな【単話】",
         "delivered": "2019-01-11"},
        {"title": "付き合ってあげてもいいかな【単話】（３）", "series_title": "付き合ってあげてもいいかな【単話】"}]),
        "2026-08-06")
    rows = bw.chapter_rows([tw, bw.record(work(), "2026-08-06")])
    s.eq(len(rows), 1, "a listing sold by the volume gives no chapters")
    s.eq(rows[0]["work_title"], "付き合ってあげてもいいかな", "the work is named without the shop's marking")
    s.eq([(c["title"], c["updated"]) for c in rows[0]["chapters"]],
         [("1", "2019-01-11"), ("2", "2019-01-18")],
         "each chapter is the number the shop wrote, in the order it went on sale, and an item with"
         " no delivery date gives no chapter")
    s.eq(rows[0]["chapters"][0]["access_modes"], ["purchase"], "a 単話 is sold")
    s.eq(rows[0]["status"], "完結", "and a listing the shop calls complete says so")
    story = bw.record(work(title="SM百合えっちアンソロジー『カガミアワセ』【単話】", completed=None, volumes=[
        {"title": "SM百合えっちアンソロジー『カガミアワセ』【単話】",
         "series_title": "SM百合えっちアンソロジー『カガミアワセ』【単話】（百合姫コミックス）",
         "delivered": "2024-08-29"}]), "2026-08-06")
    one = bw.chapter_rows([story])[0]
    s.eq([c["title"] for c in one["chapters"]], ["SM百合えっちアンソロジー『カガミアワセ』"],
         "a listing of one unnumbered item is the whole story, and its chapter carries its title")
    s.check("status" not in one, "and a listing that says nothing of completion says nothing")
    import json as _json
    import yaml as _yaml
    doc = _yaml.safe_load(bw.chapter_file(rows, "2026-11-08",
                                          lambda v: _json.dumps(v, ensure_ascii=False)))
    s.eq((doc["record_type"], doc["platform_name"], doc["date_basis"]),
         ("web_work_chapters", "BOOK☆WALKER", "shop-delivery-date"),
         "the file is a chapter list the build reads, dated by delivery and saying so")
    s.eq(doc["works"][0]["chapters"][1], {"title": "2", "updated": __import__("datetime").date(2019, 1, 18),
                                          "access_modes": ["purchase"]}, "and parses back whole")

    # A MATCHING TITLE DECIDES WHICH PILE, NEVER A MERGE. トワ・エ・モア is one title over two
    # unrelated works, which is why this cannot be allowed to join anything by itself.
    recs = [{"_key": "a", "title": "A"}, {"_key": "b", "title": "B"}]
    new, review = bw.split(recs, {"b"})
    s.eq([x["title"] for x in new], ["A"], "a title we do not hold is a new work")
    s.eq([x["title"] for x in review], ["B"], "and one we do hold waits for a person")
    # 春夏秋冬 IS TWO WORKS, and 蒼樹めい's left the corpus into the one 蔵王大志 and 影木栄貴 drew.
    two = [{"_key": "春夏秋冬", "shop_id": "531757"}, {"_key": "春夏秋冬", "shop_id": "e593ce8b"}]
    ruled = bw.distinct_listings()
    s.check("531757" in ruled, "the ruling is read from the overlay")
    new, review = bw.split(two, {"春夏秋冬"}, ruled)
    s.eq(([x["shop_id"] for x in new], [x["shop_id"] for x in review]), (["531757"], ["e593ce8b"]),
         "a listing ruled a work of its own enters, and another under that title still waits")
    s.eq(bw.distinct_listings("/nonexistent.yaml"), set(), "with no overlay nothing is ruled")
    # AND THE PASS ITSELF ASKS FOR THE RULING, before the fold that keeps one listing per title: a
    # fuller listing under the same title is not kept in its place.
    import tempfile as _tmp
    import pathlib as _pl
    with _tmp.TemporaryDirectory() as d:
        d = _pl.Path(d)

        def listing(sid, who, n):
            return {"shop_id": sid, "id_kind": "series", "url": f"https://bookwalker.jp/series/{sid}/",
                    "authors": [who], "publisher": "社", "volumes": [
                        {"uuid": f"{sid}-{i}", "series_id": sid, "series_title": "春夏秋冬",
                         "title": f"春夏秋冬 {i}"} for i in range(1, n + 1)]}
        (d / "cap.yaml").write_text(__import__("json").dumps({"retrieved": "2026-12-24", "works": [
            listing("531757", "蒼樹めい", 2), listing("900001", "別の人", 5)]}), encoding="utf-8")
        (d / "titles.json").write_text(__import__("json").dumps({"titles": ["春夏秋冬"]}), encoding="utf-8")
        (d / "ruled.yaml").write_text(__import__("json").dumps({"listings": [
            {"shop": "bookwalker.jp", "shop_id": "531757"},
            {"shop": "cmoa.jp", "shop_id": "900001"}]}), encoding="utf-8")

        def run(ruling):
            out = d / f"out-{ruling}"
            bw.main(["--capture", str(d / "cap.yaml"), "--build", str(d), "--out", str(out),
                     "--review", str(d / "review.yaml"), "--chapters", str(d / "tanwa.yaml"),
                     "--admitted", str(d / "none.yaml"), "--distinct", str(d / ruling),
                     "--registry", str(d / "registry.yaml")])
            return sorted(f.stem for f in out.glob("*.yaml"))
        s.eq((run("absent.yaml"), run("ruled.yaml")), ([], ["bw-531757"]),
             "without the ruling both wait for a person, and with it the ruled listing is a record "
             "while one whose number another shop's ruling names still waits")
        # A SERIES OF BOOKS THE REGISTRY HOLDS ONE BY ONE waits for a person, and one it holds as a
        # series does not wait again.
        for anchors, want in ((["madb:bw-531757-2"], []),
                              (["madb:bw-531757-2", "madb:bw-531757"], ["bw-531757"]), ([], ["bw-531757"])):
            (d / "registry.yaml").write_text(__import__("json").dumps(
                {"works": [{"id": "w1", "anchors": anchors}]}), encoding="utf-8")
            (d / "titles.json").write_text('{"titles": []}', encoding="utf-8")
            (d / "one.yaml").write_text(__import__("json").dumps(
                {"retrieved": "2026-12-24", "works": [listing("531757", "蒼樹めい", 2)]}))
            out = d / f"series-{len(anchors)}"
            bw.main(["--capture", str(d / "one.yaml"), "--build", str(d), "--out", str(out),
                     "--review", str(d / "review.yaml"), "--chapters", str(d / "tanwa.yaml"),
                     "--admitted", str(d / "none.yaml"), "--distinct", str(d / "absent.yaml"),
                     "--registry", str(d / "registry.yaml")])
            s.eq(sorted(f.stem for f in out.glob("*.yaml")), want,
                 f"a series is written unless a volume of it is another work ({anchors})")
            s.eq("531757" in (d / "review.yaml").read_text(), not want, "and otherwise is in review")
        # THE BOOKS A SERIES GATHERS KEEP THEIR PLACE. The series is set aside before the folds, so a
        # held book with no record on disk is still written. A ruling lets the series in, and the two
        # then meet in the fold on their shared title, where the ruled one is written.
        book = dict(listing("bbb", "蒼樹めい", 0), volumes=[{"uuid": "bbb", "title": "春夏秋冬"}])
        series = listing("9", "蒼樹めい", 3)
        series["volumes"][0]["uuid"] = "bbb"
        (d / "both.yaml").write_text(__import__("json").dumps(
            {"retrieved": "2026-12-24", "works": [book, series]}))
        (d / "registry.yaml").write_text('{"works": [{"id": "w1", "anchors": ["madb:bw-bbb"]}]}')
        (d / "nine.yaml").write_text(
            '{"listings": [{"shop": "bookwalker.jp", "shop_id": "9"}]}')
        for ruling, want in (("absent.yaml", ["bw-bbb"]), ("nine.yaml", ["bw-9"])):
            out = d / f"both-{ruling}"
            bw.main(["--capture", str(d / "both.yaml"), "--build", str(d), "--out", str(out),
                     "--review", str(d / "review.yaml"), "--chapters", str(d / "tanwa.yaml"),
                     "--admitted", str(d / "none.yaml"), "--distinct", str(d / ruling),
                     "--registry", str(d / "registry.yaml")])
            got = {f.stem for f in out.glob("*.yaml")}
            s.eq(sorted(got), want, f"the book is written and the series waits, or as ruled ({ruling})")
            s.eq('gathers: ["bbb"]' in (d / "review.yaml").read_text(), want == ["bw-bbb"],
                 "and the row of a series that waits names the books held")
        pair = [{"shop_id": "9", "_volumes": ["bbb", "ccc"]}, {"shop_id": "ccc", "_volumes": ["ccc"]},
                {"shop_id": "ddd", "_volumes": ["ddd"]}]
        s.eq([[r["shop_id"] for r in part] for part in bw.sold_as_works(pair, {"9"})],
             [["9", "ddd"], ["ccc"]], "and one book of a series held as a work waits likewise")
        s.eq(bw.sold_as_works(pair, set())[1], [], "but not one of a series nobody holds")
        s.eq(bw.sold_as_works(pair, {"9"})[1][0]["gathers"], ["9"], "naming the series")
        s.check("distinct-titles.yaml" in (d / "out-ruled.yaml" / "bw-531757.yaml").read_text(),
                "and the record says it is here by a ruling")


    # ONE RECORD PER TITLE WITHIN A BATCH: the one already written, else the fuller listing.
    recs = [{"_key": "k", "shop_id": "579215", "volume_count": 3},
            {"_key": "k", "shop_id": "d2c9", "volume_count": 1},
            {"_key": "j", "shop_id": "1", "volume_count": 1}]
    keep, doubles = bw.one_per_title(recs, kept_ids={"d2c9"})
    s.eq(([r["shop_id"] for r in keep], [r["shop_id"] for r in doubles]), (["d2c9", "1"], ["579215"]),
         "the record the registry already stands on is kept")
    keep, doubles = bw.one_per_title(recs)
    s.eq([r["shop_id"] for r in keep], ["579215", "1"], "and otherwise the listing with more volumes")
    keep, doubles = bw.one_per_title(recs, kept_ids={"d2c9", "579215"})
    s.eq((len(keep), doubles), (3, []), "and two records both already written both stay")

    # ONE RECORD PER SHOP SERIES, whatever the titles say. 鈴木りつ短編集 was listed as series
    # 541043 and as its first volume, whose title carries the volume's subtitle.
    series = {"id_kind": "series", "shop_id": "541043", "volumes": [
        {"uuid": "4559", "series_id": "541043"}, {"uuid": "59aa", "series_id": "541043"}]}
    single = {"id_kind": "detail", "shop_id": "4559", "volumes": [
        {"uuid": "4559", "series_id": "541043"}, {"uuid": "59aa", "series_id": "541043"}]}
    s.eq((bw.series_of(series), bw.series_of(single)), ("541043", "541043"),
         "a series listing and its volume's own listing name the same series")
    s.eq(bw.series_of({"id_kind": "detail", "shop_id": "x", "volumes": [{"uuid": "y", "series_id": "9"}]}),
         None, "a listing whose own product is not among its volumes names no series")
    recs = [{"_key": "鈴木りつ短編集", "series_id": "541043", "shop_id": "541043", "volume_count": 2},
            {"_key": "鈴木りつ短編集考幻学入門", "series_id": "541043", "shop_id": "4559", "volume_count": 2},
            {"_key": "other", "series_id": None, "shop_id": "7", "volume_count": 1}]
    keep, doubles = bw.one_per_title(recs, kept_ids={"4559"}, key="series_id")
    s.eq(([r["shop_id"] for r in keep], [r["shop_id"] for r in doubles]), (["4559", "7"], ["541043"]),
         "a second listing of a series already written goes to review, and no series id folds nothing")

    labelled(s)


def labelled(s):
    """A work the publisher labels is written with the publisher's label, not the shelf's."""
    import json, tempfile, yaml
    q = pathlib.Path(tempfile.mkdtemp()) / "admitted.yaml"
    label = {"source": "kadokomi", "url": "https://comic-walker.com/detail/KC_002610_S",
             "retrieved": "2026-10-31"}
    q.write_text(json.dumps({"works": [
        {"shop": "bookwalker.jp", "shop_id": "6", "publisher_label": label},
        {"shop": "bookwalker.jp", "shop_id": "7"},
        {"shop": "cmoa.jp", "shop_id": "6", "publisher_label": label}]}, ensure_ascii=False),
        encoding="utf-8")
    s.eq(bw.publisher_labels(q), {"6": label},
         "only a BOOK☆WALKER row carrying a label is read as labelled")
    block = yaml.safe_load("\n".join(bw.label_lines(label, json.dumps)))
    s.eq((block["marketing_label"], block["marketing_label_basis"]["source"],
          block["marketing_label_basis"]["url"]),
         ("yuri", "kadokomi", "https://comic-walker.com/detail/KC_002610_S"),
         "and its record names the publisher's page as the label's basis")
    s.check("admitted_by" not in block, "claiming no shop shelf as its admission")


if __name__ == "__main__":
    raise SystemExit(testkit.run(main, pathlib.Path(__file__).name))
