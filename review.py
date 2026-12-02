#!/usr/bin/env python3
"""An independent review against docs/REVIEW-RUBRIC.md, recorded for the exact code change it saw.

STANDING-INSTRUCTIONS §8a makes the review a step of every code change, in this repository and in
`yurarium.github.io`. This file is the bookkeeping that makes the step checkable:

    ./review.py brief  --repo DIR --out F       the reviewer's brief for the staged change: the
                                                rubric and the diff, nothing of the author's reasoning
    ./review.py record --repo DIR --raw R --report F
                                                record the review: R is the reviewer's own output, F
                                                the same with a disposition on every finding
    ./review.py status --repo DIR               whether the staged change has a recorded review
    ./review.py precommit                       git's pre-commit check (.githooks/pre-commit)
    ./review.py prepush                         git's pre-push check (.githooks/pre-push)
    ./review.py hook                            the Claude Code PreToolUse hook

WHAT A REVIEW IS KEYED ON: the code change, as a patch-id of the code files' diff against the
commit's parent, taken with `git patch-id --verbatim` so whitespace counts and line numbers do not.
The key is the diff, not the parent: a reviewed change rebased anywhere its diff comes out the
same keeps its key, and one whose diff changes on the new parent (other context lines, a conflict
resolved) gets a new key and needs its own review. Any edit to the code after the brief is a new
key too.

WHERE IT IS ENFORCED, AND WHAT IS OUT OF REACH.
  * pre-commit refuses a commit whose staged code change has no record. Inside git's hook the index
    is the commit's, however the commit was asked for.
  * pre-push refuses to publish any commit that changes code without a record, however that commit
    was made: --no-verify, amend, cherry-pick, commit-tree. It runs the review.py last published
    on the remote's main where there is one, so a change cannot switch off its own check.
  * The Claude Code hook refuses the common spellings of skipping those hooks and edits to
    .git/config or .git/hooks. It is wired in each clone's uncommitted .claude/settings.local.json
    and runs this working copy, so pre-push is the boundary that does not depend on it.
Out of reach: `git push --no-verify` spelled in a way the hook does not read (a variable, a script,
an alias), editing .githooks/pre-push or .githooks/review-push.sh, and a change to this file passing its own pre-commit
(pre-push, running the published copy, catches that one). This holds a cooperative author to the process.
It is not a defence against one determined to evade it, and it does not claim to be.

WHAT IT CANNOT KNOW is whether the review was any good. The rubric and the brief are what make it
good; this checks that one happened, on which change, and that every finding it returned was
answered.
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
RUBRIC = ROOT / "docs" / "REVIEW-RUBRIC.md"

#: The repositories the rule covers, by the GitHub path a remote names or the folder's own name.
COVERED = ("yurarium/yurison", "yurarium/yurarium.github.io")
COVERED_NAMES = ("yurison", "yurarium.github.io")

#: What counts as code, by suffix and by directory.
CODE_SUFFIXES = (".py", ".js", ".sh", ".sql", ".html", ".css")
CODE_DIRS = (".github/", ".githooks/")
NOT_CODE_DIRS = ("data/",)
#: Files with a data suffix that decide what runs or what a gate lets through: the stage manifests
#: name the commands the update runs, requirements pins what they import, and the duplicates
#: allow-list loosens a lint.
CODE_FILES = re.compile(r"adapters/stage-[^/]+\.yaml|requirements[^/]*\.txt|docs/duplicates-allowed\.yaml")

#: The answers a finding may get. Anything but `fixed` says why.
DISPOSITIONS = ("fixed", "not-a-fault", "deferred")

#: Every git call reads objects as push sends them. With replace refs honoured, `git replace
#: <unreviewed> <reviewed>` made the check read one commit while the push sent the other.
GIT_ENV = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1")

#: git's empty tree, the parent of a root commit.
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def _git(repo, *args, stdin=None):
    """git's answer, with paths unquoted: core.quotePath would C-quote a Japanese file name, and a
    suffix test on `"adapters/\\346\\227\\245.py"` read it as not code."""
    # AND NO COLOUR: with color.ui=always the patch fed to patch-id carried escape codes and
    # patch-id answered nothing, which refused every code commit.
    out = subprocess.run(["git", "-C", str(repo), "-c", "core.quotePath=false",
                          "-c", "color.ui=false", *args],
                         input=stdin, capture_output=True, text=True, env=GIT_ENV)
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout


def is_code(path):
    """Whether a repository path is code under the rule.

    THE SITE'S PAGES ARE DATA. kari/ holds the app (kari/src, and kari's own HTML, JS and CSS) and
    about six thousand generated pages under kari/work, kari/credit and the rest."""
    p = str(path)
    if any(p.startswith(d) for d in NOT_CODE_DIRS):
        return False
    if p.startswith("kari/"):
        rest = p[len("kari/"):]
        if "/" in rest and not rest.startswith("src/"):
            return False
    return (p.endswith(CODE_SUFFIXES) or any(p.startswith(d) for d in CODE_DIRS)
            or bool(CODE_FILES.fullmatch(p)))


def covered(repo):
    """Whether `repo` is one the rule covers: any remote naming it, or the folder's own name."""
    top = pathlib.Path(_git(repo, "rev-parse", "--show-toplevel").strip())
    return top.name in COVERED_NAMES or any(c in _git(repo, "remote", "-v") for c in COVERED)


