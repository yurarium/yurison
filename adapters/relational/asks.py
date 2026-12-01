#!/usr/bin/env python3
"""Every standing question this store answers, as SQL. STORE-PLAN §10.

WHY A QUESTION AND AN INVARIANT ARE ONE OBJECT. A derivation is a question whose answer has to be
recomputed when its inputs move; an invariant is a question whose answer must be empty; a budget is
a question whose answer is counted and ratchets down. Written as separate registries they would have
to be kept in step, and the incremental path would re-answer one of them and not the others. This is
one registry with several shapes of expectation.

WHAT A SPEC HOLDS.

    sql        the question. An invariant returns the OFFENDING ROWS, one per violation, because
               `check.py` prints them and a count alone sends the reader looking.
    reads      the tables it touches, which is what `delta.converge` follows after a write.
    asserts    `empty` for an invariant. Absent for a question nobody has ruled on.
    budget     the number it may not exceed, for a budget. Absent otherwise.
    canary_rises_by  how much the canary should move a BUDGET's count, since a budget is a number
               and cannot be probed on a pass or a fail.
    why        what the number means, shown beside it in the gate's report.
    canary     SQL that plants a violation, so `--self-test` can prove the question can fail. A
               check whose pattern never matches reports clean, which is the fault STANDING
               INSTRUCTIONS §4 exists for, and a query is no more immune to it than a loop.
    fallback   what to do when it fires, for an invariant. Prose, shown to whoever hits it.

THE CANARY RUNS ON A COPY. `sqlite3.Connection.backup` into memory costs 25 ms for this store, so a
self-test plants its violation in a database nothing else can see and throws it away, rather than
writing to the store and trusting a rollback.

WHAT DOES NOT BELONG HERE. Anything about this repository rather than about the corpus: prose,
comment shape, which modules have tests, whether an adapter fetches through `net.py`. Those read the
source tree and stay in `check.py`, where they can.
"""

#: The questions the store answered before §10, which have no expectation attached: they are
#: reported, watched, and nobody has ruled that any particular answer is wrong.
QUESTIONS = {
    "claims resting on a community database": {
        "sql": "SELECT count(*) FROM claim WHERE source_kind = 'community-db'",
        "reads": ("claim",)},
    "claims we would lose if NDL were withdrawn": {
        "sql": "SELECT count(*) FROM claim WHERE source_kind = 'national-library'",
        "reads": ("claim",)},
    "works naming nobody": {
        "sql": "SELECT count(*) FROM work w LEFT JOIN work_credit e ON e.work = w.id "
               "WHERE e.work IS NULL",
        "reads": ("work", "work_credit")},
    "names two sources disagree about": {
        "sql": "SELECT count(*) FROM (SELECT surface FROM claim "
               "GROUP BY surface, predicate HAVING count(DISTINCT value) > 1)",
        "reads": ("claim",)},
    "names nothing in the corpus is identified by": {
        "sql": "SELECT count(*) FROM surface s WHERE s.kind IN ('title', 'author', 'publisher') "
               "AND NOT EXISTS (SELECT 1 FROM names n WHERE n.surface = s.id)",
        "reads": ("surface", "names")},
    "names that name more than one thing": {
        "sql": "SELECT count(*) FROM (SELECT surface FROM names GROUP BY surface "
               "HAVING count(*) > 1)",
        "reads": ("names",)},
    "names two sources disagree about, live claims only": {
        "sql": "SELECT count(*) FROM (SELECT surface FROM claim WHERE displaced = 0 "
               "GROUP BY surface, predicate HAVING count(DISTINCT value) > 1)",
        "reads": ("claim",)},
    "dates cited to something that is not a page": {
        "sql": "SELECT count(*) FROM edition WHERE dated IS NOT NULL AND cite IS NOT NULL "
               "AND cite NOT LIKE 'http%' AND cite NOT LIKE 'madb:%' AND cite NOT LIKE 'openbd:%'",
        "reads": ("edition",)},
    "works on a house with no line named": {
        "sql": "SELECT count(*) FROM work_publisher WHERE imprint IS NULL",
        "reads": ("work_publisher",)},
    "rows the store could not admit": {
        "sql": "SELECT count(*) FROM quarantine",
        "reads": ("quarantine",)},
    "identities somebody ruled apart": {
        "sql": "SELECT count(*) FROM identity_ruling WHERE kind IN ('keep', 'homophone')",
        "reads": ("identity_ruling",)},
    "credits named by more than one work": {
        "sql": "SELECT count(*) FROM (SELECT credit FROM work_credit GROUP BY credit "
               "HAVING count(*) > 1)",
        "reads": ("work_credit",)},
    "claims whose evidence their basis does not admit": {
        "sql": "SELECT count(*) FROM claim c WHERE c.source_kind IS NOT NULL "
               "AND c.source NOT IN (SELECT source FROM self_sourced) "
               "AND EXISTS (SELECT 1 FROM basis_admits_kind a WHERE a.basis = c.basis "
               "AND a.predicate = c.predicate) AND NOT EXISTS "
               "(SELECT 1 FROM basis_admits_kind a WHERE a.basis = c.basis "
               "AND a.predicate = c.predicate AND a.source_kind = c.source_kind)",
        "reads": ("claim", "basis_admits_kind", "self_sourced")},
}


