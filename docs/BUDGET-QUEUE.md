# Working the budgeted gaps, in series

Started 2026-08-08. One gap at a time, each closed by filling it rather than by narrowing what
counts. A gap that cannot be closed is recorded here with the reason, which is a different state
from one nobody has looked at.

**How to resume.** Read the table. The first row not marked done is the next one. Each closed row
names the commit so the reasoning can be found without re-deriving it.

## One rise accepted on 2026-12-13, a page head whose content may not be stored

`adapters/naming/describe.py` (2026-12-07) reads the descriptions a page states in its meta tags
and hands them to the naming job. Its test holds the shape of ヤンマガWeb's 魔女とJK page head, 286
characters, and that is the one literal this budget gained. A fixture cannot replace it: the
fixture library proves a cut page by running the parser on the whole page and the cut and
requiring the same answer, and this parser's answer is the publisher's synopsis, which REQUIREMENTS
§2 stores nowhere. The literal now carries a placeholder where the synopsis was, which is what a
structurally reduced fixture is (REQUIREMENTS, Fixtures); the text first committed with it was the
page's own blurb and has been taken out.

| budget | was | now | why |
|---|---:|---:|---|
| invented markup in tests | 76 | 77 | a meta-tag page head whose only content is a synopsis, which §2 forbids storing as a fixture |

## One rise accepted on 2026-10-19, two rows back that a run had dropped

The update of 2026-10-19 lost セカンドバレンタイン and 戻らない季節。 from the remaining route's
capture, because another title's date embedded in their pages made the one-shot fallback give up,
and `incomplete attested rows` tightened from 45 to 43 while they were missing. Fixed the same day;
their rows are restored from the capture before, which the fixed fallback reproduces exactly, and
neither states an author or an access mode:

| budget | was | now | why |
|---|---:|---:|---|
| incomplete attested rows | 43 | 45 | the two フラコミlike! one-shots restored, counted as they were the day before |

## One rise accepted on 2026-10-18, a one-shot found late now shown when it was found

The owner ruled on 2026-10-18 that a one-shot found long after publication is shown in 更新 on the
day it was found, badged 既出 with its date, rather than filed under a month it was never reported
in. 姫野姫子の奴隷みてえな彼氏, a マガポケ one-shot first seen on 2026-10-16, came into the window
with that ruling, and its row states no access mode:

| budget | was | now | why |
|---|---:|---:|---|
| incomplete attested rows | 45 | 46 | a late-found マガポケ one-shot, already held, moved into view; its row has no access state |

## One rise accepted on 2026-10-16, four credits whose works lost their bylines

`credit identifiers naming nobody` rose 25 to 29 when the credit edges were re-derived for the first
time since 2026-08-11. The four are c02252 レオパード, c02253 ゲッコー, c02254 ぽぽらら and c02255
斉藤りょーパー, credited on コミックゼノン one-shots such as 画家の肖像 (w03172) and 散らないで菊
(w03173). On 2026-10-15 those works moved from the remaining route, which read their bylines, to the
GigaViewer episode lists, which carry none, and the bylines route reaches no GigaViewer host. The
works are still held and show no author, among 45 that do.

| budget | was | now | why |
|---|---:|---:|---|
| credit identifiers naming nobody | 25 | 29 | four credits whose works lost their byline when their capture route changed |

It falls when the bylines route reads a GigaViewer chapter page, whose og:title names the creator.
レオパード and ゲッコー will also need retiring into レオパード・ゲッコー, ruled one person on
2026-10-15.

## One rise accepted on 2026-10-16, a work the naming job inducted

The naming job's first committed run minted w03440, だって恋は月夜に灯るから, an 一迅プラス serial
credited to meji. No credit identifier covers meji yet, so the field counts as one more uncovered
run:

| budget | was | now | why |
|---|---:|---:|---|
| credit fields an identifier does not cover | 165 | 166 | meji, the creator of w03440, holds no credit identifier |

It falls when credit identifiers are minted for new arrivals, which is the launch plan's step 3.

## Two rises accepted on 2026-08-31, both the same 16 works arriving

`for_row` began consulting the work-level address, so 16 works that had been compiled and dropped
for want of an identifier entered the corpus. They bring their rows with them, and two budgets
counted the arrivals:

| budget | was | now | why |
|---|---:|---:|---|
| ruby asserting a reading per character | 196 | 197 | 超深宇宙より愛をこめて is one of the 16, and 超深 is named in that budget's own docstring as a compound SudachiDict has no entry for, so the analyser reads each character alone |
| works holding fewer volumes than the shop states | 69 | 70 | ゆるゆり arrived with 23 volumes against a shop row stating more, which is what that budget was written to notice |

Neither is a defect and neither is silence: both numbers describe works a reader can now open and
could not before. See docs/GAPS.md for the fault that had been hiding them.

## Five rises accepted on 2026-09-01, all thirty newly minted works arriving

The 33 rows that had no identifier were resolved into 29 new works and 3 attachments onto works the
corpus already held, and one pair of rows turned out to be one work. Thirty works that were compiled
and dropped every night now reach a reader, and they bring their rows with them.

| budget | was | now | why |
|---|---:|---:|---|
| credit fields an identifier does not cover | 63 | 70 | the new works' bylines name people the credit registry has never been asked about |
| credit pages listing a work that does not name them | 8 | 9 | one arriving credit is on a page whose work does not carry the name back |
| ruby asserting a reading per character | 197 | 200 | three arriving titles hold a compound SudachiDict has no entry for, so the analyser reads each character alone |
| incomplete attested rows | 91 | 93 | two arriving rows state less than an attested row is expected to |
| rows with a moving address | 3 | 9 | see below, and this one is not merely arrival |

**THE MOVING ADDRESSES ARE THE ONE WORTH READING TWICE.** Six of the thirty are anchored on a
chapter address because their platform offers nothing else: four on ヒーローズウェブ, one on
チャンピオンクロス and one on コミックエッセイ劇場. `workaddress.py` was run against them and answered
`no-series` for each, meaning the chapter page carries no atom link to follow. So their anchor moves
whenever the work publishes, which is the fault that budget exists to count, and it is counted
honestly rather than hidden by anchoring on something invented.

**AND TWENTY MORE ARE WAITING ON A SECOND FAULT.** That same run resolved a work-level address for
twenty ichicomi rows and wrote none of them, reporting `no-identifier`: it looks the work up by the
row's own chapter address, which is exactly the address that does not resolve. Those twenty now have
identifiers, so a pass that asked the row instead would close them. Recorded in docs/GAPS.md.

`works showing a romanisation` does NOT appear above. It rose 24 to 41 as the thirty arrived and is
back to 24, because each of them was given an English title in the same pass.

## Five rises accepted on 2026-09-02, all the per-series feeds thawing

Eighteen of the nineteen `*-series-feeds.yaml` files had been frozen since 2 August, because
`stage-a.yaml` ran `series_feeds.py` for ichicomi alone. Running the other platforms brought a
month of work-level records in at once, and five budgets counted the arrivals.

| budget | was | now | why |
|---|---:|---:|---|
| announced works the corpus does not hold | 3 | 12 | the nine in `data/queue/feed-discovered.yaml`. They are announced the moment they enter the target list and held once a capture makes a work of them, so this is the gap being STATED rather than widening |
| updates naming a work we do not hold | 19 | 22 | 最恐呪物令嬢 left it, being one work this database spelled two ways, and 高井さんの見える世界 left it by becoming a work. The fresh feeds then surfaced 東京つけものがたり and 私の好きな人はとても〇〇, which nothing had seen before |
| rows with a moving address | 9 | 11 | that budget's own docstring calls a rise "the notice to run adapters/gigaviewer/workaddress.py", which was run: 513 chapter pages read, 803 attachments written |
| author readings no source states | 430 | 431 | one arriving work's byline, which no source states a reading for |
| credit fields an identifier does not cover | 70 | 71 | the same arithmetic on the same arrivals |

`one work named two ways across its rows` went to 1 in the same run and is back at 0: 私の百合はお仕事です!
rendered one Japanese phrase two ways across the series and its anthology. That was a real fault and
it was fixed rather than banked.

## Seven rises accepted on 2026-09-02, all one day's intake

Run 33646109103 brought 64 release rows across 29 works dated 2026-09. Its own runtime check
reported the same seven, so this is the corpus growing rather than a local artefact, and running
the naming passes first does not settle any of them: the readings are new and nothing states them.

| budget | was | now | why |
|---|---:|---:|---|
| updates naming a work we do not hold | 22 | 25 | 今夜、エーテルで待ちあわせ arrived on Seasons with three rows and no record behind them |
| announced works the corpus does not hold | 12 | 13 | the same work, counted from the other side |
| titles read by a machine, unmarked | 1174 | 1177 | three arriving titles the analyser read and no source spells |
| author readings no source states | 431 | 433 | two arriving bylines in the same position |
| author names romanised as one word | 1198 | 1200 | the same two, whose division nothing states either |
| uncertain readings | 53 | 54 | one title assembled character by character because no analyser could read the word |
| nicovideo works with no rights | 81 | 82 | one arriving ニコニコ work whose page carries no rights line |

Every one of these falls by a person reading a page, which is what the naming work is. None is a
regression and none is a widened rule.

## Eight rises accepted on 2026-09-04, and one measure corrected downward

Run 33770934982 brought four new works the corpus holds no record of: 17歳 and 獄宝 on
となりのヤングジャンプ, 彼岸でランデヴー on カドコミ, 先生ェェェェ服着て下さい!! on ヤンマガWeb. Its own
runtime check reported the same eight, so this is the corpus growing.

| budget | was | now | why |
|---|---:|---:|---|
| updates naming a work we do not hold | 24 | 32 | the four arriving works, eight rows between them |
| announced works the corpus does not hold | 13 | 14 | the same works, counted from the other side |
| uncertain readings | 54 | 56 | 獄宝 and one more assembled character by character, no analyser reading the compound |
| author readings no source states | 433 | 435 | two arriving bylines nothing states a reading for |
| author names romanised as one word | 1200 | 1201 | one of those, whose division nothing states either |
| credit fields an identifier does not cover | 71 | 73 | two arriving credits no identifier accounts for yet |
| titles read by a machine, unmarked | 1177 | 1178 | one arriving title the analyser read and no source spells |
| incomplete attested rows | 42 | 44 | two arriving rows a capture reached without every field |

**AND `renderings with nothing to show` GOES 23 TO 0, which is a correction rather than work done.**
It asked the series ROW whether it held a rendering, and the interface asks the row and then the
floor. Every one of the 23 was spelled and shown: `ＮＯＡＨ編集部` reaches a reader as
`NOAH Editorial Department[?]` and 渡辺零・駿馬京 / くわばらたもつ as
`Watanabe Rei / Shunme Kei / Kuwabara Tamotsu (manga)`, both read off the live site. The release
half of the same measure was given this treatment when it was caught counting 140 rows that
rendered correctly; the series half never was. It now asks the floor and the divided parts, and
`--self-test` plants a name nothing can spell to prove it can still fail.

## 32 -> 34 on 2026-09-08, one unheld work publishing twice

The seventeen works are the same seventeen as yesterday. 優等生がアダルトグッズを買いに来た went
from four rows to six, which is コミックガルド publishing two more chapters of a work the corpus
still holds no record of. The count is rows rather than works, so a work that stays unheld raises it
every time it updates. It falls when the work gains a record, not when it stops publishing.

## Two rises on 2026-09-10, and ニコニコ has withdrawn six works

`targets a capture wrote no row for` 4 to 6. All six are ニコニコ漫画, and the run's own pass agrees:
it reports `failed : 6 [('no meta_info date', 6)]`. The budget's docstring says what that shape is,
and it was checked live rather than taken on trust. 将来的に死んでくれ, 打撃系鬼っ娘が征く配信道!@COMIC,
ミモザの柩, てあとるりりぃ and both entries for ハッピーシュート！ each answer HTTP 200 with a
10,383-byte shell carrying no `meta_info` at all, while two works the platform still serves render
122,483 and 203,748 bytes with three `meta_info` blocks apiece. So the platform has stopped serving
them, which the budget exists to tolerate: refusing a build because the world moved would be the
wrong answer.

`announced works the corpus does not hold` 12 to 13, and the arrival is 天使なんかにならないで on
MAGCOMI. The same work is in the run's `awaiting an identifier` list, so it is announced, captured
and not yet keyed, which is the ordinary path a new work takes on its first day.

## Five rises on 2026-09-12, all of them one work arriving

Run 34625052624 brought 悪役令嬢覇王伝　転生したら身長245cm体重210kgの恵体でした。だから無双します to
カドコミ with five rows, and the corpus holds no record of it yet. That is
`updates naming a work we do not hold` 35 to 40 on its own.

