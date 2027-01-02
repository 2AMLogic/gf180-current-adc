#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Regression cases for missing crossings, supply-dependent extrema, and the last valid RTL count."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from run_mixed_check_vbias import HERE, REPO_ROOT, binding_cases
from summarize_benches import vbias_replay_inputs
from transfer_timing import TRANSIENT_STOP_S, trip_time_ps


class TransferLimits(unittest.TestCase):
    def test_replay_requires_the_report_and_its_exact_operating_points(self):
        with tempfile.TemporaryDirectory() as tmp, patch("summarize_benches.HERE", Path(tmp)):
            bench = Path(tmp) / "transfer-vbias"
            bench.mkdir()
            values = bench / "values.json"
            shutil.copyfile(HERE / "values.json", values)
            shutil.copyfile(HERE / "control.report.json", bench / "report.json")
            with self.assertRaisesRegex(ValueError, "report status fail"):
                vbias_replay_inputs()

            shutil.copyfile(HERE / "report.json", bench / "report.json")
            units = json.loads(values.read_text())
            # All 540 IDs and all counts per (range, current, bias) still match.
            for unit in units:
                if unit["process"] == "ff":
                    unit["process"] = "tt"
            values.write_text(json.dumps(units))
            with self.assertRaisesRegex(ValueError, "108 missing.*'ff'.*108 unexpected.*'tt'"):
                vbias_replay_inputs()

            units = json.loads((HERE / "values.json").read_text())
            units[0]["values"]["t_trip_pred_s"] *= 2
            values.write_text(json.dumps(units))
            with self.assertRaisesRegex(ValueError, "values.json differs from the reduction"):
                vbias_replay_inputs()

    def test_extrapolation_requires_a_100pa_trip_beyond_the_absolute_stop(self):
        unit = {"corner_id": "100 pA", "supply_v": {"vr2sel": 0, "viin_na": 0.1},
                "values": {"t_trip_sim": None, "t_trip_pred_s": TRANSIENT_STOP_S}}
        with self.assertRaisesRegex(ValueError, "missing t_trip_sim"):
            trip_time_ps(unit)
        # One microsecond beyond the absolute stop, less than one reset interval beyond it.
        unit["values"]["t_trip_pred_s"] = 0.001201
        self.assertEqual(trip_time_ps(unit), (1199000000, "t_trip_pred_s", True))
        unit["supply_v"].update(vr2sel=1, viin_na=1000)
        with self.assertRaisesRegex(ValueError, "missing t_trip_sim"):
            trip_time_ps(unit)

    def test_select_extrema_after_applying_each_corners_own_swing(self):
        readings = []
        for rng, period, top, bottom in (("R1", 500e-9, 10, 0.1), ("R2", 50e-9, 1000, 10)):
            for vdd, top_counts, bottom_counts in ((3.63, 50, 31180.06), (2.97, 50.5, 31000.06)):
                for iin, vbias, counts in ((top, 1.1, top_counts), (bottom, 0.9, bottom_counts)):
                    readings.append({"range": rng, "vdd_v": vdd, "iin_na": iin, "vbias_v": vbias,
                                     "t_trip_s": counts * period, "count": round(counts), "ovf": 0,
                                     "corner_id": str(vdd), "t_trip_source": "synthetic"})
        cases = binding_cases(readings)
        self.assertEqual(len(cases), 4)
        for case in cases:
            with self.subTest(case=case["case"], rng=case["range"]):
                self.assertEqual(case["corner_id"], "3.63")
                est = case["linear_swing_estimate"]
                self.assertEqual(est["corner_id"], "2.97")
                if case["case"] == "max bottom-of-range":
                    self.assertFalse(case["saturates_at_clock"])
                    self.assertTrue(est["saturates_at_clock"])
                    self.assertEqual(est["controller_count_at_clock"], 32767)
                    self.assertAlmostEqual(est["expected_count_at_clock"], 33111.0581, places=3)
                else:
                    self.assertEqual(est["floored_expected_count_at_clock"], 45)

    def test_runner_at_last_valid_count(self):
        # Exercise both documented commands on disposable inputs. Keep the checkout and its
        # append-only records untouched, including when the negative control fails.
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            for directory in ("sim", "rtl", "tb"):
                shutil.copytree(REPO_ROOT / directory, repo / directory,
                                ignore=shutil.ignore_patterns("reports", "__pycache__", ".klt"))
            (repo / "layout").mkdir()
            shutil.copyfile(REPO_ROOT / "layout/toolchain.json", repo / "layout/toolchain.json")
            bench = repo / HERE.relative_to(REPO_ROOT)
            path = bench / "values.json"
            units = json.loads(path.read_text())
            first = units[0]
            self.assertEqual((first["supply_v"]["viin_na"], first["supply_v"]["vr2sel"]), (0.1, 0))

            # An absent crossing at the fast R2 corner must fail both reduction and direct replay.
            report_path = bench / "report.json"
            report = json.loads(report_path.read_text())
            corner = next(u for u in units if u["process"] == "ff" and u["temperature_c"] == 125
                          and u["supply_v"] == {"vbias": 1.1, "vdd": 2.97, "vr2sel": 1, "viin_na": 1000})
            row = next(r for r in report["corners"] if r["corner_id"] == corner["corner_id"])
            next(m for m in row["measurements"] if m["name"] == "t_trip_sim").update(value=None, status="absent")
            report_path.write_text(json.dumps(report))
            original = path.read_bytes()
            reduce = subprocess.run([sys.executable, "sim/summarize_benches.py"], cwd=repo, capture_output=True, text=True)
            self.assertNotEqual(reduce.returncode, 0)
            self.assertIn(f"{corner['corner_id']}: missing t_trip_sim", reduce.stderr)
            self.assertEqual(path.read_bytes(), original)

            run = [sys.executable, str(bench / "run_mixed_check_vbias.py")]
            shutil.copyfile(HERE / "report.json", report_path)
            corner["values"]["t_trip_sim"] = None
            path.write_text(json.dumps(units))
            replay = subprocess.run(run, cwd=repo, capture_output=True, text=True)
            self.assertNotEqual(replay.returncode, 0)
            self.assertIn(f"{corner['corner_id']}: missing t_trip_sim", replay.stderr)
            self.assertFalse((bench / "reports").exists())

            # Derive the synthetic boundary trip from the scratch report itself. A standalone
            # edit of values.json would (correctly) fail before the runner exercised the RTL.
            report = json.loads(report_path.read_text())
            row = next(r for r in report["corners"] if r["corner_id"] == first["corner_id"])
            m = {m["name"]: m for m in row["measurements"]}
            s = row["supply_v"]
            m["ramp_v_per_s"]["value"] = (s["vdd"] / 2 - s["vbias"] - 0.05) / (0.016385207 - m["t_a"]["value"])
            report_path.write_text(json.dumps(report))
            subprocess.run([sys.executable, "sim/summarize_benches.py"], cwd=repo, check=True, stdout=subprocess.PIPE)
            # The replay has its own readings: it must run without the 1.0 V transfer and floor ones.
            for nominal in ("transfer", "floor"):
                (repo / "sim" / nominal / "values.json").unlink()
            subprocess.run(run, cwd=repo, check=True)
            record, = (bench / "reports").glob("*/values.json")
            data = json.loads(record.read_text())
            record_lines = (record.parent / "record.md").read_text().splitlines()
            for source in ("sim/solver_options.py", "tb/run_functional.py"):
                with self.subTest(source=source):
                    digest = hashlib.sha256((repo / source).read_bytes()).hexdigest()
                    self.assertEqual(data["inputs"].get(source), digest)
                    self.assertIn(f"{digest}  {source}", record_lines)
            reading = next(r for r in data["readings"] if r.get("corner_id") == first["corner_id"])
            self.assertEqual((reading["count"], reading["ovf"], reading["pulses"]), (32767, 0, 32767))
            self.assertEqual(data["verdicts"]["counter_limit"]["R1"], "missed")


if __name__ == "__main__":
    unittest.main()
