#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Checks for `summarize_pex.py`: the committed reports reduce, and a damaged record is refused.

Two records reduce from one tree: the grid, each request's fleet report under `reports/` when
there is one, and the typical-corner record, the local reports, read whether or not a fleet
report shadows them. The schematic-side local reports ran on the macro before DR-0007 changed it
(`SUPERSEDED`); they are reduced as that earlier version and `comparison.json` names them. The
schematic as DR-0007 corrected it (`run_schematic_dr0007.py`) must have run the macro in the tree.
The grid may come from another client than the local record and is held to the same engine, model
library and PDK.

Each case builds on a deep copy of a committed local report, on a synthetic fleet report built
from one, or on a synthetic corner; nothing in the tree is left changed. Run from the repository
root: python3 sim/pex/test_summarize_pex.py
"""
import contextlib
import copy
import io
import json
import pathlib
import shutil
import tempfile
import unittest

import gen_pex_requests as g
import summarize_pex as sp

REPORT = json.loads((sp.HERE / "local" / "floor-extracted.1.report.json").read_text())
TOL = {"reltol": 1e-3, "vntol": 1e-6, "abstol": 1e-12}  # ngspice's defaults: a band of about 7.7 pA


def corner(process, temperature_c, vdd, vclkhi, i_in, status="pass"):
    return {"corner_id": f"{process}/{temperature_c}C/{vdd}V/{vclkhi}", "process": process, "temperature_c": temperature_c,
            "supply_v": {"vdd": vdd, "vclkhi": vclkhi, "vbias": 1.0}, "status": status,
            "measurements": [{"name": "v_a", "value": 1.007}, {"name": "v_b", "value": 1.007},
                             {"name": "i_in_floor", "value": i_in}]}


def row(process, vdd, clocks, i_in):
    return {"corner_id": f"{process}/{vdd}/{clocks}", "process": process, "temperature_c": 125, "vdd": vdd, "clocks": clocks,
            "schematic": sp.floor_side(corner(process, 125, vdd, 0 if clocks == "stopped" else vdd, i_in), sp.FLOOR_TOL),
            "extracted": sp.floor_side(corner(process, 125, vdd, 0 if clocks == "stopped" else vdd, 2 * i_in), sp.FLOOR_TOL)}


class Scratch(unittest.TestCase):
    """A copy of `sim/pex/` under a temporary root, so a case can damage a report or a deck."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        shutil.copytree(sp.HERE, root / "sim" / "pex")
        self.here, sp.HERE = sp.HERE, root / "sim" / "pex"
        self.quiet = contextlib.redirect_stdout(io.StringIO())
        self.quiet.__enter__()

    def tearDown(self):
        self.quiet.__exit__(None, None, None)
        sp.HERE = self.here
        self.tmp.cleanup()

    def write(self, name, report):
        (sp.HERE / "local" / name).write_text(json.dumps(report))


