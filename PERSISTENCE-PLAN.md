# Persistence plan: a work outlives its sources

Written 2026-12-02. The owner ruled on all three questions in §4 the same day, accepting each
recommendation: a missing work is carried forward at the corpus level, a source has withdrawn a
work after seven nights of the platform saying so or on the owner's ruling that it closed, and a
reader sees "No longer on <platform> (last seen <date>)". All six steps in §5 are built; §5a says
what each became and §5b how silence is counted once nobody can look.

## 1. The rule

REQUIREMENTS §4: "Absence of a record in a refresh is never an instruction to delete." A work
leaves the corpus only through a takedown record a person writes. The owner restated it on
2026-12-02: a site can refuse us for a long time (comici has refused every request since
2026-10-22), and a work must not be lost when its last source goes away.

This plan does not change that rule. It finds where the code falls short of it.

## 2. What protects a work today

**Captures carry what they could not read.** About ten adapters write back the rows a run failed
to reach, each under the date it was last `read:`. A refusal of any length is covered this way,
for as long as the work stays on that adapter's target list.

**The build refuses to shrink, on paper.** `build.py` stops when the work count falls below the
previous build's, unless a correction or scope ruling explains the fall. It does not work:

- It compares against `data/build/works.json`. The build writes that file only when a flag asks
  for it (`_emit_json()`), and `data/build` is not committed, so on an ordinary run, local or CI,
  the file is absent and the comparison never runs.
- It compares counts. New works arrive most days, so one lost in the same run as an arrival would
  leave the count unchanged.

## 3. Where a work can be lost

**a. The carry follows the target list.** `captures.carried_works(wanted=...)`, `remaining`'s
`carried` and `generic` keep a row only while its work is still a target. Targets come from the
comparators (webcomics.jp, Web漫画アンテナ and others). When a platform deletes a work, those
usually stop listing it too, so it leaves the targets and the capture lets it go in the same run.
That is the case where this database may be the last record. The reason the targets decide is
real: a work that left one route's list was often taken up by another capture, and carrying both
put two answers side by side. But that reason is about duplicates, and it is applied to every
departure.

**b. Nothing catches the loss.** With the build's guard not running (§2), a work that left every
capture would leave the published store silently.

**c. A published address can stop resolving.** きっと、彼女が好きだから shipped as w03443, was
minted again as w03529 under a chapter address, and w03443 was not marked merged, so its page led
nowhere from 2026-11-05 until the owner's merge on 2026-12-02. Comparing the ids the site served
on 2026-11-01 with today's found this as the only id that left with no merge or ruling. Nothing
checks for it.

**d. A rule from the 宙-CHUU- fix drops instead of flagging.** `remaining/releases.py` no longer
carries a page-route row without `named: true`. No such row exists today, but §4 asks that an
ambiguous disappearance go to a person, not be decided by the code.

**e. A carried row reads as current.** Carried chapters look like any other. During a long
refusal the work's state is computed as if we were still watching, so the gap since the last
chapter becomes `slow` or `hiatus`. That is a statement about the manga made from our own failure
to look. REQUIREMENTS §6: "we could not look is never it is gone". §4 also defines the state that
is missing: `withdrawn-at-source`, shown with the date the source last confirmed it.

## 4. Decisions for the owner

**When a work present in the last published store is absent from the new one, what happens?**

Recommended: **carry it forward at the corpus level (B)**. The build reads the previous store,
takes the missing work's record as it stood, marks it as no longer carried by any source with the
date it was last confirmed, and publishes. An issue is opened so a person can tell a real
withdrawal from a pipeline fault, and at check-in the gate refuses a loss, because a person is
present. This keeps §4 and §7 together, and it is the corpus-level form of what each adapter
already does with its own rows. It needs the store to say a record is carried forward, which is a
schema change and so a change in both repositories (the site refuses a store digest it does not
list).

The alternatives:

- **A. Refuse to publish.** Nothing is lost, and nothing updates either until someone writes a
  correction or a takedown. §7 says the site must keep updating unattended, so one lost work
  would hold back every release that day.
- **C. Publish and report.** The loss happens and is visible. It contradicts §4.

**When does a source count as having withdrawn a work, as opposed to refusing us?** The plan
assumes: only where the platform says so in its own words (掲載期間が終了, お探しのページは見つかりません
and the like) on a run of nights, or where the owner rules the platform closed, as with 裏サンデー.
The number of nights is the owner's call; seven is suggested.

**What does a reader see?** Suggested: a withdrawn source is a fact about where the work can be
read, so the work page says "No longer on 裏サンデー (last seen 2026-12-02)". A refusal is a fact
about us and goes on `status.html` only. The wording is the owner's.

## 5. Steps

Each step is its own commit, and each says in its message which rule it follows.

**1. Check work ids, not counts.** An invariant: every work id in the last published store is in
the new one, or is `merged_into` a work that is, or is covered by a scope ruling, a correction or
a takedown. Every id the site has ever shipped must also resolve to a live record through
`merged_into`, which would have caught w03443. The baseline is the latest `corpus.sqlite` release,
which CI can download as `names.yml` and `digest.yml` already do. A run that cannot read the
baseline fails the check rather than passing it. This replaces the count guard in `build.py`.
At check-in it blocks. In the update run, the alert it raises depends on decision A, B or C.

**2. Flag instead of drop (3d).** An unmarked page-route row is carried and listed for review,
not dropped.

**3. A target list decides what is read, not what is kept (3a).** `carried_works` and its
siblings let a row go only when another capture holds the same work id, read through the identity
registry rather than by title. Leaving a comparator's list stops reads and nothing else.

