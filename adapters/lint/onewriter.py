#!/usr/bin/env python3
"""Nothing writes to the relational store except the module that compiles it.

WHY THIS EXISTS. The store is DERIVED: everything in it is rebuilt from `data/build` plus the
rulings the facts hold, so deleting the database costs one rebuild and nothing else. That property
is the whole reason it is allowed to be load-bearing, and it survives exactly as long as one module
is the only thing that writes. A pass that reaches in to fix one row makes the database a source of
truth nobody declared, and the next rebuild silently throws that row away.

`adapters/lint/facts.py` proves nothing reaches past a fact's entry point. This is the same
argument for the store: one writer, named, and checked by looking rather than by remembering.

WHAT IT LOOKS FOR, outside `adapters/relational`:

    a statement that changes the database, passed to execute, executemany or executescript
    a connection opened to the store's own file

WHAT IT CANNOT SEE. SQL assembled at runtime out of pieces, and a write reached through a helper
this cannot follow. Both are why the rule is also written down in the store's own docstring: a lint
narrows the ways to break a rule, and it does not replace saying what the rule is.

    ./adapters/lint/onewriter.py             report every writer outside the compiler
    ./adapters/lint/onewriter.py --quiet     print the count alone
    ./adapters/lint/onewriter.py --self-test
"""
import argparse
import ast
import os
import pathlib
import re
import sys

# WHICH FILES ARE THIS REPOSITORY'S OWN is asked of git, in one place, because an agent
# worktree at .claude/worktrees/ is a second copy of this repo inside it and walking counted
# every file once per tree. See `lint/tree`.
sys.path.append(str(pathlib.Path(__file__).resolve().parent))
import tree as _tree                                                    # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]

#: The module allowed to write, as a path fragment. One entry, on purpose.
COMPILER = "adapters/relational/"

#: A statement that changes the database rather than asking it something.
WRITES = re.compile(r"^\s*(INSERT|UPDATE|DELETE|REPLACE|CREATE|DROP|ALTER|PRAGMA\s+\w+\s*=)",
                    re.I)

_EXEC = {"execute", "executemany", "executescript"}

_COMMENTS = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)
#: A write inside a statement that opens on WITH: the CTE reads, the statement after it writes.
_CTE_WRITE = re.compile(r"\b(INSERT\s+(?:OR\s+\w+\s+)?INTO|REPLACE\s+INTO|UPDATE\s+\w+\s+SET|"
                        r"DELETE\s+FROM)\b", re.I)