class Reduce(Scratch):
    def test_committed_reports_reduce_and_comparison_is_fresh(self):
        path = sp.HERE / "comparison.json"
        before = path.read_text()
        self.assertEqual(sp.main([]), 0)
        self.assertEqual(path.read_text(), before)
        self.assertEqual(sp.main(["--check"]), 0)

    def test_stale_comparison_fails_the_check(self):
        path = sp.HERE / "comparison.json"
        before = path.read_text()
        path.write_text(before.replace("4.68", "9.99"))
        self.assertEqual(sp.main(["--check"]), 1)

    def test_reading_moved_in_a_report_fails_the_check(self):
        path = sp.HERE / "comparison.json"
        report = json.loads((sp.HERE / "local" / "floor-extracted.1.report.json").read_text())
        report["corners"][0]["measurements"][2]["value"] *= 1.01
        self.write("floor-extracted.1.report.json", report)
        self.assertEqual(sp.main(["--check"]), 1)

    def test_local_report_on_another_deck_is_refused(self):
        report = copy.deepcopy(REPORT)
        report["environment"]["netlist_closure"][0]["sha256"] = "0" * 64
        self.write("floor-extracted.1.report.json", report)
        with self.assertRaisesRegex(SystemExit, "floor-extracted.spice is not the file the report was run on"):
            sp.main([])

    def test_report_on_another_netlist_is_refused(self):
        report = copy.deepcopy(REPORT)
        report["environment"]["netlist_closure"][1]["sha256"] = "0" * 64
        self.write("floor-extracted.1.report.json", report)
        with self.assertRaisesRegex(SystemExit, "current_adc_macro.pex.sim.spice is not the file the report was run on"):
            sp.main([])

    def test_report_naming_a_missing_file_is_refused(self):
        report = copy.deepcopy(REPORT)
        report["environment"]["netlist_closure"][0]["path"] = "sim/pex/gone.spice"
        with self.assertRaisesRegex(SystemExit, "gone.spice is missing"):
            sp.verify(report, "x")

    def test_fleet_job_that_did_not_verify_its_upload_is_refused(self):
        report = copy.deepcopy(REPORT)
        report["environment"]["remote"] = {"fleet": [{"job_id": "klt-sim-0", "netlist_closure_verified_by": None,
                                                      "runner_compatibility": "match", "state": "done"}]}
        with self.assertRaisesRegex(SystemExit, "klt-sim-0 did not verify"):
            sp.verify(report, "x")

    def test_edited_deck_is_refused(self):
        deck = sp.HERE / "floor-extracted.spice"
        deck.write_text(deck.read_text().replace("reltol=5e-7", "reltol=1e-6"))
        with self.assertRaisesRegex(SystemExit, "floor-extracted.spice is not ../floor/floor.tol.spice"):
            sp.main([])

    def test_one_side_at_another_tolerance_is_refused(self):
        deck = sp.HERE / "floor-schematic.spice"
        deck.write_text(deck.read_text().replace("reltol=5e-7", "reltol=1e-6"))
        with self.assertRaisesRegex(SystemExit, "floor-schematic.spice is not ../floor/floor.tol.spice"):
            sp.main([])

    def test_each_deck_of_the_shared_list_edited_in_turn_is_refused_by_name(self):
        """Every deck `gen_pex_requests.py` writes is held to its own bench deck, and the refusal names it."""
        for d in sp.DECKS:
            with self.subTest(deck=d.stem):
                path = sp.HERE / f"{d.stem}.spice"
                pristine = path.read_text()
                path.write_text(pristine.replace("Cl1 comp_out gnd_n 5f", "Cl1 comp_out gnd_n 6f"))
                try:
                    self.assertNotEqual(path.read_text(), pristine, "the edit did not take")
                    with self.assertRaisesRegex(SystemExit, f"{d.stem}.spice is not ../{d.bench}/{d.source}"):
                        sp.main([])
                finally:
                    path.write_text(pristine)

    def test_probe_netlist_edited_is_refused(self):
        netlist = sp.HERE / "switch-junction.pex.sim.spice"
        netlist.write_text(netlist.read_text().replace("AS=0.75P", "AS=0.7P", 1))
        with self.assertRaisesRegex(SystemExit, "is not the bench netlist with the three switches' junctions"):
            sp.main([])

    def test_probe_deck_edited_is_refused(self):
        deck = sp.HERE / "switch-junction.spice"
        deck.write_text(deck.read_text().replace("reltol=5e-7", "reltol=1e-6"))
        with self.assertRaisesRegex(SystemExit, "switch-junction.spice is not floor-extracted.spice"):
            sp.main([])

    def test_pair_on_different_engines_is_refused(self):
        report = copy.deepcopy(REPORT)
        report["environment"]["engine_version"] = "46"
        self.write("floor-schematic.1.report.json", report)
        with self.assertRaisesRegex(SystemExit, "another engine, model library, PDK or client"):
            sp.main([])

    def test_the_schematic_side_is_read_as_the_pre_dr0007_record_and_named_so(self):
        """DR-0007 moved the macro after these reports ran; they stay, and say which netlist they ran on."""
        out = sp.reduce()
        self.assertEqual(out["macro_sha256"], sp.sha256(sp.ROOT / sp.MACRO))
        pre = {name: {sp.MACRO: "pre-DR-0007"} for name in ("floor-schematic", "floor-check-schematic")}
        self.assertEqual(out["typical_record"]["earlier_netlists"], pre)
        # the grid's floor ran on the fleet, on the macro in the tree; its halved check and the transfer baseline did not
        self.assertEqual(out["earlier_netlists"], {"floor-check-schematic": {sp.MACRO: "pre-DR-0007"}, "sim/transfer/report.json": {sp.MACRO: "pre-DR-0007"}})
        after = out["typical_record"]["floor_after_dr0007"]
        self.assertEqual({(r["clocks"], sp.is_value(r["schematic"]), sp.is_value(r["extracted"])) for r in after},
                         {("stopped", True, True), ("running", True, True)})
        self.assertEqual(out["typical_record"]["sources"]["floor-schematic"],
                         {"origin": "local", "units": 2, "klt_version": "0.10.12.dev16+g9ff9a5764e1a"})

    def test_an_earlier_netlist_version_is_read_only_for_the_path_and_hash_recorded(self):
        pre = next(iter(sp.SUPERSEDED[sp.MACRO]))
        for sha, message in ((pre, "current_adc_macro.pex.sim.spice is not the file the report was run on"),
                             ("0" * 64, "current_adc_macro.pex.sim.spice is not the file the report was run on")):
            report = copy.deepcopy(REPORT)  # the extracted side never ran the macro
            report["environment"]["netlist_closure"][1]["sha256"] = sha
            self.write("floor-extracted.1.report.json", report)
            with self.assertRaisesRegex(SystemExit, message):
                sp.main([])
        report = json.loads((sp.HERE / "local" / "floor-schematic.0.report.json").read_text())
        report["environment"]["netlist_closure"][1]["sha256"] = "1" * 64
        self.write("floor-schematic.0.report.json", report)
        with self.assertRaisesRegex(SystemExit, "current_adc_macro.spice is not the file the report was run on"):
            sp.main([])

    def test_the_corrected_schematic_must_have_run_the_macro_in_the_tree(self):
        path = sp.HERE / "local" / "schematic-dr0007.0.report.json"
        report = json.loads(path.read_text())
        macro = next(e for e in report["environment"]["netlist_closure"] if e["path"] == sp.MACRO)
        self.assertEqual(macro["sha256"], sp.sha256(sp.ROOT / sp.MACRO))
        for sha in (*sp.SUPERSEDED[sp.MACRO], "0" * 64):
            macro["sha256"] = sha
            path.write_text(json.dumps(report))
            with self.assertRaisesRegex(SystemExit, "schematic-dr0007"):
                sp.main([])

    def test_corrected_schematic_request_edited_is_refused(self):
        path = sp.HERE / "schematic-dr0007.request.json"
        path.write_text(path.read_text().replace('"timeout_s": 300', '"timeout_s": 400'))
        with self.assertRaisesRegex(SystemExit, "not run on the netlists in the tree"):
            sp.main([])

    def test_reading_moved_in_a_corrected_report_fails_the_check(self):
        path = sp.HERE / "local" / "schematic-dr0007.0.report.json"
        report = json.loads(path.read_text())
        report["corners"][0]["measurements"][2]["value"] *= 1.01
        path.write_text(json.dumps(report))
        self.assertEqual(sp.main(["--check"]), 1)


