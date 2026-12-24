import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from fragment_target_check import check


def link(href, expected_id):
    return dict(href=href, expected_id=expected_id)


class FragmentTests(unittest.TestCase):
    def test_translated_percent_encoded_heading(self):
        self.assertEqual(check('<h2 id="\u76e3\u8996">Test</h2>',
                               [link('/ja/watch#%E7%9B%A3%E8%A6%96', '\u76e3\u8996')]), [])

    def test_old_english_fragment_does_not_match_local_heading(self):
        self.assertEqual(len(check('<h2 id="local-checks">Test</h2>',
                                   [link('/ja/watch#health-checks', 'local-checks')])), 1)

    def test_english_fallback_can_use_english_heading(self):
        self.assertEqual(check('<h2 id="health-checks">Test</h2>',
                               [link('/ja/watch#health-checks', 'health-checks')]), [])

    def test_missing_section_falls_back_to_page_only(self):
        self.assertEqual(check('<h2 id="other">Test</h2>', [link('/ja/watch', None)]), [])
        self.assertEqual(len(check('', [link('/ja/watch#old', None)])), 1)

    def test_duplicate_and_wrong_element(self):
        for html in ['<h2 id="x"></h2><div id="x"></div>', '<p id="x"></p>', '']:
            with self.subTest(html=html):
                self.assertTrue(check(html, [link('/watch#x', 'x')]))

    def test_wrong_existing_heading_is_not_a_pass(self):
        self.assertTrue(check('<h2 id="x"></h2><h2 id="y"></h2>', [link('/watch#y', 'x')]))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as root:
            html = Path(root) / 'article.html'
            links = Path(root) / 'links.json'
            html.write_text('<h2 id="x">Target</h2>', encoding='utf-8')
            script = Path(__file__).with_name('fragment_target_check.py')
            for rows, code in [([link('/watch#x', 'x')], 0),
                               ([link('/watch#old', 'x')], 1),
                               ([{'href': '/watch'}], 2)]:
                links.write_text(json.dumps(rows), encoding='utf-8')
                result = subprocess.run([sys.executable, script, html, links],
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, code, result.stderr + result.stdout)
