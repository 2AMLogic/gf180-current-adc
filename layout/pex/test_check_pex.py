#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Negative controls for `check_pex.py`: the committed netlist passes, a damaged one fails.

Each case edits an in-memory copy of the committed extracted netlist or of the reference; no file
is written. Run from the repository root: python3 layout/pex/test_check_pex.py
"""
import re
import unittest
from fractions import Fraction


import check_pex as cp

REFERENCE = cp.REFERENCE.read_text()
RAW = cp.RAW.read_text()
SWITCHES = {"XM_rst": "X$16", "XM_range": "X$17", "XM_park": "X$18"}
DRAWN = "ad=1p as=1p pd=4u ps=4u"  # what design/current_adc_macro.spice declares since DR-0007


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

    def junctions_refuse(self, reference, extracted, message):
        """`compare` refuses the two netlists with `message` (LVS compares no diffusion geometry)."""
        with self.assertRaisesRegex(cp.CheckError, message):
            cp.compare(reference, extracted)

    def test_the_declared_junctions_before_dr0007_are_refused(self):
        declared = REFERENCE.replace(DRAWN, "ad=0.75p as=0.75p pd=3.5u ps=3.5u")
        self.assertEqual(declared.count("ad=0.75p"), 3)
        self.junctions_refuse(declared, cards(RAW), "XM_rst: declared ad=0.75p differs from the extracted AD=1P")

    def test_every_switch_is_found_and_held_to_its_drawn_junctions(self):
        record, _ = cp.compare(REFERENCE, cards(RAW))
        self.assertEqual({(r["reference"], r["extracted"]) for r in record["switch_junctions"]}, set(SWITCHES.items()))
        for name, card in SWITCHES.items():
            line = next(l for l in cards(RAW).splitlines() if l.startswith(card + " "))
            self.assertRegex(line, r"nfet_03v3 L=2U W=1U AS=1P AD=1P PS=4U PD=4U$")
            for old, new, message in (("AS=1P", "AS=0.75P", "as=1p differs from the extracted AS=0.75P"),
                                      ("PD=4U", "PD=3.5U", "pd=4u differs from the extracted PD=3.5U")):
                mutated = cards(RAW).replace(line, line.replace(old, new), 1)
                self.junctions_refuse(REFERENCE, mutated, f"{name}: declared {message}")

    def test_a_reference_editing_one_switch_junction_is_refused(self):
        edited = REFERENCE.replace("XM_park  amp_out range_r2_n c2_node VSS nfet_03v3 W=1u L=2u nf=1 m=1 " + DRAWN,
                                   "XM_park  amp_out range_r2_n c2_node VSS nfet_03v3 W=1u L=2u nf=1 m=1 ad=1p as=1p pd=3.5u ps=4u")
        self.assertNotEqual(edited, REFERENCE)
        self.junctions_refuse(edited, cards(RAW), "XM_park: declared pd=3.5u differs from the extracted PD=4U")

    def test_a_switch_without_a_declared_junction_is_refused(self):
        self.junctions_refuse(REFERENCE.replace(" ad=1p", "", 1), cards(RAW), "XM_rst: the reference netlist does not state ad")
        self.junctions_refuse(REFERENCE, cards(RAW).replace(" PS=4U", "", 1), "XM_rst: the extracted netlist does not state ps")

    def test_the_same_junction_in_another_spelling_passes(self):
        respelt = REFERENCE.replace("pd=4u ps=4u", "pd=4.0U ps=4000n", 1)
        self.assertNotEqual(respelt, REFERENCE)
        record, _ = cp.compare(respelt, cards(RAW))
        self.assertEqual(record["switch_junctions"][0]["pd_ps_um"], [4.0, 4.0])

    def test_scale_suffixes(self):
        one_p = Fraction(1, 10**12)
        for text in ("1p", "1P", "1pF", "1000f", "0.001n", "1pA", "1PICO"):
            self.assertEqual(cp.scaled(text), one_p, text)
        self.assertEqual(cp.scaled("0.75p"), Fraction(3, 4) * one_p)
        self.assertEqual((cp.scaled("4u"), cp.scaled("1"), cp.scaled("2k"), cp.scaled("1meg"), cp.scaled("3m")),
                         (Fraction(4, 10**6), Fraction(1), Fraction(2000), Fraction(10**6), Fraction(3, 1000)))
        for text in ("1x", "W/nf", "p", ""):
            with self.assertRaisesRegex(cp.CheckError, "no known scale suffix|not a number"):
                cp.scaled(text)


if __name__ == "__main__":
    unittest.main()
