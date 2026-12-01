#!/usr/bin/env python3
"""The areas of a title as a bibliography writes it, and which of them is the work's name.

WHAT ISBD PUNCTUATION IS. A catalogue transcribes a book's title page under the International
Standard Bibliographic Description, which marks each area of the title with a punctuation mark
before it. Two of them reach this project through MADB:

    ` = `   the 並列タイトル: the same title in another language, as the title page prints it.
            `リリィシステム = LILY SYSTEM` is one work with one name and the publisher's own
            English beside it.
    ` : `   other title information: a subtitle, or an edition statement.

Both were being stored whole, so `恋愛遺伝子XX = The Romance Gene XX` was the work's name as far
as everything downstream could tell. A reader saw the punctuation, a search had to match it, and
two records of one work compared unequal: several pairs shipped as duplicates and were merged by
hand on 2026-08-07.

WHY THIS IS ITS OWN MODULE. Four capture routes write into `data/source/madb/` and every one of
them wants the same answer to "what is this work called". They reach it through
`madb/extract.render`, which is where the record shape is decided, and `render` reaches it through
here. Copying the split into each route is the shape STANDING-INSTRUCTIONS §3 is written about: the
copies would answer differently the first time one of them learned about a new mark.

THE TWO MARKS ARE NOT THE SAME CASE, and treating them alike is the mistake to avoid.

A parallel title is the SAME NAME in another language, so taking it off the Japanese loses nothing:
the English is kept and offered as the work's official English name, which outranks any
romanisation we could derive. Other title information is CONTENT. `ギャルメイドと悪役令嬢 :
おじょーさま、お世話させていただきます` says something about the book that its first six words do
not, and a rule that cut it would be deleting what a publisher printed. So the subtitle is kept on
whichever of the two names it belongs to, which `areas` decides and explains.

An edition statement, `恋愛遺伝子XX : 完全版`, sits in the same area and does a different job: it
names a reissue of a work the catalogue already holds. Telling the two apart takes a closed set,
which is `EDITIONS` below, taken from the reader interface so that the backend cannot recognise an
edition the interface has no name for.

WHAT WILL NOT SPLIT. Each refusal costs a real record and each is deliberate:

    `ルミナス = ブルー`                 a parallel half holding Japanese is not a translation. This
                                        is one title written with an equals sign in it.
    `School zone = スクールゾーン`      the same shape the other way round. Nothing here can say
                                        which half the publisher considers the name.
    `ニニンがシノブ伝ぷらす = 2×2=SHINOBUDEN+`
                                        more than one equals sign leaves no way to tell where the
                                        name ends, and guessing would invent one.
    `X : Y = Z`                         ISBD writes the parallel title BEFORE the other title
                                        information. An equals sign after a colon is not the mark
                                        this module knows, so the string stays whole.

WHERE ELSE ISBD PUNCTUATION IS READ, and why those readers are not folded in here. `madb/by_title.
keys`, `madb/by_platform_isbn._forms` and `serialisation/find.queries` each split a title on the
same marks, and none of them is producing a name: they generate the several forms a title can be
LOOKED UP under, so they want the loosest possible split and are allowed to be wrong in ways a
stored name may not be. This module answers what the work is called; those answer what to search
for.
"""
import re
from collections import namedtuple
from facts import script as _script                                     # noqa: E402

# Kana and CJK. A parallel title holding any of it is not an English name.
# ASKED OF `facts/script`, which owns which writing system a string is in.
JAPANESE = _script._SCRIPT

# ISBD puts a space on both sides of the mark, which is what tells the punctuation apart from a
# character inside a name. `2×2=SHINOBUDEN+` and `A:B` carry no ISBD mark at all.
EQUALS = re.compile(r"\s+=\s+")
COLON = re.compile(r"\s+:\s+")

# THE EDITION STATEMENTS THIS PROJECT RECOGNISES. Taken from `EDITION_EN` in the reader interface
# (`kari/app.js`), which glosses each one in English so that a work is not stranded in Japanese by
# a two-character suffix. The vocabulary lives there because that is where a reader meets it, and
# it is copied here rather than extended: a second list would let the backend recognise an edition
# the interface cannot name.
#
# A CLOSED SET IS THE WHOLE POINT. Anything else after ` : ` is a subtitle, which is content, and
# the reason this is a fixed list instead of a pattern is that no pattern can tell a reissue from a
# description of the book.
EDITIONS = ("完全版", "電子単行本", "新装版", "合本版", "分冊版", "雑誌掲載版")

