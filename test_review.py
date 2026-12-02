#!/usr/bin/env python3
"""review.py: a code change needs a recorded review before it is committed or published.

COVERS = ['review.py', '.githooks/review-push.sh', 'docs/REVIEW-RUBRIC.md']

THE RULE UNDER TEST is STANDING-INSTRUCTIONS §8a. Tested with real `git commit`s and a real pre-push
check in temporary repositories, because two independent reviews of this file got unreviewed code
past earlier versions in more than a dozen ways: staging and committing in one command, a pathspec,
`-a`, a subshell, `sh -c`, a `$VAR` directory, a Japanese file name, a lowercase hooks key, an
operator with no spaces, a full path to git, an abbreviated `--no-verify`, an alias, GIT_CONFIG_*
variables, cherry-pick and commit-tree. Each is here.
"""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "adapters"))
import testkit                                                          # noqa: E402

_spec = importlib.util.spec_from_file_location("review", HERE / "review.py")
review = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(review)

#: The hook setting's name, built so this file does not trip the hook it tests.
HP = "core." + "hooksPath"
NV = "--no-" + "verify"


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def _repo(at, origin=None, publish=()):
    """A covered clone with its hooks in place. ITS REMOTE IS A LOCAL BARE REPOSITORY whose path
    names the pipeline, so the push check can ask it what it has without the network. `publish`
    names files of this directory to commit into the base, as the published review.py is."""
    bare = pathlib.Path(at) / "yurarium" / "yurison.git"
    if origin is None:
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    at = pathlib.Path(at) / "repo"
    at.mkdir()
    hooks = at.parent / "hooks"
    hooks.mkdir()
    (hooks / "pre-commit").write_text(
        f"#!/bin/sh\nexec {sys.executable} {HERE / 'review.py'} precommit\n")
    (hooks / "pre-commit").chmod(0o755)
    for args in (["init", "-q"], ["config", "user.email", "t@example.test"],
                 ["config", "user.name", "t"], ["remote", "add", "origin", origin or str(bare)]):
        _git(at, *args)
    for name in publish:
        (at / name).write_text((HERE / name).read_text())
    (at / "a.py").write_text("x = 1\n")
    (at / "data").mkdir()
    (at / "data" / "d.yaml").write_text("a: 1\n")
    _git(at, "add", "-A")
    _git(at, "commit", "-qm", "base")                           # before the hook is installed
    if origin is None:
        _git(at, "push", "-q", "origin", "HEAD:refs/heads/main")
    _git(at, "config", HP, str(hooks))
    return at


def _commit(repo, shell):
    """Run a shell command in `repo` and say whether it moved HEAD."""
    before = _git(repo, "rev-parse", "HEAD").stdout
    subprocess.run(shell, shell=True, cwd=str(repo), capture_output=True, text=True,
                   env={"PATH": "/usr/bin:/bin", "HOME": str(repo.parent), "R": str(repo)})
    return _git(repo, "rev-parse", "HEAD").stdout != before


def _review(repo, findings=()):
    """Brief the staged change and record a review of it, as §8a does."""
    review.brief(repo)
    key, _ = review.code_key(repo, ["--cached"])
    raw = {"key": key, "reviewer": "a fresh agent given the brief alone", "findings": list(findings),
           "clean": [], "not_applicable": []}
    answered = dict(raw, findings=[dict(f, disposition="fixed") for f in findings])
    return review.record(repo, answered, raw)