#: How every diff here is taken: no renames, so a code file moved to a data path still shows as the
#: code it deleted; no external diff tool or textconv, so the patch is git's own.
DIFF = ("diff", "--no-renames", "--no-ext-diff", "--no-textconv")


def changed(repo, spec):
    """The paths a diff touches. `spec` is ["--cached"], ["--cached", base] or [parent, commit].
    NUL-separated, so no path is quoted or split."""
    return [p for p in _git(repo, *DIFF, "-z", "--name-only", *spec).split("\0") if p]


def _auto_merge(repo, a, b):
    """The tree git's own merge of `a` and `b` makes, conflict markers and all (exit 1 is a
    conflicted merge, which still writes its tree)."""
    out = subprocess.run(["git", "-C", str(repo), "merge-tree", "--write-tree", a, b],
                         capture_output=True, text=True, env=GIT_ENV)
    lines = out.stdout.split()
    if out.returncode not in (0, 1) or not lines:
        raise RuntimeError(f"git merge-tree {a} {b}: {out.stderr.strip()}")
    return lines[0]


def staged_spec(repo):
    """What the next commit changes. DURING A MERGE, only what it adds beyond git's own merge of
    the two sides: the sides' commits are reviewed on their own, and an evil merge is not."""
    try:
        merging = _git(repo, "rev-parse", "-q", "--verify", "MERGE_HEAD").strip()
    except RuntimeError:
        merging = ""
    if not merging:
        return ["--cached"]
    # BY SHA, AS AT PUSH: merge-tree writes its arguments into conflict markers, so "HEAD" here and
    # a sha in commit_spec gave a conflicted merge one key at commit and another at push.
    head = _git(repo, "rev-parse", "--verify", "HEAD^{commit}").strip()
    return ["--cached", _auto_merge(repo, head, merging)]


def commit_spec(repo, commit):
    """What `commit` changes: against its parent, against git's merge of its two parents, or
    against the empty tree for a root commit. A merge was not checked at all, and a merge built
    with commit-tree could carry any code past every hook."""
    parents = _git(repo, "rev-list", "--parents", "-n", "1", commit).split()[1:]
    if not parents:
        return [EMPTY_TREE, commit]
    if len(parents) == 2:
        return [_auto_merge(repo, parents[0], parents[1]), commit]
    return [parents[0], commit]


def code_key(repo, spec):
    """`(key, code_paths)` for the code in a diff, or `(None, [])` where it changes no code."""
    code = [p for p in changed(repo, spec) if is_code(p)]
    if not code:
        return None, []
    patch = _git(repo, *DIFF, "--binary", *spec, "--", *code)
    ids = _git(repo, "patch-id", "--verbatim", stdin=patch).split()
    if not ids:
        raise RuntimeError("git patch-id returned nothing for a non-empty code diff")
    return ids[0], code


def _store(repo):
    common = pathlib.Path(_git(repo, "rev-parse", "--git-common-dir").strip())
    if not common.is_absolute():
        common = pathlib.Path(repo) / common
    return common / "review"