# name         the work's name: the title proper, with any other title information belonging to it
# parallel     the English name the title page printed beside it, and its own subtitle, or ''
# other        the other title information, whichever of the two names it belongs to, or ''
Areas = namedtuple("Areas", "name parallel other")


# WHERE THE PUBLISHER HAS SETTLED IT AND THE STRING CANNOT. `areas` refuses to split a pair whose
# right-hand side is Japanese, because ISBD writes the title proper first and a Japanese right-hand
# side means the order is reversed and no rule in the string says which half is the name. That
# refusal is correct and stays. What it cannot know is what the book says, and a publisher's own
# catalogue can:
#
#   ニニンがシノブ伝ぷらす = 2×2=SHINOBUDEN+   KADOKAWA prints `ニニンがシノブ伝ぷらす 1`
#                                              (kadokawa.co.jp/product/322106000448/)
#   School zone = スクールゾーン               MAG Garden prints `スクールゾーン 1`
#                                              (mag-garden.co.jp/comics/7023/)
#
# So the second is a REVERSED pair, Latin first, and the corpus agreed without being able to prove
# it: it already holds スクールゾーン as a work and identity had joined the two.
#
# KEYED ON THE WHOLE CATALOGUED STRING, so this can never generalise into a rule about signs. Each
# entry is one book somebody looked up, with the page in the comment above.
RULED = {
    # 一迅社 prints ルミナス＝ブルー（1）, one name with a fullwidth sign inside it and no spaces
    # (data.ichijinsha.co.jp/detail/75807921). MADB transcribes it as a spaced ASCII `=`, which is
    # what an ISBD parallel title looks like. The name is the whole string and there is no parallel.
    "ルミナス＝ブルー": ("ルミナス＝ブルー", ""),
    "ルミナス = ブルー": ("ルミナス＝ブルー", ""),
    "ニニンがシノブ伝ぷらす = 2×2=SHINOBUDEN+": ("ニニンがシノブ伝ぷらす", "2×2=SHINOBUDEN+"),
    "School zone = スクールゾーン": ("スクールゾーン", "School zone"),
}


def areas(title):
    """One catalogued title split into the areas ISBD marked in it.

    WHICH NAME THE SUBTITLE BELONGS TO, which is the question a plain split gets wrong. ISBD writes
    `title proper = parallel title : other title information` and does not say which of the two
    names the last area describes, so the language does:

        `シナモン = Cinnamon : 人外×人間百合アンソロジー`   the subtitle is Japanese, so it is the
                                                            Japanese book's, and the name is
                                                            `シナモン : 人外×人間百合アンソロジー`
        `ザ・ファブル = THE FABLE : The silent-killer is living in this town`
                                                            the tagline is English and follows an
                                                            English name, so it is the English
                                                            name's. Nobody writes the Japanese
                                                            title with it attached.

    Neither area is thrown away in either case. What changes is which of the two names carries it.

    Everything but the parallel title is copied out of the original as written, so a subtitle
    nobody asked about is not reformatted on its way past.
    """
    s = str(title or "").strip()
    c = COLON.search(s)
    other = s[c.end():].strip() if c else ""
    head = s[:c.start()] if c else s

    e = EQUALS.search(head)
    hit = RULED.get(s) or RULED.get(str(title or "").strip())
    if hit:
        return Areas(hit[0], hit[1], other)
    if not e:
        return Areas(s, "", other)
    ja, en = head[:e.start()].strip(), head[e.end():].strip()
    # A second equals sign anywhere in the string means the mark is not doing the one job this
    # module knows about, so nothing is split and nothing is guessed. An empty area on either side
    # of the mark is a transcription with a piece missing, and `X = : Y` is refused for that:
    # reading Y as the parallel title would be repairing the catalogue.
    if not ja or not en or s.count("=") != 1 or JAPANESE.search(en):
        return Areas(s, "", other)
    if c and JAPANESE.search(other):
        return Areas(s[:e.start()] + s[c.start():], en, other)
    return Areas(ja, s[e.end():], other)


#: THE APPARATUS A PUBLISHER BOLTS ONTO A TITLE, as distinct from the cataloguing apparatus above.
#: `【完結】`, `【単話版】`, `（コスモブルー）` and their kin say something about the EDITION or the
#: state of the run, not about the work, and a shop writes them into the title field because that is
#: the only field it has. They make a different key, so an English name attached to the plain title
#: never reaches the row carrying one: `やがて君になる` is Bloom Into You and
#: `やがて君になる【タテスク】` was showing a full romanisation.
# 単行本版 and 総集編 joined on 2026-10-16, when BOOK☆WALKER's shelf brought in
# ギャップのある女子2人が百合な話。【単行本版】 and 吸血鬼の花嫁…【総集編】 as works of their own.
_EDITION_TAG = (r"百合|GL|ガールズラブ|完結|新装版|完全版|合本版|分冊版|単話版?|単話売|話売り|電子版|単行本版|総集編|"
                r"電子限定|タテスク|タテヨミ|フルカラー|カラー版|読切版?|試し読み|無料|コミック|同人版")
