#!/usr/bin/env python3
"""Parse a big capture once, not once per question asked about it.

WHY THIS EXISTS. `deploy.sh` took two minutes, and stub generation, which was the suspected cost,
was 0.03 seconds of it. The time was in YAML. `data/queue/bookwalker-volumes.yaml` and its sibling
run to megabytes, and four budget checks plus `status.py` each loaded them independently: the same
file parsed four or five times in one deploy, and again on the next deploy whether or not a capture
had run in between.

TWO CACHES, BECAUSE THERE ARE TWO REPEATS. Within one process the same file is asked for several
times, and a dict answers that. Across processes, and across deploys where nothing was captured,
the parse is still repeated, and a JSON sidecar answers that. JSON loads roughly an order of
magnitude faster than YAML for the same document.

KEYED ON WHAT WOULD MAKE THE ANSWER WRONG. The file's modification time and its size, both read in
one `stat`. A capture that has been rewritten changes at least one of them, so a stale answer is
not served; a run that only read the file changes neither, so the cache holds. Nothing here decides
whether a capture is fresh enough to use, which is the ledger's question and not this one.

WHERE THE CACHE LIVES. Outside the repository, beside the other caches. It is derived from files
that are already committed, so committing it would be storing the same data twice, and it is large.
"""
import hashlib
import json
import os
import pathlib

# One parse per file per process. Cleared by the process ending, which is the whole of its lifetime.
_MEMO = {}


def cache_root():
    """Where sidecars are written. Outside the repository, beside the other caches."""
    env = os.environ.get("YURI_CACHE")
    base = pathlib.Path(env) if env else pathlib.Path(__file__).resolve().parents[2]
    return base / "capture-cache"


def key(path):
    """What identifies this exact content: the path, its size and its modification time.

    One `stat`, no read. A capture that was rewritten changes size or mtime and misses the cache; a
    capture that was only read changes neither and hits it.
    """
    st = pathlib.Path(path).stat()
    return hashlib.sha1(f"{pathlib.Path(path).resolve()}|{st.st_size}|{st.st_mtime_ns}"
                        .encode()).hexdigest()[:16]


def load(path, root=None):
    """The parsed capture, from memory, then from a sidecar, then from YAML.

    Returns `{}` for a file that is not there, which is what every caller already does with a
    missing capture and keeps a missing file from being an exception in a checking pass.
    """
    p = pathlib.Path(path)
    if not p.exists():
        return {}
    import copy
    k = key(p)
    # A COPY EACH TIME, as yamlfast gives. The memo handed every caller one shared object, so a
    # caller that edited what it was given edited every later caller's capture.
    if k in _MEMO:
        return copy.deepcopy(_MEMO[k])

    side = pathlib.Path(root or cache_root()) / f"{k}.json"
    if side.exists():
        try:
            doc = json.loads(side.read_text())
            _MEMO[k] = doc
            return copy.deepcopy(doc)
        except ValueError:
            # A truncated sidecar is a cache miss, never an error: the source is still on disk.
            pass

    import yaml
    # ONE SHAPE WHICHEVER PATH ANSWERS. The sidecar is JSON, where a date is a string, so the YAML
    # parse is passed through the same encoding: a cold cache gave `datetime.date` and a warm one
    # `str` for the same field, and a caller could work on one and fail on the other.
    doc = json.loads(json.dumps(yaml.safe_load(p.read_text()) or {}, ensure_ascii=False,
                                default=str))
    _MEMO[k] = doc
    try:
        side.parent.mkdir(parents=True, exist_ok=True)
        # Written through a temporary file so a reader never sees half a document.
        tmp = side.with_suffix(".part")
        tmp.write_text(json.dumps(doc, ensure_ascii=False, default=str))
        tmp.replace(side)
    except OSError:
        # An unwritable cache directory costs speed and nothing else.
        pass
    return copy.deepcopy(doc)


#: Where captures live, and the registry that says which work an address belongs to.
SOURCES = "data/source"
REGISTRY = "data/identity/works.yaml"
#: Directories under SOURCES whose files name a work without holding it: a comparator's list is a
#: claim that the work exists, and a reachability check is a fact about an address.
NOT_HOLDERS = ("comparators", "reachable")
#: Captures rebuilt from scratch each run with nothing carried, so a work there today may not be
#: there tomorrow: holding in one of them is not holding. Paths under SOURCES. nicovideo's
#: works.yaml is rewritten from whatever its run fetched, so one failed fetch takes a work out.
TRANSIENT = ("webpages/backfill.yaml", "webpages/claim-resolved.yaml", "nicovideo/works.yaml")
_REG = {}