def _write(path, text):
    """Write whole or not at all: a temporary file renamed over the target."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


#: THE RECORD FORMAT THIS COPY WRITES. Format 2 is the one whose findings say whether they block.
#: A record with no `format` was written by a copy before that, and it was sound under the rule it
#: was written under: a reviewed commit not yet pushed, or a rebase that keeps its patch-id, would
#: otherwise be refused as unreviewed. Told by what the writer wrote, not by when, because an older
#: copy goes on writing the old shape wherever it is still checked out.
RECORD_FORMAT = 2


def problems(report, before_blocking=False):
    """What is wrong with a reviewer's report as answered by the author. Empty means recordable.
    `before_blocking` reads a record of a format before 2, whose findings need not say."""
    out = []
    if not isinstance(report, dict):
        return ["the report is not a mapping"]
    if not re.fullmatch(r"[0-9a-f]{40}", str(report.get("key") or "")):
        out.append("the report names no `key`; copy it from the brief the reviewer was given")
    if not str(report.get("reviewer") or "").strip():
        out.append("the report names no reviewer (who, or which agent, with what context)")
    for k in ("findings", "clean", "not_applicable"):
        if not isinstance(report.get(k), list):
            out.append(f"`{k}` is missing; the rubric asks the reviewer for it, empty or not")
    for i, f in enumerate(report.get("findings") or []):
        where = f"finding {i + 1}"
        if not isinstance(f, dict):
            out.append(f"{where} is not a mapping")
            continue
        for k in ("rubric", "where", "problem"):
            if not str(f.get(k) or "").strip():
                out.append(f"{where} has no `{k}`")
        if not isinstance(f.get("blocking"), bool) and not (before_blocking
                                                            and "blocking" not in f):
            out.append(f"{where} does not say whether it blocks (`blocking: true` where this "
                       "change introduces or worsens the fault, `false` where it was there before)")
        d = f.get("disposition")
        if d not in DISPOSITIONS:
            out.append(f"{where} has disposition {d!r}; it must be one of {DISPOSITIONS}")
        elif d != "fixed" and not str(f.get("note") or "").strip():
            out.append(f"{where} is `{d}` and says nothing about why")
        elif d == "deferred" and f.get("blocking") is True:
            # A FAULT THIS CHANGE BRINGS IS NOT BACKLOG. Deferring is for what was there before.
            out.append(f"{where} blocks and is deferred; a fault this change introduces is fixed, "
                       "or shown not to be one")
    return out


def _ids(report):
    """The findings of a report as a multiset of `(rubric, where, problem)`. WHOLE FINDINGS, COUNTED:
    keyed on (rubric, where) alone, two different findings at one place were one, and the answered
    copy could drop either. `blocking` is the reviewer's call and part of the finding, so an
    answered copy that turns a blocking finding into a non-blocking one leaves it unanswered."""
    import collections
    return collections.Counter(
        (str(f.get("rubric")).strip(), str(f.get("where")).strip(), str(f.get("problem")).strip(),
         f.get("blocking"))
        for f in (report.get("findings") or []) if isinstance(f, dict))


def raw_problems(raw, key, before_blocking=False):
    """What is wrong with the reviewer's own report, before any answer is read against it."""
    if not isinstance(raw, dict):
        return ["the reviewer's own report is not a mapping"]
    out = []
    if raw.get("key") != key:
        out.append("the reviewer's report and the answered one name different changes")
    if not isinstance(raw.get("findings"), list):
        out.append("the reviewer's report has no `findings` list, so nothing can be read against it")
    else:
        for i, f in enumerate(raw["findings"]):
            if not isinstance(f, dict) or not all(str(f.get(k) or "").strip()
                                                 for k in ("rubric", "where", "problem")):
                out.append(f"the reviewer's finding {i + 1} has no rubric, place or problem")
            elif not isinstance(f.get("blocking"), bool) and not (before_blocking
                                                                and "blocking" not in f):
                out.append(f"the reviewer's finding {i + 1} does not say whether it blocks")
    return out


def _unanswered(raw, report):
    """The reviewer's findings the answered copy does not carry, counting duplicates."""
    return _ids(raw) - _ids(report)


def _spec(repo, commit=None):
    return commit_spec(repo, commit) if commit else staged_spec(repo)


