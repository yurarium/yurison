#!/usr/bin/env python3
"""Write the naming job's answers into `data/names/curated.yaml`, each checked as a person's would be.

The job answers in JSON against `adapters/naming/schema.json` and never sees this repository. This is
the other half: each answer for a title it was asked about becomes an entry in the house format,
passes `curate.problems`, the same test a hand-written entry passes, and is written at the end of
the `titles:` section. An answer that fails is not written, and its reason is printed for the run's
record; an answer the job declined (`skip`) is reported as declined.

WHAT IT REFUSES BEYOND curate: a key it was not asked about, a key the file already holds, a basis
whose source kind does not fit it, an attributed name with no page, and a note too thin to say why.

    integrate.py --answers result.json --items data/build/naming-items.json
"""
import argparse
import datetime
import json
import pathlib
import sys
import textwrap

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from names import curate                                                # noqa: E402
from facts import division as _division                                 # noqa: E402

#: The bases the job may answer on, each with the source kinds curate lets stand behind it.
#: `stated` is left out: it is a reading of the record, never a finding of research.
FITS = {b: curate.ATTRIBUTION[b] for b in ("official-jp", "licensed", "translated", "romaji")}
NOTE_MIN = 40
#: The column the curated file's notes fold at.
WIDTH = 100


def entry(answer, today):
    """`(entry, None)` in the curated file's shape, or `(None, reason)`."""
    if answer.get("skip"):
        return None, f"declined: {answer['skip']}"
    basis, kind = answer.get("basis"), answer.get("source_kind")
    if basis not in FITS:
        return None, f"basis {basis!r} is not one of {sorted(FITS)}"
    if kind not in FITS[basis]:
        return None, f"a {basis} name cannot rest on a {kind!r} source"
    en = (answer.get("en") or "").strip()
    note = " ".join((answer.get("note") or "").replace("—", ", ").split())
    if not en:
        return None, "no English name"
    if len(note) < NOTE_MIN:
        return None, "the note does not say why"
    e = {"en": en, "basis": basis}
    if kind == "derived":
        e.update(source=curate.OURS, source_kind="derived")
    else:
        url = (answer.get("source_url") or "").strip()
        if not url.startswith("http"):
            return None, f"a {basis} name has to cite the page that states it"
        e.update(source=(answer.get("source") or url.split("/")[2]), source_kind=kind,
                 source_url=url)
        # A SECOND FORM IS KEPT ONLY WHEN IT IS ONE. Our rendering beside the publisher's name has
        # to differ in its words and say what it rests on, as curate requires; one that does not is
        # dropped and the attributed name stands alone, which costs nothing the record had.
        tr = (answer.get("translation") or "").strip()
        tn = " ".join((answer.get("translation_note") or "").replace("\u2014", ", ").split())
        if tr and tn and not curate._same_words(tr, en):
            e.update(translation=tr, translation_note=tn)
    # A ROMANISATION IS NOT A TRANSLATION OF OURS, and a title showing it and no English of ours
    # leaves a reader who ranks our renderings first with nothing to fall through to. The house rule
    # is a recorded refusal saying why our rendering would be the same name, which curate checks;
    # four of the job's romanisations went in without one and raised `titles with no translation of
    # our own` from 0 to 4.
    if basis == "romaji":
        why = " ".join((answer.get("translation_refused") or "").replace("\u2014", ", ").split())
        if not why:
            return None, "a romanisation needs translation_refused saying why ours would be the same"
        e["translation_refused"] = why
    e["reviewed"] = today
    e["note"] = note
    return e, None


#: Where a division the job answered came from, in the field a check reads.
DIVIDED_BY = "a reviewer's reading of the title's words, argued in reading_note"
READING_NOTE_MIN = 20
READING_KEYS = ("reading", "reading_basis", "reading_source_kind", "reading_boundary")


