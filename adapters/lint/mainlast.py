#!/usr/bin/env python3
"""A script's entry point is the last thing in its file.

WHY THIS EXISTS. `if __name__ == "__main__": main()` runs `main()` the moment Python reaches the
line, and anything defined below it does not exist yet. Imported, the module is whole and every
test passes; run as a script, `main()` reaches a name further down and raises NameError.
`adapters/names/pass4_analyser.py` was in that state from 2026-11-28: a helper `analyse()` calls
was added below the guard, the update workflow runs the file as a script inside a step marked
`continue-on-error`, and every run reported success while no new title was read for three days.

WHAT IT LOOKS FOR. A top-level statement after the `__main__` block. It reads source and does not
run anything, so it sees the file as Python will, top to bottom.

    ./adapters/lint/mainlast.py      report every file with code below its entry point
"""
import ast
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tree as _tree                                                    # noqa: E402


def _is_main(node):
    if not isinstance(node, ast.If):
        return False
    t = node.test
    return (isinstance(t, ast.Compare) and isinstance(t.left, ast.Name) and t.left.id == "__name__"
            and len(t.comparators) == 1 and isinstance(t.ops[0], ast.Eq) and isinstance(t.comparators[0], ast.Constant)
            and t.comparators[0].value == "__main__")


def below_entry(source):
    """Line numbers of the top-level statements that come after the `__main__` block."""
    body = ast.parse(source).body
    for i, node in enumerate(body):
        if _is_main(node):
            return [n.lineno for n in body[i + 1:]]
    return []


def findings(paths=None, root=None):
    """`[(path, line)]` for the first statement below each file's entry point.

    A FILE THAT DOES NOT PARSE IS A FINDING, at line 0, rather than a silence: a lint that skips
    what it cannot read reports a clean tree on exactly the files it never looked at.
    """
    files = [pathlib.Path(p) for p in paths] if paths else _tree.own_files(".py", root=root)
    out = []
    for f in sorted(files):
        try:
            got = below_entry(pathlib.Path(f).read_text())
        except SyntaxError:
            out.append((str(f), 0))
            continue
        if got:
            out.append((str(f), got[0]))
    return out


if __name__ == "__main__":
    found = findings()
    for path, line in found:
        print(f"{path}:{line}: code below the script's entry point" if line else
              f"{path}: does not parse")
    sys.exit(1 if found else 0)
