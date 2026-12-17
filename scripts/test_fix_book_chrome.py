#!/usr/bin/env python3
"""Checks for scripts/fix-book-chrome.py."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "fix_book_chrome", ROOT / "scripts" / "fix-book-chrome.py"
)
fix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fix)


class FixBookChromeTest(unittest.TestCase):
    def test_part_title_becomes_one_list_item(self):
        raw = (
            '<ol class="chapter">'
            '<li class="chapter-item affix "><a href="introduction.html">Introduction</a></li>'
            '<li class="chapter-item affix "><li class="part-title">Getting Started</li>'
            '<li class="chapter-item "><a href="getting-started/installation.html">Installation</a></li>'
            "</ol>"
        )
        got = fix.close_part_titles(raw)
        self.assertNotIn("<li class=\"chapter-item affix \"><li", got)
        self.assertIn(
            '<li class="chapter-item affix part-title">Getting Started</li>',
            got,
        )
        self.assertEqual(got.count("<li"), got.count("</li>"))

    def test_part_title_after_a_nested_section(self):
        raw = (
            '</ol></li><li class="chapter-item "><li class="part-title">Architecture</li>'
            '<li class="chapter-item "><a href="architecture/system-overview.html">Stack</a></li>'
        )
        got = fix.close_part_titles(raw)
        self.assertIn(
            '<li class="chapter-item affix part-title">Architecture</li>',
            got,
        )
        self.assertNotIn("<li class=\"part-title\">", got)

    def test_searcher_replays_a_typed_query(self):
        sample = (
            "        // If reloaded, do the search or mark again, depending on the current url parameters\n"
            "        doSearchOrMarkFromUrl();\n"
            "    }\n"
            "    fetch(path_to_root + 'searchindex.json')\n"
        )
        got = fix.patch_searcher(sample)
        self.assertIn("current_searchterm = \"\";", got)
        self.assertIn("doSearch(searchbar.value.trim());", got)
        self.assertIn("e.preventDefault()", got)
        self.assertIn("fetch(path_to_root + 'searchindex.json')", got)


if __name__ == "__main__":
    unittest.main()