The other four are its two credits. The run added exactly two entries to
`data/names/authors.yaml`, 伝子れんぢ and 砂礫レキ, and they are the byline on every one of those
rows. `author readings no source states` 436 to 438 and `credit fields an identifier does not cover`
74 to 76 are the pair; `author names romanised as one word` 1202 to 1203 is the one of them that
folds to a single word; `uncertain readings` 56 to 57 is the title, which no analyser could read and
which was assembled character by character.

Every one falls when somebody reads a page. None is a regression and none is a widened rule.

## `predicted updates already behind the run` 0 to 1 on 2026-09-14, and the page was opened

That budget's docstring says a rise asks somebody to go and look, so somebody did. The row is
怨霊日和 on マガポケ: cadence 毎週水曜, predicted next update 2026-03-18, run date 2026-09-14. Six
months behind, which is not the arithmetic-overshoot case the budget was written around.

マガポケ's own page settles what it is. It redirects to the work's first episode and reads
「怨霊日和【読み切り版】 イマイ悠 短期集中連載」: a 読み切り版 published as a SHORT LIMITED RUN. Four
chapters, the last on 2026-03-11, silent for 187 days since. The capture retrieved 2026-09-14 still
carries `stated_schedule: {cadence: 毎週水曜}`, so the platform is still advertising a weekly slot
for a run that finished.

**No completion verdict recorded, and that is deliberate.** `data/completion-reviewed.yaml` takes a
verdict where the platform SAYS so, `"status":"完結"` or `読み切り` in the work's own page data.
短期集中連載 describes the format rather than the state, and a run that has stopped is not the same
claim as a run that has ended. The evidence is strong and it is an inference, so it is written down
rather than banked.

What a reader currently sees is the work under 近日更新予定 marked overdue, which is the interface
being honest about a date the platform published and has not withdrawn.

## Six rises on 2026-09-15, two works and five credits between them

Checked before recording, because yesterday three of four rises turned out to be a junk byline the
capture had just started producing. These are arrivals. The run added five author entries and each
one belongs to a work the corpus does not hold yet:

| work | platform | byline |
|---|---|---|
| ６億年の博物旅 | COMIC FUZ | みなぱか, 泉賢太郎 |
| 超かぐやメシ！ | ビビビコミック | テルヤ, 山下清悟 / フジヤマルリ |

`author names romanised as one word` 1203 to 1208 and `credit fields an identifier does not cover`
76 to 81 are those five. `author readings no source states` 438 to 440 and
`kana names with no stated division` 269 to 271 are the two of them written in kana with nothing
stating where the name parts. `updates naming a work we do not hold` 40 to 45 is the rows the two
works published, and the unheld set is 22 works against 20.

`incomplete attested rows` 39 to 41 is the route-blind measure again, which the entry above and
docs/GAPS.md describe: it walks with the window rather than tracking anything about the data.

## STANDING: `incomplete attested rows` walks with the window and is not a queue item

Recorded once rather than on every run, because it has been accepted on seven of the last eight and
each entry said the same thing. Consolidated 2026-09-16 from the entries of 2026-09-09 and
2026-09-11.

**WHAT IT COUNTS ON ANY GIVEN DAY.** Almost all of it is rows carrying a chapter name and an author
and no ACCESS state, on サンデーうぇぶり, コミックDAYS, マガポケ and まんがタイムSquare. Those come
from the GigaViewer platform-wide Atom feeds, which state access on no row at all, while the
per-series feed for the same platform states it on every one: 2,991 of 2,991 for コミックDAYS. The
clause asks whether SOME attested row of the PLATFORM states access, so one route answers on the
other's behalf.

**THE SERIES OF VALUES.** 40, 54, 43, 46, 42, 43, 39, 41, 43, 44, 59. It does not drift toward
anything: the population is whichever platform-feed rows sit inside the 60-day window on the day,
and a step can be large. The 44 to 59 of 2026-09-18 is `comic-days.yaml` going from 75 releases to
93, none of them stating access, which is that feed publishing rather than anything changing.

**SO THE RATCHET IS THE WRONG CONTROL FOR IT,** which docs/GAPS.md argues under "A budget over a
churning population cannot ratchet": banking every trough makes the ceiling the lowest value ever
seen and turns every ordinary rise into a manual accept.

**THE FIX IS THE ROUTE,** in docs/GAPS.md under "One platform, two routes, and a measure that can
only see the platform". A release does not carry the pass that wrote it, so nothing separates a
series-feed row from a platform-feed row. Give `release` that field and this measure stops seeing
them at all. Until then a rise here is worth a glance at the composition and nothing more.


## Two rises on 2026-09-17, two works arriving on 一迅プラス

`titles read by a machine, unmarked` 1179 to 1181 and `updates naming a work we do not hold` 44 to
46 are both いじめてくれる君がすき and 聖なる姫のかくしごと, which arrived on 一迅プラス and which the
corpus holds no record of yet. The run added those two titles to the name store and no authors,
because both bylines were already known: まにお and 葵季むつみ. 第1話 of the first is typed
`new-series`, which is what a work's opening instalment should read as.

The unheld set is 24 works. Both fall when the works gain a record.

## Six rises on 2026-09-18, and 一迅プラス listing two works is all of them

`listing series with no feed of their own` 0 to 2 is the one worth reading, because it had been at
zero and its docstring says a rise means the name-to-id pairing has slipped again. It has not. The
listing went 168, 170, 172 over three runs while the feeds run resolved 168, 170, 170, so the two
runs before this were exactly in step and the shortfall equals the arrivals. Comparing titles names
them outright: キミに触れて、感じたい by 宇留米いわし, tagged 新人・読切, and ホテルの外でもあいたいよ
by らぱ☆, both under コミック百合姫. A pairing slip is off by one from the listing's SECOND entry
and shows nothing when titles are compared, which is the signature this does not have.

The budget's docstring assumed an early listing still resolves an id and returns no episodes, so it
concluded the honest value is zero. A work listed before it has a feed at all resolves nothing, which
puts the floor above zero for as long as the platform stays ahead of itself. Corrected in place,
with the test that tells the two causes apart.

The other five are the same two works. `author names romanised as one word` 1208 to 1209,
`author readings no source states` 440 to 441 and `credit fields an identifier does not cover` 80 to
82 are 宇留米いわし and らぱ☆, the only two entries the run added to the name store.
`announced works the corpus does not hold` 13 to 14 and `updates naming a work we do not hold` 46 to
49 are their rows. The unheld set is 26 works.

## Three moved on 2026-09-19, one fixed and two accepted

`rows with a moving address` 10 to 11 is the one with a remedy written into its own description, and
three of the eleven had it. `workaddress.py` read 512 exposed rows and came back with a work-level
address for 画家の肖像 and 散らないで菊 on コミックゼノン and for 姫虐が止まらない白桃さん on
一迅プラス, each of them the series feed the chapter page links. The count is 8 now and the ratchet
holds it there.

The arrival itself stays. きみが死ぬまで恋をしたい on コミックDAYS has answered `state: resolved,
id: null` since 2026-09-01 and answered the same today against a fresh read, and its chapter page
carries no series link in the markup and no JSON beside the episode. Closing it means changing how
the pass reads that host, which STORE-PLAN §9 keeps outside a maintenance pass.

**ATTACHING THREE ADDRESSES MINTED FIFTY-FIVE IDENTIFIERS,** which is the finding worth keeping.
`identity --attach` runs the whole pass before it writes, so three anchors arrived with w03270 to
w03324, and the same pass's dry run reports those ids contesting anchors that works already hold:
w03300 雨夜の月 against w00016, w03314 私の百合はお仕事です! against w00164, 41 in all. That is the
minter and lookup disagreeing, which docs/GAPS.md carries, reached from a direction nobody had tried.
Minting is append-only, so the registry went back to what it was and the three anchors were written
into it by hand.

`updates naming a work we do not hold` 49 to 53 is two works already in the unheld set publishing
twice each, 今夜、エーテルで待ちあわせ and 悪役令嬢覇王伝　転生したら身長245cm体重210kgの恵体でした。
だから無双します. The set is the same 26 as yesterday, name for name, with nothing arriving and
nothing leaving, established by rebuilding both days' sets from the site data each day published
rather than by reading the two numbers against each other.

`titles read by a machine, unmarked` 1181 to 1183 is キミに触れて、感じたい and
ホテルの外でもあいたいよ, the two 一迅プラス works recorded here yesterday, one step on. They arrived
as names then, and the analyser has now read both titles in ordinary vocabulary, which is where the
2026-08-10 ruling takes the mark off. The same step shows in the site repository, where
キミに触れて、感じたい left the romanisation floor on the day this rose.

**NINE TITLES GAINED AN ENGLISH NAME in the same pass, and no budget asked for it.** Eight of them
were shipping `basis: romaji` with no `en` at all, so a reader met a romanisation and nothing else,
and `works showing a romanisation` counts series rows, which a work the corpus holds no record of
does not have. The queue that sees them is `curate.py --todo`, and the measure is blind to exactly
the works most likely to need it. Each entry was written against the platform's own synopsis:
超かぐやメシ！ is a spin-off of 『超かぐや姫！』 by ビビビコミック's own account, so its English swaps
princess for grub the way the Japanese swaps 姫 for メシ, and 聖なる姫のかくしごと is 隠し事 rather
than the 描く仕事 the same kana spells elsewhere, which 一迅プラス's synopsis settles.

## One rise on 2026-09-20, and the cause its own docstring does not list

`announced works the corpus does not hold` 14 to 15 is ホテルの外でもあいたいよ, which 百合ナビ
announced on 2026-09-19 and the queue picked up on this run. Its sibling キミに触れて、感じたい
entered the same number a day earlier and both are 一迅プラス one-shots under コミック百合姫.

**THE DOCSTRING NAMES THREE CAUSES FOR A RISE AND THIS IS NONE OF THEM.** It says an adapter cannot
reach the work, or the platform titles it differently, or the promotion stopped happening. The work
is reached: it has two rows in the feed and 一迅プラス serves it at the address the queue names. It
is titled the same way in both places. The promotion had nothing to do, because
`data/coverage/webcomics-works.yaml` already lists it, which is why the run reports `admitted: 0`
and names only the two adaptations it refused. What the work lacks is a RECORD, and it lacks one
because it is in the unheld register awaiting a DEFINITIONS §2 ruling, which is the same 26 works
`updates naming a work we do not hold` counts. Two budgets over one population, and the narrower of
them describes a rise in terms that cannot produce this one.

Whether that wants a fourth clause in the docstring or a measure that stops counting a work already
registered as unheld is a question about what the number is for, so it goes to the owner rather than
being settled here.

**THE NAMING QUEUE WAS READING A FILE FROM 2026-08-15,** which is in docs/GAPS.md under "A build
artefact nothing writes any more, which ten passes still prefer over the store".
`curate.py --todo` offered ten works as still showing a romanisation and every one of them already
ships a translated English to a reader. Removing the stale `data/build/feed/names.json` takes the
queue to zero against the same store. The nine titles curated yesterday came off the same queue and
were each checked against the shipped map first, so all nine were real, which is the only reason
this cost nothing.

Nothing else moved. The unheld set is the same 26 works and 56 rows, quarantine is empty, and
`rows with a moving address` held at the 8 it was ratcheted to yesterday.

## The 百合ナビ yardstick measures coverage and feeds nothing that extends it. 2026-09-24

The WEB連載 listing moved its current month above the first `▼N月更新` header, so `webyuri.parse`
dated 10 of its 129 rows. `acceptance.py` skips an undated row, so its population fell to zero and
its floor read 0.0% against 94.0. The parser reads the leading section from `--retrieved` now, the
weekday arithmetic having settled which month it is, and a guard refuses to write when fewer than
half the rows carry a month, which is the check the row count could not give.

**THE FLOOR IS RE-ESTABLISHED AT 90.9 FROM 93.4,** the first reading taken against a listing this
could date. The population it was set against has not been stable: 49 works on 2026-09-20 with a
yardstick fifty days old, 74 once refreshed, 76 now.

**THE FIVE IT IS SHORT OF ARE THE QUEUE.** ガヴリールドロップアウト and 彗星、ロック・ユー on
カドコミ are works the corpus does not hold, and so is スライム倒して300年 on ガンガンONLINE, already
diagnosed as a claim naming no URL. The other two are worse and are the reason this entry exists:
笑顔のたえない職場です。 on コミックDAYS and 阿佐ヶ谷サキュバス同人物語 on チャンピオンクロス are
works the corpus HOLDS, w00091 and w00092, with no release row between them, and neither appears in
`data/coverage/webcomics-works.yaml`, so no pass is told to read them.

