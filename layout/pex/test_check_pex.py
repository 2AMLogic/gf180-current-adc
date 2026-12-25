#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Negative controls for `check_pex.py`: the committed netlist passes, a damaged one fails.

Each case edits an in-memory copy of the committed extracted netlist; no file is written.
Run from the repository root: python3 layout/pex/test_check_pex.py
"""
import re
import unittest

import check_pex as cp

REFERENCE = cp.REFERENCE.read_text()
RAW = cp.RAW.read_text()


def cards(text):
    """The netlist with continuation lines joined, so one card is one line."""
    return re.sub(r"\n\+ *", " ", text)


class CheckPex(unittest.TestCase):
    def fails(self, text, message):
        self.assertNotEqual(text, cards(RAW), "the mutation changed nothing")
        with self.assertRaisesRegex(cp.CheckError, message):
            cp.compare(REFERENCE, text)

    def test_committed_files_pass(self):
        self.assertEqual(cp.main([]), 0)
        cp.compare(REFERENCE, cards(RAW))

    def test_every_single_device_removal_fails(self):
        lines = cards(RAW).splitlines()
        devices = [i for i, line in enumerate(lines) if line.startswith("X")]
        self.assertEqual(len(devices), 80)
        for i in devices:
            self.fails("\n".join(lines[:i] + lines[i + 1:]), "device count")

    def test_every_single_pin_removal_fails(self):
        text = cards(RAW)
        header = re.search(r"^\.SUBCKT .*$", text, re.M).group(0)
        for pin in cp.PINS:
            tokens = header.split()
            tokens.remove(pin)
            self.fails(text.replace(header, " ".join(tokens)), "extracted ports")

    def test_mim_size_change_fails(self):
        self.fails(cards(RAW).replace("c_length=19.44U", "c_length=19U", 1), "drawn size")

    def test_moved_connection_fails(self):
        self.fails(cards(RAW).replace("i_in__t0 VSS__t", "vbias__t0 VSS__t", 1), "differs")


if __name__ == "__main__":
    unittest.main()
