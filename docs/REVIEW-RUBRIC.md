# Review rubric

Every code change to this repository or to `yurarium.github.io` is reviewed against this rubric
by an independent reviewer before it is committed. STANDING-INSTRUCTIONS §8a says how, and
`review.py` records that it happened. This file is the reviewer's checklist.

**It is maintained.** A fault that a review, the gate, a test or a reader finds, and that no item
below would have caught, adds an item here in the same commit as the fix, in the shape the items below
share. An item that has stopped catching anything
real is reworded or removed with the reason in the commit message. The rubric is the record of
what this project has learned to look for, and a review is only as good as the rubric it reads.

Each item asks a question. Under it are the fault that put it here and how to check it. The reviewer
answers every item that the change could touch, and says so for the ones it could not.

Code means `.py`, `.js`, `.sh`, `.sql`, `.html` and `.css` files, anything under `.github/` or
`.githooks/`, and the few YAML and text files that decide what runs (R29), outside `data/` and
the site's generated pages.

## Failures and silence

**R1. A failure is not an answer.** Does a failure of any kind (an error, a refusal, a timeout, an exception) become an empty
string, an empty list, `None` or `0` that is then recorded as what the source said? A page that did
not answer says nothing; it must not become "the platform lists nothing".
*Shipped:* `claims/trace.py` turned a refused comici range page into `""` and recorded the rest as
the whole history; `editions/capture.py` filed a 403 as "the platform lists no volume"; a failed
GigaViewer ticket probe published free chapters as paid.
*Check:* every `or ""`, `or []`, `except ...: return []`, `except ...: continue` and
`.get(...) or default` on a fetched value. Follow the empty value to where it is written down.

**R2. A partial run does not overwrite the whole.** Does a writer rebuild its file from only what
this run reached, asked about or was filtered to (`--limit`, `--host`, a narrower `--since`, a
failed subset)? A pass keeps what it did not look at, and a kept row says when it was read.
*Shipped:* a DNS blip cut `nicovideo.yaml` from 501 works to 21; `confirm.py --host X` deleted every
other host's verdicts.
*Check:* the write path of every file the change writes. Is there a carry-over
(`captures.carried_works`), and does the health floor fire before the write?

**R3. A check that cannot run does not pass.** Does a check of any kind (an invariant, a budget, a lint, a test) return
clean, `0` or `[]` when its own code raises, its input is missing, git refuses, or a child process
crashes? Is an unmeasured value ever banked or ratcheted?
*Shipped:* six invariants returned `[]` on an import error, and one of them had never run at all;
an UNMEASURED budget was banked and crashed the next gate; an empty git file list measured 0.
*Check:* every `except` in `check.py`, `adapters/lint/` and a test helper. What does the caller see
when this raises?

**R4. A guard sits before the exit it guards.** Is a health check, floor or count placed after an
early `return`, `break` or `continue` that the failing case takes? Does a floor count a failure
note as an answer?
*Shipped:* `if not rows: break` above the webcomics health check; `editions/capture.py` counted
"page not fetched" as an answered row, so its floor could never fire.

**R33. A rule is applied on every path that reaches its state.** Where a change states what
happens in some case (a page saying the work is gone is let go, a refusal is asked again), does
every path that reaches that case apply it, and do two adapters reading the same page decide it the
same way?
*Found in review:* a change let a work go when its page said it was gone, but only where something
on the page read as a chapter, and it decided a canonical link to the site's root three ways
across two adapters, while `net.py` and the render route leave that judgement to a run of failures.
*Check:* list each branch that ends at the stated case, and run the case through each.

**R34. A row copied between stores is found by what identifies it, and the copy is whole.** Where
code moves rows from one database into another, is every reference rewritten to the row it named,
found by its natural key, rather than kept by number? Is each row placed once, however it is
reached? Does a failure partway roll back what was copied?
*Found in review:* carrying a lost work forward linked its serialisation to another work's offer,
because a fresh compile had given that number to a different row; a failure partway left a
half-copied work that answered the loss check.
*Check:* run the copy against real data with the target's integer keys renumbered, and with a
failure injected halfway.

**R35. A row let go because another source holds it is held there in the same way.** Where code
drops a row on the ground that some other file or source has the work, does that other source
record the same fact (chapters, for a release capture), and does it keep it from run to run? A file
that only names the work, a list rebuilt each night, or a print record is not holding it.
*Found in review:* a capture let a work go when any file under `data/source` mentioned its address,
and `bylines.yaml`, which attests no chapter, was the only other file for 13 of the 31 works the
remaining route carries.
*Check:* the holder test. Name each kind of file it counts and ask whether losing this row and
keeping that one loses a fact.