def division(key, answer):
    """`(fields, None)` carrying the job's word division onto the title's own kana, else `(None, why)`.

    THE KANA ARE THE TITLE'S AND ONLY THE SPACES ARE THE JOB'S, so the answer is taken through
    `carry`, the test the catalogue's yomi passes: the same kana in the same order, with spaces. An
    answer that changes a kana or reads は as ワ is not written.

    A TITLE THE JOB SAYS IS ONE WORD IS WRITTEN WHOLE, with its argument, and that is a decision:
    the entry then states a reading, so `items.to_divide` does not ask about it again.
    """
    said = (answer.get("reading") or "").strip()
    note = " ".join((answer.get("reading_note") or "").replace("\u2014", ", ").split())
    if len(note) < READING_NOTE_MIN:
        return None, "the reading_note does not say where the words fall"
    if said and " " not in said and said == _division.flat(key):
        return {"reading": said, "reading_basis": "surface", "reading_source_kind": "derived",
                "reading_note": note}, None
    got = _division.carry(key, said)
    if not got:
        return None, "the reading is not the title's own kana with spaces between its words"
    return {"reading": got, "reading_basis": "surface", "reading_source_kind": "derived",
            "reading_boundary": DIVIDED_BY, "reading_note": note}, None


def reading_lines(e):
    """The reading fields of an entry, as the file writes them."""
    L = [f"    {k}: {e[k]}" for k in READING_KEYS if e.get(k)]
    if e.get("reading_note"):
        L.append("    reading_note: >-")
        L += textwrap.wrap(e["reading_note"], WIDTH, initial_indent="      ",
                           subsequent_indent="      ", break_long_words=False,
                           break_on_hyphens=False)
    return L


def add_reading(text, key, fields):
    """`(text with fields added to the end of key's entry under titles:, None)`, or `(None, why)`.

    THE NEW ENTRY IS CHECKED AS A WHOLE, because a reading is a claim beside whatever the entry
    already says: an entry carrying `reading_refuted` refuses one, and an entry `curate.py --apply`
    refuses would refuse the night's names with it.
    """
    import re
    lines = text.split("\n")
    heads = {f"  {json.dumps(key, ensure_ascii=False)}:", f"  {key}:", f"  '{key}':"}
    end_titles = next((i for i, ln in enumerate(lines) if ln == "authors:"), len(lines))
    start = next((i for i, ln in enumerate(lines[:end_titles]) if ln.rstrip() in heads), None)
    if start is None:
        return None, "its entry is not written in a form this can find"
    stop = next((i for i in range(start + 1, end_titles)
                 if re.match(r"^ {0,2}\S", lines[i])), end_titles)
    if any(re.match(r"^    reading:", ln) for ln in lines[start:stop]):
        return None, "its entry already states a reading"
    while stop > start + 1 and not lines[stop - 1].strip():
        stop -= 1
    out = "\n".join(lines[:stop] + reading_lines(fields) + lines[stop:])
    e = ((yaml.safe_load(out) or {}).get("titles") or {}).get(key) or {}
    bad = curate.problems("titles", key, e)
    if bad:
        return None, "; ".join(bad)
    return out, None


def render(key, e):
    """One entry as the file writes entries: free text quoted, vocabulary bare, notes folded at
    the width the rest of the file keeps."""
    L = [f"  {json.dumps(key, ensure_ascii=False)}:"]
    for k in ("en", "translation", "basis", "source", "source_kind", "source_url"):
        if e.get(k):
            bare = k in ("basis", "source_kind") or e[k] == curate.OURS
            L.append(f"    {k}: {e[k] if bare else json.dumps(e[k], ensure_ascii=False)}")
    L.append(f"    reviewed: '{e['reviewed']}'")
    for k in ("note", "translation_note", "translation_refused"):
        if e.get(k):
            L.append(f"    {k}: >-")
            L += textwrap.wrap(e[k], WIDTH, initial_indent="      ", subsequent_indent="      ",
                               break_long_words=False, break_on_hyphens=False)
    L += reading_lines(e)
    return "\n".join(L) + "\n"


