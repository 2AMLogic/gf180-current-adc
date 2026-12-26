#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# /// script
# dependencies = ["markdown-it-py==4.0.0"]
# ///
"""Item-10 check: the root README still links the spec table, the reproduction guide and the license.

The item-10 inventories list `README.md` presence-only, because its status section changes as
the design advances. This check keeps what item 10 asks of the README from being edited away:
each target must exist and have a link in the rendered Markdown.

Exit 0 when every link holds, 1 otherwise (the failing links go to stderr).
"""

from __future__ import annotations

import sys
from pathlib import Path
from posixpath import normpath
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode

REPO_ROOT = Path(__file__).resolve().parent.parent
LINKS = ("spec/target-spec.md", "REPRODUCE.md", "LICENSE")


def markdown_link_targets(readme: str) -> set[str]:
    targets = set()
    document = SyntaxTreeNode(MarkdownIt("commonmark").enable("table").parse(readme))
    for link in document.walk():
        if link.type != "link":
            continue
        if not any(
            node.type == "image" or (node.type in ("text", "code_inline") and node.content.strip())
            for node in link.walk(include_self=False)
        ):
            continue
        try:
            href = urlsplit(link.attrs["href"])
        except ValueError:
            continue
        if not href.scheme and not href.netloc:
            targets.add(normpath(unquote(href.path)))
    return targets


def main() -> int:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    targets = markdown_link_targets(readme)
    problems = [f"README.md has no visible Markdown link to {t}" for t in LINKS if t not in targets]
    problems += [f"README.md link target {t} is missing" for t in LINKS if not (REPO_ROOT / t).is_file()]
    for problem in problems:
        print(f"check_readme: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