That is the shape under all five. The target list every platform adapter reads is built from
Web漫画アンテナ alone, so 百合ナビ's listing scores coverage and feeds nothing that extends it, and a
work the antenna misses and 百合ナビ names can never stop being a miss however long it sits here.
Whether the admission policy of 2026-08-15 should read this listing too is the owner's, and it is
the difference between a queue that drains and a number that cannot reach its floor.

## `incomplete attested rows` 44 to 51, and an analyser upgrade under it. 2026-09-24

The rise is the access clause and nothing else. `no_name` and `no_author` are zero on every
platform but ニコニコ漫画's standing two, both days, so no row lost what a moved selector takes.
What moved is コミックDAYS 12 to 15, サンデーうぇぶり 15 to 17, コロコロオンライン 1 to 2, and
少年ジャンプ+ arriving with its first such row, which is the GigaViewer route asymmetry recorded in
docs/GAPS.md reaching a fifth platform. The measure has read 59 before, so 51 sits inside its band.

**THE FALL BESIDE IT IS THE ONE WORTH READING.** `titles read by a machine, unmarked` fell 1183 to
1148 because the runner installed sudachipy 0.7.0 where the day before it installed 0.6.11, and the
newer version reports a synthesised word as out of vocabulary where the older one claimed to hold
it. 36 coinages a reader saw unmarked now carry the mark. GAPS carries it under "An unpinned
analyser changed forty of the corpus's verdicts overnight", with the reproduction and with what it
has already done to the difference between this working copy and CI.

## Twenty-eight works were inducted, and four budgets moved with them. 2026-09-26

The owner ruled that a work from a known non age-gated platform is inducted by default and that the
comparator's listing is its inclusion basis. `build.py` reads that listing into `_cands` now, which
is the gate that had been dropping these works: scope was anchored to `claim-targets.yaml`, a
derived file last written on 2026-08-02, topped up from the releases inside the 60-day window. A
work the comparator lists was therefore in scope only while it had a release in the window, so a
one-shot left the corpus the day its single chapter aged out. That is the same fault the comment
below it in build.py records fixing for works with print records.

The corpus went from 3,066 works to 3,094, every one of the 1,450 rows carries an identifier where
1,422 did, and the unheld set went from 25 works to 1. The 21 curated entries that were resting on
the feed window are resting on records now.

**`rows with a moving address` 8 to 31 and back to 8.** The 28 new works are anchored on the episode
address each was found at, which is what that measure watches: a chapter address moves when the work
publishes. `workaddress.py` read 535 exposed rows and found work-level addresses for 23 of them, 38
anchors in all, and the count returned to where it started.

`titles showing a romanisation nobody has ruled on` went 0 to 7 and back to 0, by writing the seven
English names the newly visible works needed. Each rests on the platform's own synopsis: 彼岸 is the
far shore rather than the equinox because カドコミ has the pair touring places with a story attached,
and アンラッキースケベ inverts the lucky-lecher convention, which its synopsis spells out by asking
who the luck is lucky for. 獄宝 was read from its two characters alone and the note says so, because
となりのヤングジャンプ carries only its award line.

**Three are accepted.** `works showing a romanisation` 23 to 24 is ゆあとさき, which already carries
a §10 refusal written before today and reached a reader for the first time now. `credit fields an
identifier does not cover` 80 to 83 and `ruby asserting a reading per character` 199 to 202 are the
new works' credits and readings arriving. All three are the same event counted from three sides, and
the event is 28 works becoming visible rather than anything going wrong.

## One work inducted, one author shipped, and five budgets. 2026-09-27

GOOD HUNT arrived on となりのヤングジャンプ and was inducted under the policy of 2026-08-15 the way
yesterday's twenty-eight were: confirm it against the platform, then mint. It is `w03298`, the
unheld set is back to one work, and `updates naming a work we do not hold` cleared with it.

**CONFIRMING IT MADE A SECOND ROW, which is worth knowing before the next one.** となりのヤングジャンプ
prints `[10Pショート読切]` in front of the title and its own feed does not, and a series bucket is
keyed on the title, so the work arrived twice and minting both would have published one one-shot as
two. `data/work-aliases.yaml` is where that question belongs and its own note draws the line:
【タテスク】 is the same work in another format and 【読み切り版】 is a different work. A marker
giving the length and the format, with no serialisation beside it, is the first kind.

`rows with a moving address` 8 to 9 and back to 8. The work was anchored on the episode address it
was found at, and `gigaviewer/confirm.py` had already recorded its series id, so the work-level
anchor cost nothing: no second walk of 500 pages was needed for one work.

**FOUR BUDGETS MOVED BY EXACTLY ONE AND IT IS ONE PERSON.** 森数機 is GOOD HUNT's author, and the
shipped record for them is `undivided`, read by the analyser with no source behind it, and
`uncertain`. That is `author names romanised as one word` 1209 to 1210, `author readings no source
states` 441 to 442, `uncertain readings` 57 to 58 and `credit fields an identifier does not cover`
83 to 84, all at once. The name was already in `data/names/authors.yaml`; what changed is that it
reaches a reader now, because a name is shipped when its work is in the corpus.

`incomplete attested rows` 45 to 48 is the access clause again, with `no_name` and `no_author` at
zero on every platform but ニコニコ漫画's standing two. くらげバンチ is the tenth platform to show
the GigaViewer route asymmetry recorded in docs/GAPS.md.

## Order, and why

Value first, where value is what a reader meets, then tractability. Engineering debt is last because
it measures nothing about the data.

