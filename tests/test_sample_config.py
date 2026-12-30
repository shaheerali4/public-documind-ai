"""Test the public demo config schema.

Install jsonschema, then run: python -m unittest discover -s tests
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]


class DemoSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample = json.loads((ROOT / "sample-config.json").read_text(encoding="utf-8"))
        cls.schema = json.loads((ROOT / "sample-config.schema.json").read_text(encoding="utf-8"))
        cls.validator = Draft202012Validator(cls.schema)

    def test_committed_sample_is_valid(self):
        Draft202012Validator.check_schema(self.schema)
        self.assertEqual(self.sample["$schema"], "./sample-config.schema.json")
        self.validator.validate(self.sample)

    def test_non_demo_settings_are_rejected(self):
        changes = (
            {"mode": "production"},
            {"documentStorage": "enabled"},
            {"credentialsIncluded": True},
            {"apiKey": "fictional"},
        )
        for change in changes:
            with self.subTest(change=change):
                self.assertFalse(self.validator.is_valid({**self.sample, **change}))

    def test_demo_safety_flags_are_required(self):
        for key in ("mode", "documentStorage", "credentialsIncluded"):
            with self.subTest(key=key):
                without_key = self.sample.copy()
                del without_key[key]
                self.assertFalse(self.validator.is_valid(without_key))


class DemoConfigCommandTests(unittest.TestCase):
    def run_checker(self, contents):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "example.json"
            path.write_text(contents, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(ROOT / "tools" / "validate_demo_config.py"), str(path)],
                cwd=directory,
                capture_output=True,
                text=True,
                check=False,
            )

    def test_accepts_the_sample_from_another_working_directory(self):
        result = self.run_checker((ROOT / "sample-config.json").read_text(encoding="utf-8"))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_json_reports_a_line_and_column(self):
        result = self.run_checker("{\n ")
        self.assertEqual(result.returncode, 1)
        self.assertIn("line 2, column 2", result.stderr)

    def test_schema_error_does_not_print_config_values(self):
        sample = json.loads((ROOT / "sample-config.json").read_text(encoding="utf-8"))
        sample["mode"] = "example-private-value"
        result = self.run_checker(json.dumps(sample))
        self.assertEqual(result.returncode, 1)
        self.assertIn("$.mode: failed the const schema rule", result.stderr)
        self.assertNotIn(sample["mode"], result.stderr)

    def test_repeated_json_keys_cannot_hide_an_earlier_setting(self):
        contents = (
            '{"mode":"production","mode":"demo",'
            '"documentStorage":"disabled","credentialsIncluded":false}'
        )
        result = self.run_checker(contents)
        self.assertEqual(result.returncode, 1)
        self.assertIn("a config key appears more than once", result.stderr)
        self.assertNotIn("production", result.stderr)

    def test_accepts_a_utf8_config_with_a_byte_order_mark(self):
        sample = (ROOT / "sample-config.json").read_text(encoding="utf-8")
        result = self.run_checker("\ufeff" + sample)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_accepts_demo_json_piped_to_standard_input(self):
        sample = (ROOT / "sample-config.json").read_bytes()
        result = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "validate_demo_config.py"), "-"],
            input=sample,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"Demo configuration is valid.", result.stdout)

    def test_lists_schema_field_names_when_required_values_are_missing(self):
        result = self.run_checker('{"note":"private-example-text"}')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            result.stderr.strip(),
            "Add the required fields mode, documentStorage, credentialsIncluded.",
        )
