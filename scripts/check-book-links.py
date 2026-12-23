#!/usr/bin/env python3
"""Fail when a relative markdown link in src/ does not resolve.

Checks file targets and heading anchors. Skips http(s), mailto, and links
inside fenced code blocks. `mdbook test` compiles Rust samples; it does not
check these links.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
FENCE_RE = re.compile(r"^```")
HTML_ID_RE = re.compile(r'\bid=["\']([^"\']+)["\']')
EXPLICIT_ID_RE = re.compile(r"\{#([^}]+)\}")


def slug(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"\s+", "-", text)
    return text.strip("-")


def strip_fences(lines: list[str]) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    in_fence = False
    for i, line in enumerate(lines, 1):
        if FENCE_RE.match(line.strip()):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append((i, line))
    return out


def heading_ids(path: Path) -> set[str]:
    ids: set[str] = set()
    counts: dict[str, int] = {}
    text = path.read_text(encoding="utf-8")
    for raw in text.splitlines():
        for html_id in HTML_ID_RE.findall(raw):
            ids.add(html_id)
        match = HEADING_RE.match(raw)
        if not match:
            continue
        title = match.group(2).strip()
        explicit = EXPLICIT_ID_RE.search(title)
        if explicit:
            ids.add(explicit.group(1))
            title = EXPLICIT_ID_RE.sub("", title).strip()
        base = slug(title)
        if not base:
            continue
        n = counts.get(base, 0)
        counts[base] = n + 1
        ids.add(base if n == 0 else f"{base}-{n}")
    return ids


def iter_markdown() -> list[Path]:
    return sorted(p for p in SRC.rglob("*.md") if p.is_file())


def split_target(raw: str) -> tuple[str, str]:
    target = raw.strip()
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1]
    if " " in target:
        target = target.split(" ", 1)[0]
    if "#" in target:
        path, anchor = target.split("#", 1)
        return path, anchor
    return target, ""


def main() -> int:
    errors: list[str] = []
    heading_cache: dict[Path, set[str]] = {}

    for md in iter_markdown():
        lines = md.read_text(encoding="utf-8").splitlines()
        for lineno, line in strip_fences(lines):
            for _label, raw in LINK_RE.findall(line):
                href = raw.strip()
                if not href or href.startswith(("http://", "https://", "mailto:", "irc:")):
                    continue
                path_part, anchor = split_target(href)
                if path_part.startswith("/"):
                    errors.append(f"{md.relative_to(ROOT)}:{lineno}: absolute link {href}")
                    continue
                if path_part == "":
                    dest = md
                else:
                    dest = (md.parent / path_part).resolve()
                    try:
                        dest.relative_to(ROOT)
                    except ValueError:
                        errors.append(
                            f"{md.relative_to(ROOT)}:{lineno}: link leaves the repo: {href}"
                        )
                        continue
                if not dest.exists():
                    errors.append(f"{md.relative_to(ROOT)}:{lineno}: missing {href}")
                    continue
                if anchor and dest.suffix == ".md":
                    ids = heading_cache.setdefault(dest, heading_ids(dest))
                    if anchor not in ids:
                        errors.append(
                            f"{md.relative_to(ROOT)}:{lineno}: missing anchor #{anchor} in {dest.relative_to(ROOT)}"
                        )

    if errors:
        print("check-book-links: broken links", file=sys.stderr)
        for err in errors:
            print(err, file=sys.stderr)
        return 1
    print(f"check-book-links: OK ({len(iter_markdown())} markdown files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
