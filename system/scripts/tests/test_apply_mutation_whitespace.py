"""Regression tests for bounded mutation whitespace handling.

Run: python3 -m unittest system/scripts/tests/test_apply_mutation_whitespace.py
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

EXECUTOR = Path(__file__).resolve().parents[1] / "apply_mutation.py"


class MutationWhitespaceTests(unittest.TestCase):
    def apply(self, original, old, new, wrap=lambda value: value, error=None, expected_blob_sha=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            target = root / "fixture.md"
            target.write_bytes(original)
            expected = subprocess.check_output(
                ["git", "hash-object", "fixture.md"], cwd=root, text=True
            ).strip()
            request = {
                "version": 1,
                "operation": "replace_exact",
                "path": "fixture.md",
                "expected_blob_sha": expected if expected_blob_sha is None else expected_blob_sha,
                "old": old,
                "new": new,
            }
            env = dict(os.environ, MUTATION_REQUEST_JSON=wrap(json.dumps(request)))
            run = subprocess.run(
                [sys.executable, str(EXECUTOR)], cwd=root, env=env,
                capture_output=True, text=True,
            )
            if error is not None:
                self.assertNotEqual(run.returncode, 0)
                self.assertIn(error, run.stderr)
                self.assertEqual(target.read_bytes(), original)
                return
            self.assertEqual(run.returncode, 0, run.stderr)
            result = target.read_bytes()
            subprocess.run(["git", "add", "fixture.md"], cwd=root, check=True)
            check = subprocess.run(
                ["git", "diff", "--cached", "--check"], cwd=root,
                capture_output=True, text=True,
            )
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            return result

    def test_eof_extra_blank_lines_removed(self):
        self.assertEqual(
            self.apply(b"Header\n\nLast.\n\n", "Last.", "Last.\n\nNew.\n\n"),
            b"Header\n\nLast.\n\nNew.\n",
        )

    def test_trailing_spaces_removed(self):
        self.assertEqual(
            self.apply(b"A\nB\n", "B", "B  \nC\t"),
            b"A\nB\nC\n",
        )

    def test_midfile_preserves_other_content(self):
        self.assertEqual(
            self.apply(b"Start\n\nMiddle\n\nEnd\n", "Middle", "Middle\nAdded"),
            b"Start\n\nMiddle\nAdded\n\nEnd\n",
        )

    def test_single_newline_remains(self):
        self.assertEqual(
            self.apply(b"Intro\nLast\n", "Last", "Last\nAdded\n"),
            b"Intro\nLast\nAdded\n",
        )


    def test_fenced_json(self):
        for prefix in ("```json", "```JSON", "```"):
            with self.subTest(prefix=prefix):
                self.assertEqual(
                    self.apply(b"A\n", "A", "B",
                               wrap=lambda value: prefix + "\n" + value + "\n```"),
                    b"B\n",
                )

    def test_invalid_request_wrappers(self):
        for wrap in (
            lambda value: "{",
            lambda value: "Explanation\n```json\n" + value + "\n```",
            lambda value: "```json\n" + value + "\n```\n```json\n{}\n```",
            lambda value: "```json\n" + value,
        ):
            with self.subTest(wrap=wrap):
                self.apply(b"A\n", "A", "B", wrap=wrap,
                           error="Issue body must be valid JSON")

    def test_stale_blob_rejected(self):
        self.apply(b"A\n", "A", "B", expected_blob_sha="0" * 40,
                   error="Revision conflict")

    def test_ambiguous_old_text_rejected(self):
        self.apply(b"A\nA\n", "A", "B", error="found 2")

    def test_missing_old_text_rejected(self):
        self.apply(b"A\n", "Z", "B", error="found 0")

    def test_empty_old_text_rejected(self):
        self.apply(b"A\n", "", "B", error="must not be empty")

    def test_non_object_json(self):
        for value in ("null", "[]", "1", '"text"'):
            with self.subTest(value=value):
                self.apply(b"A\n", "A", "B", wrap=lambda _: value,
                           error="Issue body must be a JSON object")


if __name__ == "__main__":
    unittest.main()
