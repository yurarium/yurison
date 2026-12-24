# Interface features

What the reader-facing site does and why. Layer 3 of the authority order: it may not contradict
[Requirements](REQUIREMENTS.md) or [Definitions](DEFINITIONS.md), and the invariants in `check.py`
enforce the parts of it that admit a correct answer.

This is a **record of decisions**, not a plan. An earlier `INTERFACE-PLAN.md` covered four topics,
all of which are built and described here; that file is gone. The name now holds a new plan,
[INTERFACE-PLAN.md](INTERFACE-PLAN.md), for the interface once the print and retailer captures
land. Anything there moves here as it ships.

---

## 1. The governing rule

**The interface states facts about manga. Facts about us go to `status.html`.**

Coverage, confidence, what we have not reached, how we grouped something — none of it is
actionable by a reader, because no reader is going to check a listing site against a publisher.
Presenting it there is a category error, not a kindness.

The one deliberate exception is §5.

## 2. Three tabs

| tab | holds | source |
|---|---|---|
| 更新 / Updates | releases, newest first, grouped by day; within a day the latest additions first | `feed/current.json` + archives |
| 作品 / Works | one row per web work, its platforms listed as sources | `series.json` |
| 単行本 / Volumes | print works and their volumes | `index.json` |

**A work is one row with several sources, not several rows.** 雨夜の月 is one series that コミックDAYS
carries 121 chapters of and マガポケ 10 — that is two coverages of one story, not two lengths of it,
so the count is stated per source rather than summed or picked between.

## 3. The updates window

Fourteen days in `feed/current.json`; completed months in `feed/YYYY-MM.json`, fetched on demand.
Before this the tab downloaded 1.34 MB to render its first screen.

**An archived month holds the whole month**, overlapping the current window. The alternative — "the
month minus whatever the window still covers" — makes a file's contents depend on the day the build
ran, which breaks the write-once rule it exists to serve.

**An archive locks its row set, not its bytes** (REQUIREMENTS §5). What is history is which updates
happened in the month. What we called a work at the time is not: a name has a right answer we
converge on, so a title improving is the system working and an archive showing a name nobody uses is
simply wrong. The file is therefore rewritten every build and `no published update leaves its month`
asks the only question that matters, which is whether an update we published stopped being
published.

It was written once and never rewritten until 2026-08-11, and that froze far more than dates. 602 of
July's 605 rows had baked a title, a reading and three romaji styles; 573 of those titles were
spellings the store had since corrected, and no fix could reach them. `球詠` read `Tamaei` where the
work is `Tamayomi`.

A row's month is decided by the first-seen ledger, so re-deriving cannot move one: a chapter
published in July and first seen in August belongs to August and is drawn as `既出` with the day it
was published.

Only 2026-07 onward is archived. Earlier data was bootstrap-imported from platform back-catalogue
dates, and publishing it as "the updates of June" would assert a history nobody observed.

## 4. Language

Three modes: 日本語, EN, 併記.

**併記 renders the whole row twice, once per language, stacked.** Not an English title bolted under a
Japanese row — everything translatable is translated on its own line, so the English line is usable
without reference to the one above it. The second line is one step quieter so it reads as a
translation rather than a second entry.

**EN mode contains no Japanese at all** — no kanji, kana or full-width characters. Full-width
punctuation counts: ！？【】・～ read as Japanese typography however Latin the letters around them
are. Enforced by `inv_english_mode_has_no_japanese`.

Structure translates and content romanises: 第90話 becomes `Ch. 90`, 原作 becomes `story`, and the
name beside it is romanised. Doing either wholesale gives "Dai 90 Wa" and "Gensaku Miyazawa Iori",
which help nobody.

**Where nothing is held, the Japanese shows.** That is a finished state, not a gap.

**A date is mostly not a translation problem.** `08-03` and `2026-08-03` belong to neither
language: English would write 3 Aug and Japanese 8月3日, and the ISO order reads correctly to both.
It is also what the archive URLs and filenames use, so a reader who could switch it would see the
page disagree with its own links. Only two tokens are language-bound, the weekday and the month
name, and in 併記 both show: `08-03 月 Mon`.

The day heading is a divider, so it cannot take a second line the way a title does, but the token
is three characters and doubles along the axis that is free. Neither weekday
nor month name decided anything for 併記 before this: `LANG === 'en' ? EN : JA` gave it Japanese
because it is not `en`, so the page showed 月 beside a picker button reading 最新 / latest, from the
same mode, because that one happened to route through `T()`.