**R36. A test of "another file" puts the file under test where the rule looks.** Where code
excludes the caller's own file from a scan, does a test place that file inside the scanned tree,
with the content that would otherwise count?
*Found in review:* both suites testing which other capture holds a work kept the capture outside
the scanned directory, so removing the self-exclusion passed every test, and in production it
would let every untargeted work go.
*Check:* delete the exclusion and run the test.

**R37. A rule that lets one writer drop a row because another has it holds when they run at once.**
Where two writers each drop a shared row on the evidence of the other's file, and a stage runs them
side by side, can both read before either writes, so that both drop it?
*Found in review:* six adapters in one parallel stage let a work go where another capture held it,
and two of them held one work today, each on the strength of the other.
*Check:* list the writers that apply the rule in each parallel stage, and either break the tie in a
fixed order or show they cannot hold the same row.

**R38. A test whose verdict turns on how two paths sort makes both paths in one tree, in a known
order.** Does a test compare or order paths made by separate `mkdtemp()` calls, whose names sort at
random?
*Found in review:* a suite of the rule that lets the later of two holders go put the holder and the
file under test in two temporary directories, and failed in about half of eight runs.
*Check:* run the suite ten times.

**R39. A row that speaks for one source takes every field from a record that passed the same
filter.** Where a change sets some of a work's sources aside (withdrawn, refused), does any field on
the row still come from a record that did not pass: a statement keyed by platform name, or a headline
field chosen before the filter?
*Found in review:* the coming-soon tab left withdrawn sources out and still named and linked the
withdrawn platform through its carried next-update date and the work's headline address.
*Check:* for each filtered list, find every other field on the row that names a platform or an
address, and run a case where that field names the one set aside.

**R40. A fallback is tested with the field it falls back from absent.** Where a change alters a
later term of an `a || b || c` chain, does a test make the earlier terms empty, so the changed term
is the one that answers?
*Found in review:* a predicted row's new address fallback was tested only on a source carrying its
own address, so restoring the old fallback to a withdrawn platform's page passed every test.
*Check:* revert the changed term and run the suite.

**R41. A ledger several routes write keeps each observation for what it is.** Where two routes
record the same key in one run under different rules, does the later overwrite the earlier and
restart a run a standing is counted from?
*Found in review:* the render and remaining routes both wrote one `platform|title` row for 14 works,
each by its own rule, so a run of nights restarted every night it was meant to be counting.
*Check:* list every writer of the key in one run, and run a case where they disagree.

**R42. A state reached after N nights counts nights observed, not nights elapsed.** Does a run
threshold read a date span that nights with no look at all fill in?
*Found in review:* a work would have read as withdrawn on two sightings six days apart.
*Check:* record the first and the seventh day only, and ask whether the threshold fires.

**R43. A label in a slot that does not wrap fits a phone at its widest.** Where new text goes in an
element styled `white-space:nowrap` (a chip, a badge, a cell), does it fit a 375px screen under 併記,
where `T()` doubles it?
*Found in review:* the withdrawn-source chip carried a two-language sentence and made the catalogue
611px wide on a phone.
*Check:* render the longest form at 375px under 併記 and compare the page's scrollWidth with the
viewport.

**R44. A renderer's failure is a failure in the shape of a page.** Does a caller treat the empty
string a browser render returns on a timeout, a crash or a missing browser as what the page said?
*Found in review:* the generic route's rendered path recorded a Chrome timeout as the platform
refusing us.
*Check:* feed each classifier of a rendered DOM an empty one and read what it records.

**R45. A page that answered is not a refusal.** Where a route records a served page that does not
show the work, does its fallback call that a refusal of us when the route's own reasoning says the
page says nothing?
*Found in review:* the generic route's fetched path recorded a front page with a canonical link to
the root as `blocked`, which reads as refused from the first night.
*Check:* feed each fetched-page classifier a 200 front page with and without a canonical link, and
read the standing.

**R46. A verdict overridden keeps no reason from the rule it overrode.** Where code takes a
`(result, note)` from a shared classifier and replaces the result, does the note it records still
describe the result it replaced?
*Found in review:* the generic route's fetched path recorded `error` rows noted "not shown to us"
and `missing` rows noted "the platform refused the page", and the build publishes that note as a
claim's reason.
*Check:* for each override, print the stored pairs and read each note against its result.