#: What must never be true. Each returns the offending rows, and the first column is what the
#: gate prints, so it names the thing rather than counting it.
INVARIANTS = {
    # THE STORE CARRIES WHAT THE CHECKS ANSWERED, §13. `check.py` writes `check_result` after the
    # checks have run, which is a second write on a store that is already stamped and on disk, and
    # a second write is a thing that can quietly stop happening. It reports its own count every run
    # so a person watching CI would see it go, and this is the part that does not need watching.
    #
    # WHAT THE RUN THAT WRITES IT RECORDS. `check.py`'s `_store_report` files this one as answered
    # by the write it is doing, because the SQL below is evaluated before the table is filled and a
    # store compiled fresh therefore published a violation its own rows contradict. The question
    # here is still the honest one for every reader that is not that write: an empty table means
    # the last write never landed.
    #
    # EMPTINESS IS ALL IT CAN ASK, and that is deliberate rather than weak. A run's checks are
    # evaluated BEFORE the same run records them, so anything comparing this table against the
    # checks that exist today would fail on the run that adds a check and pass on the next one,
    # which is a check that cries wolf about its own deployment. An empty table means the write has
    # never succeeded, which no ordering makes acceptable.
    "the store carries what the checks answered": {
        "sql": "SELECT 'check_result is empty' WHERE NOT EXISTS (SELECT 1 FROM check_result)",
        "reads": ("check_result",),
        "asserts": "empty",
        "fallback": "the run's report is whatever the last successful write left",
        "canary": "DELETE FROM check_result"},
    # EVERY PLATFORM A READER IS SHOWN IS ONE THE REGISTER HOLDS, READER-PLAN item 4. `bylines`,
    # which is the filename of the pass that reads a byline off a platform's own page, sat in the
    # Platform column of seven work pages and in the reader's platform filter, beside COMIC FUZ
    # and カドコミ. Nothing said a platform had to be one `data/platforms.yaml` knows, so thirteen
    # of the 49 the corpus serves were absent from it and the adapter's own name looked no
    # different from the rest.
    #
    # THE REGISTER IS WHAT MAKES A NAME A PLATFORM. It carries the host, which is how
    # `facts/platform` names the platform a page is on; a platform missing from it is a platform
    # nothing can attribute a page to, which is the same gap seen from the other end.
    "every platform a reader is shown is registered": {
        "sql": "SELECT DISTINCT p.name FROM platform p"
               " WHERE NOT EXISTS (SELECT 1 FROM platform_register r WHERE r.name = p.name)",
        "reads": ("platform", "platform_register"),
        "asserts": "empty",
        "fallback": "the name reaches a reader as it stands, which is how `bylines` did",
        "canary": "INSERT INTO platform (name) VALUES ('an adapter, not a platform')"},
    # NO CAPTURE IS DATED AFTER THE RUN THAT READ IT, READER-PLAN item 3. The workflow dates its
    # captures `TZ=Asia/Tokyo`, deliberately, and `build.py` dated the run from the machine's own
    # clock, so a run after 15:00 UTC stamped itself a day behind the captures it had just read and
    # the status page showed five sources with an age of MINUS ONE DAY. Two clocks in one run.
    #
    # ASKED OF THE PAIR RATHER THAN OF EITHER DATE. Neither the run's date nor a capture's is wrong
    # on its own, which is why nothing had caught it; what cannot be true is a capture from after
    # the run that compiled it. `facts/dating.today` is the one clock now and this says so.
    # THE STORE TOOK EVERY ROW THE RUN COMPILED. A refusal was a line in the build log and nothing
    # else: on 2026-10-12 the store refused four rows, two work anchors left on a survivor when a
    # merge was undone and an offer the same work held twice, and the run published with every check
    # green. A refused row is a fact the corpus compiled and no reader received.
    "the store refused no row": {
        "sql": "SELECT value FROM run_report WHERE key = 'store_refused'"
               " AND CAST(value AS INTEGER) > 0",
        "reads": ("run_report",),
        "asserts": "empty",
        "fallback": "the refused rows are missing from every page the store feeds",
        "canary": "INSERT OR REPLACE INTO run_report (key, value) VALUES ('store_refused', '1')"},
    # EVERY CAPTURE IN data/source PARSED. A file that did not was skipped by the run's census, so
    # a source whose capture was truncated counted fewer rows and nothing named the file.
    "every source file parses": {
        "sql": "SELECT value FROM run_report WHERE key = 'source_files_unreadable'"
               " AND CAST(value AS INTEGER) > 0",
        "reads": ("run_report",),
        "asserts": "empty",
        "fallback": "the unparsed capture's rows are missing from the store",
        "canary": "INSERT OR REPLACE INTO run_report (key, value)"
                  " VALUES ('source_files_unreadable', '1')"},
    "no capture is dated after the run that read it": {
        "sql": "SELECT s.source, s.retrieved FROM run_source s"
               " WHERE s.retrieved > (SELECT value FROM run_report WHERE key = 'generated')",
        "reads": ("run_source", "run_report"),
        "asserts": "empty",
        "fallback": "the status page shows a negative age",
        "canary": "UPDATE run_source SET retrieved = '2099-01-01'"
                  " WHERE source = (SELECT source FROM run_source LIMIT 1)"},
    # AND EVERY REGISTERED PLATFORM WHOSE NAME IS JAPANESE HAS AN ENGLISH NAME, item 5. The
    # interface held its own table of these, which is a second register and drifted: きら星ポータル
    # and comicブースト were never in it and reached an English page in Japanese, while きららベース
    # was in it and was rendered through a path that never asked. The table is gone and the map is
    # emitted from here, so a platform arriving without one would go out untranslated.
    #
    # A LATIN NAME NEEDS NOTHING. COMIC FUZ and MAGCOMI are already what an English page shows, and
    # asserting a translation for them would be inventing one.
    "every platform a reader is shown has an English name": {
        "sql": "SELECT name FROM platform_register"
               " WHERE en IS NULL AND name GLOB '*[぀-ヿ㐀-鿿]*'",
        "reads": ("platform_register",),
        "asserts": "empty",
        "fallback": "the Japanese name is shown to an English reader",
        "canary": "UPDATE platform_register SET en = NULL WHERE name = 'カドコミ'"},
    # AND THE SAME FOR THE CENSUS, which `build.py` writes the same way and for the same reason.
    # `_store_census` names this check in its own docstring as the thing that would notice it
    # stopping, and for its first day the check did not exist: the function swallows every
    # exception by design, so a schema that refused a row or a locked store would have cost the
    # census silently and for ever. That is STANDING-INSTRUCTIONS §13 with the promise written down
    # and unkept, which is worse than not promising.
    #
    # BOTH TABLES, BECAUSE THEY ARE WRITTEN BY ONE CALL AND CAN FAIL APART. `run_queue` reads
    # `data/queue` and `run_source` reads a capture census, so a fault in either loop leaves the
    # other populated and the run looking well.
    "the store carries this run's census": {
        "sql": "SELECT 'run_source is empty' WHERE NOT EXISTS (SELECT 1 FROM run_source)"
               " UNION ALL"
               " SELECT 'run_queue is empty' WHERE NOT EXISTS (SELECT 1 FROM run_queue)",
        "reads": ("run_source", "run_queue"),
        "asserts": "empty",
        "fallback": "the status page counts whatever the last successful write left",
        "canary": "DELETE FROM run_source"},
    # THE FEED HOLDS WHAT A PLATFORM ATTESTED, AND WHAT A LISTING SITE REPORTED WHERE NO PLATFORM
    # CAN. A claim is an input to the pipeline, and a row that reached the feed on one is the
    # pipeline publishing its own working, except where the platform has closed to us: the owner
    # ruled on 2026-11-03 that the listing site's report is then published, named as theirs. Such a
    # row says who reported it, and that is what is asked here. A claim row without its reporter is
    # the old fault, an unattributed claim in the feed.
    "a feed row is attested or names who reported it": {
        "sql": "SELECT work_raw, id FROM release WHERE coalesce(provenance, '') <> 'attested'"
               " AND NOT (provenance = 'claimed' AND coalesce(claim_source, '') <> ''"
               " AND basis = 'listing-site')",
        "reads": ("release",),
        "asserts": "empty",
        "fallback": "drop the row from the feed; it stays in the claim trace on status.html",
        "canary": "INSERT INTO release (id, platform, provenance) "
                  "VALUES ('canary', (SELECT name FROM platform LIMIT 1), 'claimed')"},
    # EVERY UPDATE SAYS WHAT KIND OF UPDATE IT IS. `unknown` meant a claim row with nothing to infer
    # a kind from. A reported row takes its kind from the history we read before its platform closed.
    "every update has a kind": {
        "sql": "SELECT work_raw, id FROM release WHERE event = 'unknown'",
        "reads": ("release",),
        "asserts": "empty",
        "fallback": "drop the row rather than publish an uncategorised update",
        "canary": "INSERT INTO release (id, platform, provenance, event) "
                  "VALUES ('canary', (SELECT name FROM platform LIMIT 1), 'attested', 'unknown')"},
    # A WORK'S DATES RUN FORWARD. A run cannot end before it began, and a row saying otherwise is
    # two sources being read as one work.
    "dates within a row are ordered": {
        "sql": "SELECT work, first, latest FROM serialisation "
               "WHERE first IS NOT NULL AND latest IS NOT NULL AND substr(first, 1, 7) > "
               "substr(latest, 1, 7)",
        "reads": ("serialisation",),
        "asserts": "empty",
        "fallback": "the two dates come from different sources; find which and keep the source's",
        "canary": "UPDATE serialisation SET first = '2099-01', latest = '2000-01' "
                  "WHERE work = (SELECT work FROM serialisation WHERE first IS NOT NULL "
                  "AND latest IS NOT NULL LIMIT 1)"},
    # A PRINT RUN STARTS BEFORE ITS LAST VOLUME. Same argument on the other layer.
    "a print run's dates are ordered": {
        "sql": "SELECT record, first, last FROM print_row "
               "WHERE first IS NOT NULL AND last IS NOT NULL AND first > last",
        "reads": ("print_row",),
        "asserts": "empty",
        "fallback": "one of the two dates belongs to another record of the same run",
        # PLANTED AS A ROW AND NOT AS AN EDIT, because no print row in the corpus states both dates
        # today: `last` is empty on all 2,512 of them. An UPDATE canary matched nothing and the
        # check reported clean, which is §4 exactly.
        "canary": "INSERT INTO print_row (work, record, first, last) "
                  "SELECT id, 'canary-record', '2099-01', '2000-01' FROM work LIMIT 1"},
    # A REFUTATION IS ABOUT A SERIALISATION, so a work that only ever appeared in print cannot be
    # rebutted for one. `work_presentation.visibility` is the register and `print` is the state.
    "no refutation of print serials": {
        "sql": "SELECT p.work FROM work_presentation p JOIN work_state s ON s.work = p.work "
               "WHERE p.visibility = 'rebutted' AND s.state = 'print'",
        "reads": ("work_presentation", "work_state"),
        "asserts": "empty",
        "fallback": "withdraw the rebuttal; the work was never published as a serialisation",
        # INSERT OR REPLACE, because 1,407 of the 1,648 print works have no presentation row at
        # all, so an UPDATE canary landed on nothing.
        "canary": "INSERT OR REPLACE INTO work_presentation (work, visibility) "
                  "SELECT work, 'rebutted' FROM work_state WHERE state = 'print' LIMIT 1"},
    # AN IMPRINT BELONGS TO THE HOUSE THAT RUNS IT. A line resolved against one publisher and
    # attached to a print row of another is a join that crossed two houses.
    "an imprint spelling belongs to its own publisher": {
        "sql": "SELECT y.imprint_raw, y.publisher, i.publisher FROM print_party y "
               "JOIN imprint i ON i.id = y.imprint "
               "WHERE y.publisher IS NOT NULL AND i.publisher <> y.publisher",
        "reads": ("print_party", "imprint"),
        "asserts": "empty",
        "fallback": "the registry names the line under the wrong house, or the spelling is shared",
        "canary": "UPDATE print_party SET publisher = (SELECT id FROM publisher WHERE id <> "
                  "(SELECT publisher FROM imprint WHERE id = print_party.imprint) LIMIT 1) "
                  "WHERE imprint IS NOT NULL AND id = "
                  "(SELECT min(id) FROM print_party WHERE imprint IS NOT NULL)"},
    # EVERY VOLUME THE STORE HOLDS BELONGS TO A RECORD THAT EXISTS. The foreign key says the work
    # exists; this says the RECORD does, which is what a volume is filed under.
    "every volume names a record the store holds": {
        "sql": "SELECT v.record, count(*) FROM volume v WHERE NOT EXISTS "
               "(SELECT 1 FROM record r WHERE r.id = v.record) GROUP BY v.record",
        "reads": ("volume", "record"),
        "asserts": "empty",
        "fallback": "the record was dropped from the compile and its volumes came with it",
        "canary": "UPDATE volume SET record = 'canary-no-such-record' WHERE id = "
                  "(SELECT min(id) FROM volume)"},
    # A CLAIM STANDS BEHIND EXACTLY ONE VALUE PER RECORD. Two live claims from one record about one
    # predicate is a record contradicting itself on the same line of the page.
    "a record makes one live claim per predicate": {
        "sql": "SELECT r.spelling, c.predicate, count(*) FROM claim c "
               "JOIN claim_record cr ON cr.claim = c.id JOIN name_record r ON r.id = cr.record "
               "WHERE c.displaced = 0 GROUP BY cr.record, c.predicate HAVING count(*) > 1",
        "reads": ("claim", "claim_record", "name_record"),
        "asserts": "empty",
        "fallback": "one of the two is displaced and the record has not said which",
        # THE SCHEMA REFUSED THE FIRST VERSION OF THIS CANARY, which is the constraint doing its
        # job: a `stated` claim owes a document, so a canary copying one had to carry its citation
        # or pick a basis that owes none.
        "canary": "INSERT INTO claim (surface, kind, predicate, value, basis, displaced) "
                  "SELECT c.surface, c.kind, c.predicate, 'カナリア', c.basis, 0 FROM claim c "
                  "JOIN claim_record cr ON cr.claim = c.id WHERE c.displaced = 0 "
                  "AND c.basis <> 'stated' LIMIT 1; "
                  "INSERT INTO claim_record (claim, record) SELECT (SELECT id FROM claim "
                  "WHERE value = 'カナリア'), cr.record FROM claim_record cr "
                  "JOIN claim c ON c.id = cr.claim WHERE c.displaced = 0 "
                  "AND c.basis <> 'stated' LIMIT 1"},
}