_APPARATUS = re.compile(
    rf"[【\[]\s*(?:{_EDITION_TAG})[^】\]]*[】\]]|[（(]\s*(?:{_EDITION_TAG}|[A-Za-z][A-Za-z0-9 .!+-]{{1,22}})\s*[)）]")


def without_edition_apparatus(title):
    """`title` with edition and status markers taken off, or unchanged where it carries none.

    IT TAKES NOTHING OFF THE NAME. Everything this removes is bracketed and matches a closed list of
    edition and status words, so `ギャルメイドと悪役令嬢 : おじょーさま…` keeps its subtitle and
    `百合色ミュージアム（OrangeVox）` loses only the label. A bracket holding anything else stays,
    because a bracketed gloss is often the publisher stating a reading and that is a different fact.

    WHAT IT IS FOR is joining a row to the record that already names it, and not for display: the
    apparatus is real and a reader of that edition should see it.
    """
    s = str(title or "")
    for _ in range(6):
        s2 = _APPARATUS.sub("", s).strip(" 　-–—・:：")
        if s2 == s:
            break
        s = s2
    return s or str(title or "")


#: WHAT AN EDITION MARKER IS CALLED IN ENGLISH. A closed table, because these are the publisher's
#: own words for a format and not prose to be translated freshly each time. The corpus already
#: renders several this way, `Yankee x Jerky (single chapters)` and `Tōma-kun (single chapters)`
#: among them, so this is the convention written down rather than a new one.
#:
#: A MARKER NOT IN HERE IS LEFT IN JAPANESE AND THE ROW KEEPS ITS OWN NAME, which is the safe
#: direction: two editions sharing one English name with nothing to tell them apart is worse than a
#: row that still reads as it did.
EDITION_EN = {
    "単話版": "single chapters", "単話": "single chapters", "単話売": "single chapters",
    "話売り": "single chapters", "分冊版": "single chapters",
    "合本版": "omnibus", "完全版": "complete edition", "新装版": "new edition",
    "電子版": "digital edition", "電子限定": "digital only", "フルカラー": "full colour",
    "カラー版": "colour edition", "タテスク": "vertical scroll", "タテヨミ": "vertical scroll",
    "読切版": "one-shot", "読切": "one-shot", "試し読み": "preview", "完結": "completed",
}


def edition_marker(title):
    """The English for the edition marker `title` carries, or None where it carries none this knows.

    Returns the words alone, so a caller decides how to attach them. `EDITION_EN` is the table and
    a marker absent from it yields nothing, which leaves the row showing what it showed before.
    """
    for ja, en in EDITION_EN.items():
        if f"【{ja}" in title or f"[{ja}" in title or f"（{ja}" in title or f"({ja}" in title:
            return en
    return None


def title_proper(title):
    """The work's name, with the parallel title taken off and the subtitle left on."""
    return areas(title).name


def parallel_title(title):
    """The English name a title page printed after ` = `, or '' where it printed none."""
    return areas(title).parallel


def other_title_information(title):
    """Whatever ISBD's ` : ` introduced, subtitle or edition statement alike, or ''."""
    return areas(title).other


def edition_statement(title):
    """The edition this title names a reissue under, or '' where it names none.

    Only a member of `EDITIONS` counts. A subtitle is not an edition statement and this must never
    guess that it is: the cost of a wrong yes is a work's own description read as apparatus and
    dropped, which is unrecoverable from the record afterwards.
    """
    other = areas(title).other
    return other if other in EDITIONS else ""


def _checks():
    import importlib
    return importlib.import_module(".checks", __name__)


def equals_any():
    """Every spelling of the parallel-title sign, looser than the one the ingest acts on. Owned by
    `checks.py` beside the census that uses it, and reached through here."""
    return _checks().EQUALS_ANY


#: WHAT THIS FACT CAN BE CHECKED ON, reached through the entry point. check.py imported
#: `cataloguing.checks` by its bare name, which `adapters/lint/facts.py` now reports.
CHECKS = {
    "titles carrying cataloguing punctuation":
        lambda works: _checks().CHECKS["titles carrying cataloguing punctuation"](works),
}
