from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import unittest

CLI = Path(__file__).with_name("toc_text_contract.py").resolve()


def row(text="1.1. Field notes", level=2, **extra):
    return {"level": level, "text": text, **extra}


class Contract(unittest.TestCase):
    def run_case(self, left, right):
        with TemporaryDirectory() as tmp:
            a, b = (Path(tmp) / p for p in ("expect.json", "actual.json"))
            for path, value in ((a, left), (b, right)):
                path.write_text(json.dumps(value), encoding="utf-8")
            return subprocess.run([sys.executable, "-B", str(CLI), str(a), str(b)],
                                  capture_output=True, text=True, check=False)

    def test_omitted_number_is_detected(self):
        result = self.run_case([row()], [row("Field notes")])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["issues"],
                         [{"code": "entry_mismatch", "entry": 1, "fields": ["text"]}])

    def test_changed_number_is_detected_without_printing_titles(self):
        result = self.run_case([row()], [row("1.2. Field notes")])
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Field notes", result.stdout)

    def test_levels_distinguished(self):
        result = self.run_case([row()], [row(level=1)])
        self.assertEqual(json.loads(result.stdout)["issues"][0]["fields"], ["level"])

    def test_unicode_compatibility_without_erasing_punctuation(self):
        self.assertEqual(self.run_case([row("1.1. Café sem pressa")],
                                       [row(" 1.1.\tCafe\u0301\u00a0sem pressa  ")]).returncode, 0)
        self.assertEqual(self.run_case([row("IV. Map")], [row("IV Map")]).returncode, 1)

    def test_page_ignored_but_document_mismatch_detected(self):
        left = [row(document="A", page="2")]
        self.assertEqual(self.run_case(left, [row(document="A", page="7")]).returncode, 0)
        self.assertEqual(json.loads(self.run_case(left, [row(document="B")]).stdout)
                         ["issues"][0]["fields"], ["document"])

    def test_duplicate_titles_valid_in_order(self):
        left = [row(document="A"), row(document="B")]
        self.assertEqual(self.run_case(left, left).returncode, 0)
        self.assertEqual(self.run_case(left, list(reversed(left))).returncode, 1)

    def test_missing_extra_and_empty_list_cannot_pass(self):
        for left, right in (([row()], []), ([row()], [row(), row()]), ([], [])):
            self.assertEqual(self.run_case(left, right).returncode, 1)

    def test_invalid_schema(self):
        for bad in ({}, [{"text": "1.1. Test", "level": True}], [row("  ")]):
            result = self.run_case([row()], bad)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
