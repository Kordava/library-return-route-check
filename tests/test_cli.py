"""Verify graph diagnostics through the installed route checker."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipapp


ROOT = Path(__file__).resolve().parents[1]


class RouteTests(unittest.TestCase):
    """Cover both successful and invalid return routes."""

    def setUp(self):
        """Install the route checker in an isolated directory."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.app = self.directory / "library-return-route-check"
        zipapp.create_archive(ROOT / "src", self.app, interpreter="/usr/bin/env python3.12")

    def invoke(self, route):
        """Run the installed command against the specified route file."""
        return subprocess.run(
            [self.app, route], cwd=self.directory, capture_output=True, text=True, timeout=5,
        )

    def validate(self, route):
        """Write and validate a synthetic route in the current test directory."""
        path = self.directory / "return.json"
        path.write_text(json.dumps(route), encoding="utf-8")
        return self.invoke(path)

    def test_demo_reaches_two_outcomes(self):
        """Confirm that both repair and shelving are reachable."""
        result = self.invoke(ROOT / "examples/route.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (ROOT / "examples/expected.txt").read_text())

    def test_invalid_routes_include_the_name_or_path(self):
        """Reject a missing stage, a cycle, and duplicate declarations."""
        document = json.loads((ROOT / "examples/route.json").read_text())
        inspect, shelve, repair = document["stages"]
        for stages, diagnostic in [
            ([inspect, shelve], "missing stage repair along inspect -> repair"),
            ([inspect, shelve, {**repair, "next": ["inspect"]}], "cycle: inspect -> repair -> inspect"),
            ([inspect, shelve, repair, inspect], "duplicate declaration: inspect"),
            ([inspect, shelve, {**repair, "next": []}], "repair must have at least one transition"),
        ]:
            with self.subTest(diagnostic=diagnostic):
                result = self.validate({**document, "stages": stages})
                self.assertEqual(result.returncode, 2)
                self.assertIn(diagnostic, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_converging_paths_and_unreachable_cycle(self):
        """Accept converging branches and validate cycles only on reachable paths."""
        result = self.validate({
            "entry": "sort",
            "outcomes": ["done", "unused"],
            "stages": [
                {"name": "sort", "next": ["cart", "desk"]},
                {"name": "cart", "next": ["record"]},
                {"name": "desk", "next": ["record"]},
                {"name": "record", "next": ["done"]},
                {"name": "spare", "next": ["spare"]},
            ],
        })
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Reachable outcomes: done\n")

    def test_missing_reference_in_unreachable_stage(self):
        """Identify a dangling reference even outside the entry route."""
        result = self.validate({
            "entry": "sort",
            "outcomes": ["done"],
            "stages": [
                {"name": "sort", "next": ["done"]},
                {"name": "spare", "next": ["absent"]},
            ],
        })
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing stage absent in unreachable transition spare -> absent", result.stderr)


if __name__ == "__main__":
    unittest.main()
