#!/usr/bin/env python3
"""lint/mainlast: a script's entry point is the last thing in its file.

COVERS = ['adapters/lint/mainlast.py']

THE FAULT THIS IS FOR. pass4_analyser.py had thirteen definitions below its `__main__` block, so
run as a script it raised NameError on a helper `analyse()` calls, and the update workflow's
naming step failed quietly for three days.
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import testkit                                                          # noqa: E402
import mainlast                                                         # noqa: E402


def main(s):
    broken = 'def main():\n    helper()\n\nif __name__ == "__main__":\n    main()\n\ndef helper():\n    pass\n'
    s.eq(mainlast.below_entry(broken), [7], "a definition below the guard is found")
    s.eq(mainlast.below_entry(broken.split("\ndef helper")[0]), [], "a guard at the end is not")
    s.eq(mainlast.below_entry("x = 1\n"), [], "a module with no entry point has nothing to say")
    s.eq(mainlast.below_entry('if __name__ != "__main__":\n    pass\nx = 1\n'), [],
         "only the entry-point test counts")
    with tempfile.TemporaryDirectory() as d:
        bad = pathlib.Path(d) / "bad.py"
        bad.write_text("def (:\n")
        s.eq(mainlast.findings([bad]), [(str(bad), 0)], "a file that does not parse is a finding")
    s.eq(mainlast.findings(), [], "and no file in this tree has code below its entry point")


if __name__ == "__main__":
    raise SystemExit(testkit.run(main, pathlib.Path(__file__).name))