## 5. Marked and unmarked

Unmarked: an English name the work itself uses (`official-jp`) or a licensor publishes
(`licensed`).

Marked with a dotted underline: our romanisation or translation.

Marked `[?]`: a reading assembled character by character because no analyser could read the word.
Likelier wrong in a specific, visible place — the isolated reading of a character is often not its
reading in a compound.

**The unverified-reading mark is the one piece of our own uncertainty shown to readers, and that is
deliberate.** It is a fact about the content rather than about our process; a Japanese-literate
reader can judge it on sight, which was never true of 要確認; and it stops a real person being
authoritatively misnamed under their own work. Removing it would not simplify the interface, it
would move a cost onto someone who did not consent to it. See `NAMES-PLAN.md` §5d — **do not tidy it
away by applying §1 mechanically.**

## 6. Reader controls

Language, theme, romanisation style (ō / ou / o) and furigana. All persist in `localStorage`;
nothing is transmitted and no cookies are set.

**Controls that do not apply keep their space and go inert** rather than disappearing — a control
vanishing reflows the header and the reader loses their place. The always-applicable controls sit on
one row and the two language-dependent ones on a second, which is the fewest rows that lets them
come and go without moving anything.

Romanisation style is the reader's, not ours: all three forms are rendered at build time from the
same kana, so switching costs nothing and the store keeps no romanised string.

## 7. Badges

One size, one weight. **Colour is the only variable**, because it is the only difference that
carries meaning: accent = readable, grey = neutral, queue = ended, warn = costs something.

A badge states what the update did. `有料先行` is a standing fact about the series — how many
chapters sit ahead of the free line — and carries no count, because no number means the same thing
in both readings, and every row that has one also released something free.

## 8. status.html

Everything about our own process: claim dispositions, coverage gaps, source freshness, bulk
re-dating, releases per week, and when the record starts.

Linked from the footer, out of the way of the common visit. Obeys the reader's theme.

## Navigation, history and the address bar

**Navigation goes in the URL; preference does not.** What moves a reader somewhere is the tab, the
period being read, and opening a work's record. Each pushes a history entry, so Back undoes it.
Everything else stays out: language, theme, romanisation, furigana and compact/detailed are
preferences, and Back flipping a reader's language would be a bug.

Filters and sort are deliberately not in the URL yet. They carry a weaker expectation than the
three above, and pushing on every adjustment fills the history stack so that leaving the site takes
a dozen presses. If they are added, the rule should be to push on the first application of a filter
and replace on later adjustment of the same one.

**The URL wins over the saved view, and the order is the whole of how.** `restoreView()` clicks the
saved tab, that click calls `navSync`, and `navSync` rewrites the address from what is on screen.
Reading `location.search` afterwards therefore returns the view just restored rather than the link
that was followed. That destroyed every deep link, and it was written into the code by the same
commit whose comment warned against it. Read the address first, and run the restore with
`NAV_APPLYING` set so it cannot push an entry of its own.

The address also describes only what is visible. A period means something on the updates tab and an
open record on the volumes tab, so neither is carried into a URL for a different tab. The DOM keeps
the record open behind the scenes; the address stops claiming it.

**Shareability is the larger gain.** Before this every address was identical, so no view could be
linked to at all. Deep links change no indexing posture: `robots.txt` and the `noindex` meta stand.

## Before changing the layout

Ask which of these a control is, because the answer decides where it belongs and whether it is
navigable:

- **Selects a body of data** (period, tab, a record) is navigation. It goes near the top, it gets a
  history entry, and it belongs in the URL.
- **Narrows the current body** (platform, kind, access, search) is a filter. It sits with the other
  filters and is not in history today.
- **Changes how the same data looks** (language, theme, romanisation, furigana, compact) is a
  preference. It is persisted, never in history, and sits apart from the filters.