**R47. A state read off a capped clock says so on every state that reads it.** Where a change caps
a duration at our last look, does every branch comparing that duration with a freshness threshold
(hiatus, active, slow, dormant) also say the count stopped?
*Found in review:* the stale-look cap reached the hiatus test, and only the age-based branch said
"not checked since".
*Check:* list every comparison against the capped value and run a stale case through each.

**R48. A step said to run after every branch is reached by every branch.** Where code puts a step at
the end of a loop body so earlier branches cannot overwrite it, does a branch above it `continue`,
`break` or `return` past it?
*Found in review:* the stale-look clause sat after the review's sentence, the review's branch
continued past it, and a test compared the two lines' positions in the source.
*Check:* list every early exit between each branch and the step, and test the path, not the order
of the text.

**R49. A qualifier added to a sentence does not trigger a rule that throws the sentence away.** Where
one pass appends a clause and a later pass reads that clause as a reason to replace the sentence,
does the replacement lose evidence the sentence carried that the clause did not touch?
*Found in review:* adding "not checked since" to a reviewer's verdict made the work-level pass
rebuild it as bare arithmetic, so the verdict and a platform's running claim were lost.
*Check:* give each kind of sentence the clause, run it through every reader of the clause, and
compare what is published with what was there before.

**R50. A clock capped at the last look does not say "today".** Where a sentence has a special
wording for a zero or fresh count, can a count stopped at a stale look reach it? And does a state
whose own test was passed at the old look pass it again at the new one?
*Found in review:* a count stopped on the day of a chapter read "a chapter arrived today", and a
hiatus corrected to a newer look kept a notice that was stale at that look.
*Check:* give a row whose newest chapter fell on its last look a look older than STALE_LOOK_DAYS,
and read the published sentence.

**R51. An observation that says nothing touches no run.** Where a ledger counts runs of answers,
does a fault (a timeout, a crash) start or break the run of the answer around it?
*Found in review:* a route faulting every night ahead of one reading the same refusal restarted the
refusal's run nightly, so the source read "refusing since today" every day.
*Check:* record a fault then the same reading on three nights in a row, and read when the run began.

**R52. A rule letting one source overturn another's state compares with the evidence for that
state.** Where a pass overturns a row's state because another platform has something newer, does it
compare with the date the state was read from, or with an earlier date a lagging copy can pass?
*Found in review:* a hiatus was dropped because a syndicated copy dated the same chapter later than
the home platform, before the skipped-slot notices.
*Check:* give the other platform a date between the row's latest chapter and its newest notice.

**R53. A state held at a stopped clock stops everything that reads it as live.** Where a change
freezes a state that used to age, does every reader that relied on the ageing to stop it
(predictions, cadence projection, overdue notices) also stop or say the count stopped?
*Found in review:* a work held `slow` at its last look would have stayed in the coming-soon tab as
overdue for good, where before it aged into `dormant` and left.
*Check:* hold a work at a look more than a year after its last chapter and read every view that
filters on the state.

**R54. A gate that restates the build's derivation reads the same rows.** Where an invariant
recomputes a value the build derived, does it read the set the build read, not a thinned subset?
*Found in review:* the state invariant took the newest look over the emitted sources, which drop a
second row at one address, while the build took it over every row.
*Check:* give a dropped duplicate row the newest date and run both.

**R55. A follower of a guarded result reads the guard's verdict.** Where a step acts on something a
later check may reject, does it run on `if: always()` and take a rejected product as a true answer?
*Found in review:* the carried-forward issue sync would have read no carried works from a store
whose carry had not run, and closed every issue as answered for again.
*Check:* for each `if: always()` step, name the check that vouches for its input, and run the step
with that check failed.

**R57. A work the store holds is also on every list a reader sees.** Can a refused, partial or
malformed row leave a published work in the store and off a page? The site lists a work through its
`serialisation` row, and leaves out one with neither a chapter nor a print row.
*Found in review:* a date in the wrong shape refused a work's only print row; the work was held, the
loss check passed, and the Works tab no longer listed it.
*Check:* refuse the row the work is listed through, then ask what the site would list and not what
the store holds.

## Remembered answers and keys

**R5. A remembered answer is keyed on everything it read.** Does a cache, a fingerprint, a remembered
pass, or a `--changed` key leave out an input the answer depends on: the store, a table, a module the
code imports, a data file a test opens?
*Shipped:* the gate's key left out `data/relational.db`; the phrase map's fingerprint hashed
`analyse` but not the tables it reads; the self-test suite was keyed on `check.py` alone.
*Check:* list what the cached computation reads. Is each in the key?