#: AN ATTESTED RELEASE MISSING A CHAPTER NAME OR AN AUTHOR, which is what a moved selector takes out
#: and no route is entitled to return empty. A WORK-LEVEL EVENT HAS NO CHAPTER TO NAME: ニコニコ漫画's
#: update capture says a work updated on a day and names no instalment, so its row is complete
#: without one, and two of them were counted as broken selectors.
UNNAMED = ("provenance = 'attested' "
           "AND ((trim(coalesce(instalment, '')) = '' AND coalesce(work_level, 0) = 0) "
           "     OR author IS NULL)")
#: AN ATTESTED RELEASE WITH NO ACCESS STATE on a platform whose other rows carry one. Not a selector
#: fault as a rule: on 2026-10-22 every one of the 47 rows the combined count held was this, from a
#: route that reads no access (マガポケ's feed, the remaining pass's render) or a chapter the
#: platform had withdrawn, which `build.access_from_lists` now states.
#: A work-level event is left out here too: it names no chapter, so there is no chapter to be free.
NO_ACCESS = ("provenance = 'attested' AND coalesce(work_level, 0) = 0 "
             "AND NOT EXISTS (SELECT 1 FROM release_access_mode m WHERE m.release = release.id)"
             " AND EXISTS (SELECT 1 FROM release o"
             "             JOIN release_access_mode am ON am.release = o.id"
             "             WHERE o.platform = release.platform"
             "               AND o.provenance = 'attested')")
