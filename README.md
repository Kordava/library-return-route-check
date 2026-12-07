# Library Return Route Check

A librarian can check a proposed book-return route before using it. In the
synthetic example, inspection branches to shelving and repair. The checker
reports both terminal outcomes, `in-repair` and `on-shelf`.

[Run and verify the demo](#run-and-verify-the-demo).

## Run and verify the demo

Use CPython 3.12.x and a POSIX shell with `mktemp` and `diff`. The demo and
tests were verified on Linux with CPython 3.12.3. From the repository root,
install the zipapp and run it from a separate directory.

```sh
project=$(pwd)
demo_dir=$(mktemp -d)
tool="$demo_dir/library-return-route-check"
python3.12 -B -m zipapp src -p '/usr/bin/env python3.12' -o "$tool"
cd "$demo_dir"
"$tool" "$project/examples/route.json" | diff -u "$project/examples/expected.txt" -
cd "$project"
python3.12 -B -m unittest discover -s tests -v
```

The comparison produces no output when both expected outcomes are reached.
The tests also remove the repair stage, add a cycle back to inspection, and
repeat the inspection declaration. The command exits with status 2 and a
diagnostic in each case.

## Why cycle detection tracks the current path

A single visited set can classify two branches that converge at the same
stage as a cycle. The [validator](src/routes.py) distinguishes the current
path from completed stages. Revisiting a stage on the current path closes
a loop. A revisit to a completed stage can reuse the previous traversal.
A reachable missing target includes the path from the entry.

The [route file](examples/route.json) declares a stage as the entry. Every
stage has at least one transition to another stage or an outcome. Stage and
outcome names share a namespace. References are checked across all stages,
while only paths from the entry contribute outcomes or cycle diagnostics.
The [CLI tests](tests/test_cli.py) exercise these distinctions.
