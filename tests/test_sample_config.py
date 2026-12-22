"""Test the public demo config schema.

Install jsonschema, then run: python -m unittest discover -s tests
"""

import json
import unittest
from pathlib import Path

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
