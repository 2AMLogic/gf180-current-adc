# SPDX-License-Identifier: Apache-2.0
"""The solver tolerances a tightened deck sets, named once for every sim script that writes or reads them.

A tightened deck (issue #67) sets `reltol`, `vntol` and `abstol` on one `.options` line, in that
order. `gen_bench_requests.py` halves them on that line, `summarize_benches.py` reads them back to
mark a reading against its solver band, and `pex/gen_pex_requests.py` requires the complete ordered
line of the floor decks. The names and the patterns that read them live here, so a tolerance added
here reaches every reader and nothing is halved, checked or compared on a different set. Each caller
keeps its own line selection, boundary and failure.
"""
import re

TOL_NAMES = ("reltol", "vntol", "abstol")


def assignment(boundary=""):
    """Pattern for one `<name>=<value>` of a tolerance; `boundary` is what must precede the name."""
    return re.compile(rf"{boundary}({'|'.join(TOL_NAMES)})=(\S+)")


ASSIGNMENT = assignment()
ORDERED_LINE = re.compile(r"^\.options " + r" ".join(rf"{n}=\S+" for n in TOL_NAMES) + r"$", re.M)