FLEET_KLT = "0.10.13.dev209+g30cb0af6b79c"  # a client newer than the local reports'; the fleet's may differ from them


def unit_corner(unit, head, measurements, status="pass"):
    return {"corner_id": head, "process": unit["process"]["name"], "supply_v": unit["supply_v"],
            "temperature_c": unit["temperature_c"], "status": status, "measurements": measurements}


def floor_corners(name, i_in=lambda u: 4e-13, failed=lambda u: False):
    """Every unit of floor request `name` as a corner reading `i_in(unit)`; a unit where `failed(unit)` did not pass."""
    out = []
    for u in sp.units(name):
        s = u["supply_v"]
        out.append(unit_corner(u, f"{u['process']['name']}/vbias={s['vbias']:.3f}_vclkhi={s['vclkhi']:.3f}_vdd={s['vdd']:.3f}V/{u['temperature_c']}C",
                               [{"name": "v_a", "value": 1.007}, {"name": "v_b", "value": 1.0075}, {"name": "i_in_floor", "value": i_in(u)}],
                               "fail" if failed(u) else "pass"))
    return out


def transfer_corners(trip=lambda u: None if u["supply_v"]["viin_na"] == 0.1 else 5e-5):
    out = []
    for u in sp.units("transfer-extracted"):
        s = u["supply_v"]
        out.append(unit_corner(u, f"{u['process']['name']}/vbias={s['vbias']:.3f}_vdd={s['vdd']:.3f}_viin_na={s['viin_na']:.3f}_vr2sel={s['vr2sel']:.3f}V/{u['temperature_c']}C",
                               [{"name": "ramp_v_per_s", "value": s["viin_na"] * 1e-9 / (sp.C_R2 if s["vr2sel"] else sp.C_R1)},
                                {"name": "t_trip_sim", "value": trip(u)}]))
    return out