def insert(text, blocks):
    """`text` with `blocks` at the end of its `titles:` section."""
    at = text.find("\nauthors:\n")
    if at < 0:
        raise SystemExit("curated.yaml has no authors: section to write before")
    return text[:at + 1] + "".join(blocks) + text[at + 1:]


def answers_of(result, field="names"):
    """The `field` list from the folded result: its structured output, or JSON in its text."""
    got = result.get("structured_output")
    if not got:
        text = result.get("result") or ""
        start = text.find("{")
        try:
            got = json.loads(text[start:]) if start >= 0 else {}
        except ValueError:
            got = {}
    return (got or {}).get(field) or []


def integrate(text, answers, asked, today, divide_only=()):
    """`(new text, written keys, [(key, reason)])` for one run's answers.

    `divide_only` are the keys asked only where their words fall: a title already named, whose
    answer adds a reading to its entry, or makes an entry holding only the reading.
    """
    held = set(((yaml.safe_load(text) or {}).get("titles") or {}))
    blocks, written, refused, seen = [], [], [], set()
    for a in answers:
        key = a.get("key")
        if key not in asked:
            refused.append((key, "not a title it was asked about"))
            continue
        if key in divide_only:
            if key in seen:
                refused.append((key, "answered twice"))
                continue
            if a.get("skip") or not a.get("reading"):
                refused.append((key, f"declined: {a.get('skip') or 'states no reading'}"))
                continue
            fields, why = division(key, a)
            if why:
                refused.append((key, why))
                continue
            if key in held:
                got, why = add_reading(text, key, fields)
                if why:
                    refused.append((key, why))
                    continue
                text = got
            else:
                e = dict(fields, source=curate.OURS, source_kind="derived", reviewed=today)
                bad = curate.problems("titles", key, e)
                if bad:
                    refused.append((key, "; ".join(bad)))
                    continue
                blocks.append(f"  {json.dumps(key, ensure_ascii=False)}:\n"
                              f"    source: {curate.OURS}\n    source_kind: derived\n"
                              f"    reviewed: '{today}'\n" + "\n".join(reading_lines(e)) + "\n")
            seen.add(key)
            written.append(key)
            continue
        if key in held or key in seen:
            refused.append((key, "already named"))
            continue
        e, why = entry(a, today)
        if why:
            refused.append((key, why))
            continue
        # THE WORDS, ASKED BESIDE THE NAME. A division that fails is reported and the name is
        # still written: one is no reason to lose the other.
        if a.get("reading"):
            fields, rwhy = division(key, a)
            if rwhy:
                refused.append((key, f"name written, reading not: {rwhy}"))
            else:
                e.update(fields)
        bad = curate.problems("titles", key, e)
        if bad:
            refused.append((key, "; ".join(bad)))
            continue
        seen.add(key)
        blocks.append(render(key, e))
        written.append(key)
    for key in sorted(set(asked) - {a.get("key") for a in answers}):
        refused.append((key, "no answer"))
    return (insert(text, blocks) if blocks else text), written, refused


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--answers", required=True)
    ap.add_argument("--items", default="data/build/naming-items.json")
    ap.add_argument("--curated", default=str(curate.FILE))
    a = ap.parse_args(argv)

    result = json.loads(pathlib.Path(a.answers).read_text(encoding="utf-8") or "{}")
    items = json.loads(pathlib.Path(a.items).read_text(encoding="utf-8"))
    asked = {i["key"] for i in items}
    path = pathlib.Path(a.curated)
    text, written, refused = integrate(path.read_text(encoding="utf-8"), answers_of(result), asked,
                                       datetime.date.today().isoformat(),
                                       divide_only={i["key"] for i in items if i.get("named_as")})
    if written:
        path.write_text(text, encoding="utf-8")
    print(f"{len(written)} name(s) written, {len(refused)} not")
    for key, why in refused:
        print(f"  {key}: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