**4. One record of source state for every reader.** The render route already counts failures per
address in `data/state/checks.yaml` through `checkstate`. `remaining`, `generic` and the other
carrying adapters record there too, as `reachable`, `refused since <date>`, or
`withdrawn-at-source` under the rule decided in §4.

**5. The build and the store carry it (3e).** Each source row gains `last_confirmed` and its
state. The state calculation does not advance a work toward `slow` or `hiatus` on silence from a
source that is refusing us. It says "not checked since" in the status basis instead. The site
shows a withdrawn source on the work page and a refusal on `status.html`. This is the schema
change, made in both repositories.

**6. Corpus-level carry (decision B).** The build carries a missing work forward from the
previous store, marked as in step 5, and opens one issue per work so carried.

Order: 1 and 2 first, since the first shows what is being lost and the second is small. Then 3,
which closes the main loss path. Steps 4 to 6 belong together and wait on §4.

## 5a. Where each step stands

- **1. Ids, not counts.** Done (`4e06c17f3`). The gate fetches the last published store and a loss
  holds the nightly publish.
- **2. Flag instead of drop.** Done (`08c694896`).
- **3. A target list decides what is read, not what is kept.** Done (`06a1f21d7`, rebased as
  `35f719554`). A capture keeps a row that left its target list unless another capture records the
  same work's chapters, read through the identity registry. Leaving a list stops reads; it does not
  start them again elsewhere.
- **4. One record of source state.** Done (`c6e5d2bd2`). `checkstate` records the day each run
  of answers began and on how many nights it was seen, and reads a source as `reachable`,
  `refused` from the first night, or `withdrawn` after seven nights observed of the platform's own
  word or on the owner's `closed:` ruling in `data/platforms.yaml`. The first route to look at an
  address on a night speaks for it, unless all it found was a fault. The render, generic and
  claim-trace routes write to it. The remaining route does not: its fetch answers a 403, a 404 and
  a timeout alike. Nor do the adapters that carry through `captures.carried_works`, by decision:
  they read the works a platform lists and cannot tell a refusal from a withdrawal, so all they
  could add is "reached". A platform refusing us as a whole is in `platform-access.yaml`, an
  adapter that keeps failing is in the source-health ledger, and each row they carry keeps `read`,
  which the build takes as the day the platform last confirmed it.
- **5. The build, store and site carry it.** An offer's `retrieved` is the day the platform last
  confirmed the work, not the day its file was written. Offers gain `standing` and
  `standing_since`, and a withdrawn offer is never a work's headline while another carries it. An
  empty browser render and a linked page's 404 are faults, never a refusal or a withdrawal, and a
  fault neither starts nor breaks a run of nights. The site (`021d62c14`) draws a withdrawn source
  as "No longer on <platform> (last seen <date>)", unlinked, leaves it out of predicted chapters,
  and lists the platforms refusing us on the status page.
  **Silence counted to the last look** follows the design in §5b: a work no platform has shown
  us for two weeks is held as it stood at the newest look, its sentence written once, at the work.
  A source's standing is read through its run of answers, so one night of faults blanks nothing.
- **6. Corpus-level carry.** Done (`65a255a9f`). The update run opens one `carried-forward` issue
  per work so carried, and closes it when a source answers for the work again or a ruling covers
  it (`persistence.py --issues sync`).

## 5b. Silence counted to the last look: the design

The first version capped each source's count at its own last look and reworded each row's
sentence, then corrected the work's sentence from its rows. Every review round found another
sentence that came out wrong, because two passes were each editing prose the other had written.
This design touches the prose once, at the work, and only where every source is out of sight.

**Where it applies.** Only to a work whose every source was last read more than two weeks ago
(`STALE_LOOK_DAYS`), counted from the newest look across them. A work any platform answered within
two weeks is computed exactly as before, row by row and to today. So a refused source beside a
live one changes nothing; a work we can no longer see at all is held where it stood.

**What is held.** The work's state is worked out as of that newest look, by the same rules as a
row: two or more skipped-slot notices after the best row's latest chapter, the newest within
`HIATUS_FRESH_DAYS` of the look, is `hiatus`; otherwise the age of the newest chapter on any platform
at the look decides `active`, `slow` or `dormant`. Only a work in one of those four states is
touched: an ending, a one-shot, print and `unknown` are statements no look changes. Another
platform's later date never ends a hiatus, since no date tells a late copy from a new chapter.

**What a reader is told.** Where the held state is the state the work already had, its sentence is
kept as it is, a reviewer's verdict or a platform's running claim included, and "; not checked
since <look>" is added to it, in Japanese too where there is a Japanese sentence. Where the held
state differs, the sentence is the held state's own and names the look itself: "the newest chapter
we hold is from <date>, and no platform has been read since <look>" (最新話は<date>で、<look>以降は
どのプラットフォームも未確認), or for a hiatus the skipped-slot sentence with the clause. No count of
days is written in either, so nothing has to be corrected after.

**Reading a standing through faults.** A source's standing is read from its run of answers, not its
last answer, so one night of faults does not blank a withdrawal or a refusal on the site.

## 6. Not in this plan

- The render route accepting structured chapters without asking whether the page names the work,
  and `names_work` matching a title anywhere on a page. Both are about reading the right page, not
  about keeping what was read. They are in the backlog.
- Archive URLs captured at first sight (REQUIREMENTS §5). Not checked here, and worth an audit of
  its own.