def _sql_text(node):
    """The literal text of a SQL argument, or None where it is not written out.

    An f-string counts by its literal parts, because the statement's verb is almost always
    literal even where a table or a value is interpolated. Runtime-assembled SQL with a computed
    verb stays the stated blind spot."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "x" for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _sql_text(node.left), _sql_text(node.right)
        return a + b if a is not None and b is not None else None
    return None


def writes(sql):
    """Whether any statement in `sql` changes the database.

    EACH STATEMENT, NOT THE FIRST, and after its comments. Anchoring on the start of the string
    missed `-- fix` above a DELETE, `BEGIN; DELETE ...` passed to executescript, and a CTE that
    ends in an INSERT."""
    for stmt in _COMMENTS.sub(" ", sql).split(";"):
        if WRITES.match(stmt):
            return True
        if re.match(r"^\s*WITH\b", stmt, re.I) and _CTE_WRITE.search(stmt):
            return True
    return False


def findings(paths=None, root=None):
    """`[(path, line, what)]` for every write to the store outside the compiler."""
    root = pathlib.Path(root or ROOT)
    # ASKED OF GIT (`lint/tree`), so a nested worktree is not read as a second writer.
    files = [pathlib.Path(p) for p in paths] if paths else [
        f for f in _tree.own_files(".py", root=root)
        if not any(x in f.parts for x in ("data", "__pycache__", "node_modules"))]

    out = []
    for f in sorted(files):
        rel = str(f.relative_to(root)) if f.is_relative_to(root) else str(f)
        # THE COMPILER MAY WRITE, and so may its own suite, which plants rows the schema must
        # refuse. A test that could not write could not prove a constraint rejects anything.
        if COMPILER in rel.replace("\\", "/"):
            continue
        try:
            tree = ast.parse(f.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        # WHAT `sqlite3.connect` IS CALLED IN THIS FILE: `import sqlite3 as sq` and
        # `from sqlite3 import connect` both reached the store unseen.
        modules, connects = {"sqlite3"}, set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                modules |= {a.asname or a.name for a in n.names if a.name == "sqlite3"}
            elif isinstance(n, ast.ImportFrom) and n.module == "sqlite3":
                connects |= {a.asname or a.name for a in n.names if a.name == "connect"}
        for n in ast.walk(tree):
            if not isinstance(n, ast.Call):
                continue
            if (isinstance(n.func, ast.Attribute) and n.func.attr in _EXEC and n.args):
                sql = _sql_text(n.args[0])
                if sql is not None and writes(sql):
                    out.append((rel, n.lineno, sql.strip().split("\n")[0][:60]))
            if ((isinstance(n.func, ast.Attribute) and n.func.attr == "connect"
                 and isinstance(n.func.value, ast.Name) and n.func.value.id in modules)
                    or (isinstance(n.func, ast.Name) and n.func.id in connects)):
                out.append((rel, n.lineno, "opens its own connection to a database"))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    if a.self_test:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            (p / "adapters" / "relational").mkdir(parents=True)
            (p / "adapters" / "relational" / "__init__.py").write_text(
                'db.execute("INSERT INTO work (id) VALUES (?)", (1,))\n')
            (p / "elsewhere.py").write_text(
                'db.execute("INSERT INTO work (id) VALUES (?)", (1,))\n')
            (p / "reader.py").write_text(
                'db.execute("SELECT id FROM work WHERE title = ?", (t,))\n')
            (p / "opener.py").write_text('import sqlite3\nc = sqlite3.connect("x.db")\n')
            for name, body in (
                    ("commented.py", 'db.execute("-- fix\\nDELETE FROM work")\n'),
                    ("script.py", 'db.executescript("BEGIN; DELETE FROM work; COMMIT;")\n'),
                    ("cte.py", 'db.execute("WITH x AS (SELECT 1) INSERT INTO work SELECT * FROM x")\n'),
                    ("fstring.py", 'db.execute(f"UPDATE {t} SET a = 1")\n'),
                    ("aliased.py", "from sqlite3 import connect\nc = connect('x.db')\n")):
                (p / name).write_text(body)
            (p / "function.py").write_text(
                'db.execute("SELECT replace(title, \'a\', \'b\') FROM work")\n')
            got = findings(root=p)
        where = {g[0] for g in got}
        if "elsewhere.py" not in where:
            print("  self-test FAILED — a write outside the compiler was not caught")
            return 1
        if "opener.py" not in where:
            print("  self-test FAILED — a second connection was not caught")
            return 1
        if any("relational" in w for w in where):
            print("  self-test FAILED — the compiler's own write was reported")
            return 1
        missed = {"commented.py", "script.py", "cte.py", "fstring.py", "aliased.py"} - where
        if missed:
            print(f"  self-test FAILED: these writers were not caught: {sorted(missed)}")
            return 1
        if "function.py" in where:
            print("  self-test FAILED: the SQL function replace() was read as a write")
            return 1
        if "reader.py" in where:
            print("  self-test FAILED — a SELECT was read as a write")
            return 1
        if os.environ.get("YURA_CANARY"):
            print("CANARY-PROVEN")
        print("  self-test passed (7 writers caught, the compiler and two readers left alone)")
        return 0

    got = findings()
    if a.quiet:
        print(len(got))
        return 0
    for path, line, what in got:
        print(f"  {path}:{line}: {what}")
    print(f"{len(got)} write(s) to the store outside {COMPILER}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