def _owner_of(registry):
    """`({anchor: work id}, web_anchor)` from the registry, parsed once per version of the file."""
    import sys
    import yaml
    here = str(pathlib.Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    from facts import identity as _identity
    reg = pathlib.Path(registry)
    k = (str(reg.resolve()), key(reg) if reg.exists() else None)
    if k not in _REG:
        entries = ((yaml.safe_load(reg.read_text(encoding="utf-8")) or {}).get("works") or []) \
            if reg.exists() else []
        _REG.clear()
        _REG[k] = (_identity.index(entries), _identity.web_anchor)
    return _REG[k]


def _holds(row):
    """Whether a capture row records the work's releases: dated chapters, or a dated update."""
    return isinstance(row, dict) and bool(row.get("url")) and bool(
        row.get("chapters") or row.get("episodes") or row.get("updated"))


def holders(root=SOURCES, registry=REGISTRY):
    """`{work id: {capture file}}` over every capture row that records a work's releases.

    HOLDING IS RECORDING THE SAME FACT. A byline file, a title list, a print catalogue and a
    comparator all name a work and hold none of its chapters, so a row is counted only where it
    carries chapters or a dated update (`_holds`), in a file that keeps its rows from run to run
    (not TRANSIENT). Which work a row is about is the registry's answer for its address; an address
    the registry does not know answers nothing, so the test errs toward keeping a row.

    READ FRESH ON EVERY CALL, through `load`, which is keyed on each file's size and modification
    time. An adapter that writes several files in one run asks after each write, and a cached
    answer would show a work held by a file this run had just let it go from.
    """
    owner_of, anchor = _owner_of(registry)
    out = {}
    base = pathlib.Path(root)
    for f in sorted(base.rglob("*.yaml")) if base.exists() else []:
        rel = f.relative_to(base)
        if rel.parts[0] in NOT_HOLDERS or rel.as_posix() in TRANSIENT:
            continue
        try:
            doc = load(f)
        except Exception:                                         # noqa: BLE001
            # A FILE ANOTHER ADAPTER IS WRITING AT THIS MOMENT may not parse. It holds nothing
            # for this answer, which can only keep a row.
            continue
        if not isinstance(doc, dict):
            continue
        for rows in doc.values():
            for w in rows if isinstance(rows, list) else ():
                if _holds(w):
                    wid = owner_of.get(anchor(str(w["url"])))
                    if wid:
                        out.setdefault(wid, set()).add(str(f.resolve()))
    return out


def held_elsewhere(path, url, root=SOURCES, registry=REGISTRY, _held=None):
    """True where another capture than `path` records the releases of the work `url` belongs to.

    ONLY A HOLDER WHOSE PATH SORTS BEFORE THIS ONE COUNTS. The adapters that apply this run side by
    side in one stage, so two files holding one work can each be read before the other is written,
    and each would let the work go on the strength of the other. In a fixed order exactly one of
    them does, whenever and in whatever order they run.
    """
    if not url:
        return False
    owner_of, anchor = _owner_of(registry)
    wid = owner_of.get(anchor(str(url)))
    if not wid:
        return False
    held = holders(root, registry) if _held is None else _held
    me = str(pathlib.Path(path).resolve())
    return any(other < me for other in held.get(wid, set()))


def carried_works(path, done, key="url", wanted=None, section="works",
                  rename=(("chapters", "episodes"),), root=SOURCES, registry=REGISTRY):
    """The works a capture's last run wrote that this run did not answer, each with `read`.

    A PASS KEEPS WHAT IT DID NOT LOOK AT. Six adapters rewrote their file from the works one run
    reached, so a DNS blip that let 21 of 377 ニコニコ works through cut the file from 501 works to
    21 and exited 0. Five others carried their unreached works forward, each with its own copy of
    this; these use one.

    `done` holds the keys this run answered; `wanted`, where given, the keys it was asked about.
    Each kept work carries `read`, the day its rows were last read, so a carried row cannot pass for
    a fresh one. `rename` maps a field as the file spells it to the name the adapter's writer reads.

    A TARGET LIST DECIDES WHAT IS READ, NOT WHAT IS KEPT (PERSISTENCE-PLAN step 3). A work left
    the target list when its comparator stopped listing it, and a platform that deletes a work is
    usually why, so this file may be the last record of it. A work outside `wanted` is let go only
    where another capture holds the same work, read through the identity registry
    (`held_elsewhere`); that was the reason for letting it go, and it is asked of each work instead
    of assumed of all of them.
    """
    doc = load(path)
    prior = str(doc.get("retrieved") or "")
    done = {str(x) for x in done}
    wanted = None if wanted is None else {str(x) for x in wanted}
    out, held = [], None
    for w in doc.get(section) or []:
        k = str(w.get(key) or "")
        if not k or k in done:
            continue
        if wanted is not None and k not in wanted:
            held = holders(root, registry) if held is None else held
            if held_elsewhere(path, w.get("url") or (k if k.startswith("http") else None),
                              root, registry, _held=held):
                continue
        w = dict(w)
        for was, now in rename:
            if was in w:
                w[now] = w.pop(was)
        w["read"] = str(w.get("read") or prior)
        out.append(w)
    return out


def sweep(root=None, keep=40):
    """Drop the oldest sidecars past `keep`, so a directory of them cannot grow without bound."""
    d = pathlib.Path(root or cache_root())
    if not d.exists():
        return 0
    files = sorted(d.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True)
    for f in files[keep:]:
        f.unlink()
    return max(0, len(files) - keep)
