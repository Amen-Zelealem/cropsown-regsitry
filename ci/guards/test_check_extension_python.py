"""Exercise the guard against real commits in a temporary repository."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


GUARD = Path(__file__).with_name("check_extension_python.py").resolve()
SOURCE = "registry-extension/src/extension/sample.py"


class ExtensionPythonGuardTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        self.git("init", "-q")
        self.git("config", "user.email", "tests@example.invalid")
        self.git("config", "user.name", "Guard tests")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "core.hooksPath", str(self.repo / ".git" / "hooks-disabled"))

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def commit(self, path, content):
        target = self.repo / path
        if content is None:
            target.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        self.git("add", "--", path)
        self.git("commit", "-qm", "Update fixture")
        return self.git("rev-parse", "HEAD")

    def check(self, before, after, path=SOURCE, labels=()):
        if before is None:
            base = self.commit("README.md", b"# Base\n")
        else:
            base = self.commit(path, before)
        head = self.commit(path, after)
        environment = dict(os.environ, PR_LABELS=json.dumps([{"name": name} for name in labels]))
        return subprocess.run(
            [sys.executable, str(GUARD), base, head],
            cwd=self.repo,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_added_file(self):
        result = self.check(None, b"")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"{SOURCE!r}: 0 -> 0 lines (added)", result.stdout)

    def test_grown_file(self):
        result = self.check(b"x = 1\n", b"x = 1\ny = 2")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"{SOURCE!r}: 1 -> 2 lines (grown)", result.stdout)

    def test_shrunk_file(self):
        result = self.check(b"x = 1\ny = 2\n", b"x = 1\n")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_deleted_file(self):
        result = self.check(b"x = 1\n", None)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_exempt_directories(self):
        for directory in ("tests", "test", "ci"):
            with self.subTest(directory=directory):
                path = f"registry-extension/src/extension/{directory}/test_sample.py"
                result = self.check(b"x = 1\n", b"x = 1\ny = 2\n", path=path)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_pr_behind_base(self):
        self.commit(SOURCE, b"x = 1\ny = 2\n")
        self.git("checkout", "-qb", "topic")
        head = self.commit("README.md", b"# PR change\n")
        self.git("checkout", "-q", "-")
        base = self.commit(SOURCE, b"x = 1\n")

        result = subprocess.run(
            [sys.executable, str(GUARD), base, head],
            cwd=self.repo,
            env=dict(os.environ, PR_LABELS="[]"),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)


    def test_label_override(self):
        result = self.check(b"x = 1\n", b"x = 1\ny = 2\n", labels=("python-justified",))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("waived by the python-justified label", result.stdout)
