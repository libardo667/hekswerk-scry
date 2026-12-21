"""Mutation checks must never edit the developer's files, even during a test."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from hekswerk_scry.lean.processes import run_program


class TestMutationCheck(unittest.TestCase):
    def test_only_the_copy_changes_while_tests_are_running(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "scripts").mkdir()
            script = Path(__file__).parents[1] / "scripts" / "mutation_check.py"
            shutil.copy(script, root / "scripts")
            (root / "lean" / "Examples").mkdir(parents=True)
            (root / "benchmarks").mkdir()
            package = root / "src" / "hekswerk_scry"
            package.mkdir(parents=True)
            (package / "__init__.py").touch()
            target = package / "sample.py"
            target.write_text("value = 1\n", encoding="utf-8")
            tests = root / "tests"
            tests.mkdir()
            (tests / "__init__.py").touch()
            observations = root / "observations"
            (tests / "test_sample.py").write_text(f"""
import unittest
from pathlib import Path
from hekswerk_scry import sample

class SampleTest(unittest.TestCase):
    def test_value(self):
        if sample.value != 1:
            Path({str(observations)!r}).write_bytes(Path({str(target)!r}).read_bytes())
        self.assertEqual(sample.value, 1)
""", encoding="utf-8")
            result = run_program([sys.executable, "-c", """
from scripts import mutation_check as check
check.MUTATIONS = [("src/hekswerk_scry/sample.py", "1", "2", "wrong value")]
raise SystemExit(check.main())
"""], cwd=root, timeout=10)
            self.assertEqual(result.exit_code, 0, result.stdout + result.stderr)
            self.assertEqual(observations.read_bytes(), b"value = 1\n")