- **Leaves the site** (a link to a chapter on the publisher's platform) needs nothing from us. The
  browser gives it history already, and Back does the right thing.

The period selector was at the foot of the updates tab, below the list it governed, which put the
most navigational control furthest from every other control and read as an afterthought. It is
first in the bar now, as a calendar grid rather than an option list, because the list grows by
twelve entries a year.

## The period selector, and the one prediction

**The button says what you are looking at; the popover says what that means.** "latest" rather than
"last 14 days": the widest control in the bar should not spend itself on a number a reader rarely
needs, and a default view labelled with a window length reads as a filter. The window length sits
in the popover, where the choice is made.

**"coming soon" is the only place this interface states something that has not happened.** It is
calculated from each series' own mean interval, needs three chapters before an interval means
anything, and carries a note above the list saying it is inferred, in the same style used for
generated readings. Its rows carry 更新予定 / Expected rather than 新話, because reusing the chapter
badge would assert that a chapter exists, which is the claim the note disclaims.

Its horizon runs forward only, and that is where it parts from `adapters/render/due.py`. That
module tolerates a prediction three intervals late, because being overdue is a reason to go and
look. It is not a reason to tell a reader something is coming. The first version reused that rule
and offered dates nine months in the past.

## One height per control bar

An input, a select and a button size themselves differently from the same padding, so a bar built
from all three had four heights in one row and read as several rows that happened to be adjacent.
Every control in a `.controls` bar shares one height, set once as a custom property.

Hierarchy stays in weight and colour rather than in size. `reset` is quieter than the filters
beside it; it is not shorter than them.

## Showing which filters are set

Filters persist across sessions, so a reader can return to a list already narrowed by a choice they
have forgotten making. Opening to "1 shown of 251" with nothing indicating why is the failure this
prevents: the dropdown responsible looks exactly like the others beside it, and when the bar wraps
it may not even share a line with them.

**What is marked is exactly what reset clears**, taken from one list per tab. Deriving it from
anything else drifts: eventually something is marked that the button does not clear, or something
it does clear is left unmarked. Those lists already excluded the presentation control, which is the
same line §15 draws.

The reset button goes live at the same moment and states how many filters it will clear, so the
mark and the way out are learned together. It is disabled otherwise, which it never was, although
pressing it then did nothing.

Border and weight carry the mark and the text colour is left alone. All three together read as an
alert rather than as a mark, and colour by itself carries the meaning for nobody who cannot see it.

## Search

**Every form of a name is searchable, whichever one is displayed.** The index holds the Japanese
surface, the kana reading, the English name where there is one, and all three romanisations.
Japanese was always findable in either language mode because the box matched the stored Japanese;
English was findable in neither, and 87% of the catalogue renders as romaji in English mode, so a
reader could search only the text the interface was hiding from them.

The rule matters most once a work has a translation. The interface then shows the English name and
hides the romanisation, so indexing what is shown would make translating a title lose the romaji
somebody already knew it by.

Indexing the reading also means a work answers to how it sounds: 百合の花 is found by ゆりのはな
without knowing the kanji.

**Long vowels: index all three romanisations, fold macrons, leave ASCII doubles alone.** Waingāruzu,
Waingaaruzu and Waingaruzu each hit exactly because all three are indexed. Macrons fold on top,
since a reader who sees ā and cannot type it writes a, and ā is never anything but a long a.

Folding ASCII doubles looks symmetrical and is wrong. Titles mix scripts, so collapsing ee turns
Free into Fre, and ゆり and ゆうり are genuinely different words. The doubled romanisation is
indexed in full, which covers the same typing without the damage.

**Spacing is not identity**, on both sides of the comparison. Readings arrive word-separated
(ハル ナツ アキ フユ) and a reader typing ハルナツアキフユ means the same thing, while "bloom into
you" must still match with its spaces. Both are compared stripped as well as intact, in one place,
so a field gets the same treatment whether or not it came through the index builder.

Search does not depend on the romanisation toggle either. A preference about display must not
change which rows exist, or two readers looking at the same database get different answers to one
question.

**It over-matches rather than under-matching.** Once macrons fold, `yuri` finds works read ユリ and
ユウリ alike. A reader can see the results and choose; a work that cannot be found is invisible.


## Publisher and author pages, and the order they have to come in

The work page settled into four parts: the work with no heading, because the page is the work, then
its serialisation, then its collected volumes, then its sources collapsed. Publisher and author
pages take the same shape. Neither is built yet and the sequence below is the reason why.

**Every author gets an identifier and an address, whatever they are credited on.** The project
owner's ruling, 2026-08-08, and it settles a question the paragraph below had answered the other way
for publishers. An author with one work has a page holding that one work, and a reader following a
citation to it arrives somewhere that answers. The alternative makes an author's address depend on
how much of their output this database happens to hold, which is a fact about our coverage standing
in the reader's way.

**The credit is the name, and anything linking two credits is ancillary.** The same ruling. A pen
name is the object, so the identifier belongs to the credit as filed. Where a later source shows that
two credits are one person, that is information hung beside them and never a merge that replaces one
with the other. The one thing that does merge is a credit this database recorded twice, which is what
`data/identity/credit-rulings.yaml` settles for each of the 82 readings the shipped name map gives to
more than one credit.

2,238 identifiers are minted, in `data/identity/credits.yaml`. They are opaque and sequential for the
reason work identifiers are: 華葉 was read ハナハ, then カヨウ, then カバ inside one day, and a
romanised address would have broken twice. See `adapters/credit_identity.py`.

20 of them are not people and must not get a person-shaped page. 円谷プロダクション is a company,
「真夜中ぱんチ」製作委員会 a committee, 代々木アニメーション学院 a school, and each is a credit a
source really wrote. 電撃G'sマガジン and nine editorial desks are something else again: DEFINITIONS
treats a magazine as a place where yuri is published, so its page says where rather than who. The
registry carries `kind` so the renderer can tell them apart.

**A page for the head of the distribution, and this is the publisher side.** The corpus holds 166
publishers and 345 imprints. 28 publishers carry ten works or more; **65 carry exactly one**. A
publisher with one work has nothing to put on a page, so it stays a plain name and does not become a
link. The ruling above is about authors and leaves this standing: an author with one work is a person
whose page is the record of that work, while a publisher with one work on our shelf is a company
whose page would describe our shelf.

**What a publisher page shows that nothing else can: which of its imprints are yuri lines.**
百合コレ holds 496 works, 百合姫コミックス 354, まんがタイムKRコミックス 151. That
concentration is the same structural signal used to find entries admitted on a shop's shelf with
nothing behind them, and on a publisher page a reader can see it directly. One house runs a yuri
line; another has a single book somebody shelved as yuri.

### The order, and why each step blocks the next

**First, the record has to say who the publisher is.** MADB writes a distributor as `[発売]講談社`
and `[頒布]講談社`, and those stand in the publisher field as though they were companies: 102 works
under one, 80 under the other. Built today, 講談社 would have three pages. Building pages over that
would design around the damage instead of fixing it.

**Then the same question about the imprint, which is settled.** One line reaches us as many strings,
because MADB, openBD and a retailer each transcribe the printed logotype their own way and our own
extractor stores whichever spelling the record it read stated. 一迅社 runs a single yuri line and
the corpus held 27 strings for it. `data/names/imprints.yaml` holds one entry per line with every
recorded spelling on it, `adapters/names/imprints.py` decides which line a string names, and the
build ships the answer in `feed/names.json`. The four houses carrying most of the corpus come to 44
lines out of 95 strings, and `imprint strings that reach no line` counts what is left.

**A spelling is a historical variant and is not thrown away.** The line's own name is what a page
is headed with; a reader looking at a 2008 volume still sees `Yuri-hime comics`, which is what that
volume says, because the record keeps the string it was catalogued under. The years each spelling
covers are measured off the rows rather than written down, so a page can show the line's history
without a second copy of a fact the rows already hold.

**The sub-line is the identity and the umbrella is recorded beside it.** ISBD's ". " states a series
inside a series, and both halves are real: `IDコミックス. Yurihime comics` is the yuri line, and
bare `IDコミックス` is 一迅社's general comics umbrella carrying 47 works that make no yuri claim at
all. Folding either into the other would destroy the one thing a publisher page is for. Only the
publisher can settle which is which, and 芳文社 has one of each: `Manga time KR comics. Kirara menu`
is the parent line, because KIRARA MENU is that line's own running number in the 奥付, while
つぼみシリーズ has its own label page and is its own line.

A publisher page also needs the publisher's name in English, and 301 publisher and
imprint names have none: the renderer carries a hand-written map of 7. That work is needed whether
or not the pages are built, and it serves both. The company's own English name is preferred where it
publishes one, and a romanisation is the fallback rather than the default.

**Then the pages**, for the 28 publishers and for every credit. Author pages share the scaffolding
and belong in the same pass, since a work names its author and its publisher, a publisher lists its
imprints and their works, and an author lists works and the houses behind them. That is a small graph
and not a hierarchy.

**On the author side the two preparatory steps are done**, 2026-08-08. `data/identity/credits.yaml`
holds the identifiers and the merges; `data/identity/credit-works.yaml` holds 4,362 edges from a
credit to the works it is named on, with the role on the edge, because one person is 原作 on one work
and 作画 on another. What is left before a page can be served is listed under
"What the credit pages still need" in [GAPS.md](GAPS.md).

### What the owner settled, 2026-08-08, and how it reorders the above

**They are URL-holding objects, and identifiers are minted for ALL of them.** Not a search, and not
only for the publishers carrying ten works or more. So the sequence above is wrong in one respect:
it put the English naming before the pages, and naming is a DISPLAY concern that can improve freely
for ever. An identifier cannot. 華葉 was read ハナハ, then カヨウ, then カバ, inside one day, and a
romanised slug would have broken twice. Identity comes first and everything else follows it.

**A URL is a promise, and the works model already paid for this lesson.** Works carry opaque
`w{n:05d}`, never a name, with anchors and `merged_into` so a retired identifier lends its anchors to
its successor. 49 work identifiers are retired today and each serves a stub with rel=canonical,
robots noindex, a refresh, a redirect and a sentence naming the successor. Authors and publishers get
the same, because minting about 2,700 addresses guarantees some will merge.

**The credit is the name; anything linking credits is ancillary.** The identity is the credit as
filed, so a pen name is the object. Information that two credits are one person hangs beside them and
never replaces one with the other. Asked whether the corpus even holds such a case, the answer was
no: the only two records mentioning an alias are the two BUGS, where 古川楊也 published as HOSHINO
Katsura and 彦田ジュン as YAMAMOTO Urara because a query could not tell an alias match from a label
match. What the corpus does hold is 82 readings shared by two surfaces, and those are one pen name
written in two scripts, which is duplication to merge rather than a pen-name question.

**The credited publisher is a publisher, and publishers and distributors are not separate
namespaces.** 講談社 handling 発売 for 一迅社 is the same company in a different seat, so the role
belongs on the edge. `NAME_FIELDS` already normalises `distributor` the same way, which is the shape
this ruling confirms.

**An imprint is one object with recorded spellings, and the spellings carry dates.** 一迅社 stores
about twenty strings for one line and they sort by first publication year almost without overlap:
the hyphen drops in 2015, the ／ becomes ISBD's . in 2022, a Japanese form appears in 2023. Only four
works carry two spellings and all four straddle the 2015 change, which is what drift predicts and
which is impossible if these were separate lines. So it is one category and ". " naming a series
within a series does not make a second level. The variants are kept with their date ranges rather
than a winner being chosen, because a reader looking at a 2008 volume should see what that volume
says.

**The coverage framing binds authors harder than publishers.** A KADOKAWA page listing 387 works
plainly describes our slice, since nobody thinks that is all KADOKAWA prints. An author page listing
three works implies that is the person's body of work, when they may have thirty and we hold the
three that are yuri. A person does not read as bigger than our coverage of them, so the page has to
say what it is.

### What was built, 2026-08-08

**Both pages exist and both are addresses.** `credit/<id>/` and `publisher/<id>/`, one per record,
pre-rendered as real HTML for a reader without JavaScript and handing over to the interface for one
with it, exactly as a work's page does. 2,241 credit pages and 164 publisher pages, plus a forwarder
for every retired identifier of either kind, built by `adapters/pages.py` from `credits.json` and
`publishers.json`.

**A credit page shows the credit, the reading, and the works.** The name as filed, its reading with
the source it was read from and the day somebody last looked, the romanisation in the reader's own
style and order, the houses behind the works, and every work in this corpus the credit is named on
with the job on each pairing where a source states one. Where no reading is known the page says so
in one sentence: 2,171 names carry a recorded failed search and a reader does not need to know which
shop was asked on which day, only that the reading is unknown rather than unexamined.

**What is deliberately not on it.** The notes. The store holds 1,247 author reading notes and 3,044
title notes, and they are our reasoning for our own decisions, which §1 keeps off a reader's page;
the citation says which document, where and when, which is what a reader can act on. And the
conflicting readings: 565 of the 1,142 the store held were one reading written with a different word
division, which is a code fault before it is a display question and is fixed in `store._merge_group`
rather than shown.

**A publisher page shows which of its imprints are yuri lines**, which is the thing no other page in
this interface can show. 一迅社's 百合姫コミックス carries 354 books over 2006 to 2026, its
ZERO-SUMコミックス 10 and its DNAメディアコミックス one. Each line carries the years its catalogued
spellings cover, measured off the rows, so a reader looking at a 2008 volume can see that
`Yuri-hime comics` is what that volume says.

**A page says what its list is, above the list**, in both languages, and the wording differs by what
the record is. A person's page says the works are the yuri ones this database holds and not their
body of work; a house's says the same about its shelf; a venue's says where rather than who.

**A credit nobody is named on gets no page.** Five identifiers are in that state and all five are one
shape: `iimAn&惟丞`, `大島永遠&大島智` and three more were single credits because no splitter divided
on an ampersand, and each half holds its own identifier now. The registry is append-only so the
joined entry stays and keeps resolving; a page for it would head a record with a name no source uses.
`credit identifiers naming nobody` counts them.

### What the work page gained

**Where the attribution came from.** The page cited who catalogued a volume count and not who says
the book is by this person, which is the fact at the top of it. 2,662 of 3,079 works now carry an
`attribution` row in their sources table naming the source and the day it was read.

**Where an English title came from.** `official-jp` and `licensed` are shown unmarked because
neither is our claim, so the one form a reader has no reason to doubt was the one carrying no
evidence. 234 titles now cite the licensor's or the publisher's own page, which
`data/names/curated.yaml` had held all along and the build simply never emitted.

Every credit and every publisher on the page is a link. Each name still reaches output through
`authorLabel` or `publisherPartsHtml`, so the reader's language, romanisation style, name order and
furigana all apply as before; what is added is the address. The work page had grown its own copy of
the three names on a volume row so it could wrap two of them in an anchor, which `names reach a page
only through their renderer` reported the moment that check landed, and the link belongs in the
renderer rather than at the call site.

### The framing this must not get wrong

We hold KADOKAWA's 378 **yuri** works. KADOKAWA publishes tens of thousands of books. A page headed
with the company's name and listing 378 works claims to describe a publisher when it describes our
coverage of one, which is the same category error the works list made when a count of the entries we
hold read as the length of a work. The page says what it is: the yuri works this database holds from
that publisher.

### The credit field is divided once, in the build, 2026-08-08

A credit field is a catalogue's notation wrapped round some people: `[著]嵩乃朔 [ほか]`,
`南部くまこ(作) / 東河みそ(絵)`, `iimAn&惟丞`, `若（わか）`. `kari/app.js` held two readers of it.
`credit()` glossed a role inside square brackets against a table of six words and looked the rest up
as a name; `creditNames()` split on the slash and took a leading bracket off. Neither knew about a
role in round brackets, a doubled bracket, `ほか`, an ampersand or an interpunct, so 236 catalogue
credit lines and 97 bylines on the 発売 tab reached an English page in Japanese while the store held
every person in them.

**The division ships.** `adapters/names/creditline.py` divides every credit field a reader can meet,
using `names.inputs.split_credits_detail`, which is the splitter the name store is keyed on, and
`feed/names.json` carries the answer under `credit_parts`. The interface renders what it is given.
Two rules live in that module and nowhere else, because both need the store and the store does not
exist when a splitter runs: an interpunct divides only where a romanisation is recorded for every
piece, which keeps `矢立肇・富野由悠季` apart and `るいす・まくられん` whole; and a katakana part is
the reading of another part where the store or the surface says so, which is what tells
`紬めめ / ツムギメメ` from `[原作]王月よう / [漫画]アジイチ`.

**In place, so nothing is lost.** The renderer replaces each name and each role where the field puts
them and leaves the field's own separators alone. Rebuilding the line would drop whatever the
division did not find, and a byline that has quietly lost a company is worse than one a reader can
see is in Japanese. `credit fields the division does not account for` counts the fields where that
could happen and stands at zero; where it is not zero the field is drawn as the catalogue wrote it.

**One gloss table.** `ROLE_EN` holds the atoms and `roleWord` composes a compound out of them, so
`キャラクター原案・漫画` reads "character design and art" without anybody listing that combination.
`every credit role has an English gloss` asks the interface about every role the splitter can
produce and every role the corpus states, and it blocks at zero: a role is a closed vocabulary
somebody wrote down, so a role with no gloss is a missing table entry and not a name nobody has
researched. A scheduled build publishes up to 25 credits and bylines stating such a role, each
drawn as the floor spells it and marked as a guess, and opens an issue naming them.

**What is still Japanese in English is a name and nothing else.** `no cataloguing notation in an
English rendering` blocks on a role, on `ほか` and on a reading printed beside its own name.
`renderings still Japanese in English mode` keeps what §6 leaves standing, which is a person the
store has never met, and it falls when somebody finds a reading.