**R30. A key taken on two routes is taken with the same arguments on both.** A review keyed at
commit and checked again at push must compute the same value both times.
*Shipped:* `review.py` gave git's merge `HEAD` at commit and a sha at push; merge-tree writes its
arguments into conflict markers, so every hand-resolved merge was refused at push.
*Check:* compute the key both ways in a test, for a plain commit and a conflicted merge.

## One fact, one place

**R6. One fact has one producer (§3).** Does the change add a second copy of a rule, a regex, a
table, a date function or a writer? Does it compute something the store or a fact package already
owns?
*Shipped:* three `jst_date` copies had drifted; `build.py` assigned each update's work after the
store had already done it differently; the role separator was hand-typed in four places.
*Check:* search the repository for the new rule's distinctive part. `adapters/lint/duplicates.py`
catches identical bodies and regexes, not paraphrases.

**R7. A fact is reached through its entry point.** Does code import a fact's submodule, or put a
directory on `sys.path` so that a bare name could resolve to two modules?
*Shipped:* `check.py` put `adapters` and `adapters/lint` on one path, so `import facts` got the
facts package where it wanted the lint.
*Check:* the facts and shadowing lints, and read every new `sys.path` line.

## Shapes and places

**R8. Producer and consumer agree on shape.** Does every return path return the same arity and
types? Does a value read back from a file have the same keys and types as the one written?
*Shipped:* `load_names()` returned two maps on its fallback and its caller unpacked three;
`credit_fields_built` returned tuples where callers split strings; `captures.load` gave a date on a
cold cache and a string on a warm one.
*Check:* every return statement of a changed function, and every caller.

**R9. A path names a file that is there.** Is a path computed from `__file__` still right where the
file now lives? Does code read a file the build no longer writes, and silently skip when it is
absent?
*Shipped:* `boundary.py` named `adapters/data/names/authors.yaml` for four months after a move;
two tests skipped for months because `series.json` was no longer written.
*Check:* resolve every new or moved `parents[N]` and `.parent` path; grep for `data/build/` reads.

## Scripts

**R10. A script's entry point is last.** Is any definition below `if __name__ == "__main__"`?
*Shipped:* `pass4_analyser.py` raised NameError as a script for three days.
*Check:* `adapters/lint/mainlast.py`.

## Durable files and concurrency

**R11. A durable file is written whole, and a shared one under the lock.** Is a ledger, store or
names file written in place with `write_text`? Does a pass read a shared YAML and write the whole
file back minutes later?
*Shipped:* the first-seen ledger was rewritten in place; the names passes wrote whole files over
each other's work.
*Check:* `names/store.write_back` for names files, temp file plus `os.replace` elsewhere.

## Identity, matching and time

**R12. A match key does not merge different things.** Does a key collapse two distinct items: a
first digit run or a title prefix, or a first-wins lookup over a shared title? Is there a counter-case
test for the near miss?
*Shipped:* `episode_key` merged 第5話① with 第5話② and read 2人の夜 as chapter 2; `sighting.carried`
gave a sequel its first work's dates.
*Check:* for every new key, name two items that must stay apart and test them.

**R13. Time is read on the right clock and at the right precision.** The corpus keeps JST
and the browser keeps the reader's local date, and neither slices a UTC timestamp. Dates of
different precision are not compared as strings.
*Shipped:* `todayISO` and `predictedRows` disagreed in the browser; `'2025-12' < '2025-12-01'`
dropped month-dated volumes.

## Unattended runs

**R14. One source cannot cost the night.** Can a failing fetch or adapter or a hanging command stop
more than itself? It must not stop the rest of a loop or the job before Compile. Is a timeout recorded as that
command's failure?
*Shipped:* one 503 on ichicomi's listing wrote no GigaViewer platform; a hanging browser adapter
hit the step limit and nothing was published.
*Check:* every network call in a loop has its own guard; every stage command has a limit.

**R58. Repairing one work costs no other, and never touches a key.** Where code repairs rows one by
one, does a row it cannot repair fail alone? Where a repair leaves a bad value out, can that value be
the one that identifies the row?
*Found in review:* one work that could not be relisted rolled back every other work's carry, and a
work with a malformed id was stored with none, since SQLite takes NULL in a TEXT primary key.
*Check:* put one row beyond repair beside one that can be repaired, and give the repair a bad key.

## Gates and their records