#: EITHER, which is what `adapters/backfill/fields.py` goes and fills: one predicate for the pass,
#: so the pass and the two counts agree on which rows they mean.
INCOMPLETE = f"(({UNNAMED}) OR ({NO_ACCESS}))"


#: What is counted and ratchets down. The number lives in `docs/budgets.json` beside every other
#: budget, so a rise is accepted in one place with a reason.
BUDGETS = {
    # A RECORD'S RUBY SPELLS THE RECORD'S OWN NAME, and 11 sets do not. Two classes, both real. 9
    # are a bracketed reading the aligner drops: `恋する小惑星 (アステロイド)` gets spans covering
    # `恋する小惑星` and nothing over the gloss, so a renderer splicing them lands them short. 2 are
    # a name stored with a COMBINING dakuten where the aligner emits the composed character, so
    # `お嬢さま` and `お嬢さま` differ by a code point nobody can see. docs/GAPS.md carries both.
    #
    # ASKED OF THE RECORD AND NOT OF THE FOLD, which is the distinction §6 was bitten by: the
    # fold-keyed spans are the WINNING record's, and 362 of them legitimately spell `イマイ　悠`
    # where the fold is `イマイ悠`.
    "ruby spans that do not spell their own name": {
        "sql": "SELECT count(*) FROM (SELECT r.record FROM ruby r "
               "JOIN name_record n ON n.id = r.record GROUP BY r.record "
               "HAVING group_concat(r.text, '') <> n.spelling)",
        "reads": ("ruby", "name_record"),
        "why": "name records whose stored furigana do not reconstruct the name they sit over, so a "
               "renderer splicing them lands them on the wrong characters"},
    # THE CLASSIC SIGN OF A MOVED CSS SELECTOR: the adapter still returns rows, just emptier ones.
    #
    # A ROUTE THAT READS NO ACCESS IS NOT A ROW THAT LOST ONE, and counting those made this number
    # climb as those platforms PUBLISHED. コミックエッセイ劇場, やわらかスピリッツ and てれびくん
    # ヒーローコミックス are read by `try_labels`, which takes a bare list of chapter labels off a
    # page carrying no date, no byline and no price; their 38 rows are most of the rise from 101 to
    # 110 that stopped the equivalence run on 2026-08-17, in which nothing had gone wrong. The
    # access clause therefore asks only about a platform some attested row of which states access.
    #
    # THE MISSING NAME AND THE MISSING AUTHOR ARE UNCONDITIONAL, because those are what a moved
    # selector takes out and no route is entitled to return them empty.
    #
    # WHAT THIS CANNOT SEE, SAID PLAINLY: a platform that loses access on EVERY row at once leaves
    # no priced row behind, so it drops out of this count instead of raising it. That is why the
    # tripwire is not this number. `adapters/fieldaudit.py` counts silent rows against a ceiling
    # and exempts only the routes `data/coverage/extract.yaml` DECLARES read no access, so a
    # platform going silent unannounced still stops the run there.
    "incomplete attested rows": {
        "sql": "SELECT count(*) FROM release WHERE " + UNNAMED,
        "reads": ("release",),
        "why": "attested releases missing a chapter name or an author. The classic sign of a moved "
               "CSS selector: the adapter still returns rows, just emptier ones. It counted a "
               "missing access state too until 2026-10-22, and rose and fell with each day's mix "
               "of routes while nothing had broken; that half is counted below on its own."},
    "attested rows with no access state": {
        "sql": "SELECT count(*) FROM release WHERE " + NO_ACCESS,
        "reads": ("release", "release_access_mode"),
        "why": "attested releases that state no access on a platform whose other rows do, nearly "
               "always because the route that read them reads none. `rows with no access state, "
               "by route` lists them. A number to work down by route, not a tripwire: "
               "`adapters/fieldaudit.py` is the one for a platform going silent."},
    # A NAME WITH NOTHING TO SHOW AN ENGLISH READER. The floor answers for most strings, so what
    # this counts is a title the store holds no reading, no rendering and no romanisation for.
    "works without English": {
        "sql": "SELECT count(*) FROM work w WHERE NOT EXISTS ("
               "SELECT 1 FROM names n JOIN claim c ON c.surface = n.surface "
               "WHERE n.work = w.id AND c.predicate = 'english' AND c.displaced = 0) "
               "AND NOT EXISTS (SELECT 1 FROM names n JOIN romanisation r ON r.surface = n.surface "
               "WHERE n.work = w.id)",
        "reads": ("work", "names", "claim", "romanisation"),
        "why": "works whose title reaches neither an English name nor a romanisation, so an "
               "English-only reader is shown the Japanese"},
    # A VOLUME NOBODY CAN DATE. `volumes with an isbn and no date` is the sharper form and is 0;
    # this is the whole population, including the volumes that state no ISBN either.
    "volume rows with no publication date": {
        # A PRINTING DATE AND NOT ANY DATE. A shop's delivery date is a different fact about the
        # same book, carries its own label, and does not date the printing.
        "sql": "SELECT count(*) FROM volume v WHERE v.record IN "
               "(SELECT record FROM print_row_record) AND NOT EXISTS (SELECT 1 FROM edition e "
               "WHERE e.volume = v.id AND e.kind = 'printing' AND e.dated IS NOT NULL)",
        "reads": ("volume", "edition", "print_row_record"),
        "why": "volumes on a work's print run that state no printing date, which is what the "
               "dating passes work through",
        # BOTH HALVES OF THE RULE, which is what the scratch self-test asserted before §10. The
        # first row is undated and on a run, so it counts; the second is undated and on a record no
        # print row reaches, and counting that would report a debt nobody owes.
        "canary": "INSERT INTO volume (work, record, seq) SELECT work, record, 9001 FROM volume "
                  "WHERE record IN (SELECT record FROM print_row_record) LIMIT 1; "
                  "INSERT INTO volume (work, record, seq) SELECT work, 'canary-unreached', 9002 "
                  "FROM volume LIMIT 1",
        "canary_rises_by": 1},
    # ── A RHYTHM THAT HAS PASSED WITH NOTHING SINCE ───────────────────────────────────────────
    #
    # WHAT IT COUNTS AND WHY BOTH CAUSES DESERVE THE SAME LOOK. `next_from_cadence` is the date a
    # platform's stated rhythm puts the next update on, worked out from the latest chapter there
    # is, and the interface shows a work whose date has passed under 近日更新予定 marked overdue.
    # A date behind the run is therefore either a series that has genuinely gone quiet, which is a
    # reason to go and look, or arithmetic that predicted a slot already filled, which is what
    # happened: 怪獣ロマンティクス published its August instalment on the 7th and was handed the
    # 13th, the same month's second Thursday, and the site told a reader it was late while the
    # chapter sat on the platform. Both are somebody opening the page.
    #
    # A BUDGET RATHER THAN AN INVARIANT, because a quiet series is a true state of the world and
    # the interface exists to show it. Zero today, and a rise asks somebody to open the page.
    #
    # AGAINST THE STORE'S OWN STAMP, not against the clock this happens to run on. The corpus keeps
    # the date it is in Japan and `store_stamp.generated` is where that is written down.
    "predicted updates already behind the run": {
        "sql": "SELECT count(*) FROM stated_next WHERE next_from_cadence IS NOT NULL "
               "AND next_from_cadence < (SELECT value FROM store_stamp WHERE key = 'generated')",
        "reads": ("stated_next", "store_stamp"),
        "why": "works whose stated rhythm names a date the run has already passed, so the updates "
               "tab reports them overdue. Either the series has gone quiet or the date was worked "
               "out for a slot the month's chapter had already filled",
        # PLANTED, NOT REWRITTEN, and the difference took down a night's run. This used to set
        # EVERY stated prediction to 1970 and expect the count to rise by 2, which is not a
        # property of the check: it is however many predictions happen to be AHEAD of the run that
        # day. Two platforms shifting a rhythm changes it, and on 2026-09-06 it changed, so
        # `--self-test` reported that the check could no longer be made to fail and the run died
        # before it published. The check was fine; the canary was pinned to the weather.
        #
        # ONE ROW FOR A WORK THAT HAS NO PREDICTION, dated far enough back that no run's stamp can
        # be behind it. `work` is the primary key here, so it has to be a work without a row, and
        # the corpus holds 2,574 works against 2 predictions.
        "canary": "INSERT INTO stated_next (work, platform, next_from_cadence) "
                  "SELECT w.id, (SELECT name FROM platform LIMIT 1), '1970-01-01' FROM work w "
                  "WHERE w.id NOT IN (SELECT work FROM stated_next) LIMIT 1",
        "canary_rises_by": 1},
    # A RUN THE CATALOGUE COUNTS AND CANNOT LIST. The record states how many volumes there are and
    # the store holds fewer rows than that, which is a gap in what was captured.
    "volume rows a page counts but cannot list": {
        # A ROW WITH NOTHING ON IT. Not blocking, because a source could legitimately state that a
        # volume exists and nothing else; none does today, and a rise says a field stopped being
        # carried.
        "sql": "SELECT count(*) FROM volume v WHERE v.record IN "
               "(SELECT record FROM print_row_record) AND v.number_raw IS NULL "
               "AND v.designation IS NULL AND NOT EXISTS "
               "(SELECT 1 FROM volume_isbn i WHERE i.volume = v.id) AND NOT EXISTS "
               "(SELECT 1 FROM edition e WHERE e.volume = v.id AND e.dated IS NOT NULL)",
        "reads": ("volume", "volume_isbn", "edition", "print_row_record"),
        "why": "volume rows a catalogue counts and states nothing about, so a page can show the "
               "count and list nothing",
        "canary": "INSERT INTO volume (work, record, seq) SELECT work, record, 9003 FROM volume "
                  "WHERE record IN (SELECT record FROM print_row_record) LIMIT 1",
        "canary_rises_by": 1},
    # A NAME CARRYING ITS OWN CATALOGUING. `[カラー版]` and `【単話版】` are what an edition is, and
    # a work whose title states one is a row that will not join its siblings.
    "works named by a truncation": {
        # THE ASCII ELLIPSIS ALONE, which is what a listing page writes when it cuts a long name.
        # `…` and `‥` are typography a title may legitimately end in.
        "sql": "SELECT count(*) FROM (SELECT title AS t FROM work WHERE title LIKE '%...' "
               "UNION SELECT work_raw FROM release WHERE work_raw LIKE '%...')",
        "reads": ("work", "release"),
        "why": "titles ending in an ASCII ellipsis, which is a listing page truncating a long name "
               "and the pipeline storing the truncation as the work. A published month keeps its "
               "row set, so a row shipped that way stays until the archive ages out."},
}


