#!/usr/bin/env python3
"""Sync the Latest Writing section in README.md from https://mazenaymn.me/blog."""

from __future__ import annotations

import html
from html.parser import HTMLParser
import pathlib
import re
import sys
import urllib.error
import urllib.request

WORKSPACE_ROOT = pathlib.Path(__file__).resolve().parents[2]
README_PATH = WORKSPACE_ROOT / "README.md"
BLOG_URL = "https://mazenaymn.me/blog"
BASE_URL = "https://mazenaymn.me"
MAX_POSTS = 5

START_MARKER = "<!-- WRITING:START -->"
END_MARKER = "<!-- WRITING:END -->"


class BlogListParser(HTMLParser):
    """Parse Astro SSR post links from https://mazenaymn.me/blog."""

    def __init__(self) -> None:
        super().__init__()
        self.posts: list[dict[str, object]] = []
        self._in_post_link = False
        self._link_depth = 0
        self._current_post: dict[str, object] | None = None
        self._capture_field: str | None = None
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == "a" and not self._in_post_link:
            href = (attr_map.get("href") or "").strip()
            if href.startswith("/blog/") and len(href) > len("/blog/"):
                self._in_post_link = True
                self._link_depth = 1
                self._current_post = {
                    "href": href,
                    "title": "",
                    "description": "",
                    "tags": [],
                    "date": "",
                }
                return

        if not self._in_post_link or self._current_post is None:
            return

        if tag == "a":
            self._link_depth += 1
        elif tag == "h2":
            self._capture_field = "title"
            self._buffer = []
        elif tag == "p":
            self._capture_field = "description"
            self._buffer = []
        elif tag == "time":
            self._capture_field = "date"
            self._buffer = []
        elif tag == "span":
            classes = (attr_map.get("class") or "").split()
            if "tag" in classes:
                self._capture_field = "tag"
                self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._capture_field:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if not self._in_post_link or self._current_post is None:
            return

        if self._capture_field:
            text = re.sub(r"\s+", " ", html.unescape("".join(self._buffer))).strip()
            if tag == "h2" and self._capture_field == "title":
                self._current_post["title"] = text
                self._capture_field = None
            elif tag == "p" and self._capture_field == "description":
                self._current_post["description"] = text
                self._capture_field = None
            elif tag == "time" and self._capture_field == "date":
                self._current_post["date"] = text
                self._capture_field = None
            elif tag == "span" and self._capture_field == "tag":
                if text:
                    self._current_post["tags"].append(text)  # type: ignore[union-attr]
                self._capture_field = None

        if tag == "a":
            self._link_depth -= 1
            if self._link_depth <= 0:
                if self._current_post.get("title"):
                    self.posts.append(self._current_post)
                self._in_post_link = False
                self._current_post = None
                self._capture_field = None


def fetch_posts() -> list[dict[str, object]]:
    request = urllib.request.Request(
        BLOG_URL,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        content = response.read().decode("utf-8", errors="replace")

    parser = BlogListParser()
    parser.feed(content)

    # Deduplicate by href while preserving order
    seen: set[str] = set()
    unique_posts: list[dict[str, object]] = []
    for post in parser.posts:
        href = str(post["href"])
        if href in seen:
            continue
        seen.add(href)
        unique_posts.append(post)

    return unique_posts[:MAX_POSTS]


def format_markdown(posts: list[dict[str, object]]) -> str:
    lines: list[str] = []
    for post in posts:
        url = f"{BASE_URL}{post['href']}"
        title = str(post["title"])
        date = str(post.get("date") or "")
        tags = list(post.get("tags") or [])
        description = str(post.get("description") or "")

        meta_parts: list[str] = []
        if date:
            meta_parts.append(f"`{date}`")
        if tags:
            tag_str = " ".join(f"`{tag}`" for tag in tags[:4])
            meta_parts.append(tag_str)

        meta = f" — {' · '.join(meta_parts)}" if meta_parts else ""
        lines.append(f"- **[{title}]({url})**{meta}")
        if description:
            lines.append(f"  <br/><sub>{description}</sub>")
    return "\n".join(lines)


def update_readme(markdown_block: str) -> bool:
    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"({re.escape(START_MARKER)}\n)(.*?)(\n{re.escape(END_MARKER)})",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError(
            f"Could not find {START_MARKER} ... {END_MARKER} markers in {README_PATH}"
        )

    updated = pattern.sub(rf"\1{markdown_block}\3", content, count=1)
    if updated == content:
        return False

    README_PATH.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    try:
        posts = fetch_posts()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"Warning: could not fetch {BLOG_URL} ({exc}); keeping existing README entries.", file=sys.stderr)
        return 0

    if not posts:
        print(f"Warning: no blog posts parsed from {BLOG_URL}; keeping existing README entries.", file=sys.stderr)
        return 0

    block = format_markdown(posts)
    changed = update_readme(block)
    print(f"Synced {len(posts)} posts from {BLOG_URL} (changed={changed}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