**R18. A gate judges what the command will do, not the state before it runs.** Does a guard read
state (the index or a file) that an earlier part of the same command changes, or that the
command's own arguments override? Where git or the tool itself can answer at the moment of the
act, ask it there instead of predicting.
*Shipped:* the first `review.py hook` read the shell command and judged the index as it was, so
`git add -A && git commit`, a pathspec, a subshell and a `$VAR` directory each committed
unreviewed code. The check moved into git's pre-commit hook.
*Check:* write the commands that change the state and act in one line, and the ones that hide the
verb (`sh -c`, `( )`, `env`, `$VAR`), and run each through the guard against a temporary repository.

**R19. A record of an approval names what was approved, and the recorder compares it.** Does the
bookkeeping bind the answer to the exact input the reviewer or approver saw, or to whatever exists
when the record is written?
*Shipped:* `review.py record` filed a review under whatever tree was staged when it ran, so a review
of one tree certified any later one.
*Check:* change the subject between the review and the record, and see whether the record notices.

**R21. A gate does not run code the change under review can edit.** Does a gate run a file from
the working tree that the same commit may change, or that a tool the guard does not watch can
change? Its own script is such a file, and so is the hook that calls it.
*Shipped:* pre-commit ran the working copy of `review.py`, so a change could make its own check
pass. Pre-push now runs the copy published on main.
*Check:* edit the gate to pass, or make it non-executable, and commit through it.

**R22. A guard that reads command text names every route to the act it guards.** For a commit
those include aliases and abbreviated long options and GIT_CONFIG_* variables, operators with no
spaces round them, a full path to the binary, script files, and the commands that commit without
pre-commit (commit-tree with update-ref, cherry-pick, merge, am, rebase). Each is refused, or
caught at a later boundary that does not read text, or named in the docs as out of reach.
*Shipped:* the second `review.py hook` was got past eleven ways; pre-push now checks the commits
themselves.

**R59. A gate switched on by a file runs only while something writes that file.** Where a hook,
workflow or script runs a check only if some path exists, does anything still write that path?
*Shipped:* the pre-push hook ran the data gate where data/build/series.json existed, and the build had
stopped writing it, so pushes ran the tests alone and one went out with a budget exceeded.
*Check:* find the writer of every path a gate's own condition names.

## Hooks

**R20. A hook fails closed within its own limit.** A Claude Code hook that exits non-zero (other
than 2), crashes on unexpected input, or overruns its configured timeout lets the call through.
*Check:* feed it malformed JSON and a JSON list, and compare the sum of its subprocess timeouts
with the timeout in settings.

## Git output

**R23. A path list from git is read raw.** Does code read `git diff --name-only`, `ls-files`,
`status` or `log --name-only` without `-z` or `core.quotePath=false`? Git C-quotes a non-ASCII
path, and in this corpus Japanese file names are expected.
*Shipped:* `review.py` read `adapters/日本.py` as a quoted string ending in `"`, called it not code,
and let it commit unreviewed.
*Check:* every git path listing in the change, and a test with a Japanese path.

**R24. A diff read for what it touches sees both sides of a rename.** `git diff --name-only`
lists only a rename's new name, so a code file moved to a data path drops out with its edits.
*Shipped:* `review.py` called `git mv b.py data/b.txt` with an edit "no code in this commit".
*Check:* every name listing uses `--no-renames` or reads both paths; test a `.py` moved into data/.

## Commits and references

**R25. A gate over commits covers merge commits.** A merge's tree can carry changes neither parent
has, and commit-tree builds one past every commit hook.
*Shipped:* `review.py` listed commits with `--no-merges`.
*Check:* any `--no-merges` in a gate; test a two-parent commit-tree carrying new code.