def fleet(name, corners, klt=FLEET_KLT, pdk=None, **environment):
    """A fleet report of `corners` under reports/, on the netlists in the tree, every job verified, client `klt`."""
    report = json.loads((sp.HERE / "local" / f"{name}.0.report.json").read_text())
    for entry in report["environment"]["netlist_closure"]:
        if entry.get("sha256") is not None:
            entry["sha256"] = sp.sha256(sp.ROOT / entry["path"])
    report["environment"]["remote"] = {"fleet": [{"job_id": "klt-sim-0", "netlist_closure_verified_by": "worker",
                                                  "runner_compatibility": "match", "state": "done"}]}
    report["environment"].update(environment)
    report["provenance"]["klt_version"] = klt
    if pdk:
        report["provenance"]["pdk"]["version"] = pdk
    report["corners"], report["corner_count"] = corners, len(corners)
    (sp.HERE / "reports").mkdir(exist_ok=True)
    (sp.HERE / "reports" / f"{name}.report.json").write_text(json.dumps(report))


def the_grid(**kw):
    """Fleet reports for the five grid requests, every unit passing."""
    for name in sp.FLOOR_REQUESTS:
        fleet(name, floor_corners(name), **kw)
    fleet("transfer-extracted", transfer_corners(), **kw)


def fleet_report(name):
    return json.loads((sp.HERE / "reports" / f"{name}.report.json").read_text())