def earlier(repo, keys):
    """The findings of earlier reviews of this change and how each was answered, as brief text.

    A FRESH REVIEWER DOES NOT KNOW WHAT WAS DECIDED. Each round of the 2026-12-02 review of the
    remaining route was a new agent, and one point, already answered with its reason, came back in
    three rounds. Earlier rounds are the same change and are not the author's reasoning about it:
    a reviewer may challenge an answer, and should say why rather than raise the point again.
    A key with no record raises, so a brief cannot claim history it does not hold.
    """
    lines = []
    for k in keys:
        try:
            held = json.loads((_store(repo) / f"{k}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise ValueError(f"no record of an earlier review {k[:12]}; name a recorded key")
        for f in (held.get("report") or {}).get("findings") or []:
            lines.append(f"- {f.get('rubric')} at {f.get('where')}: "
                         f"{' '.join(str(f.get('problem')).split())}")
            lines.append(f"  answered `{f.get('disposition')}`"
                         f"{' (blocking)' if f.get('blocking') else ''}: "
                         f"{' '.join(str(f.get('note') or '').split()) or 'fixed'}")
    return lines


def brief(repo, commit=None, prior=()):
    """The reviewer's whole input for the staged change, or for `commit` against its parent, kept
    so a record can show it was given. A commit is briefed where it was made without one: an amend,
    a cherry-pick, a merge. `prior` names earlier reviews of the same change by their keys."""
    spec = _spec(repo, commit)
    key, code = code_key(repo, spec)
    if not key:
        raise ValueError("the change touches no code, so it needs no review")
    history = earlier(repo, prior)
    text = "\n".join([
        f"# Review brief for change {key} in {pathlib.Path(repo).name}",
        "",
        "You are reviewing a change you did not write, against the rubric below. You have the",
        "rubric and the diff and nothing of the author's reasoning, on purpose. Read the files the",
        "diff touches in the repository, and their callers, as far as you need to. Try to find what",
        "is wrong; do not confirm what looks right. Answer every rubric item the change could touch.",
        "Mark each finding `blocking: true` where this diff introduces the fault or makes it worse,",
        "and `blocking: false` where it was there before in the same form. Judge that honestly in",
        "both directions. Only a blocking finding stops the commit; the others go to the backlog.",
        f"Return the findings in the shape the rubric's last section gives, with `key: {key}`.",
        "",
        f"Code files changed: {', '.join(code)}",
        f"All files changed: {', '.join(changed(repo, spec))}",
        "",
        *(["## Earlier reviews of this change", "",
           "What earlier rounds found and how each was answered. Challenge an answer you think is",
           "wrong and say why; do not raise an answered point again without one.", "",
           *history, ""] if history else []),
        "## Rubric",
        "",
        RUBRIC.read_text(encoding="utf-8"),
        "",
        "## Diff",
        "",
        "```diff",
        _git(repo, *DIFF, *spec),
        "```",
    ])
    _write(_store(repo) / "briefs" / f"{key}.md", text)
    return text


def record(repo, report, raw, commit=None):
    """Record a review of the staged change, or of `commit`. `raw` is the reviewer's own report;
    `report` is the same with the author's dispositions. Raises ValueError, writing nothing, where
    they do not agree, where a finding is unanswered, or where the review was of another change."""
    bad = problems(report)
    if not bad:
        bad += raw_problems(raw, report.get("key"))
    if not bad:
        # EVERY FINDING THE REVIEWER RETURNED IS ANSWERED. The answered copy is the author's, and
        # a finding dropped from it would otherwise leave no trace.
        missing = _unanswered(raw, report)
        if missing:
            bad.append(f"{sum(missing.values())} finding(s) the reviewer returned are not answered: "
                       + "; ".join(f"{r} at {w}" for r, w, *_ in sorted(missing, key=str)))
    if bad:
        raise ValueError("; ".join(bad))
    key, code = code_key(repo, _spec(repo, commit))
    if report["key"] != key:
        raise ValueError(f"the review was of change {report['key'][:12]} and this change is "
                         f"{str(key)[:12]}; anything changed after the brief needs a new brief "
                         "and a new review")
    if not (_store(repo) / "briefs" / f"{key}.md").exists():
        raise ValueError(f"no brief was written for change {key[:12]}; run `review.py brief`")
    at = _store(repo) / f"{key}.json"
    _write(at, json.dumps({
        "key": key, "format": RECORD_FORMAT, "paths": code,
        "rubric": _git(ROOT, "hash-object", str(RUBRIC)).strip(),
        "recorded": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "raw": raw, "report": report}, ensure_ascii=False, indent=1))
    return at


def is_reviewed(repo, key):
    """Whether a sound record exists for this change: its brief, a raw report and an answered one
    that agree, every finding answered. A record file written by hand is checked as strictly as
    `record` would have."""
    try:
        held = json.loads((_store(repo) / f"{key}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    report, raw = held.get("report"), held.get("raw")
    old = held.get("format", 1) < RECORD_FORMAT
    return (held.get("key") == key and isinstance(report, dict) and report.get("key") == key
            and (_store(repo) / "briefs" / f"{key}.md").exists()
            and not problems(report, old) and not raw_problems(raw, key, old)
            and not _unanswered(raw, report))


def reviewed(repo):
    """`(ok, why)`: whether the staged change may be committed under the rule."""
    if not covered(repo):
        return True, "not a repository the rule covers"
    key, code = code_key(repo, staged_spec(repo))
    if not key:
        return True, "no code in this commit"
    if is_reviewed(repo, key):
        return True, f"change {key[:12]} was reviewed"
    return False, (f"change {key[:12]} touches code ({', '.join(code[:5])}"
                   f"{' and more' if len(code) > 5 else ''}) and has no recorded review")


INSTRUCTIONS = ("STANDING-INSTRUCTIONS §8a: every code change is reviewed against "
                "docs/REVIEW-RUBRIC.md by an independent reviewer before it is committed. Stage the "
                "change, run `review.py brief --repo <repo> --out <file>`, give that brief alone to "
                "a fresh reviewer (with `--prior <key>` for each earlier review of the same change), answer "
                "every finding, then `review.py record --repo <repo> "
                "--raw <reviewer's file> --report <answered file>` and commit the same change. "
                "A commit made without that (an amend, a cherry-pick, a merge) is briefed and "
                "recorded with `--commit <rev>`.")


def precommit(repo="."):
    """git's pre-commit check. Fails closed: anything it cannot answer refuses the commit."""
    try:
        ok, why = reviewed(repo)
    except Exception as e:                                      # noqa: BLE001
        ok, why = False, f"review.py could not assess this commit ({type(e).__name__}: {e})"
    if ok:
        return 0
    print(f"review: {why}.\n{INSTRUCTIONS}", file=sys.stderr)
    return 1


def published(repo, remote):
    """The commits the remote itself advertises and this clone has. ASKED OF THE REMOTE: the
    local refs/remotes/* are written by fetch and update-ref alike, and a gate that excluded them
    trusted whatever an author had moved there. Raises when the remote cannot be asked."""
    tips = {line.split()[0] for line in _git(repo, "ls-remote", remote).splitlines() if line.strip()}
    have = []
    for sha in sorted(tips):
        try:
            _git(repo, "cat-file", "-e", f"{sha}^{{commit}}")
            have.append(sha)
        except RuntimeError:
            pass                                   # not here, so nothing here descends from it
    return have


def unreviewed(repo, local, seen=()):
    """The commits `local` would publish that the remote does not already have and that change
    code with no record. Merges included, judged on what they add beyond git's own merge of their
    parents. `seen` is what `published` found; a commit already there was checked when it went."""
    span = [local, "--not", *seen] if seen else [local]
    out = []
    for c in _git(repo, "rev-list", *span).split():
        key, _code = code_key(repo, commit_spec(repo, c))
        if key and not is_reviewed(repo, key):
            out.append(c)
    return out


def prepush(stdin, repo=".", remote="origin"):
    """git's pre-push check over every commit being published. `remote` is git's first argument
    to the hook, the remote's name or URL. Fails closed, and so when the remote cannot be asked."""
    try:
        if not covered(repo):
            return 0
        bad, seen = [], None
        for line in (stdin or "").splitlines():
            parts = line.split()
            if len(parts) == 4 and parts[1] != "0" * 40:
                if seen is None:
                    seen = published(repo, remote)
                bad += unreviewed(repo, parts[1], seen)
    except Exception as e:                                      # noqa: BLE001
        print(f"review: could not assess this push ({type(e).__name__}: {e})", file=sys.stderr)
        return 1
    if not bad:
        return 0
    print("review: these commits change code and have no recorded review:", file=sys.stderr)
    for c in bad:
        print(f"  {_git(repo, 'log', '-1', '--format=%h %s', c).strip()}", file=sys.stderr)
    print(INSTRUCTIONS, file=sys.stderr)
    return 1


# ── The Claude Code hook ────────────────────────────────────────────────────────────────────────

#: Words that would skip git's hooks, read case-blind because git's config keys are.
_HOOKS_KEY = re.compile(r"hooks?path", re.I)
_SKIP_FLAG = re.compile(r"--no-veri(?:f|fy)?$")
_READ_ONLY = ("--get", "--get-all", "--get-regexp", "--list", "-l", "--show-origin")


def _words(command):
    """shlex words with shell operators split off even without spaces round them: `x|git`."""
    lexer = shlex.shlex(command or "", posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:
        return (command or "").split()


def bypasses(command):
    """Why `command` would commit or push past git's hooks, or None. A best-effort reading of the
    common spellings; pre-push is the backstop for what it misses, and the docstring says what
    neither reaches."""
    words = _words(command)
    for w in words:
        # A QUOTED COMMAND IS READ TOO: `bash -c 'git commit --no-verify'`.
        if " " in w.strip() and w.strip() != (command or "").strip():
            inner = bypasses(w)
            if inner:
                return inner
    # A HOOKS-PATH CHANGE, read one shell command at a time: a `config` write, a `-c` or
    # `--config-env` override, or a GIT_CONFIG_* variable. A read of the setting (`--get`, `--list`)
    # in the same command is not a change, and a read in an earlier command clears nothing.
    segment = []
    for w in words + [";"]:
        if w not in ("&&", "||", ";", "|", "&"):
            segment.append(w)
            continue
        for i, x in enumerate(segment):
            if not _HOOKS_KEY.search(x):
                continue
            before = segment[:i]
            if (x.upper().startswith("GIT_CONFIG") or (before and before[-1] in ("-c",))
                    or any(b.startswith("--config-env") for b in before + [x])
                    or ("config" in before and not any(r in before for r in _READ_ONLY))):
                return "it changes or overrides the hooks path, which is where the review check runs"
        if any(x.upper().startswith("GIT_CONFIG_") for x in segment) and \
                "HOOK" in " ".join(segment).upper():
            return "it sets git config through GIT_CONFIG_* variables near a hooks setting"
        # A SHELL WRITE TO .git/config: `>> .git/config`, `tee -a .git/config`.
        if any(re.search(r"(^|/)\.git/config$", x) for x in segment) and \
                any(x in (">", ">>", "tee", "sed", "perl", "dd", "cp", "mv") for x in segment):
            return "it writes to .git/config, which decides whether git's hooks run"
        segment = []
    # AN ALIAS DEFINED TO SKIP THE HOOKS, as a `-c alias.X=...` value or in config.
    for i, w in enumerate(words):
        value = words[i + 1] if w == "-c" and i + 1 < len(words) else (w[2:] if w.startswith("-c")
                                                                         else "")
        if value.lower().startswith("alias.") and re.search(r"--no-veri|\s-[A-Za-z]*n", value):
            return "it defines an alias that skips git's hooks"
    # A HOOK MADE NON-EXECUTABLE IS SKIPPED BY GIT with only a hint.
    if "chmod" in words and any(re.search(r"(^|/)(\.githooks|\.git/hooks)/", w) for w in words) \
            and any(re.fullmatch(r"[ugoa]*-[rwx]*x[rwx]*|0?[0-7]?[0-6][0-6][0-6]", w) for w in words):
        return "it makes a git hook non-executable, and git then skips it"
    state, takes_value = "out", False
    for raw in words:
        w = raw.strip("()")
        if w in ("&&", "||", ";", "|", "&", "(", ")"):
            state, takes_value = "out", False
            continue
        if takes_value:
            takes_value = False
            continue
        if state == "out":
            if os.path.basename(w) == "git":
                state = "git"
            continue
        if state == "git":
            if w == "-c":
                takes_value = True
            elif w in ("-C", "--git-dir", "--work-tree"):
                takes_value = True
            elif w in ("commit", "push", "merge", "am", "cherry-pick", "rebase", "revert"):
                state = w
            elif w.startswith("-c") and "alias." in w and "no-verify" in w:
                return "it defines an alias that skips git's hooks"
            elif not w.startswith("-"):
                state = "out"
            continue
        if _SKIP_FLAG.match(w):
            return f"`{w}` skips git's hooks, which is where the review check runs"
        if state == "commit" and re.fullmatch(r"-[A-Za-z]+", w) and "n" in w[1:] \
                and not w[1:].startswith(("m", "F", "C", "c")):
            return f"`{w}` skips git's pre-commit hook, which is where the review check runs"
        if w in ("-m", "-F", "-C", "-c", "--message", "--file", "--author", "--date"):
            takes_value = True
    return None


def edits_git_internals(path):
    """Whether a file tool's target is .git/config or a file under .git/hooks."""
    p = str(path or "").replace("\\", "/")
    return bool(re.search(r"(^|/)\.git/(config$|hooks/)", p))


def hook(stdin):
    """The Claude Code PreToolUse hook. Fails closed on what it cannot read: input that is not the
    JSON it expects is searched as text."""
    if isinstance(stdin, bytes):
        stdin = stdin.decode("utf-8", errors="replace")
    command, target = None, None
    try:
        call = json.loads(stdin or "{}")
        if isinstance(call, dict) and isinstance(call.get("tool_input"), dict):
            command = call["tool_input"].get("command")
            target = call["tool_input"].get("file_path") or call["tool_input"].get("notebook_path")
        elif isinstance(call, dict) and "tool_input" in call:
            command = json.dumps(call["tool_input"])         # an unexpected shape is read as text
    except ValueError:
        pass
    if target is not None and edits_git_internals(target):
        why = "it edits .git/config or a file under .git/hooks, which decide whether git's hooks run"
    else:
        if not isinstance(command, str):
            command = str(stdin or "") if target is None else ""
        low = command.lower()
        if not any(w in low for w in ("commit", "push", "hookspath", "hooks", "git_config",
                                       "git/config", "config-env", "merge", "cherry-pick",
                                       "rebase")):
            return 0, ""
        why = bypasses(command)
    if not why:
        return 0, ""
    return 0, json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"Refused: {why}. {INSTRUCTIONS}"}})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("brief", "record", "status"):
        p = sub.add_parser(name)
        p.add_argument("--repo", default=".")
        if name == "record":
            p.add_argument("--raw", required=True, help="the reviewer's own report, as YAML")
            p.add_argument("--report", required=True, help="the same, answered, as YAML")
        if name == "brief":
            p.add_argument("--out", default=None)
            p.add_argument("--prior", action="append", default=[], metavar="KEY",
                           help="an earlier review of this change, by its recorded key")
        if name in ("brief", "record"):
            p.add_argument("--commit", default=None,
                           help="review this commit against its parent instead of the staged change")
    sub.add_parser("precommit")
    pp = sub.add_parser("prepush")
    pp.add_argument("remote", nargs="?", default="origin")
    sub.add_parser("hook")
    a = ap.parse_args(argv)

    if a.cmd == "hook":
        code, out = hook(sys.stdin.buffer.read())
        if out:
            print(out)
        return code
    if a.cmd == "precommit":
        return precommit(".")
    if a.cmd == "prepush":
        return prepush(sys.stdin.read(), ".", a.remote)
    repo = _git(a.repo, "rev-parse", "--show-toplevel").strip()
    if a.cmd == "brief":
        try:
            text = brief(repo, a.commit, a.prior)
        except ValueError as e:
            print(e)
            return 1
        if a.out:
            pathlib.Path(a.out).write_text(text, encoding="utf-8")
            print(a.out)
        else:
            print(text)
        return 0
    if a.cmd == "status":
        ok, why = reviewed(repo)
        print(("reviewed: " if ok else "NOT reviewed: ") + why)
        return 0 if ok else 1
    import yaml
    report = yaml.safe_load(pathlib.Path(a.report).read_text(encoding="utf-8"))
    raw = yaml.safe_load(pathlib.Path(a.raw).read_text(encoding="utf-8"))
    try:
        at = record(repo, report, raw, a.commit)
    except ValueError as e:
        print(f"refused: {e}")
        return 1
    print(f"recorded {at}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