| # | budget | at start | state |
|---|---|---:|---|
| 1 | renderings still Japanese in English mode | 334 | in progress |
| 2 | citations withheld from readers | 244 | **done, 36** (an ISBN cites where a query cannot) |
| 2b | the 36 that remain | 36 | queued: 21 reachable via NDL /books/ from a work they are credited on; the other 15 want a platform byline, a shop page or the artist's own account, per §14c |
| 3 | nicovideo works with no rights | 189 | **done, 60** (capture re-run with the fixed pattern; 3 of the residue state only the platform's own ©DWANGO, 57 have no cached page and belong to the capture measure) |
| 4 | imprint strings that reach no line | 139 | **done, 18** (100 were the field repeating its publisher and moved to a measure that says so; 21 genuine lines added; the 18 left are magazines and companies, which are not lines) |
| 5 | one work under two names in a list | 71 | **done, 53** (9 merged on identical title plus shared credit; the rest fold equal with titles that differ, which is where an earlier round found 3 of 41 were bad anchors, so each wants a ruling) |
| 6 | labels with nothing to quote | 49 | **done, 0** (the YH spellings placed on 百合姫コミックス, so the line the reader is shown carries the term; bare IDコミックス still not the yuri line) |
| 7 | credits carrying their own cataloguing | 38 | **examined, unchanged**: this counts a working filter and not a debt. All 38 are a person with a role welded on, correctly withheld so the lookup reaches the person; 34 of the 38 have a person record that reads BETTER than the welded one, which reads the notation aloud (`アオ ト ヒビキ ( エ )` against `アオト ヒビキ`). It falls when captures stop welding, which is upstream in the capture and not curation. |
| 8 | updates naming a work we do not hold | 27 | queued, and **raised 28 -> 76 on 2026-08-30** because the month in progress is now published as an archive. The 48 extra rows are August's, which the store always held and no served file carried, so no measure could read them. Withholding `feed/2026-08.json` returns the number to 28 exactly, which is the §9 test for whether a rise is new rows or a defect. 29 works now, against 18. |
| 9 | titles carrying cataloguing punctuation | 23 | **done, 0** (8 editions merged; the measure now counts what a reader is shown and not a record's faithful transcription of an edition; two publisher rulings; the last edition filed under its canonical name) |
| 10 | credits the corpus files as a venue | 20 | **done, 16** (4 ruled companies; the 16 left are artists who self-publish, which the measure was written to expect) |
| 11 | credit fields an identifier does not cover | 19 | queued, and **raised 55 -> 63 on 2026-08-30** for the same reason and by the same test: the measure reads every published feed file, August is now one of them, and withholding it returns the number to 55. |
| 12 | unreadable bookwalker rows | 15 | queued |
| 13 | incomplete attested rows | 14 | queued |
| 14 | one page cited for two claims | 12 | queued |
| 15 | undated cmoa candidates | 11 | queued |
| 16 | captures with no floor | 11 | queued |
| 17 | credit pages listing a work that does not name them | 8 | queued |
| 18 | credit identifiers naming nobody | 5 | queued |
| 19 | targets a capture wrote no row for | 4 | queued |
| 20 | titles shorter than their own reading | 3 | queued |
| 21 | names rendered two ways | 2 | queued |
| 22 | scraped counters in chapter names | 1 | queued |

**Held back, and why.** The name backlog (author readings 312, kana divisions 263, works showing a
romanisation 180, titles with no translation 171, works without English 104, uncertain readings 53,
publisher readings 16) has its own task recorded under "search the unsettled names one at a time",
because it is slow by nature and a sweep is what produced the residue. Engineering debt (stock
phrasing 903, invented markup 75, shadowed names 41, adapters off net.py 35, three as an organising
shape 27, interface reads outside an entry point 13) measures the codebase and not the corpus.

**What closing a gap may not mean.** Suppressing a mark, hiding a row, narrowing the measure, or
falling back to a romanisation where a real name is obtainable. A number that falls because the
question got smaller has told nobody anything.

## Wikidata is noncanonical and raises the floor. Ruled 2026-08-09, closed

**The project owner's ruling, verbatim:** "treat wikidata as noncanonical. use it to raise the floor
on romaji, including additional required searches". Setting the question up, earlier the same day:
"I would accept wikidata as an improved basis for any fallback romanisations (with overcoming their
fallback basis)". And the correction, made after the first implementation shipped: "important
correction to wikidata instructions: I mistyped 'without overcoming their fallback basis'".

**So the ruling is: a better string, and not a better claim.** Wikidata may raise the floor on the
romanisation a reader SEES. It does not overcome the fallback basis of the record, so a name resting
on a fallback goes on resting on one and stays in every count of the gap. That is what the rest of
this section is written against; the first implementation read the sentence without the "without"
and had these records leaving the fallback population, which is recorded below because it is the
expensive half of the knowledge.

Wikidata is analogous to Wikipedia. It never STATES a name. It is better than a machine guess and
worse than anything a publisher or the national library prints, and its job is to lift a name off
the mechanical floor. A pass earlier that day had put `community-db` in
`curate.READING_ATTRIBUTION["stated"]`, arguing that a reading is a transcription and a user-edited
base can print kana correctly without having standing over a person's name. The ruling overturns it.

**The basis is `community-printed`**, which says what it is: a community database printed the kana
and nobody with standing over the name has spoken. It outranks `analyser` and `back-converted`, it
sits below `researched`, `surface` and `stated`, and it satisfies no check asking whether a source
stated the reading. `curate.STATED_BASES` is the one list that answers that question and it carries
`stated` alone.

**Where the basis is admitted and where it is refused**, reviewed one list at a time under the
correction. It survives in three places, all of which decide which STRING is used and none of which
decides what a record may claim: `store.READING_RANK` and `build._READING_BASIS`, which pick the
better of two spellings of one person, and `pass4_analyser.wants_reading`, which lets a kana surface
take its own spelling back. It survives in `provenance.SOURCED`, because the Wikidata item page is a
document a reader can open and a marked fallback needs the route to it more than a stated reading
does. It survives in `boundary.SETTLED_BASES`, so a division may still be lent, with
`boundary.donor_basis` naming the origin on the record that receives it. It leaves
`curate.DIVIDING_BASES`, which is the list of bases whose division arrived cited, and it was never
in `curate.STATED_BASES`, `check.STATES_A_READING` or `openbd_reading.SETTLED`, all three of which
the correction reinforces.

**The division stands and is counted, and it is no longer counted as cited.** 68 of the 73 readings
carry P734 and P735, so the kana arrive divided, and 20 more records took a space from one of them
through `boundary.fill`. Refusing the space alone would take the harder half of a single editor's
claim and return 88 people to a glued romanisation. `check.UNCITED_DIVISIONS_COUNTED` is what admits
the basis past `a division cites its source`, beside `back-converted` and for the same reason: a
weak claim is still a claim, and what keeps it honest is a number somebody can watch.
`divisions resting on a community database` is that number, and `reading_boundary_basis` carries the
origin onto a record that borrowed a division rather than leaving it behind on the donor. Filling
that field is no longer enough to count as a citation either, which is the same correction one
record further on: a loan does not make a division cited.

**The mark.** A `community-printed` reading is `verified: false`, so it draws the `[?]` superscript,
whose tooltip says the reading comes from a community-edited database and that no publisher or
library confirms it. Under the correction that superscript carries the floor's own class, which is
the mark every rendering an English page spelled for itself already had, so these names are marked
exactly as a fallback is marked and `renderings resting on a mechanical romanisation` counts them.
The tooltip stays the specific sentence: the class is what the count reads, and naming the database
is what tells a reader where to go and settle it. The dotted underline says a claim is ours or that
a name's division is unknown, and neither is true here.

**The search that followed.** Every author name the project holds or renders has now been offered to
Wikidata: 1,887 names were asked for the first time, in 19 batched requests. It answered with a
reading for 132, of which 126 landed on names openBD, MADB, the National Diet Library or a reviewer
had already settled. Five of those contradicted the stronger source and lost. Six raised the floor.
221 names gained an English label. Four names were never offered, because a publisher, a platform
and the artist's own page had already settled both their reading and their English name.

Wikidata holds almost nothing for the names this project cannot read, and that is the finding. It is
worth having and it is not the route that closes the reading gap.

Note that `boundary.py` still refuses a subset of Wikidata rows for a different reason: some are
MangaUpdates romanisations converted back into kana, which is `back-converted` and never a donor.
That refusal is untouched by the ruling.

**What the budgets did, so the integrator can re-measure against it.** `renderings resting on a
mechanical romanisation` went 44 to 628, which is 584 renderings of the 73 names rejoining the count
they should never have left. `divisions resting on a community database` held at 88 and now carries
the whole weight of the admission, since the invariant stopped treating an anonymous edit as a
citation. Nothing fell.

`credits carrying their own cataloguing` went 38 to 46 for a reason that is not this ruling and is
not a fault either. It counts store records the build publishes no rendering for, and eight records
were added to the store by the round below without a build being run over them, which is what
STANDING-INSTRUCTIONS §14a means by a number that is true of one tree. A build ships all eight and
takes it back to 38. The integrator measures it again on the merge result rather than believing
either figure.

A question the correction raises and does not answer: 1,914 renderings carry `unc` without the floor
class, which is a reading a morphological analyser produced or one assembled character by character.
Those rest on less than a Wikidata edit does, and they sit outside a measure that now counts the
stronger case, which is the shape STANDING-INSTRUCTIONS §14b warns about. `author readings no source
states` counts the 393 records behind them, so the population is not invisible. Whether the floor
class should widen to take the renderings is a ruling nobody has made, and deciding it as a side
effect of this correction is the mistake this correction exists to undo.

## The interpunct in a credit is settled by evidence. Closed 2026-08-09

This was left open by the round above: `pass4_analyser.is_credit_line` refused any string holding an
interpunct, so `くろば・Ｕ` could not enter the name store even though `credits.split_credits` handed
it over whole.

Measuring the class found the larger half of it. ・ is a separator for the splitter that feeds the
store, so seven people were already IN the store cut in half, with a registry identifier minted for
each half, and five of them reached a reader that way: `Kuro Ba, U`, `Sarii, B`, `Jei, Katō`,
`Ana, C, Sanchesu` and `Buririanto, Buraun`.

**What decides it.** A ・ separates people where every piece it separates is credited somewhere else
on its own. The bibliography lists 機動戦士ガンダム 水星の魔女 青春フロンティア as
`HISADAKE / 富野由悠季 / 波多ヒロ / 矢立肇`, which is a source writing 矢立肇・富野由悠季 apart on
the work that joins them, and nothing anywhere credits くろば or Ｕ alone.

**Where the evidence may not come from**, which is the whole of the care in it. The name store and
the credit registry both hold records for くろば and for Ｕ, because the splitter under question put
them there, so a rule that asks either agrees with the split that made it: all twelve strings read as
two people, including the seven that are one. That rule was live, in `creditline`, and it is why the
site drew `Jei, Katō`. `adapters/names/interpunct.py` reads the evidence off credit fields holding no
・ at all, which is 8,812 of the corpus's 8,865 and none of the ones under question.

Two rules were tried and rejected. Script shape, that a ・ separates people where every piece holds a
kanji, gets eleven of twelve right and is wrong about `スタジオクロマト・スタジオコロリド`, two
animation studios with no kanji between them. Piece count, that three pieces means a foreign name,
fits four examples and states nothing.

The residue a person is owed is zero, and `interpunct credits nobody has ruled on` is what says so.
`data/identity/interpunct-rulings.yaml` is where an answer goes, and it is a different file from
`credit-rulings.yaml`, which settles pairs of credits sharing one reading and was here first.

## Make a glued fallback look like a name pair

**Raised by the project owner, 2026-08-09.** `上田香子` renders `Uedakyōko`, which reads as one
token and no reader would take for a Japanese name. The budget `author names romanised as one word`
counts 1,191 of these.

The record says why: `reading_basis: analyser`, `reading_source: sudachi`, and both
`reading_boundary` and `reading_boundary_basis` null. The analyser returned the whole reading as one
opaque guess, so the store cannot say that 上田 is ウエダ with near-certainty while the given name is
open. It holds one claim about the whole string, and the romaniser receives one unspaced run.

The owner asks that these at least take the shape of a plausible family and given pair. Two routes
worth weighing, and the choice belongs to the owner:

1. Record a reading per morpheme, so a surname the analyser is confident about can be spaced off
   while the rest stays glued. This makes the store able to hold a partly known reading, which is
   the thing it currently cannot do, and it serves the other 1,190 as well.
2. Space by the surface's own kanji boundary where the reading aligns, which is arithmetic on
   `上田`+`香子` and states nothing new. `九羊ボン` is filed `クラムボン` and shows why this is unsafe
   in general, so it would need the alignment to be checked rather than assumed.

Neither invents a division from nothing, which the standing ruling forbids. Both need the mark to
stay, since the sounds are still the analyser's.

## A kana name that spells a name from another language

**Raised by the project owner, 2026-08-09.** `ステファン・セジク` renders `Sutefan Sejiku`. The kana are
attested and the romanisation is faithful to them, and the person is Stephen Sedjik or a spelling
near it. Transliterating kana that are themselves a transliteration takes a reader further from the
name than the Japanese did.

Others in the same shape are `アナ・C・サンチェス` (`Ana C Sanchesu`), `ブリリアント・ブラウン`
(`Buririanto Buraun`), `マリコ・タマキ` and `ジリアンタマキ`, who are Canadian, and
`るいす・まくられん` (`Ruisu Makuraren`), which is hiragana and reads as a Scottish surname.

Two pieces of work. Research the underlying Latin spelling, for which a translated edition's
copyright page, the original publisher and the artist's own site are the routes. Then, where the
Latin cannot be settled, mark the rendering and say in the tooltip that the kana spell a name from
another language whose own spelling we have not found, so a reader knows the romanisation is a
transliteration of a transliteration.

The population is small enough to work through one at a time. Note that a name in katakana is not
by itself evidence of a foreign name, since katakana pen names are ordinary, so this needs the same
care as the interpunct rule about what the corpus can actually settle.

## Fold the Latin inside an editorial desk name

`まんがタイムきららＭＡＸ編集部` renders `MangataimukiraraＭＡＸEditorial Department`: the floor
romanises the Japanese and hands the full-width Latin through untouched, with no space where the
desk word begins. `ＮＯＡＨ編集部` is the same shape.

These joined `full-width forms in English renderings` when `creditLine` became a measured surface,
so they are newly counted and not newly wrong. The budget stands at 38 for that reason.

The tolerance the budget exists for is a work published with a full-width sign in its own name,
`2×2＝SHINOBUDEN+` being the case its docstring cites. A desk name is not that: nobody prints
`ＭＡＸ` as a claim about typography, so NFKC folding it costs nothing a reader wants. The spacing
is the other half, since a romanised run and an English common noun run together today.

## Eight researched readings carry no reasoning

Found by the relational schema on 2026-08-09, not by a check. `researched` means a reviewer weighed
evidence, and the argument for admitting that basis at all is that it carries a note saying what was
weighed. These eight say `researched` from `yurarium` and hold no note:

志乃と恋, 明日ちゃんのセーラー服, 梓月は天に咲う, 獄門撫子此処ニ在リ, 由花緒リニューアル,
聖さまの思うままに, 角野兎はかわいい夢を見続ける?, 陰キャギャルでもイキがりたい！

`curate.problems` demands the note and these escaped it, so the enforcement has a hole as well as
the data. Each one is a reading somebody concluded and did not write down why, and the honest
options are to reconstruct the reasoning or to demote the basis.

The schema refuses the row outright, so they are the eight the loader reports as refused. That
number is the fault and not a tolerance.

## Two modules are called store

`adapters/names/store.py` and `adapters/relational/`. Whichever is on the path first wins, which made a
test import the wrong one. One of them should be renamed.

## How a title's honorifics are rendered. Raised 2026-08-10, held for the owner

**Raised by the project owner**, who called the treatment inconsistent and said it may itself be a
"nerd configuration" question, since fans differ. Held rather than decided, with the survey below so
whoever rules has the numbers.

**342 titles are ours to rule on.** A further 32 carry a licensor's English and are not ours to
change. Among ours, `さん` alone is 64 dropped, 63 kept as `-san` and 16 translated: a coin flip.
Across every honorific it is 178 dropped, 91 kept hyphenated, 48 translated to Miss, Lady or Sister,
and 25 kept as an English word (senpai, sensei).

Three policies, any of which beats the present state. Each is stated with what it costs.

**A. Keep every honorific, hyphenated.** `-san`, `-chan`, `-sama`, and `senpai` and `sensei` as
words. This is what most English-language yuri publishing does now. 116 titles already read this way
and 226 would move. It also answers the definite-article question the owner raised the same day: an
honorific carries the definiteness, so `Onee-san Is Interested in Elementary School Girls.` needs no
`The`.

**B. Drop every honorific, translating the relation where it carries meaning.** The cleanest English
and what older licensed practice did. 178 titles already read this way and 164 would move. The cost
is register: お姉さま and お姉ちゃん become one word, and several of these works are about the
difference.

**C. Follow the licensor where one exists and take A otherwise.** The most defensible bibliographic
rule, because it never contradicts a published English name. The cost is that the corpus is then
inconsistent by design, which is the thing being complained about.

**The recommendation is A**, and item 18 below belongs to it.

### One term, three treatments, which is the same fault at a smaller scale

`地雷系` reaches a reader as `Jirai-kei`, as `Jiraikei` and as `Landmine-Type`, one hyphenated, one glued inside a mostly
romanised line and one translated literally. The owner's note on it is that it
"has an understandable meaning that could be translated". It names a fashion and personality
subculture, doll-like and emotionally volatile, and English-language fandom writes both `jirai kei`
and `landmine girl`, so any of the three is defensible on its own and no two of them are defensible
together. Whichever policy is chosen above has to name what happens to a subculture term, or this
recurs under a different word.

### Romanise a name, translate a phrase

`重しれー女` ships as `Omoshiree Onna`, a bare romanisation. The owner's ruling: it "admits a
translation in the ordinary sense". おもしれー女 is a stock line rather than anybody's name, and 重
stands in for 面 to pun on 重い, a heavy or clinging affection. A rendering that romanises a phrase
tells an English reader nothing, and this is the same decision as A one step further on: an
honorific and a stock phrase are both language rather than name.

Whoever applies A should apply it in one pass over all 342 with the rule written into `facts/`, so
that it stops being decided per title, which is how it came to be decided both ways.

## Titles the owner raised on 2026-08-10 and which are not yet done

Each is confirmed and none is a policy question.

- **深爪さん is rendered two ways.** `Fukazume-san` on `ネイルちゃんと深爪さん。` and on its series
  row, `Cut-Too-Short-san` on the anthology. One person, one spelling; the pun belongs in the note.
- **`Café Hitoku-i` has a hyphen with no source.** The analyser split 秘匿異 into 秘匿 and 異 and the
  romaniser hyphenated across the split. It is キッサヒトクイ, which puns on 人喰い, a title this
  corpus also holds.
- **`伽藍の姫 -がらんのひめ-` romanises its own furigana gloss**, giving
  `Garan no Hime - Garan no Hime -`. The dashes carry the publisher's stated reading, not more title.
  "Princess of Cathedral" appears only on a scanlation aggregator, which is never an attribution.
- **お姉さまと巨人 has a licensed English name and the record does not hold it.** Yen Press publish it
  as *Sister and Giant: A Young Lady Is Reborn in Another World*. The `～` variant carries only our
  translation, so the licensed name wins there on rank; the `:` variant carries the Japanese
  publisher's own `MY SISTER AND GIANT`, which outranks a licensor's under the standing ruling.
- **Two romanisations reach a reader where they should not**, `Senketsu Ōjo, Minagorosu ~ ...` and
  `Watashi no Megami ga Kyō mo Oseru`, the second on a work that has an English name.

- **†でぃすてにぃ・ふれんず† prints its own English.** The work's lead page on カドコミ shows
  `Destiny` in Latin letters, read there by the owner on 2026-08-10. The record carried
  `†Disteny Friends†`, a misspelling invented here to mirror the hiragana affectation. How a work
  styles itself is the work's to decide and it had already decided. Corrected in
  `data/names/curated.yaml`; the apply was racing three agents writing the same files, so it is
  recorded here until a clean run lands it.

## A word the record itself says it could not resolve. Found 2026-08-10

Five renderings the owner corrected on one day were the same fault: **the source already stated the
answer and the pipeline reached past it for a guess.** The publisher's tagline said 勇者 while the
reading said ユウモノ. The title's own dashes said がらんのひめ and were romanised as more title. The
work's lead art said Destiny while the record carried a misspelling invented here. A note said 언니
while the rendering said Onni. And ベーズ, in a maid romance, is baize.

**The records flag it themselves.** Twelve curated entries carry a note saying, in their own words,
that a word could not be resolved: "does not resolve to any word or name found elsewhere", "isn't
glossed anywhere reachable", "kept in transliteration rather than guessed". That is a queue and not
a state, and nobody has worked it.

Resolved so far: `散り損ないのヒラエス` is Hiraeth, `ベーズのドアの向こうには` is baize, and
`ブリリアント・ブラウン` is recorded as a name whose own spelling has not been found.

Left, with the note's own admission beside each:

| Title | Rendering | What the note says |
|---|---|---|
| `メイドのデューデ` | The Maid's Dyūde | kept rather than guessed |
| `チャンマスと勇者ちゃん` | Chanmasu and the Hero Girl | does not resolve |
| `まるせっせんす` | Marusessensu | kept in transliteration |
| `ぐがぐもぐるてん` | Gugagumoguruten | does not resolve |
| `ことのことのは` | Koto no Kotonoha | kept in transliteration |
| `色知らぬ黒は青に触れる` | Black That Knows No Colour Touches Blue | rather than guess |
| `私の宝箱` | My Treasure Box | rather than guess |
| `御羊ちゃんは触りたい` | Little Miss Sheep Wants to Touch | rather than guess |

**One candidate worth checking rather than asserting**: `まるせっせんす` in hiragana reads as
*marcescence*, the botanical word for leaves that wither and stay on the branch through winter. That
is the same shape as ヒラエス for hiraeth, and it is a guess until a page says so.

**The setting is usually the evidence.** ベーズ was unresolvable in a record whose own note said the
work is a maid romance, which is the one setting where that word is a door. Whoever works this queue
should read what the entry already knows before looking anywhere else.

## A blank and a censored word are two things, and neither is rendered consistently

**Raised by the project owner, 2026-08-10**, asking about consistency after the elision in
`セッ○スしないと出られない部屋` was corrected. Surveying every title carrying one of these marks
turns up seven spellings for what are really three different things.

**One mark, several jobs.**

**A BLANK** is `○○`, `〇〇`, `××` or `×××` standing in for a word the reader supplies, and the joke
is that the title refuses to say it. **A CENSORED WORD** is `セッ○ス` or `おマ◯コ`, where the reader
knows the word and a character is withheld.

**A PAIRING SIGN** is neither. `彼女×彼女`, `ゆり×こちょ!` and `教師×生徒` are rendered `x` throughout,
which is right, and it is the one part of this already consistent.

**What the corpus does with a blank today**, one row per spelling in use:

| Source | Rendering |
|---|---|
| `ひとりぼっちの○○生活` | `Hitoribocchi's ○○ Life` |
| `異種族女子に〇〇する話` | `The Story of Doing ___ to Interspecies Girls` |
| `白百合に×いを込めて` | `A ____ Upon the White Lily` |
| `幼馴染を選ばない奴は〇〇だ!` | `Anyone Who Doesn't Pick the Childhood Friend Is a **!` |
| `×××したいくらい可愛い君が` | `You're Cute Enough That I Want to xxx` |
| `夕日の見えるバルコニーで、君と××` | `XX with You` |

Three underscores, four underscores, two asterisks, lowercase `xxx`, uppercase `XX`, and one title
that keeps the Japanese circles. That last one also puts Japanese typography into an English
rendering, which is the fault a reader reported the same day about work pages.

**The proposal, which needs a ruling because it is a house style and not a fact.**

- A BLANK becomes `___`, whatever the source uses to mark it and however many characters it hides.
  The reader's job is to fill it, and an underscore is the English shape for that.
- A CENSORED WORD keeps its letters and loses one to `*`: `s*x`. The mark has to cover something
  or it is decoration, which is what `Se*x` was.
- A PAIRING `×` stays `x`, recorded so it is not swept up with the rest.
- A LICENSED NAME overrides all of the above, since a published English name is not a house style
  question.

`ひとりぼっちの○○生活` is the one to check before applying anything, since a licensor may have
published it with the circles intact, in which case it is a licensed name and outranks any
house style. No English licence was found on the search made, and the anime's
convention is not a manga licence.

## What a reader actually sees romanised. Swept 2026-08-10

**Read off the rendered works list and not off `feed/names.json`**, at the owner's instruction. It
matters: a measurement taken from the data said 26 rows and the interface says 57, and neither list
is a subset of the other. The reader's view is the subject, so the reader's view is what was swept.

57 of 3,046 rows show a bare romanisation, and they are not one problem.

**Eight would gain a real English name from a sibling record.** These are the same work under
edition or status apparatus. The apparatus makes a different key, so the English attached to the
base never reaches them.

| Row | Shown now | Available on a sibling |
|---|---|---|
| `【完結】冬木先輩と夏井` | `[Kanketsu] Fuyuki Senpai to Natsui` | Fuyuki-senpai and Natsui |
| `【百合】奴隷扱いの娘が足を舐めて幸せになる(かもしれない)話` | `[Yuri] Dorei Atsukai no Musume…` | A Story About a Girl Treated as a Slave… |
| `心の声が漏れやすいメイドさん` | `Kokoro no Koe ga Moreyasui Meidosan` | The Maid Whose Thoughts Slip Out |
| `異世界でも風俗嬢やってみた` | `Isekai Demo Fūzokujō Yattemita` | Call Girl in Another World |
| `男だけど死神姫の嫁になりました(仮)` | `Otoko Dakedo Shinigamihime no…` | I'm a Man, but I've Become the Reaper Princess… |
| `志乃と恋` | `Shino to Ren` | Shino and Ren |
| `花子さんと花子ちゃん` | `Hanako San to Hanako Chan` | Hanako-san and Hanako-chan |

**Twenty-four inherit only another romanisation**, so joining them changes a spelling and not a
state. Worth doing for consistency, worth nobody's time before the group above.

**Twenty-five have no English anywhere and one has to be written.** Several are well known and some
are licensed: `ゆゆ式`, `けいおん!`, `うらら迷路帖`. Others are coinages where a romanisation may be
the right answer. Three carry romanisations that are broken rather than absent, which belongs with
the analyser work: `豹藤さんは攻略したい` renders `Hyōdōsanhaotoshitai` glued into one word,
`さろめりっく` renders `Saro Meri Kku`, and `ゆりでなる♡えすぽわーる` renders `Yuri de Naru ♡ e Supo Wāru`.

## Related titles whose English renderings disagree. Swept 2026-08-10

**Asked for by the owner** after 深爪さん was found rendered two ways. Grouping every title by its
stem and comparing the English gives sixteen pairs. These are the ones where the same phrase is
rendered two ways, which is the fault; a subtitle adding words is not.

| Work | One record says | The other says |
|---|---|---|
| `ネイルちゃんと深爪さん。` | Fukazume-san | Cut-Too-Short-san |
| `飛野さんのバカ` | **Hino**, You Idiot! | **Tobino**-san, You Idiot |
| `ギャルメイドと悪役令嬢` | Gyaru Maid | Gal Maid |
| `恋愛遺伝子XX` | The Romance Gene XX | Love Gene XX |
| `無力聖女と無能王女` | Useless Princess | Incompetent Princess |
| `ロンリーガールに花束を` | A Bouquet for the Lonely Girl | Flowers for the Lonely Girl |
| `悪役令嬢の中の人` | the person in a villainess | The Person Inside the Villainess |
| `抱かれたい女` | person who wants to be embraced | The Woman Who Wants to Be Held |
| `私の女神が今日も推せる` | Worth Championing Again Today | is Precious Today, Too |

**`飛野さんのバカ` is the serious one.** 飛野 is read Hino on one record and Tobino on the other, so
the same person is named two ways rather than described two ways. Everything else here is wording;
that one is a fact.

**Two are not renderings at all.** `the person in a villainess` and `person who wants to be
embraced` are lowercase and ungrammatical, which is what a machine translation looks like when
nothing caught it.

One pair on the list is settled by rank rather than by argument:
`私の女神が今日も推せる~これからも、いつまでも~` carries a licensor's name, so it outranks ours, while the
base record's `Worth Championing` is ours and stands where no licensor has spoken.

### The residue after the 2026-08-10 naming pass

Re-swept once the accepted names landed, grouping on the shared title core instead of on the fold
key. The fold key finds none of these, because an anthology and its base are two works and not two
editions, so nothing was going to catch them by the route the earlier sweep took.

Seven work names still reach a reader rendered more than one way:

| Work | One row says | Another says |
|---|---|---|
| `うらら迷路帖` | URARA MEIROCHOU | Urara Meirochō |
| `ネイルちゃんと深爪さん。` | Fukazume-san | Cut-Too-Short-san |
| `ギャルメイドと悪役令嬢` | The Gyaru Maid | The Gal Maid |
| `ステラのまほう` | Stella's Magic | Stella's Magic Anthology Comic |
| `人妻とJK` | Married Woman and JK | The Married Woman and the Schoolgirl |
| `私の女神が今日も推せる` | Worth Championing Again Today | is Precious Today, Too |
| `乙女ゲームの破滅フラグしかない悪役令嬢に転生してしまった…` | My Next Life as a Villainess | I Reincarnated as a Villainess in an Otome Game |

**The last one is settled by rank and not by argument.** Two of its three rows carry the licensed
name and the anthology carries ours, so the licensed name takes the anthology too. `うらら迷路帖` is
the same shape at a smaller scale: one row shouts the romanisation in capitals and the other sets it
with a macron, and neither spelling is a decision anybody recorded.

**`ステラのまほう` and `人妻とJK` are the honest half of the list.** Adding `Anthology Comic` or
`Series` to a name is what those rows are, so what disagrees is whether the apparatus belongs in the
English at all. That is the same question `EDITION_EN` answers for `単話版` and `合本版`, and three
rows are still waiting on labels it does not hold: `（LatteComi）`, `（コスモブルー）` and
`（OrangeVox）`.

## `titles with no translation of our own` accepted at 172. 2026-08-10

**Raised by one**, and the one is `うらら迷路帖`. It carried no English name at all until its own
Latin form was read off the work, so it moved from having nothing into having an `official-jp` name
and no translation beside it. The budget counts exactly that state, and it counted it correctly.

**A translation is not owed here and the entry says why.** うらら is the rank an apprentice diviner
holds in this setting rather than an ordinary word, and 迷路帖 puns 帖, a register, against 迷路町,
the town the girls train in, so an English line has to choose which half of the pun to keep. The
work having published a Latin form of its own makes the question moot: a name a work gives itself
outranks anything composed here.

So the rise is what an improvement looks like from inside this measure. Accepted rather than
answered, which is the only honest way to move a ratchet upward.

## Eight budgets rose when the first successful update landed. Accepted 2026-08-10

Run 31399575062 is the first run of the update workflow that has ever finished. It fetched, compiled
and pushed fresh data, and eight budgets moved with it. Each is recorded here because a rise is
accepted with a reason and never edited away.

**Six are the corpus growing**, which is what a working pipeline does to a deficit measured in works.
`renderings resting on a mechanical romanisation` 866 to 873, `works showing a romanisation` 148 to
150, `author readings no source states` 397 to 398, `credit phrases spelling a person otherwise` 4 to
5, `credit fields an identifier does not cover` 18 to 21, and `one work under two names in a list` 13
to 14. New works arrive unnamed and unread, which is the state every naming pass exists to reduce.
`author readings no source states` also carries 泉朝樹, whose analyser reading was refuted the same
day rather than shipped.

`incomplete attested rows` 13 to 31 is the same class the field audit was re-cut around. All of the
rise is `access_modes`, and none of it is a row losing its name. マガポケ reaches us two ways and only
the rendered one states access, so a work reached by the feed alone arrives without it. The audit in
the workflow now counts the two apart, and the name half sits at 3 where it can still see the first
one.

`rows with a moving address` 0 to 2 was answered before it was accepted. The check's own docstring
says the rise is the notice to run `adapters/gigaviewer/workaddress.py`, so it was run: 507 chapter
pages read, 505 addresses resolved, 841 attachments written to `data/queue/`, which `build.py` picks
up by glob. The two that remain are `カナリアは綺羅星の夢をみる` and
`病弱少女、転生して健康な肉体(最強)を手に入れる`, and the pass reported why in its own summary as
`no-identifier: 2`: both arrived in this run carrying a chapter address and no identifier yet, so
there is nothing to attach a work address to. They need an identity minted, which is a different
pass, and the number falls when it runs.

## The discovery listing resumed, and it is 25 works ahead of us. 2026-08-10

`adapters/webcomics/coverage.py` had been reading 0 entries since around 2026-08-04, because
webcomics.jp added an attribute to the container its parser splits on. With that fixed, the
acceptance measure against Web漫画アンテナ took its first true reading in six days: **223 of 248,
89.9%**, where the floor said 90.0 and had been set from a 92.5 reading on the stale listing.

The floor is re-established at the measurement rather than the measurement argued down to the
floor. What it is short of is a queue, and the run names every one of them. The shape of it:
`君が一等星に光るまで` on COMIC FUZ is also the fifth entry in `targets a capture wrote no row for`,
so it is a work the discovery pass found, a capture was asked for, and no row came back.
`お葉花を愛でる` is on チャンピオンクロス and `ロリースイートロリー` on キミコミ, both platforms the
`webpages` adapter serves, which had written nothing at all in the run before this one after a
single 502 ended it.

**What this measure is for** is exactly this: it is the yardstick REQUIREMENTS §5 sets, every listed
update eventually appearing in our feed. It could not do that job while its input was empty, and the
0.0% it reported was a rate over an empty denominator rather than a coverage collapse.

## Reading the listing to the frontier. Open, 2026-08-10

The 8-page walk is a recency window, not the end of the listing: page 8 and page 20 each return 50
rows, page 60 returns 0 and page 150 answers 404, so the tag runs to roughly 32 pages. The owner's
shape for it is to read pages until reaching one that holds only entries already known, since page
boundaries move and a page cache cannot express that, and to use what is new to find new works and
parts instead of rescanning everything the list yields.

**What blocks it is the target lists, not the walk.** The frontier stop is four lines and it was
written and reverted the same hour, because the gap report is built from the listings THIS run read.
A walk that stops after one page shrinks `works_missing` from 376 rows to 47, and five adapters take
that file as their targets. Merging the carry-forward into the report before writing it fixes the
shrinking and overshoots the other way, to 1,446, which sets every adapter re-reading works already
held: the opposite of using new entries to find new things.

So the walk and the target selection have to change together. Nothing is lost by waiting: the
carry-forward means no work ever leaves this file, and the window is deep enough while the pipeline
runs often.

## Seven budgets rose on the first run with discovery working. Accepted 2026-08-10

Run 31407905313 is the first to read the Web漫画アンテナ listing since the parser broke: 400 listings
over 8 pages from the runner, which also settles that the host was never refusing it. Fresh works
followed, and with them the deficits counted in works.

`updates naming a work we do not hold` 26 to 29 is the one to read first, because it is the pass
doing its job. Discovery exists to name works we do not have, and three more are now named.

`renderings resting on a mechanical romanisation` 873 to 876, `works showing a romanisation` 150 to
151, `titles read by a machine, unmarked` 1474 to 1475, `author readings no source states` 398 to
399 and `credit fields an identifier does not cover` 21 to 23 are the same arrivals seen from the
naming side: a work lands unnamed and unread, and every naming pass exists to reduce that.

`incomplete attested rows` 31 to 33 is the マガポケ route asymmetry recorded above, unchanged in
kind. All of the rise is access, none of it a row losing its name, and the field audit counts the
two apart.

One invariant went with them and was fixed rather than accepted. 安藤いも arrived divided
アンドウ イモ, which its own surface accounts for, since it changes script between the kanji and the
kana exactly as あの冨田 does. `analyser_division.py --apply` writes that mark, and it wrote nothing:
its CLI asked for a corrected reading before saving, so a run reporting 136 accounted for and 0
corrected discarded every mark it had just made. It compares the document now, which is what
`retire_store` beside it already did, and is why the autopilot never hit this.

## Four budgets rose on inducting two カドコミ works. Accepted 2026-09-27

リユナイテッド・ルナ and 真夜中に愛してよ came in on run 36343509237, both tagged 百合 by KADOKAWA
on its own カドコミ pages, so DEFINITIONS §2 admits them publisher-side and not only on the
antenna's listing. They were the two series rows carrying no work identifier, `w03299` and `w03300`,
and the four rises are what two unnamed works cost.

`works showing a romanisation` 24 to 25 is リユナイテッド・ルナ, whose kana spell Reunited Luna.
That number counts what a reader meets and cannot reach zero, because a romanisation is the
finished answer for a name the kana are already spelling in English. Its queue half,
`titles showing a romanisation nobody has ruled on`, went to 2 and back to 0 in the same pass: both
titles are ruled, one translated and one with the translation refused for repeating the rendering.

`titles read by a machine, unmarked` 1146 to 1147 is 真夜中に愛してよ, whose reading the analyser
supplies and whose vocabulary is ordinary throughout, which the 2026-08-10 ruling says needs no
mark. The English is ours and the reading is the machine's, which is the ordinary shape.

`author names romanised as one word` 1210 to 1211 and `author readings no source states` 442 to 443
are both 梢, the artist of リユナイテッド・ルナ. A single-kanji pen name IS one word, so the first
is right about it; the second is the honest state, an analyser's コズエ with a note saying no source
states it. 甘崎水菓 cost nothing, already carrying AMAZAKI Suika from MangaUpdates.

Nothing here is a defect and none of it was narrowed. The route down is a source for 梢's reading,
which is the queue these two budgets have always been.

## `incomplete attested rows` 45 to 49, and the ratchet banked a trough. Accepted 2026-09-29

Four rows, all on マガポケ and コミックDAYS, every one of them carrying a chapter name and an
author and failing only the third arm of the measure: no access state, on a platform whose other
attested rows have one. That arm is the moved-selector arm, so it was worth establishing rather
than waving through.

It is not a moved selector. マガポケ took five new attested rows this run and two of them carry an
access state, so the reader still fires. Across the six published stores from 2026-09-16 the gap
there has run 5, 3, 5, 3, 3 and now 6, and コミックDAYS 11, 11, 12, 12, 12 and now 13. Today sits at
the top of a range it has been inside all fortnight. `adapters/fieldaudit.py`, which the measure's
own docstring names as the real tripwire because it counts silent rows against a declared ceiling,
passes: 1,259 attested, 51 missing access, no platform over its ceiling.

What made this fail is the ratchet meeting an oscillation. The population is a rolling window, the
number rises and falls with it, and `--gate` banks every fall, so the budget walks down to the
trough and the next ordinary peak is a NO GO. It was 48 on 2026-09-27, banked to 47 the same day
and 45 on 2026-09-28, both troughs, and 49 today is inside the same band those came from.

`renderings resting on a mechanical romanisation` in the site repository did the same thing the
same evening and stopped a deploy, on its fifth consecutive window rise. Two budgets, one shape.
What would settle it is a band or a rate for a windowed population instead of a floor, which is the
control the owner has had open since the churning budgets came up, and this is the second and third
number now waiting on it.

**The site half was ruled on 2026-09-30, after it blocked a second deploy.** It reports and no
longer gates: the owner's call, on the reasoning that the same data gap is gated here by
`author readings no source states`, which counts records and does not move with the window. An
overrun there now emits a run warning, because that file writes nothing and its exit code had been
the whole of the number's audience. That leaves `incomplete attested rows` as the one still on a
floor over a windowed population, and the band or rate is still what would settle it. Reporting
instead of gating is available to this one too and is a worse fit: it IS the moved-selector
tripwire's neighbour, and its arms about a missing name and a missing author are not windowed.

## `incomplete attested rows` 49 to 52. Accepted 2026-10-01

Three rows, each the newest release of its work and dated the day of the run: コミック アース・スター
第15話①, 少年ジャンプ+ [第25打]春雷卓球 and サンデーうぇぶり 第１５話. Each has a chapter name and
an author and fails only on the access state, and the earlier rows of all three works carry one.

THE MOVED-SELECTOR TEST, done directly this time instead of by platform ratio. Of the 1,259
attested rows present in both the 2026-10-01 and 2026-10-02 stores, none that had an access state
lost it. A selector that moves strips the state from rows the reader used to read, and that did
not happen on any platform. The fourth new row this run, on コミックDAYS, did get its state.

The same comparison found the reason the number only ever climbs between window exits: none of
those 1,259 gained a state either. The four rows that arrived without one on 2026-09-30 still lack
it two runs later, and the two サンデーうぇぶり rows from 2026-09-15 have lacked it for a fortnight
while newer chapters of the same works arrived with theirs. A release that is recorded without an
access state stays that way until it leaves the window. Deferred to docs/GAPS.md, since the remedy
is in the pipeline.

## Five budgets rose on inducting three works. Accepted 2026-10-02

Run 37034737564 brought three works the antenna lists under its 百合 tag and the corpus did not hold:
仕事のあとは同じ教室で on カドコミ, はるは巡る on コミック アース・スター and 午後4時。透明、ときどき声優
on キミコミ. The first is also KADOKAWA's own 百合 tag, so §2 admits it publisher-side. Minted
`w03301` to `w03303` by hand, and `updates naming a work we do not hold` and `announced works the
corpus does not hold` went back to where they were.

`titles read by a machine, unmarked` 1147 to 1150 is the three titles, whose readings the analyser
supplies over ordinary vocabulary. `works showing a romanisation` 25 to 26 is はるは巡る, ruled
`translation_refused` because はる in kana is 春 or a given name and nothing captured says which.
The other two are translated.

`author names romanised as one word` 1211 to 1212, `author readings no source states` 443 to 444
and `credit fields an identifier does not cover` 84 to 85 are 藤鶉, the artist of はるは巡る, read
フジウズラ by the analyser alone and credited `漫画：藤鶉`. 藤松盟 cost nothing, already holding
Mei Fujimatsu from Wikidata.

`rows with a moving address` went 8 to 9 and back within the pass, which is worth saying because the
rise was this pass's own: 午後4時 arrived on a chapter address, `/episodes/9f79b9c018e62/`, and the
first mint anchored only that. Its episode page links one series, `/series/699382e254c67`, which
answers 200 and titles itself as the work, and that is anchored now with the evidence in
`data/queue/address-work-level-comici.yaml`, so its fourth chapter will find it.

## Five naming budgets rose as bylines arrived where there were none. Accepted 2026-10-03

No new works and no new credit identifiers: the store held 2,249 credits before and after. What
arrived is bylines. The 2026-10-02 fix that reads a comici work's byline off its series page when
the page captured is a chapter was written for 午後4時。透明、ときどき声優, and it reached further
than that work: 贋作の第十番 on チャンピオンクロス, とくにある日々, のんちゃんとアカリ,
ストリーミング・ウォー and ブランクスペース on HERO'S Web, and 最恐呪物令嬢 on ヤングアニマル all
showed readers no credits before it and show their bylines now. Eight author names entered
`data/names/authors.yaml` with them: 漆赤, 岬鷺宮, いちかわはる, 梶本レイカ, なか憲人, 日日ねるこ,
シガマ and 熊倉献.

`author names romanised as one word` 1212 to 1217, `kana names with no stated division` 271 to 272,
`author readings no source states` 444 to 450 and `credit fields an identifier does not cover` 85
to 93 are those names as they arrive: read by the analyser, divided by nobody, and with no credit
identifier minted for them yet. Every one of these is coverage a reader did not have on 2026-10-01.

`credits sharing a reading nobody has ruled on` 22 to 23 is the one that is a question.
なか憲人, credited on とくにある日々 (HERO'S Web), reads ナカケント, and so does 中憲人, credited on
雑な生活 (KADOKAWA, on カドコミ). Writing 中 as なか is a common way for one pen name to be spelled
two ways, and that resemblance is all there is: different works, different houses, and no page in
hand naming both. A `merge` would assert one person and a `keep` two, and neither is established,
so the pair is left unruled in `data/identity/credit-rulings.yaml` and this number says so. What
would settle it is the artist's own page or a publisher's listing that names both works.

## Four budgets rose by one name. Accepted 2026-10-04

JKのストレス発散方法, a KADOKAWA special one-shot on カドコミ dated 2026-10-04, arrived on the
antenna's 百合 tag with KADOKAWA's own 百合 tag on its page, so §2 admits it publisher-side. It was
the one series row of 1,457 with no identifier; `w03304` is minted by hand and the title is
translated, How a High School Girl Blows Off Steam.

`author names romanised as one word`, `author readings no source states`, `credit fields an
identifier does not cover` and `uncertain readings` each rose by one, and all four are its artist,
野際凰生. The analyser reads ノギワコウナマ, which takes 生 as なま and looks wrong for a given name;
that doubt is what `uncertain readings` exists to carry, and a reading of ours would be a second
guess with a cleaner look. The route down is a source that states it.

## `incomplete attested rows` 49 to 50, and a correction to the entry of 2026-10-01. Accepted 2026-10-05

The moved-selector test again, rows present in both the 2026-10-05 and 2026-10-06 stores: two lost an
access state and three gained one, the first movement either way since this was first measured.
All five are マガポケ. The two that lost one are chapters from 2026-08-19 and 2026-08-26 that read
`free` the day before; the three that gained one are the newest chapters of 2026-09-30, which had
been empty for five days and now read `purchase`.

That is not a moved selector, which strips the state from rows across a platform, and it is
`adapters/magapoke.py`'s documented limit: マガポケ shows access only for a ten-episode window on
the rendered page, so a chapter has a state while it is inside the window and none outside it. The
net rise is that window plus ordinary arrivals, two on webアクション and one ニコニコ row replacing
another.

THE ENTRY OF 2026-10-01 SAID A RECORDED-EMPTY ROW "STAYS THAT WAY UNTIL IT LEAVES THE WINDOW", and
that was wrong. It rested on two consecutive stores in which nothing moved, and the rows it cited
are among the three that gained a state today. Every run re-reads every row. The GAPS entry it
pointed to is corrected in place, retitled, with the remedy it proposed withdrawn.

## `credit pages listing a work that does not name them` 9 to 12, a wrong credit fixed at capture. Accepted 2026-10-06

All three new pairings are one work. 超かぐや姫！'s page showed テルヤ / 山下清悟 / フジヤマルリ from
2026-10-06, the byline of its spin-off 超かぐやメシ！, so its credit page's three credits, 米田タロウ,
スタジオクロマト and スタジオコロリド, no longer appeared in its field. Neither work's own capture
changed. Web漫画アンテナ lists 超かぐや姫! at the spin-off's ビビビコミック address as well as its
own, the capture wrote that page's chapters and byline as an entry titled 超かぐや姫!, and the build
fills a カドコミ row's author from a map keyed by folded title where the first source met wins. It
was the only byline in the corpus that changed overnight. This is the fault docs/GAPS.md recorded
on 2026-09-27, reaching readers.

Fixed in `adapters/webpages/releases.py` on the owner's ruling of 2026-10-06: a candidate is refused
at an address held as another work when another of its own addresses is held as the work it names,
and the page does not title itself as the candidate. Over the 1,612 aggregator candidates it refuses
that one address and nothing else. Simulated on the build, 超かぐや姫！ reads its own byline again
and the address carries one offer, which also empties the quarantine. The number is accepted because
the committed capture still holds the entry until the next run recaptures, and it banks back down
then.

`incomplete attested rows` 50 to 51 is one row, today's コミックDAYS chapter of w00054 on its release
day; no attested row lost or gained an access state between the two stores.

## Three budgets rose with one induction and a quiet Wednesday. Accepted 2026-10-07

八尺様とコロポックル-215cmと135cmの女子高生- arrived on Gコミ, on the antenna's 百合 tag at its
`/series/` address, running since 2026-06-28 with four chapters. Gコミ applies no 百合 tag, so it is
admitted on the comparator. It was the one row of 1,458 with no identifier; `w03305` is minted by
hand and the title translated, Hasshaku-sama and a Koropokkur -High School Girls of 215 cm and
135 cm-. Its byline is `Hiramedousa, いとまん`: いとまん holds c00758 and Hiramedousa holds no
identifier, which is `credit fields an identifier does not cover` 91 to 92.

`incomplete attested rows` 51 to 59 is eight rows, all dated 2026-10-08 and all without an access
state on the day they appeared: chapters 1 to 5 of w03170 landing on コミックDAYS together, which is
an import, its 第6話 on マガポケ, and two マガポケ chapters of w00198. No attested row in both the
2026-10-07 and 2026-10-08 stores lost or gained a state, so no reader stopped working.

`predicted updates already behind the run` 1 to 2 is ドリーム☆ジャンボ☆ガール, stated as 毎週水曜 on
マガポケ and predicted for 2026-10-07. The measure asks for the page to be opened, and three routes
to it were read on 2026-10-08, the rendered page, the series feed and the sitemap, and all three
hold 第59話 of 2026-09-30 as the newest. The series skipped a week, which is the true state the
updates tab is right to show as overdue. 怨霊日和 is the other, behind since March.

## Two budgets rose by one. Accepted 2026-10-08

`announced works the corpus does not hold` 0 to 1 is ぎるてぃらいぶらり, which 百合ナビ announced on
2026-10-08 as a new serialisation on マガポケ, title 03349, after a one-shot that drew a response.
Web漫画アンテナ has listed it under its 百合 tag since 2026-10-07, so it is admissible on either
comparator, but none of the three マガポケ routes has captured it in two runs: it is absent from the
sitemap, the series feeds and the rendered pages, and `data/coverage/webcomics-gap.yaml` carries it
as not yet reachable. A work with no captured chapters has no row to give an identifier to, so
nothing is minted, and this number is the honest state of a work announced the day it started. If
it is still uncaptured in a few runs, the rendered マガポケ step is the place to look: it reported
four works with no dated chapters this run without naming them, and a brand-new series is the
likeliest of those.

`incomplete attested rows` 59 to 60 is one サンデーうぇぶり chapter of w00095 on its release day, and
ニコニコ漫画's untitled row for w01352 moving from 2026-10-04 to 2026-10-08. No attested row lost or
gained an access state between the two stores.

## `incomplete attested rows` 60 to 62. Accepted 2026-10-09

Two rows on their release day: COMIC OGYAAA!!'s 第8話 of w00192 and Seasons' 第18話 後編 of
w00106, both dated 2026-10-09. No attested row lost or gained an access state between the stores of
2026-10-09 and 2026-10-10. `works showing a romanisation` fell to 24 the same day, which is
まるせっせんす shipping the publisher's MARCESCENCE instead of Marusessensu.

## Four budgets rose with six inductions and two works a run behind. Accepted 2026-10-09

Six works the comparators list were captured for the first time in run 37962136793, once the render
targets were derived each run and 百合ナビ's links reached the capture steps, and were minted by
hand as `w03306` to `w03311`: 舞ちゃんのお姉さん飼育ごはん。, 彗星、ロック・ユー, スライム倒して300年、
知らないうちにレベルMAXになってました, ぎるてぃらいぶらり, 御贖事処 煮るばあな and 姫騎士と姫巫女. All six
are named in `data/names/curated.yaml`, スライム under Yen Press's licensed title with our own
translation beside it, and 御贖事処 with a reading: the analyser put ご over all four kanji, which was
the one `implausible ruby spans`, now back at 0. `announced works the corpus does not hold` banks 1
to 0 on ぎるてぃらいぶらり.

`author names romanised as one word` 1218 to 1221 and `author readings no source states` 451 to 454
are the same three people, 秋津貴央 (舞ちゃん), 閉伊川広輔 (ぎるてぃらいぶらり) and 城生 (御贖事処),
whose bylines arrived with their works and were read by the analyser. No page captured states their
readings. `credit fields an identifier does not cover` 92 to 96 is those three and ひな姫, the byline
of w03199 on ニコニコ漫画, which holds no credit identifier and was first counted in the same run; the
first run of the day measured 92 on the same work, and why it moved was not established.

`updates naming a work we do not hold` 2 to 6 is two works with two feed rows each, アイドルビーバック！
and なーんもうまくいかん！, on ニコニコ漫画's きららベース channel and listed by 百合ナビ. Both are ruled
in in `data/queue/unheld-works.yaml`. Their update dates were captured in the second run of the day,
and Stage A runs its adapters side by side, so `nicovideo/works.py` read the copy of
`nicovideo.yaml` the run had checked out, which did not yet name them. Their episode lists are read
on the next run, the rows form, and this banks back to 2 when they are minted.

## Five budgets rose with the run after the inductions. Accepted 2026-10-09

Run 37969858010 formed rows for アイドルビーバック！ and なーんもうまくいかん！, minted by hand as
`w03312` and `w03313` and named, and every one of the 1,466 rows carries an identifier.
`updates naming a work we do not hold` banks 6 to 2, the standing 不器用ビンボーダンス　３ case.

The same run found a fault in `adapters/candidates.py`, fixed in this commit. It dropped a 百合ナビ
work from the capture list once any capture held it, and the capture holding it was the one the
list had asked for, so the work left the list the run after it arrived. ニコニコ漫画's update
capture stopped naming the two works above, and 舞ちゃんのお姉さん飼育ごはん。 and 彗星、ロック・ユー
were held only by carry-over, which writes a work back without reading it. A work held at its own
address now stays on the list; one held at another address is still left to the route that holds it.

`author names romanised as one word` 1221 to 1224 and `author readings no source states` 454 to 456
are the creators of スライム倒して300年、知らないうちにレベルMAXになってました, 森田季節, シバユウスケ and
紅緒, and ミナミト of なーんもうまくいかん！, all read by the analyser. Yen Press's catalogue page names
the first three as Kisetsu Morita, Yusuke Shiba and Benio, which states where each name divides and
is the route to clearing them. `kana names with no stated division` 272 to 273 is ミナミト, a pen name
in one word that no captured page divides.

`credit fields an identifier does not cover` 96 to 102 is mostly ガンガンONLINE's credit line for the
same work, `原作／森田季節(GAノベル／SBクリエイティブ刊)　漫画／シバユウスケ　キャラクター原案／紅緒`, which
the release rows carry raw. The shipped byline is 森田季節 / シバユウスケ / 紅緒 and is right; the
residue is the three names without identifiers plus fragments of the imprint note and a role label,
the same kind as 原作 and 柾みどり監修 already in the count.

`predicted updates already behind the run` 2 to 3 is 怪獣ロマンティクス on マガポケ. Its page states
two rhythms, 毎月第2木曜 and 毎月9日前後, and the prediction took the first, 2026-10-08. The newest
chapter captured is from 2026-09-09, and the page opened on 2026-10-09 shows nothing newer, so the
series is a day behind its own statement at the store's stamp of 2026-10-10.

CORRECTED 2026-10-11: it was not behind. 第4話(1) and (2) published on 2026-10-08 and were
captured; the title page renders only its first episode, and the corpus discounted the date as an
import. See the entry of 2026-10-11.

## One budget rose for one run, and a held work lost its identifier. Accepted 2026-10-09

Run 37973227207 was the first with the candidates fix, and the list now keeps all six works only
百合ナビ names. Two consequences followed, one expected and one not.

`updates naming a work we do not hold` 2 to 6 is アイドルビーバック！ and なーんもうまくいかん！ again. The
run before had already dropped them from `nicovideo.yaml`, and the episode-list step reads the copy
the run checks out, so their rows were missing for this run. This run's `nicovideo.yaml` names both,
their rows form on the next run, and this banks back to 2.

The unexpected one: 阿佐ヶ谷サキュバス同人物語, `w00092`, came back on the list because it is held only
at its own address, and the capture wrote 百合ナビ's link for it with a trailing slash. The registry
holds the address without one, so the row stood unkeyed and the published store dropped a work it
had held since August. `facts/identity.index` now answers each web anchor in both forms, never over
a form somebody registered for another work, and every one of the 1,464 rows carries an identifier
again.

## Two budgets rose, and the 2026-10-09 reading of 怪獣ロマンティクス was wrong. Accepted 2026-10-11

`predicted updates already behind the run` 3 to 4 is アイ・ヘイ・チュー on マガポケ, stated as 毎月第2
土曜 and predicted for 2026-10-10. Two of the four are not behind at all. アイ・ヘイ・チュー published
【第6話】今に木阿弥 on 2026-10-08 and 怪獣ロマンティクス published 【第4話(1)】 and 【第4話(2)】 the same
day, its own 毎月第2木曜; the corpus captured all three with their dates. They are discounted as
an import: `importdates.platform_wide` reads a date as a catalogue import when at least four works
sit on it and half of them contribute two chapters or more, and 2026-10-08 on `magapoke-feeds.yaml`
had exactly four works, two of them with two chapters, ぎるてぃらいぶらり's launch and 怪獣ロマンティクス's
two-part instalment. So both works show their September chapter as the newest, and the prediction
runs from it. The entry of 2026-10-09 above said 怪獣ロマンティクス showed nothing newer; that was
read off the title page, which renders only its first episode, and it was wrong.

The threshold is left as it is for now. The rule's own measurements put a real import at eight works
or more and an ordinary day at six works and 17%, and four works at exactly half is the boundary.
Six dates across the sources sit there, and only 2026-10-08 has been checked against the platform.
Recorded in docs/GAPS.md for the owner's decision.

`incomplete attested rows` 61 to 62 is today's webアクション chapter of w00105, 第12話(1), dated
2026-10-11, its release day.

## `one work under two names in a list` 3 to 5. Accepted 2026-10-11

Both new pairs are decided, and decided the other way from what the check asks about: they are two
works each, related in `data/identity/works.yaml` and not merged. 怨霊日和 is w00336, the
【読み切り版】 short serial at マガポケ title/03125, and w03314, the 週刊少年マガジン serialisation at
title/03338. 今夜、エーテルで待ちあわせ is w00391, Seasons' 読切, and w03271, the serial by the same
author. The project owner ruled on 2026-10-11 that the two versions of such a work are not
identical, so a merge would claim more than the evidence does. The check never reads the registry,
by design, and so cannot see the ruling; the two pairs stay in its count.

## Two budgets rose as two merged one-shots became works again. Accepted 2026-10-11

On the owner's ruling that a short version and its serialisation are not identical, the two merges
that rested on "a 読み切り版 is an edition" are undone: 超深宇宙より愛をこめて【読み切り版】 (w00486)
and 白妙様、秘密ですよ／読切版 (w00650) are works again, each related to its serialisation and
marked as coming first.

`one work under two names in a list` 5 to 6 is one more of those decided pairs, which the check
counts because it never reads the registry. `ruby asserting a reading per character` 202 to 203 is
w00486's title, which carries the same per-character spans as its serialisation's, 超 and 深 read
apart; it is a second row showing a reading the corpus already showed once.

## `incomplete attested rows` 62 to 63. Accepted 2026-10-12

One row, おやすみシェヘラザード's (w01352) update on ニコニコ漫画 dated 2026-10-12. ニコニコ漫画 states
that a work updated and not which chapter, and this time named no newest episode either, so the row
has no instalment to give. It is the work-level shape the platform publishes, on its day.

The same run published with the store refusing four rows, which the gate could not see: two
anchors of 超深宇宙より愛をこめて【読み切り版】 and one of 白妙様、秘密ですよ／読切版 were still listed on
the serialisations they had been merged into, and an offer for 今夜、エーテルで待ちあわせ's 読切 came
twice. All are fixed in this commit, and `the store refused no row` now fails the gate on the next.

## Six budgets rose with two arrivals and a platform nothing read. Accepted 2026-10-13

忍者アシスタントとアナログ漫画家, a 特別読切 by 音橋りた on MAGCOMI from 2026-10-13 and listed under
the antenna's 百合 tag, is minted by hand as w03315 and named. セーラー服と関西弁 by ライムマン on
ニコニコ漫画's きららベース channel, listed by 百合ナビ, is ruled in and forms its row on the next run.

`author names romanised as one word` 1224 to 1226, `author readings no source states` 456 to 457,
`kana names with no stated division` 273 to 274 and `credit fields an identifier does not cover`
102 to 104 are those two people, 音橋りた and ライムマン, read by the analyser or by their own kana,
with no page stating a reading or a division and no credit identifier yet.

`updates naming a work we do not hold` 2 to 4 is セーラー服と関西弁's two feed rows, and banks back
when its row forms.

`announced works the corpus does not hold` 0 to 1 is 葵とおねーちゃん, a 百合 one-shot 百合ナビ
announced on comicブースト on 2026-10-13, free there since 2026-10-02. The comicブースト adapter was
written on 2026-08-04, run once and never put in a stage, so nothing read the platform after that
day and every comicブースト work was frozen at it. It runs in Stage A from this commit, reading the
hand-kept targets beside every candidate on comic-boost.com, which adds four works the antenna
lists: Cry for the Moon, ふたりべや, 猫とシュガーポット and 葵とおねーちゃん.

`data reaching the site around the store` read 8 in CI and 0 here. `served.paths` sampled the
first thirty rows of each list, so a field that first appears later was never counted, and which
rows came first differed between the two stores: the eight were the `related` list added on
2026-10-11. It now walks every row, which found twelve more served fields the declaration had never
seen; each is read by `emit` from a table, so each is declared with it and the count is 0.

## Four budgets rose with two inductions and a feed day. Accepted 2026-10-14

ノスフェルワイス, a one-shot by しくへく on カドコミ on the antenna's 百合 tag, and 死神さんと昇天ごはん,
a serial by 菅野マナミ under カドコミ's own 百合 tag that 百合ナビ announced the same day, are minted
by hand as w03319 and w03320 and named. `author names romanised as one word` 1226 to 1227, `kana
names with no stated division` 274 to 275 and `credit fields an identifier does not cover` 104 to
105 are しくへく, a kana pen name no page divides and no credit identifier covers yet.

`incomplete attested rows` 63 to 65 is the day's release-day rows without an access state yet:
ぎるてぃらいぶらり 【第3話】, 怨霊日和's 【第7話】, w00054's 第３４２話 on コミックDAYS and a work-level
row on ニコニコ漫画. It read 66 in CI, the 66th being スライム倒して300年's 第1話-1 on ガンガンONLINE,
which was not a chapter: the rendered route went on rendering ガンガンONLINE beside the adapter
written to replace it, and read the page's "start from chapter 1" link into the
作品インフォメーション block, dated each day it was read. The rendered route now skips a platform
marked `own_adapter`, `rendered-ganganonline.yaml` is removed, and three offers lose the false
chapter.

## Five budgets rose with a new serial a run ahead of its row. Accepted 2026-10-15

百合の間に挟まる梅田ダンジョン by 矢嶋こずみ is a new serial in 一迅プラス's own 百合 genre, announced by
百合ナビ on 2026-10-15. Its first chapter is in the platform feed and its series feed is not yet read,
so `announced works the corpus does not hold` 0 to 1 and `updates naming a work we do not hold` 2 to
4 are this one work; it is ruled in and minted when its row forms. `author names romanised as one
word` 1227 to 1228, `author readings no source states` 457 to 458 and `credit fields an identifier
does not cover` 105 to 106 are the new credits the same run brought, 渡辺 零, 矢嶋こずみ and 駿馬 京,
read by the analyser with no page stating a reading.

`incomplete attested rows` 65 to 67, accepted 2026-10-15: two more release-day rows of 2026-10-15
without an access state yet, コミック アース・スター's 第15話② of w00043 and a 一迅プラス 読み切り that
names no held work yet.

## Wiring the frozen producers moved five budgets. Settled 2026-10-15

Running eleven producers that had last run by hand in August brought in what they had been missing,
and each count that rose is that arrival, measured before the next scheduled run settles it.

| budget | was | now | why |
|---|---:|---:|---|
| targets a capture wrote no row for | 6 | 10 | カドコミ's own catalogue, refreshed for the first time since 2026-08-01, names fifteen more works; four of them (きらめきのDolphin Line, まりあ†ほりっく その後の12か月のおはなし, 白粉花の告白, and 盗賊少女に転生したけど、…) are captured by Stage A of the next run, which now runs after the catalogue does |
| credit fields an identifier does not cover | 106 | 110 | credits the byline and backfill passes read for the first time: 二月公 and さばみぞれ for 声優ラジオのウラオモテ, and 矢嶋こずみ for the newly minted w03321. Minting credit identifiers without a person is launch plan section 4 |
| predicted updates already behind the run | 1 | 2 | 御贖事処 煮るばあな (w03310) states a rhythm whose next date, 2026-10-10, has passed. A fact about the series, measured on the day the store was stamped |

Two fell. `incomplete attested rows` went from 66 to 42 when the field backfill first ran against
the store's own list of them. `one page cited for two claims` went from 11 to 1: a claim naming its
own kind of source no longer borrows its entry's page (`names/store.py`, `_foreign`), so ten
readings worked out here stopped citing the licensor whose English title the entry records, and the
two National Diet Library readings, 犬井あゆ and 野宮りおん, now cite the NDL records that state them.

The entry above for 2026-10-15 calls 百合の間に挟まる梅田ダンジョン a new serial. It is a 読み切り, as
百合ナビ's own headline and the platform's one-entry series feed both say.

## A run that lost thirty works, and six rises from what came back. Accepted 2026-10-16

Run 38779148001 published a store holding 3,090 works against 3,120. `webpages/releases.py` had
begun recording each row at the address its page calls canonical, which on ビッコミ is
`/series/X/new` and on HERO'S Web another host, so every row moved address and `carry_over` kept the
old one beside it: thirty works read as sixty, and the same-site split published neither. The row
keeps the address it was asked for now, the six captures were restored and read again, and the
next run's store holds every one.

The same run read the credits and titles of everything the newly scheduled passes brought in, and
five were minted by hand from `awaiting-identifier.json` and one joined to its book, so these rose
with arrivals:

| budget | was | now |
|---|---:|---:|
| author names romanised as one word | 1228 | 1242 |
| author readings no source states | 458 | 471 |
| titles read by a machine, unmarked | 1149 | 1157 |
| credit fields an identifier does not cover | 110 | 116 |
| kana names with no stated division | 275 | 279 |
| uncertain readings | 59 | 60 |

## The first weekly print intake brought 83 works. Accepted 2026-10-16

BOOK☆WALKER's 百合 shelf was read again for the first time since 2026-08-04 and held 136 rows it
had not listed then. Through `shelfingest.py`, the volume capture and `bwingest.py`, 83 became new
print works, minted by `adapters/naming/mint.py` on their shop records; six second listings of
works the shelf shows twice, and two editions (【単行本版】, 【総集編】) of works we hold, went to
`data/queue/bw-review.yaml` instead. Every count below rose with those 83 and describes them: their
credits, readings and dates have not been researched yet, and 82 of the titles wait for the naming
job. `bookwalker series unread` is the volume capture's own backlog, read down by the weekly cap.

| budget | was | now |
|---|---:|---:|
| an imprint field repeating its publisher | 360 | 370 |
| imprint strings that reach no line | 18 | 19 |
| author names romanised as one word | 1242 | 1266 |
| publisher readings nobody has settled | 22 | 23 |
| kana names with no stated division | 279 | 285 |
| author readings no source states | 471 | 499 |
| credit fields an identifier does not cover | 116 | 154 |
| credits sharing a reading nobody has ruled on | 23 | 24 |
| ruby asserting a reading per character | 203 | 208 |
| titles read by a machine, unmarked | 1157 | 1194 |
| uncertain readings | 60 | 63 |
| titles showing a romanisation nobody has ruled on | 0 | 82 |
| works showing a romanisation | 24 | 106 |
| bookwalker series unread | 0 | 39 |
| works whose first publication country is unattested | 2574 | 2657 |
| volume rows with no publication date | 2436 | 2572 |

## `credit fields an identifier does not cover` 153 to 154. Accepted 2026-10-16

The feed now prefers a platform's own row to a route's copy of the same chapter (`ROUTES` in
build.py), so メイド＆ロイドはお嬢様のお役に立ちたい！ is drawn from サンデーうぇぶり's capture rather than
the backfill's, and that row writes its credit field in a spelling no identifier holds yet.

## Twenty-nine works the remaining route reached, inducted. Accepted 2026-10-16

The remaining route, now fed from the candidate list, reached thirty works Web漫画アンテナ lists
under 百合 that nothing had captured before. Twenty-nine were minted by hand (w03410 to w03438)
with English names; the thirtieth, on comicグラスト, waits, because whether that platform gates
its readers by age could not be checked from here. One title the antenna cuts short with three
dots now carries its full name through an alias, and the comparators' titles are read through the
aliases too, which is what kept it in scope. `credit pages listing a work that does not name them`
(13) and `incomplete attested rows` (46) were already at these values in the published store of
2026-10-15 21:45; the rest rose with the twenty-nine and describe them.

| budget | was | now |
|---|---:|---:|
| credit fields an identifier does not cover | 154 | 166 |
| credit pages listing a work that does not name them | 9 | 13 |
| ruby asserting a reading per character | 208 | 219 |
| works holding more volumes than the shop states | 26 | 28 |
| updates naming a work we do not hold | 2 | 4 |
| incomplete attested rows | 42 | 46 |
| volume rows with no publication date | 2572 | 2580 |

`ruby asserting a reading per character` 219 to 220, accepted 2026-10-16: w03439,
最愛のお姉様が悪役令嬢だったので、神が定めた運命に抗います@COMIC, inducted the same night, carries a
compound the analyser reads one character at a time.