#: POPULATIONS A CAPTURE PASS WORKS FROM, as against questions with an expectation. A pass asking
#: what the PUBLISHED database is missing is asking about the compiled form, which is this store: it
#: used to be asked of `data/build/series.json`, which the store emits, so the answer went out
#: through a file and came back in. That also made the pass depend on a compile having written that
#: file, and on a fresh runner it had not, so the pass died on a missing path every time.
POPULATIONS = {
    # A WORK SERIALISED ON THE WEB THAT NO PRINT RUN COVERS. `shopquery` and `editions/capture` ask
    # this same question, and their docstrings have each claimed to be its one producer while both
    # held a copy of the loop. One query, asked by both.
    "works with a serialisation and no print edition": {
        "sql": "SELECT w.id AS id, w.title AS work, b.field AS author, o.platform AS platform,"
               " o.url AS url FROM work w"
               " JOIN offer o ON o.work = w.id"
               " LEFT JOIN work_byline b ON b.work = w.id"
               " WHERE NOT EXISTS (SELECT 1 FROM print_row p WHERE p.work = w.id)"
               " ORDER BY w.id, o.id",
        "reads": ("work", "offer", "print_row", "work_byline")},
    # EVERY WORK IN A GIVEN STATE, WITH WHAT A SHELF NEEDS TO SEARCH FOR IT. `ndl`, `bookwalker`
    # and `ndl_volumes` each read `series.json` and filtered it on `state` in Python, which is one
    # question written three times and a compile the pass could not say it needed. The state is
    # bound rather than interpolated: these run from a workflow argument.
    # HOW MANY VOLUMES THE CORPUS HOLDS OF EACH WORK, the most any of its print records states.
    # `bookwalker.py` asks the shop about a quiet series again only when this rises, since a
    # 完結巻 is a new volume and the shop's answer cannot change without one.
    # THE ROWS THE BACKFILL PASS FILLS, with the page a reader would open. One per row and not per
    # work: a GigaViewer work is still fetched once, since one series feed answers for all of it,
    # and マガポケ states access only on each episode's own page, so the pass needs every address.
    "incomplete attested rows": {
        "sql": "SELECT coalesce(w.title, release.work_raw) AS work, release.url AS url,"
               " release.platform AS platform,"
               " max(trim(coalesce(release.instalment, '')) = '') AS no_instalment,"
               " max(release.author IS NULL) AS no_author"
               " FROM release LEFT JOIN work w ON w.id = release.work"
               " WHERE " + INCOMPLETE + " AND release.url IS NOT NULL"
               " GROUP BY coalesce(w.title, release.work_raw), release.platform, release.url"
               " ORDER BY 1, 2",
        "reads": ("release", "release_access_mode", "work")},
    # THE ROWS `attested rows with no access state` COUNTS, by platform and by the date basis that
    # names the route which read them, so a route that never reads access shows as one line.
    "rows with no access state, by route": {
        "sql": "SELECT platform, basis, count(*) AS n, max(published) AS latest FROM release"
               " WHERE " + NO_ACCESS + " GROUP BY platform, basis ORDER BY n DESC",
        "reads": ("release", "release_access_mode")},
    "volumes held per work": {
        "sql": "SELECT w.title AS work, max(p.volumes) AS volumes"
               " FROM print_row p JOIN work w ON w.id = p.work"
               " WHERE p.volumes IS NOT NULL GROUP BY w.id ORDER BY w.id",
        "reads": ("print_row", "work")},
    "works in a state": {
        "sql": "SELECT w.id AS id, w.title AS work, b.field AS author, s.state AS state"
               " FROM work w JOIN work_state s ON s.work = w.id"
               " LEFT JOIN work_byline b ON b.work = w.id"
               " WHERE s.state = :state ORDER BY w.id",
        "reads": ("work", "work_state", "work_byline"),
        "params": ("state",)},
    # EVERY ATTESTED RELEASE WITH THE FIELDS A MOVED SELECTOR TAKES OUT. `adapters/fieldaudit.py`
    # decides whether a day's capture may be published, and it read `data/build/feed.json` from
    # inside a workflow until §13 stopped writing that file and the run died on the audit step. The
    # question is about the store's own rows and this is where the corpus's questions live.
    #
    # THE ACCESS COUNT COMES BACK AS A NUMBER, because what the audit asks is whether the row states
    # any access at all, and a join would return the row once per mode and make every count wrong.
    "attested releases and the fields a selector carries": {
        # THE ROUTE AS WELL AS THE PLATFORM, because a selector belongs to a route. コミックゼノン
        # is read by its own adapter, which states access on every row, and by the catch-all
        # resolver, which states it on none; asked per platform, that reads as a platform which has
        # stopped reading prices on most of its rows. `plat_slug` is which pass read the row.
        # AND THE SHAPE OF THE CAPTURE, which is one level below the route. コミックDAYS is read by
        # one route through two files: the platform's atom feed, which states a release and carries
        # no price, and the per-series feeds, which carry one on every row. `basis` is what the store
        # already records to tell those apart, `observed` against `bootstrap`.
        "sql": "SELECT r.id AS id, r.platform AS plat, r.plat_slug AS route, r.basis AS reading,"
               " r.instalment AS ep, r.author AS author, r.work_raw AS work,"
               " (SELECT count(*) FROM release_access_mode m WHERE m.release = r.id) AS access"
               " FROM release r WHERE r.provenance = 'attested' ORDER BY r.id",
        "reads": ("release", "release_access_mode")},
    # AND EVERY WORK THE CORPUS HOLDS, for the passes that need to answer "is this one of ours"
    # about a title arriving from outside. `sevenseas` keys its own lookup on the folded title and
    # so does `recon/bookwalker_shelf` on the author, and both were rebuilding that map from the
    # file each run.
    "works with their title and byline": {
        "sql": "SELECT w.id AS id, w.title AS work, b.field AS author FROM work w"
               " LEFT JOIN work_byline b ON b.work = w.id ORDER BY w.id",
        "reads": ("work", "work_byline")},
}


def population(db, name, **params):
    """The rows of a named population, as dicts keyed by the columns the query selects.

    A POPULATION MAY TAKE PARAMETERS AND THEY ARE BOUND, never interpolated. `works in a state` is
    asked with whichever state a workflow argument named, and a query built by concatenation would
    make the caller's argument part of the SQL.
    """
    spec = POPULATIONS[name]
    wanted = tuple(spec.get("params") or ())
    missing = [k for k in wanted if k not in params]
    if missing:
        raise TypeError(f"{name} needs {', '.join(missing)}")
    extra = [k for k in params if k not in wanted]
    if extra:
        raise TypeError(f"{name} takes no {', '.join(extra)}")
    cur = db.execute(spec["sql"], {k: params[k] for k in wanted})
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def all_asks():
    """Every ask, whatever shape its expectation has."""
    return {**QUESTIONS, **INVARIANTS, **BUDGETS}


def store_checks():
    """The asks `check.py` turns into invariants and budgets: those with an expectation."""
    return {**INVARIANTS, **BUDGETS}