**R26. A trusted reference is not a ref the author can move.** refs/remotes/* is written by
fetch, update-ref and a remote rename, and a gate that falls back when the ref is missing trusts
whatever it falls back to.
*Shipped:* pre-push read the "published" `review.py` from refs/remotes/origin/main and fell back to
the working copy, and judged only commits not on `--remotes`, so `update-ref` on a remote-tracking
ref excused any commit. Both now ask the remote with `ls-remote` and refuse when they cannot.

## Other repositories

**R31. A git call aimed at another repository from inside a hook clears git's repository
variables first.** git exports `GIT_DIR` to a hook run from a linked worktree, and `GIT_DIR`
overrides `git -C`.
*Shipped:* `.githooks/review-push.sh`, called from the site's pre-push in a worktree, asked the site
for the published `review.py` and fell back to the pipeline's working copy.
*Check:* every `git -C` in a hook or a script a hook runs, and every suite or gate the hook starts;
test each with `GIT_DIR` set to another repository.
*Also shipped:* the pipeline's pre-push ran the test suites with the worktree's `GIT_DIR`, and
`test_review.py` wrote its throwaway config into the real clone. `test.py` and pre-push now drop
every variable `git rev-parse --local-env-vars` names. Where git can list them, ask it: three
hand-typed lists had drifted, and all missed the config variables.

## Objects

**R28. A gate reads objects as git sends them.** git honours replace refs when it reads, and
push sends the real objects. A gate that reads with replacements on judges one commit while
another is published.
*Shipped:* `review.py` read through `git replace`, so an unreviewed commit replaced by a reviewed
one passed pre-push. Every git call in it now runs with `GIT_NO_REPLACE_OBJECTS=1`.
*Check:* every git call in a gate, including the shell around it; test with a replace ref.

## Interpreters

**R27. A gate never runs a script from a shared directory without isolation.** `python3 /tmp/x`
puts /tmp first on sys.path, so another account's `shlex.py` there runs inside the gate.
*Shipped:* pre-push ran the published copy from a mktemp file in /tmp.
*Check:* every interpreter call on a temporary file uses `-I` or a private directory.

## What counts as code

**R29. Code covers whatever runs or loosens a gate, whatever its suffix.** A stage manifest names
the commands the update runs and an allow-list switches a lint off for what it names. A rule keyed on suffixes alone lets those change unreviewed.
*Shipped:* `review.py` called `adapters/stage-*.yaml`, `requirements.txt` and
`docs/duplicates-allowed.yaml` data.
*Check:* for each new non-code file the change adds, ask whether it is run, imported or read by a
gate; if so, `review.is_code` names it.

## Tests

**R15. A test runs offline and can fail, and it covers the counter-case too.** Does the change ship a test
with a new module (§12)? Could the test pass with the fix reverted? Does it skip silently when a
file is missing? Does it pin the case that must not be caught as well as the one that must?
*Check:* revert the fix in your head and read the assertion again.

## The site

**R16. The interface has one producer per fact and survives a failed load.** One producer each for
today's date, the preferences, each fetched file and the Works badge. A failed fetch clears its cached
promise and says so; a DOM lookup that can come back empty is checked; a changed script is
re-versioned in the HTML (`cache_bust`).
*Shipped:* three copies of the `works.json` fetch cached a rejected promise for the visit; the
Works badge and its list counted different things.

**R32. A list's mark that it needs drawing is cleared by a draw that happened.** Where the
interface draws a list when its tab is shown, does a mark cleared before an asynchronous load stay
cleared when that load fails or returns early, so that reopening the tab does nothing?
*Shipped:* the Releases tab cleared its mark, then failed to load `works.json`, and every later
visit found nothing to do; the failure stayed on screen for the visit.
*Check:* make each list's load fail, then leave its tab and open it again.

## Project rules

**R17. The standing rules hold.** Honest User-Agent and robots.txt in every fetcher; never NDL's
`/api`; no `/home/<user>/` path or token in a commit, and no address or real name either; generated ledgers and
budgets reverted before commit; a schema change is a two-repository change; an owner's ruling in
data is not changed without saying so; comments and docs follow §11.
*Check:* the diff itself, and STANDING-INSTRUCTIONS.

**R56. A sentence shown in two languages is written in both, and joins cleanly in each.** Where a
change writes or replaces an English sentence a reader is shown, does it write the Japanese beside
it in the same place, and where it joins two Japanese sentences, does exactly one 。 stand between
them, with none doubled and none lost?
*Shipped:* 61 works explained their state in English only, each from a place that replaced the
English sentence and set the Japanese to nothing; and a reviewer's verdict joined to the held
sentence would have read 。。 where the verdict already ended in one.
*Check:* run each replacing branch and read both fields; join a sentence ending in 。 and one not.

## What the reviewer returns

For each finding: the rubric item, `file:line`, what goes wrong, a concrete input or state that
makes it go wrong, how sure the reviewer is, and `blocking`: `true` where this diff introduces the
fault or makes it worse, `false` where it was there before in the same form, with a line saying
which. Only a blocking finding stops the commit. Where the brief lists earlier reviews of the
change, an answered point is raised again only with a reason the answer is wrong. Then the rubric items checked and found clean,
and the items not applicable to this change. Then separately any fault the reviewer found that
no item covers: that is a proposed rubric addition, and it is added in the same commit.
