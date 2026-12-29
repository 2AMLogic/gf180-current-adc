#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Item-1 freshness check for the analog partition.

`layout/build/current_adc_macro.spice` is the SPICE view `layout/spice_export.py` renders from
`design/current_adc_macro.spice` and `design/vendor/comparator.spice`, the text
`layout/gen_current_adc.py` writes with the macro's other views. The renderer is deterministic,
so freshness is checked by rendering the view again and byte-comparing it with the committed
one. The renderer imports only the standard library, and so does this check: the inventory runs
it as `python3 -I <this file>`, without KLayout or `uv`.

Exit 0 when the bytes match, 1 otherwise.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "layout"))

from spice_export import render_spice  # noqa: E402

COMMITTED = REPO_ROOT / "layout" / "build" / "current_adc_macro.spice"


def main() -> int:
    fresh = hashlib.sha256(render_spice().text.encode()).hexdigest()
    committed = hashlib.sha256(COMMITTED.read_bytes()).hexdigest()
    if fresh != committed:
        print(
            f"check_analog_freshness: {COMMITTED.relative_to(REPO_ROOT)} hashes to {committed}, "
            f"the renderer produces {fresh}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
