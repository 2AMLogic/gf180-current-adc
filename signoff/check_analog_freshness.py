#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Item-1 freshness check for the analog partition.

`layout/build/current_adc_macro.spice` is the SPICE view `layout/gen_current_adc.py` derives from
`design/current_adc_macro.spice` and `design/vendor/comparator.spice`. The generator is
deterministic, so freshness is checked by regenerating the macro views into a scratch directory
and byte-comparing the SPICE view with the committed one. Needs the `klayout` package; the
inventory runs it as `uv run --no-project --with klayout==0.30.14 python -I <this file>`, the
form `layout/README.md` documents for the generator.

Exit 0 when the bytes match, 1 otherwise.
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "layout"))

import gen_current_adc as gen  # noqa: E402

COMMITTED = REPO_ROOT / "layout" / "build" / f"{gen.MACRO}.spice"


def main() -> int:
    with tempfile.TemporaryDirectory() as scratch:
        gen.build_macro(Path(scratch))
        fresh = hashlib.sha256((Path(scratch) / f"{gen.MACRO}.spice").read_bytes()).hexdigest()
    committed = hashlib.sha256(COMMITTED.read_bytes()).hexdigest()
    if fresh != committed:
        print(
            f"check_analog_freshness: {COMMITTED.relative_to(REPO_ROOT)} hashes to {committed}, "
            f"the generator produces {fresh}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
