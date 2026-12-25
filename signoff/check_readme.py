#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Item-10 check: the root README still links the spec table, the reproduction guide and the license.

The item-10 inventories list `README.md` presence-only, because its status section changes as
the design advances. This check keeps what item 10 asks of the README from being edited away:
each link below must still be there and its target must exist. It reads no other content.

Exit 0 when every link holds, 1 otherwise (the failing links go to stderr).
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LINKS = ("spec/target-spec.md", "REPRODUCE.md", "LICENSE")


def main() -> int:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    problems = [f"README.md has no link to {t}" for t in LINKS if f"]({t})" not in readme]
    problems += [f"README.md link target {t} is missing" for t in LINKS if not (REPO_ROOT / t).is_file()]
    for problem in problems:
        print(f"check_readme: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
