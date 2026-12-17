#!/usr/bin/env python3
"""Repair mdBook sidebar markup and search startup after the book is built.

mdBook 0.4.43 opens a chapter-item for every part title and then writes a
second list item without closing the first. The search field is on screen
while searchindex.json is still loading, and the key listener is attached
only after that load.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# mdBook opens a chapter-item, then a part-title item, and never closes the first.
# After a nested section the chapter-item is not marked affix.
PART_TITLE = re.compile(
    r'<li class="chapter-item(?: affix)? "><li class="part-title">(.*?)</li>'
)

SEARCH_REPLAY_OLD = """        // If reloaded, do the search or mark again, depending on the current url parameters
        doSearchOrMarkFromUrl();
    }
"""
SEARCH_REPLAY_NEW = """        // If reloaded, do the search or mark again, depending on the current url parameters
        doSearchOrMarkFromUrl();
        // The field is visible while the index is still downloading. Replay a query
        // typed during that gap. doSearch ignores a repeat of the same term.
        if (searchbar && searchbar.value.trim() !== "") {
            current_searchterm = "";
            doSearch(searchbar.value.trim());
        }
    }
"""

SEARCH_FETCH_OLD = "    fetch(path_to_root + 'searchindex.json')\n"
SEARCH_FETCH_NEW = """    // Enter in the visible search field must not reload the page before init runs.
    document.addEventListener('submit', function(e) { e.preventDefault(); }, false);

    fetch(path_to_root + 'searchindex.json')
"""


def close_part_titles(text: str) -> str:
    """Turn each unclosed part-title pair into one list item."""
    return PART_TITLE.sub(
        r'<li class="chapter-item affix part-title">\1</li>',
        text,
    )


def patch_searcher(text: str) -> str:
    if SEARCH_REPLAY_OLD not in text:
        raise SystemExit("searcher.js is missing the init tail this patch expects")
    if SEARCH_FETCH_OLD not in text:
        raise SystemExit("searcher.js is missing the searchindex fetch this patch expects")
    text = text.replace(SEARCH_REPLAY_OLD, SEARCH_REPLAY_NEW, 1)
    text = text.replace(SEARCH_FETCH_OLD, SEARCH_FETCH_NEW, 1)
    return text


def patch_book(book_dir: Path) -> None:
    toc_files = [book_dir / "toc.js", book_dir / "toc.html"]
    for path in toc_files:
        if not path.is_file():
            print(f"::error::missing {path}", file=sys.stderr)
            raise SystemExit(1)
        original = path.read_text(encoding="utf-8")
        updated = close_part_titles(original)
        if updated == original:
            print(f"::error::{path} had no part-title markup to repair", file=sys.stderr)
            raise SystemExit(1)
        if PART_TITLE.search(updated):
            print(f"::error::{path} still has an unclosed part title", file=sys.stderr)
            raise SystemExit(1)
        path.write_text(updated, encoding="utf-8")
        print(f"closed part titles in {path.name}")

    searcher = book_dir / "searcher.js"
    if not searcher.is_file():
        print(f"::error::missing {searcher}", file=sys.stderr)
        raise SystemExit(1)
    searcher.write_text(patch_searcher(searcher.read_text(encoding="utf-8")), encoding="utf-8")
    print("searcher.js replays a query typed before the index loads")


def main() -> int:
    book_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "book")
    if not book_dir.is_dir():
        print(f"::error::book directory not found: {book_dir}", file=sys.stderr)
        return 1
    patch_book(book_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
