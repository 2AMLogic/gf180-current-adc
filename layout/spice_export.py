#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Standard-library SPICE view renderer for `current_adc_macro`.

`layout/build/current_adc_macro.spice` is `design/current_adc_macro.spice` with its
`.include "vendor/comparator.spice"` replaced by the vendored comparator's subcircuits, inlined
in leaf-first order so single-pass Netgen.LVS, ngspice and klt lvs all resolve
`comparator_dut_{analog,latch}` without forward-reference placeholders.

`gen_current_adc.py` writes the view among the macro's other exports, and
`signoff/check_analog_freshness.py` renders the same text to byte-compare it with the committed
view. Only the standard library is imported here, so that comparison needs neither KLayout nor
`uv`.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent

MACRO_SOURCE = "design/current_adc_macro.spice"
COMPARATOR_SOURCE = "design/vendor/comparator.spice"
COMPARATOR_INCLUDE = '.include "vendor/comparator.spice"'

COMPARATOR_REPO = "2AMLogic/gf180-comparator"
COMPARATOR_COMMIT = "cc289f9b5237be377ef2224008f7a524d99616d4"
LEAF_FIRST = ("comparator_dut_analog", "comparator_dut_latch", "comparator_dut")

_SUBCIRCUIT = re.compile(
    r"^\.subckt\s+(\S+)\b.*?^\.ends\b[^\n]*", flags=re.MULTILINE | re.DOTALL
)


class SpiceView(NamedTuple):
    text: str
    comparator_sha256: str


def render_spice() -> SpiceView:
    """Render the SPICE view from the two committed design sources.

    `comparator_sha256` digests the comparator source as inlined: the value the layout manifest
    records as `comparator_source.spice_sha256`.
    """
    comp_spice = (REPO_ROOT / COMPARATOR_SOURCE).read_text()
    macro_spice_src = (REPO_ROOT / MACRO_SOURCE).read_text()
    comp_subckts = {m.group(1): m.group(0) for m in _SUBCIRCUIT.finditer(comp_spice)}
    ordered_comp_spice = "\n\n".join(
        [
            f"* Vendored from {COMPARATOR_SOURCE} ({COMPARATOR_REPO} @ {COMPARATOR_COMMIT})",
            "* Subcircuits ordered leaf-first for single-pass Netgen.LVS compatibility.",
            *(comp_subckts[name] for name in LEAF_FIRST),
        ]
    )
    return SpiceView(
        text=macro_spice_src.replace(COMPARATOR_INCLUDE, ordered_comp_spice),
        comparator_sha256=hashlib.sha256(comp_spice.encode()).hexdigest(),
    )