class Fleet(Scratch):
    """A fleet report under reports/ is the grid; the local reports stay beside it as the typical-corner record."""

    def test_the_grid_is_read_from_reports_and_the_typical_record_stays_the_local_one(self):
        the_grid()
        out = sp.reduce()
        self.assertEqual({n: (v["origin"], v["units"]) for n, v in out["sources"].items()},
                         {"floor-schematic": ("batch", 90), "floor-extracted": ("batch", 90), "floor-check-schematic": ("batch", 2),
                          "floor-check-extracted": ("batch", 2), "transfer-extracted": ("batch", 225)})
        self.assertEqual((out["floor_units"]["compared"], out["transfer_units"]["compared"]), (90, 225))
        self.assertEqual(len(out["floor_convergence"]), 4)
        gate = out["row6_gate"]
        self.assertEqual((gate["verdict"], gate["request_units"], gate["units_with_value"], gate["units_without_result"]),
                         ("within limit", 15, 15, 0))
        # the grid's schematic ran the macro in the tree: only the transfer baseline is from an earlier one
        self.assertEqual(out["earlier_netlists"], {"sim/transfer/report.json": {sp.MACRO: "pre-DR-0007"}})
        rec = out["typical_record"]
        self.assertEqual({n: (v["origin"], v["units"]) for n, v in rec["sources"].items()},
                         {"floor-schematic": ("local", 2), "floor-extracted": ("local", 2), "floor-check-schematic": ("local", 2),
                          "floor-check-extracted": ("local", 2), "transfer-extracted": ("local", 5), "schematic-dr0007": ("local", 2)})
        self.assertEqual((rec["row6_gate"]["verdict"], rec["row6_gate"]["units_with_value"], rec["floor_units"]["compared"]), ("incomplete", 1, 2))
        self.assertEqual(sorted(rec["earlier_netlists"]), ["floor-check-schematic", "floor-schematic"])
        self.assertEqual(len(rec["floor_after_dr0007"]), 2)
        self.assertIn("switch_junction_probe", rec)
        self.assertEqual(len(rec["floor_units"]["units_not_compared"]), 88)  # the units the local run never covered, each named
        self.assertEqual(sp.main([]), 0)
        self.assertEqual(sp.main(["--check"]), 0)

    def test_the_grid_may_run_on_another_client_than_the_local_record_and_each_names_its_own(self):
        the_grid(klt="0.10.14.dev1+g000000000000")
        out = sp.reduce()
        self.assertEqual({v["klt_version"] for v in out["sources"].values()}, {"0.10.14.dev1+g000000000000"})
        self.assertEqual({v["klt_version"] for v in out["typical_record"]["sources"].values()}, {"0.10.12.dev16+g9ff9a5764e1a"})
        self.assertEqual(sorted(out["environment"]), ["engine_version", "models_lib_sha256", "pdk_version"])

    def test_a_grid_source_on_another_engine_or_model_library_than_its_peers_is_refused(self):
        the_grid()
        fleet("floor-check-extracted", floor_corners("floor-check-extracted"), engine_version="46")
        with self.assertRaisesRegex(SystemExit, "the grid: floor-check-extracted ran on another engine, model library or PDK"):
            sp.reduce()
        shutil.rmtree(sp.HERE / "reports")
        the_grid()
        fleet("transfer-extracted", transfer_corners(), models_lib_sha256="0" * 64)
        with self.assertRaisesRegex(SystemExit, "the grid: transfer-extracted ran on another engine, model library or PDK"):
            sp.reduce()

    def test_a_grid_on_another_engine_model_library_or_pdk_than_the_local_record_is_refused(self):
        """A client may differ; the simulation environment the two records are read in may not."""
        for kw in ({"engine_version": "46"}, {"models_lib_sha256": "0" * 64}, {"pdk": "open_pdks 0000"}):
            shutil.rmtree(sp.HERE / "reports", ignore_errors=True)
            the_grid(**kw)
            with self.assertRaisesRegex(SystemExit, "the local record ran on another engine, model library or PDK than the grid"):
                sp.reduce()

    def test_an_extracted_grid_corner_without_its_schematic_corner_is_refused(self):
        the_grid()
        fleet("floor-schematic", floor_corners("floor-schematic")[:-1])
        with self.assertRaisesRegex(SystemExit, "do not cover the same corners"):
            sp.reduce()

    def test_a_fleet_report_on_another_netlist_is_refused(self):
        the_grid()
        report = fleet_report("floor-extracted")
        report["environment"]["netlist_closure"][1]["sha256"] = "0" * 64
        (sp.HERE / "reports" / "floor-extracted.report.json").write_text(json.dumps(report))
        with self.assertRaisesRegex(SystemExit, "current_adc_macro.pex.sim.spice is not the file the report was run on"):
            sp.reduce()

    def test_the_grids_schematic_must_have_run_the_macro_in_the_tree(self):
        the_grid()
        report = fleet_report("floor-schematic")
        report["environment"]["netlist_closure"][1]["sha256"] = next(iter(sp.SUPERSEDED[sp.MACRO]))
        (sp.HERE / "reports" / "floor-schematic.report.json").write_text(json.dumps(report))
        with self.assertRaisesRegex(SystemExit, "floor-schematic \\(design/current_adc_macro.spice\\) ran on an earlier version"):
            sp.reduce()

    def test_a_fleet_job_that_did_not_verify_its_upload_or_finish_is_refused(self):
        the_grid()
        for field, value in (("netlist_closure_verified_by", None), ("runner_compatibility", "mismatch"), ("state", "running")):
            report = fleet_report("transfer-extracted")
            report["environment"]["remote"]["fleet"][0][field] = value
            (sp.HERE / "reports" / "transfer-extracted.report.json").write_text(json.dumps(report))
            with self.assertRaisesRegex(SystemExit, "klt-sim-0 did not verify"):
                sp.reduce()

    def test_a_halving_check_is_read_only_beside_the_floor_side_of_its_own_origin(self):
        """The local pre-DR-0007 halved readings do not pair with a fleet DR-0007 base; a fleet check does."""
        the_grid()
        for level in ("schematic", "extracted"):
            (sp.HERE / "reports" / f"{sp.CHECK}{level}.report.json").unlink()
        out = sp.reduce()  # both floors from the fleet, both halved checks the local pre-DR-0007 ones
        self.assertEqual((out["halving_checked"], out["floor_convergence"]), ([], []))
        self.assertEqual(out["typical_record"]["halving_checked"], ["schematic", "extracted"])
        self.assertEqual(len(out["typical_record"]["floor_convergence"]), 4)
        fleet(f"{sp.CHECK}extracted", floor_corners(f"{sp.CHECK}extracted"))
        out = sp.reduce()  # the fleet's own halved check beside the fleet's floor
        self.assertEqual((out["halving_checked"], [c["level"] for c in out["floor_convergence"]]), (["extracted"], ["extracted", "extracted"]))

    def test_an_unlaunched_shard_is_not_a_job_and_its_units_are_named_lost(self):
        """A shard the fleet never launched is a null in fleet[]; its corners come back `lost_shard`, are named, keep
        the gate incomplete, and reduce and print without a reading (the halving check's base among them)."""
        the_grid()
        report = fleet_report("floor-extracted")
        lost = [c for c in report["corners"] if c["process"] == "typical" and c["temperature_c"] == 125]
        for c in lost:
            c["status"], c["measurements"] = "lost_shard", [{"name": n, "value": None, "status": "absent"} for n in ("v_a", "v_b", "i_in_floor")]
        report["environment"]["remote"]["fleet"] = [{"job_id": "klt-sim-0", "netlist_closure_verified_by": "worker", "runner_compatibility": "match",
                                                     "state": "done"}, None]
        (sp.HERE / "reports" / "floor-extracted.report.json").write_text(json.dumps(report))
        self.assertEqual(sp.main([]), 0)
        out = json.loads((sp.HERE / "comparison.json").read_text())
        self.assertEqual(out["floor_units"]["compared"], 90)
        self.assertEqual(set(out["floor_units"]["extracted_without_result"]), {c["corner_id"] for c in lost})
        gate = out["row6_gate"]
        self.assertEqual((gate["verdict"], gate["units_with_value"], gate["units_without_result"]), ("incomplete", 12, 3))
        self.assertEqual({(u["process"], u["status"]) for u in gate["units"] if u["process"] == "typical"}, {("typical", "lost_shard")})
        halved = [c for c in out["floor_convergence"] if c["level"] == "extracted"]
        self.assertEqual({(c["i_in_A"], c["converged"]) for c in halved}, {(None, None)})

    def test_a_grid_unit_without_a_result_keeps_the_gate_incomplete_and_is_named(self):
        def failed(u):  # ss at 2.97 V, 125 C, clocks running
            return u["process"]["name"] == "ss" and u["supply_v"]["vdd"] == 2.97 and u["temperature_c"] == 125 and u["supply_v"]["vclkhi"] > 0
        for name in sp.FLOOR_REQUESTS:
            fleet(name, floor_corners(name, failed=failed))
        fleet("transfer-extracted", transfer_corners())
        out = sp.reduce()
        gate = out["row6_gate"]
        self.assertEqual((gate["verdict"], gate["units_with_value"], gate["units_without_result"]), ("incomplete", 14, 1))
        unit = next(u for u in gate["units"] if (u["process"], u["vdd"]) == ("ss", 2.97))
        self.assertEqual((unit["status"], unit["reading"], unit["i_in_A"]), ("fail", "no result", None))
        self.assertEqual(out["floor_units"]["extracted_without_result"], [unit["corner_id"]])
        self.assertEqual(out["floor_units"]["schematic_without_result"], [unit["corner_id"]])
        self.assertEqual(out["floor_units"]["units_not_compared"], [])

    def test_a_unit_absent_from_the_extracted_report_is_named_by_corner(self):
        """A Row 6 unit the extracted report does not hold is not compared, is named, and keeps the gate incomplete."""
        the_grid()

        def absent(u):
            return u["process"]["name"] == "ff" and u["supply_v"]["vdd"] == 3.63 and u["temperature_c"] == 125 and u["supply_v"]["vclkhi"] > 0
        fleet("floor-extracted", [c for c, u in zip(floor_corners("floor-extracted"), sp.units("floor-extracted")) if not absent(u)])
        out = sp.reduce()
        gate = out["row6_gate"]
        self.assertEqual((gate["verdict"], gate["units_without_result"]), ("incomplete", 1))
        unit = next(u for u in gate["units"] if (u["process"], u["vdd"]) == ("ff", 3.63))
        self.assertEqual((unit["status"], unit["reading"], unit["corner_id"]), ("missing", "no result", None))
        self.assertEqual(out["floor_units"]["units_not_compared"], [{"process": "ff", "temperature_c": 125, "vdd": 3.63, "clocks": "running"}])

    def test_a_grid_unit_over_the_limit_is_an_exceedance(self):
        def i_in(u):
            return 2e-11 if (u["process"]["name"], u["supply_v"]["vdd"]) == ("ff", 3.63) else 4e-13
        for name in ("floor-schematic", "floor-extracted"):
            fleet(name, floor_corners(name, i_in))
        for name in (f"{sp.CHECK}schematic", f"{sp.CHECK}extracted"):
            fleet(name, floor_corners(name))
        fleet("transfer-extracted", transfer_corners())
        gate = sp.reduce()["row6_gate"]
        self.assertEqual((gate["verdict"], gate["worst_extracted_abs_A"]), ("exceeds limit", 2e-11))
        self.assertEqual(gate["units_over_limit"], [gate["worst_unit"]])
        self.assertIn("ff/vbias=1.000_vclkhi=3.630_vdd=3.630V/125C", gate["worst_unit"])

    def test_transfer_calls_out_unavailable_results_by_corner(self):
        the_grid()
        def trip(u):  # every 100 pA point, and ff at 1 nA, where the schematic still trips
            return None if u["supply_v"]["viin_na"] == 0.1 or (u["process"]["name"] == "ff" and u["supply_v"]["viin_na"] == 1) else 5e-5
        fleet("transfer-extracted", transfer_corners(trip))
        t = sp.reduce()["transfer_units"]
        self.assertEqual(t["trip"], {"compared": 171, "outside window": 45, "unavailable": 9})
        self.assertEqual(t["ramp"], {"compared": 225})
        self.assertEqual(len(t["trip_unavailable"]), 9)
        for corner_id in t["trip_unavailable"]:
            self.assertTrue(corner_id.startswith("ff/") and "viin_na=1.000" in corner_id, corner_id)
        self.assertEqual(t["schematic_baseline"], {"report": "sim/transfer/report.json", "macro_netlist": "pre-DR-0007", "klt_version": "0.10.0"})

    def test_transfer_pairs_by_stimulus_whatever_the_clients_corner_id_string(self):
        the_grid()
        corners = transfer_corners()
        for c in corners:
            c["corner_id"] = "another-format/" + c["corner_id"]
        fleet("transfer-extracted", corners)
        self.assertEqual(sp.reduce()["transfer_units"]["compared"], 225)