def main(s):
    # ── what is code ─────────────────────────────────────────────────────────────────────────
    s.check(review.is_code("adapters/x.py") and review.is_code("kari/src/20-app.js"),
            "Python and the site's source are code")
    s.check(review.is_code("kari/index.html") and review.is_code(".github/workflows/update.yml"),
            "and so are the site's own page and a workflow")
    s.check(not review.is_code("kari/work/w00001/index.html"),
            "but a generated page is data: a site publish is not a code change")
    s.check(not review.is_code("data/names/titles.yaml") and not review.is_code("README.md"),
            "nor is data or prose")

    # ── a report answers every finding the reviewer returned ─────────────────────────────────
    key0 = "0" * 40
    clean = {"key": key0, "reviewer": "r", "findings": [], "clean": [], "not_applicable": []}
    s.eq(review.problems(clean), [], "a clean review naming its change and reviewer is a report")
    s.check(review.problems(dict(clean, key=None)), "one naming no change is not")
    s.check(review.problems({k: v for k, v in clean.items() if k != "clean"}),
            "nor one leaving out what the reviewer found clean")
    s.check(review.problems(dict(clean, findings=[{"rubric": "R1", "where": "a.py:1",
                                                   "problem": "p", "disposition": "deferred"}])),
            "a finding deferred without saying why is refused")

    # ── a finding says whether it blocks, and only one that does not may wait ──────────────
    f0 = {"rubric": "R1", "where": "a.py:1", "problem": "p", "note": "older than this change"}
    s.check(review.problems(dict(clean, findings=[dict(f0, disposition="deferred")])),
            "a finding that does not say whether it blocks is refused")
    s.check(review.problems(dict(clean, findings=[dict(f0, disposition="deferred", blocking=True)])),
            "a blocking finding cannot be deferred: what this change brings is fixed")
    s.eq(review.problems(dict(clean, findings=[dict(f0, disposition="deferred", blocking=False)])),
         [], "while one that was there before goes to the backlog with its reason")
    s.eq(review.problems(dict(clean, findings=[dict(f0, disposition="fixed", blocking=True)])),
         [], "and a blocking finding fixed is answered")
    raw0 = dict(clean, findings=[dict(f0, blocking=True)])
    s.check(review.raw_problems(dict(raw0, findings=[f0]), key0),
            "the reviewer's own finding must say whether it blocks")
    s.eq(sum(review._unanswered(raw0, dict(clean, findings=[dict(f0, blocking=False,
                                                                 disposition="deferred")])).values()),
         1, "an answer that turns the reviewer's blocking finding into a non-blocking one leaves it "
         "unanswered")

    with tempfile.TemporaryDirectory() as d:
        repo = _repo(d)
        (repo / "data" / "d.yaml").write_text("a: 2\n")
        s.check(_commit(repo, "git add -A && git commit -qm data"), "a data-only commit goes through")

        # ── every way of committing unreviewed code is refused ─────────────────────────────
        (repo / "a.py").write_text("x = 2\n")
        for how in ("git add -A && git commit -qm x", "git commit -qam x",
                    "git commit -qm x a.py", "(cd \"$R\" && git commit -qam x)",
                    "sh -c 'git commit -qam x'", "cd $R && git commit -qam x"):
            s.check(not _commit(repo, how), f"unreviewed code is refused: {how}")
        (repo / "adapters").mkdir()
        (repo / "adapters" / "日本.py").write_text("y = 1\n")
        s.check(not _commit(repo, "git add -A && git commit -qm x"),
                "and so is a code file with a Japanese name, which git would otherwise quote")
        (repo / "adapters" / "日本.py").unlink()

        # ── the reviewed change goes through, and only that change ─────────────────────────
        _git(repo, "add", "-A")
        _review(repo, [{"rubric": "R4", "where": "a.py:1", "problem": "a guard after its exit",
                        "blocking": True}])
        key1, _ = review.code_key(repo, ["--cached"])
        text = review.brief(repo, prior=[key1])
        s.check("## Earlier reviews of this change" in text and "a guard after its exit" in text,
                "a brief naming an earlier review carries its findings and their answers")
        s.check("## Earlier reviews" not in review.brief(repo),
                "and one naming none carries no such section")
        s.raises(ValueError, lambda: review.brief(repo, prior=["f" * 40]),
                 "an earlier review that was never recorded is refused, not left out")

        # A RECORD FROM BEFORE THE RULE STILL COUNTS. Findings say whether they block from record
        # format 2; a record an older copy wrote has no format and was sound when written.
        import json as _json
        at = review._store(repo) / f"{key1}.json"
        held = _json.loads(at.read_text())
        for side in ("raw", "report"):
            for f in held[side]["findings"]:
                f.pop("blocking")
        at.write_text(_json.dumps(held))
        s.check(not review.is_reviewed(repo, key1),
                "a record of the current format whose findings do not say whether they block is not "
                "a review")
        held.pop("format")
        held["recorded"] = "2026-12-04T12:00:00+00:00"
        at.write_text(_json.dumps(held))
        s.check(review.is_reviewed(repo, key1),
                "while one an older copy wrote, with no format, is, whenever it was written")
        _review(repo, [{"rubric": "R4", "where": "a.py:1", "problem": "a guard after its exit",
                        "blocking": True}])
        review.brief(repo)
        (repo / "a.py").write_text("x = 3\n")
        s.check(not _commit(repo, "git add -A && git commit -qm x"),
                "an edit after the review, staged and committed in one command, is refused")
        (repo / "a.py").write_text("x = 2\n")
        s.check(_commit(repo, "git add -A && git commit -qm reviewed"),
                "while the change the review saw commits")

        # ── a record binds the change its brief showed, and every finding in it ─────────────
        (repo / "a.py").write_text("x = 4\n")
        _git(repo, "add", "-A")
        review.brief(repo)
        briefed, _ = review.code_key(repo, ["--cached"])
        f1 = {"rubric": "R1", "where": "a.py:1", "problem": "p", "blocking": True}
        f2 = {"rubric": "R2", "where": "a.py:1", "problem": "q", "blocking": False}
        raw = dict(clean, key=briefed, findings=[f1, f2])
        # WELL-FORMED, SO THE REFUSAL IS FOR THE DROP. With findings that failed an earlier check
        # this passed while the message it builds raised on the finding's shape.
        for answered, what in (([dict(f1, disposition="fixed")], "dropped from the answers"),
                               ([dict(f1, disposition="fixed"),
                                 dict(f2, blocking=True, disposition="fixed")],
                                "answered as though the reviewer had called it blocking")):
            try:
                review.record(repo, dict(raw, findings=answered), raw)
                s.check(False, f"a finding the reviewer returned cannot be {what}")
            except ValueError as e:
                s.check("not answered: R2 at a.py:1" in str(e),
                        f"a finding the reviewer returned cannot be {what}, and the refusal names it")
        (repo / "a.py").write_text("x = 5\n")
        _git(repo, "add", "-A")
        try:
            review.record(repo, dict(clean, key=briefed), dict(clean, key=briefed))
            s.check(False, "a review of one change is refused for another")
        except ValueError:
            s.check(True, "a review of one change is refused for another")
        now, _ = review.code_key(repo, ["--cached"])
        s.check(not (review._store(repo) / f"{now}.json").exists(), "and nothing is recorded")
        (review._store(repo) / f"{now}.json").write_text("")
        s.eq(review.reviewed(repo)[0], False, "an empty record file is no record")

        # ── pre-push catches a commit made by any route ─────────────────────────────────────
        _git(repo, "reset", "-q", "--hard")
        base = _git(repo, "rev-parse", "HEAD").stdout.strip()
        (repo / "a.py").write_text("x = 6\n")
        _git(repo, "add", "-A")
        tree = _git(repo, "write-tree").stdout.strip()
        made = _git(repo, "commit-tree", tree, "-p", base, "-m", "plumbing").stdout.strip()
        _git(repo, "update-ref", "HEAD", made)
        line = f"refs/heads/main {made} refs/heads/main {base}\n"
        s.eq(review.unreviewed(repo, made, [base]), [made],
             "a commit made with commit-tree, past pre-commit, is caught before it is published")
        s.eq(review.prepush(line, repo), 1, "and the push is refused")
        _git(repo, "reset", "-q", "--soft", base)
        _review(repo)
        s.eq(review.unreviewed(repo, made, [base]), [], "once that change is reviewed it may go")
        s.eq(review.prepush(line, repo, str(pathlib.Path(d) / "nowhere.git")), 1,
             "a push whose remote cannot be asked what it has is refused")

        # ── a review survives a rebase over data, where the diff comes out the same ────────
        key_made, _ = review.code_key(repo, [base, made])
        (repo / "data" / "d.yaml").write_text("a: 9\n")
        _git(repo, "reset", "-q", "--hard", base)
        _git(repo, "add", "-A")
        (repo / "data" / "d.yaml").write_text("a: 9\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "data moved on")
        data_tip = _git(repo, "rev-parse", "HEAD").stdout.strip()
        (repo / "a.py").write_text("x = 6\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "the same code change on the new data")
        tip = _git(repo, "rev-parse", "HEAD").stdout.strip()
        s.eq(review.code_key(repo, [data_tip, tip])[0], key_made,
             "the same code change over new data is the same change, and keeps its review")

    with tempfile.TemporaryDirectory() as d:
        repo = _repo(d)
        base = _git(repo, "rev-parse", "HEAD").stdout.strip()
        # ── a pathspec commit is judged on what it commits, not on what is staged ───────────
        (repo / "a.py").write_text("x = 7\n")
        _git(repo, "add", "a.py")
        (repo / "data" / "d.yaml").write_text("a: 7\n")
        s.check(_commit(repo, "git commit -qm data-only data/d.yaml"),
                "committing only a data path goes through though unreviewed code is staged")
        _git(repo, "reset", "-q", "--hard")

        # ── a code file moved out of code is still a code change ───────────────────────────
        _git(repo, "mv", "a.py", "data/a.txt")
        s.eq(review.code_key(repo, ["--cached"])[1], ["a.py"],
             "a .py moved into data/ shows as the code it deletes")
        _git(repo, "reset", "-q", "--hard")

        # ── a merge is checked on what it adds beyond git's own merge ──────────────────────
        _git(repo, "checkout", "-qb", "side")
        (repo / "data" / "d.yaml").write_text("a: side\n")
        _git(repo, "commit", "-qam", "side data")
        side = _git(repo, "rev-parse", "HEAD").stdout.strip()
        _git(repo, "checkout", "-q", "-")
        (repo / "data" / "d.yaml").write_text("a: side\n")
        (repo / "a.py").write_text("x = 8\n")
        _git(repo, "add", "-A")
        tree = _git(repo, "write-tree").stdout.strip()
        merge = _git(repo, "commit-tree", tree, "-p", base, "-p", side, "-m", "evil").stdout.strip()
        s.eq(review.unreviewed(repo, merge, [base]), [merge],
             "a merge built with commit-tree carrying new code is caught at push")
        _git(repo, "reset", "-q", "--hard")
        clean_merge = _git(repo, "commit-tree", _git(repo, "rev-parse", f"{side}^{{tree}}").stdout.strip(),
                           "-p", base, "-p", side, "-m", "clean").stdout.strip()
        s.eq(review.unreviewed(repo, clean_merge, [base]), [],
             "while a merge that adds nothing beyond git's own merge needs no review")

        # ── a conflicted merge has the same key at commit as at push ───────────────────────
        start = _git(repo, "symbolic-ref", "--short", "HEAD").stdout.strip()
        _git(repo, "checkout", "-qb", "left", base)
        (repo / "a.py").write_text("x = 'left'\n")
        _git(repo, "commit", "-qam", "left", NV)
        _git(repo, "checkout", "-qb", "right", base)
        (repo / "a.py").write_text("x = 'right'\n")
        _git(repo, "commit", "-qam", "right", NV)
        _git(repo, "merge", "-q", "left")                     # conflicts, and stops before committing
        (repo / "a.py").write_text("x = 'both'\n")
        _git(repo, "add", "a.py")
        staged, _ = review.code_key(repo, review.staged_spec(repo))
        _git(repo, "commit", "-qm", "merged", NV)
        merged = _git(repo, "rev-parse", "HEAD").stdout.strip()
        s.eq(review.code_key(repo, review.commit_spec(repo, merged))[0], staged,
             "a conflicted merge resolved by hand keeps its key from commit to push")
        _git(repo, "checkout", "-q", "-f", start)
        _git(repo, "reset", "-q", "--hard", base)

        # ── colour in the user's config does not break the key ─────────────────────────────
        _git(repo, "config", "color.ui", "always")
        (repo / "a.py").write_text("x = 9\n")
        _git(repo, "add", "-A")
        s.check(review.code_key(repo, ["--cached"])[0], "color.ui=always still gives a key")

        # ── every finding counts, and the reviewer's own report is read ────────────────────
        key, _ = review.code_key(repo, ["--cached"])
        review.brief(repo)
        p1 = {"rubric": "R1", "where": "a.py:1", "problem": "p"}
        p2 = {"rubric": "R1", "where": "a.py:1", "problem": "q"}
        raw = dict(clean, key=key, findings=[p1, p2])
        try:
            review.record(repo, dict(raw, findings=[dict(p1, disposition="fixed")]), raw)
            s.check(False, "two findings at one place are two findings")
        except ValueError:
            s.check(True, "two findings at one place are two findings")
        try:
            review.record(repo, dict(clean, key=key), dict(clean, key=key, findings="R1 a.py:1 p"))
            s.check(False, "a reviewer's report whose findings are not a list is refused")
        except ValueError:
            s.check(True, "a reviewer's report whose findings are not a list is refused")
        forged = review._store(repo) / f"{key}.json"
        forged.write_text(json.dumps({"key": key, "report": dict(clean, key=key)}))
        s.eq(review.is_reviewed(repo, key), False, "a record written by hand with no raw report is no record")

    with tempfile.TemporaryDirectory() as d:
        other = _repo(d, origin="https://github.com/someone/else.git")
        (other / "a.py").write_text("x = 9\n")
        s.check(_commit(other, "git commit -qam x"), "a repository the rule does not cover is left alone")

    with tempfile.TemporaryDirectory() as d:
        repo = _repo(d, publish=("review.py",))
        base = _git(repo, "rev-parse", "HEAD").stdout.strip()
        (repo / "a.py").write_text("x = 10\n")
        _git(repo, "add", "-A")
        _review(repo)
        _git(repo, "commit", "-qm", "reviewed")
        good = _git(repo, "rev-parse", "HEAD").stdout.strip()
        (repo / "a.py").write_text("x = 11\n")
        _git(repo, "add", "-A")
        tree = _git(repo, "write-tree").stdout.strip()
        bad = _git(repo, "commit-tree", tree, "-p", good, "-m", "unreviewed").stdout.strip()

        # ── what is already published is asked of the remote, not read from local refs ─────
        _git(repo, "update-ref", "refs/remotes/origin/main", bad)
        s.eq(review.unreviewed(repo, bad, review.published(repo, "origin")), [bad],
             "a remote-tracking ref moved onto an unreviewed commit does not excuse it")
        _git(repo, "replace", bad, good)
        s.eq(review.unreviewed(repo, bad, review.published(repo, "origin")), [bad],
             "nor does a replace ref that shows a reviewed commit in its place")
        _git(repo, "replace", "-d", bad)
        _git(repo, "push", "-q", "origin", f"{good}:refs/heads/main")
        s.eq(review.unreviewed(repo, good, review.published(repo, "origin")), [],
             "a commit the remote already has is not checked again")

        # ── the shell step pre-push runs, against the copy published on the remote ─────────
        script = HERE / ".githooks" / "review-push.sh"
        def push_check(tip, remote="origin", pipe=repo):
            line = f"refs/heads/main {tip} refs/heads/main {good}\n"
            return subprocess.run([str(script), str(pipe), remote], input=line, cwd=str(repo),
                                  capture_output=True, text=True).returncode
        s.eq(push_check(good), 0, "pre-push lets a reviewed push through")
        s.check(push_check(bad) != 0, "and refuses one carrying an unreviewed commit")
        s.check(push_check(good, remote=str(pathlib.Path(d) / "nowhere.git")) != 0,
                "and refuses when the remote cannot be asked")
        (repo / "review.py").write_text("import sys\nsys.exit(0)\n")
        # A SITE WHOSE REMOTE'S MAIN HAS NO review.py, as a hook run from its worktree would see.
        site, site_bare = pathlib.Path(d) / "site", pathlib.Path(d) / "site.git"
        subprocess.run(["git", "init", "-q", "--bare", str(site_bare)], check=True)
        subprocess.run(["git", "init", "-q", str(site)], check=True)
        for args in (["config", "user.email", "t@example.test"], ["config", "user.name", "t"],
                     ["remote", "add", "origin", str(site_bare)],
                     ["commit", "-q", "--allow-empty", "-m", "site"],
                     ["push", "-q", "origin", "HEAD:refs/heads/main"]):
            _git(site, *args)
        line = f"refs/heads/main {bad} refs/heads/main {good}\n"
        s.check(subprocess.run([str(script), str(repo), "origin"], input=line, cwd=str(repo),
                               env=dict(os.environ, GIT_DIR=str(site / ".git")),
                               capture_output=True, text=True).returncode != 0,
                "and a GIT_DIR from the hook that called it does not point it at another repository")
        # A -c SETTING FROM THE PUSH ITSELF does not reach the step: one naming another origin made
        # it ask a copy where the unreviewed commit was already "published".
        decoy = pathlib.Path(d) / "decoy.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(pathlib.Path(d) / "yurarium" / "yurison.git"),
                        str(decoy)], check=True)
        _git(repo, "push", "-q", str(decoy), f"{bad}:refs/heads/main")
        s.check(subprocess.run([str(script), str(repo), "origin"], input=line, cwd=str(repo),
                               env=dict(os.environ,
                                        GIT_CONFIG_PARAMETERS=f"'url.{decoy}.insteadof'="
                                                              f"'{pathlib.Path(d) / 'yurarium' / 'yurison.git'}'"),
                               capture_output=True, text=True).returncode != 0,
                "and a config setting passed to the push does not point it at another remote")
        s.check(push_check(bad) != 0,
                "and an edited working copy of review.py does not change the verdict")
        _git(repo, "remote", "set-url", "origin", str(pathlib.Path(d) / "nowhere.git"))
        s.check(push_check(good) != 0, "and so does an unreachable pipeline remote, with no published review.py to run")

    # ── the Claude Code hook refuses the common ways of skipping git's hooks ─────────────────
    def denied(cmd=None, **tool_input):
        payload = {"tool_input": tool_input or {"command": cmd}}
        return '"deny"' in review.hook(json.dumps(payload))[1]
    for cmd in (f"git commit -n -m x", f"git commit {NV} -m x", "cd x && git commit -anm z",
                "(git commit -nm z)", f"bash -c 'git commit {NV}'",
                f"git -c {HP}=/dev/null commit -m x", f"git config --unset {HP}",
                f"git config core.hookspath /dev/null && git commit -m x",
                "echo x|git commit -q -F - -n", "true&&git commit -qnm x", "/usr/bin/git commit -qnm x",
                "git commit --no-veri -qm x", f"git -c alias.ci='commit {NV}' ci -qm x",
                f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0={HP} GIT_CONFIG_VALUE_0=/dev/null git commit -m x",
                f"git push {NV}", "chmod -x .githooks/pre-commit",
                f"git config --list && git config {HP} /dev/null",
                f"git config --get user.name; git config {HP} /tmp/x",
                f"V=/dev/null git --config-env={HP}=V commit -m x",
                "printf '[core]\\n' >> .git/config"):
        s.check(denied(cmd), f"the hook refuses {cmd}")
    for cmd in ("git commit -m 'drop the -n option'", "git log --grep commit -n 5",
                "git commit -am x", f"echo 'mentions {HP} and commit'", f"git config --get {HP}",
                "git push -n", "ls -la"):
        s.check(not denied(cmd), f"and lets through {cmd}")
    s.check(denied(file_path="/w/yurison/.git/config", content="x"),
            "an edit to .git/config is refused")
    s.check(denied(file_path=".git/config", content="x"), "and so is one named by a relative path")
    s.check('"deny"' in review.hook(json.dumps({"tool_input": f"git push {NV}"}))[1],
            "a tool_input that is not a mapping is read as text, and refused")
    s.check(not denied(file_path="/w/yurison/adapters/x.py", content="x"),
            "while an ordinary file edit is not looked at")
    s.check('"deny"' in review.hook(f"not json: git commit {NV}")[1],
            "input that is not the JSON it expects is still read, and refused")
    s.check('"deny"' in review.hook(b"\xff\xfe git commit -n -m x")[1],
            "and so is input that is not UTF-8")
    s.eq(review.hook("[]"), (0, ""), "and a list is not a crash")


if __name__ == "__main__":
    sys.exit(testkit.run(main, "review"))