class Rules(unittest.TestCase):
    def test_below_floor_is_never_a_value(self):
        self.assertEqual(sp.floor_side(corner("typical", 27, 3.3, 0, 3e-15), sp.FLOOR_TOL)["reading"], "below floor")
        self.assertEqual(sp.floor_side(corner("typical", 27, 3.3, 0, -7.9e-15), sp.FLOOR_TOL)["reading"], "below floor")

    def test_reading_inside_the_solver_band_is_unresolved(self):
        loose = sp.floor_side(corner("typical", 27, 3.3, 0, 5e-13), TOL)
        tight = sp.floor_side(corner("typical", 27, 3.3, 0, 5e-13), sp.FLOOR_TOL)
        self.assertEqual((loose["reading"], loose["solver"]), ("5.0000e-13 A", "unresolved"))
        self.assertEqual((tight["reading"], tight["solver"]), ("5.0000e-13 A", "resolved"))
        self.assertAlmostEqual(loose["solver_band_A"], 0.7702e-12 * (1e-3 * 1.007 + 1e-6) / 100e-6)

    def test_failed_corner_has_no_reading(self):
        failed = sp.floor_side(corner("typical", 27, 3.3, 0, None, status="fail"), sp.FLOOR_TOL)
        self.assertEqual((failed["i_in_A"], failed["reading"]), (None, "no result"))

    def test_corner_missing_on_one_side_is_refused(self):
        with self.assertRaisesRegex(SystemExit, "do not cover the same corners"):
            sp.compare([corner("typical", 125, 3.3, 0, 4e-13)], [corner("ff", 125, 3.3, 0, 4e-13)])

    def test_compare_pairs_by_corner_not_by_order(self):
        rows = sp.compare([corner("ff", 125, 3.3, 0, 2e-13), corner("typical", 125, 3.3, 0, 4e-13)],
                          [corner("typical", 125, 3.3, 0, 6e-13)])
        self.assertEqual(rows[0]["process"], "typical")
        self.assertAlmostEqual(rows[0]["extracted_over_schematic"], 1.5)

    def test_gate_is_incomplete_until_every_125_c_running_unit_has_a_reading(self):
        units = [{"process": {"name": p}, "temperature_c": 125, "supply_v": {"vdd": v, "vclkhi": v}}
                 for p in ("typical", "ss") for v in (2.97, 3.3)]
        rows = [row("typical", 3.3, "running", 4e-13)]
        gate = sp.gate(rows, units)
        self.assertEqual((gate["request_units"], gate["verdict"], gate["units_without_result"]), (4, "incomplete", 3))
        rows += [row(p, v, "running", 4e-13) for p in ("typical", "ss") for v in (2.97, 3.3) if (p, v) != ("typical", 3.3)]
        self.assertEqual(sp.gate(rows, units)["verdict"], "within limit")
        big = copy.deepcopy(rows)
        for r in big:
            r["extracted"]["i_in_A"] = 2e-11
        self.assertEqual(sp.gate(big, units)["verdict"], "exceeds limit")
        big[0]["extracted"] = sp.floor_side(corner("typical", 125, 3.3, 3.3, None, status="fail"), sp.FLOOR_TOL)
        self.assertEqual(sp.gate(big, units)["verdict"], "incomplete")

    def test_reading_below_floor_counts_as_read_for_the_gate(self):
        units = [{"process": {"name": "typical"}, "temperature_c": 125, "supply_v": {"vdd": 3.3, "vclkhi": 3.3}}]
        gate = sp.gate([row("typical", 3.3, "running", 1e-15)], units)
        self.assertEqual((gate["verdict"], gate["units_below_floor"], gate["worst_extracted_abs_A"]), ("within limit", 1, None))

    def test_halving_must_move_a_reading_by_less_than_its_band(self):
        base = [{"schematic": sp.floor_side(corner("typical", 125, 3.3, 3.3, 4e-13), sp.FLOOR_TOL)}]
        moved = sp.convergence(base, [corner("typical", 125, 3.3, 3.3, 4.1e-13)], "schematic")[0]
        still = sp.convergence(base, [corner("typical", 125, 3.3, 3.3, 4e-13 + 1e-16)], "schematic")[0]
        self.assertEqual((moved["converged"], still["converged"]), (False, True))
        with self.assertRaisesRegex(SystemExit, "no reading at the floor tolerances"):
            sp.convergence(base, [corner("ff", 125, 3.3, 3.3, 4e-13)], "schematic")

    def test_probe_changes_only_the_three_switch_junctions(self):
        source = sp.probe_switch_junction.SOURCE.read_text().splitlines()
        probe = sp.probe_switch_junction.netlist().splitlines()[1:]
        self.assertEqual(len(source), len(probe))
        changed = [(a, b) for a, b in zip(source, probe) if a != b]
        self.assertEqual(len(changed), 6)  # three cards of two lines each
        for a, b in changed:
            self.assertRegex(a, r"^(X\$\d+ .*nfet_03v3 L=2U W=1U|\+ P[SD]=4U)")
            self.assertNotRegex(b, r"=(1P|4U)\b")

    def test_kickback_is_running_minus_stopped_of_the_same_corner(self):
        out = sp.kickback([row("typical", 3.3, "stopped", 4e-13), row("typical", 3.3, "running", 4.1e-13), row("ff", 3.3, "running", 1e-13)])
        self.assertEqual([k["process"] for k in out], ["typical"])
        self.assertAlmostEqual(out[0]["schematic_A"], 1e-14)
        self.assertAlmostEqual(out[0]["extracted_A"], 2e-14)

    def test_transfer_change_is_extracted_against_schematic(self):
        def tcorner(i, ramp, trip):
            return {"corner_id": "c", "process": "typical", "temperature_c": 27,
                    "supply_v": {"vdd": 3.3, "vbias": 1.0, "viin_na": i, "vr2sel": 0}, "status": "pass",
                    "measurements": [{"name": "ramp_v_per_s", "value": ramp}, {"name": "t_trip_sim", "value": trip}]}
        out = sp.transfer([tcorner(1, 1000.0, 5e-5)], [tcorner(1, 990.0, None)])[0]
        self.assertAlmostEqual(out["ramp_change_pct"], -1.0)
        self.assertIsNone(out["t_trip_change_pct"])
        self.assertAlmostEqual(out["extracted"]["c_nom_slope_over_iin"], 0.7702e-12 * 990.0 / 1e-9)
        with self.assertRaisesRegex(SystemExit, "not on the schematic side"):
            sp.transfer([tcorner(1, 1000.0, 5e-5)], [tcorner(2, 990.0, None)])
        paired = sp.transfer([tcorner(1, 1000.0, None)], [dict(tcorner(1, 990.0, None), corner_id="another client's string")])[0]
        self.assertEqual((round(paired["ramp_change_pct"], 9), paired["trip"]), (-1.0, "outside window"))  # by stimulus, not by id
        failed = sp.transfer([tcorner(1, 1000.0, 5e-5)], [dict(tcorner(1, 990.0, 5e-5), status="fail")])[0]
        self.assertEqual((failed["ramp"], failed["trip"], failed["ramp_change_pct"]), ("no result", "no result", None))


class Generated(unittest.TestCase):
    """The generator's side of the shared list: its writer reproduces the committed decks and requests."""

    def test_the_writer_reproduces_the_committed_decks_and_requests_byte_for_byte(self):
        """`generate()` over `DECKS` into a scratch directory: every deck and request comes back as committed."""
        with tempfile.TemporaryDirectory() as tmp:
            out, committed = pathlib.Path(tmp), g.HERE
            g.HERE = out
            try:
                g.generate()
            finally:
                g.HERE = committed
            for d in g.DECKS:
                for suffix in (".spice", ".request.json"):
                    with self.subTest(file=d.stem + suffix):
                        self.assertEqual((out / (d.stem + suffix)).read_bytes(), (committed / (d.stem + suffix)).read_bytes())


if __name__ == "__main__":
    unittest.main()
