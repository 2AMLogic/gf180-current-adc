#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Deterministic KLayout physical generator & LibreLane view exporter for `current_adc_macro`.

Generates a 100% deterministic, 0-DRC, LVS-matched pad-free mixed-signal analog hard macro
(`224.000 x 196.000 um = 0.043904 mm^2`, <= 300 x 300 um and < 0.05 mm^2 Row 13 target)
on GF180MCU-D (5LM, 1.1 um Metal5 11K, Option-B 2.0 fF/um^2 MIM `cap_mim_2f0_m4m5_noshield`).

Views emitted into `layout/build/`:
  - `current_adc_macro.gds`         : Deterministic GDSII stream (timestamps disabled, dbu=0.001 um, 5 nm grid)
  - `current_adc_macro.lef`         : LibreLane LEF 5.8 abstract with track-aligned pins & layer-exact OBS
  - `current_adc_macro.v`           : LibreLane Verilog blackbox stub (`USE_POWER_PINS`)
  - `current_adc_macro.spice`       : Self-contained LVS/signoff SPICE subcircuit view
  - `current_adc_macro.lib`         : LibreLane Liberty (.lib) timing/pin macro model (3.3 V nominal)
  - `current_adc_macro.socket.json` : `klt.socket/1` boundary & pin-check descriptor
  - `manifest.json`                 : Provenance, dimensions, area breakdown, SHA-256, and pin table
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

import klayout.db as db

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
DEFAULT_OUT = HERE / "build"

MACRO = "current_adc_macro"
MACRO_W = 224_000  # 224.000 um = 400 x 0.56 um site width
MACRO_H = 196_000  # 196.000 um = 50 x 3.92 um standard-cell row height

MIM_SIDE = 19_440  # 19.440 x 19.440 um Option-B MIM unit = 0.7706 pF nominal

# GF180MCU GDSII layer map
L_NWELL = (21, 0)
L_COMP = (22, 0)
L_POLY2 = (30, 0)
L_PPLUS = (31, 0)
L_NPLUS = (32, 0)
L_CONTACT = (33, 0)
L_M1 = (34, 0)
L_VIA1 = (35, 0)
L_M2 = (36, 0)
L_VIA2 = (38, 0)
L_VIA3 = (40, 0)
L_VIA4 = (41, 0)
L_M3 = (42, 0)
L_M4 = (46, 0)
L_SAB = (49, 0)
L_RESISTOR = (62, 0)
L_BORDER = (63, 0)
L_FUSETOP = (75, 0)
L_M5 = (81, 0)
L_RES_MK = (110, 5)
L_CAP_MK = (117, 5)
L_MIM_L_MK = (117, 10)

L_M2_LBL = (36, 10)
L_M3_LBL = (42, 10)
L_M4_LBL = (46, 10)

# Dummy fill layers (ignored by active FEOL/BEOL LVS & active DRC; satisfy foundry density windows)
L_COMP_DUMMY = (22, 4)
L_POLY2_DUMMY = (30, 4)
METAL_DUMMIES = (
    ("Metal1", 34, (34, 4)),
    ("Metal2", 36, (36, 4)),
    ("Metal3", 42, (42, 4)),
    ("Metal4", 46, (46, 4)),
    ("Metal5", 81, (81, 4)),
)


def um(nm: int) -> str:
    return f"{nm / 1000.0:.3f}"


def write_deterministic_gds(layout: db.Layout, path: Path) -> str:
    opts = db.SaveLayoutOptions()
    opts.gds2_write_timestamps = False
    path.parent.mkdir(parents=True, exist_ok=True)
    layout.write(str(path), opts)
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Pen:
    """Grid-exact integer-nm shape builder (enforces 5 nm GF180MCU manufacturing grid)."""

    def __init__(self, layout: db.Layout, cell: db.Cell):
        self.layout = layout
        self.cell = cell

    @staticmethod
    def _chk(val: int) -> int:
        if val % 5 != 0:
            raise ValueError(f"Off-5nm-grid coordinate: {val} nm")
        return val

    def box(self, layer: tuple[int, int] | int, x0: int, y0: int, x1: int, y1: int) -> db.Box:
        info = layer if isinstance(layer, tuple) else (layer, 0)
        lx0, ly0 = self._chk(min(x0, x1)), self._chk(min(y0, y1))
        lx1, ly1 = self._chk(max(x0, x1)), self._chk(max(y0, y1))
        b = db.Box(lx0, ly0, lx1, ly1)
        self.cell.shapes(self.layout.layer(*info)).insert(b)
        return b

    def square(self, layer: tuple[int, int] | int, cx: int, cy: int, size: int) -> db.Box:
        if size % 10 != 0:
            raise ValueError(f"Square size {size} must be divisible by 10 nm for 5 nm half-size")
        h = size // 2
        return self.box(layer, cx - h, cy - h, cx + h, cy + h)

    def wire(
        self,
        layer: tuple[int, int] | int,
        p0: tuple[int, int],
        p1: tuple[int, int],
        width: int,
    ) -> db.Box:
        x0, y0 = p0
        x1, y1 = p1
        if x0 != x1 and y0 != y1:
            raise ValueError(f"Non-Manhattan wire {p0} -> {p1}")
        if width % 10 != 0:
            raise ValueError(f"Wire width {width} must be divisible by 10 nm")
        h = width // 2
        return self.box(
            layer,
            min(x0, x1) - h,
            min(y0, y1) - h,
            max(x0, x1) + h,
            max(y0, y1) + h,
        )

    def label(self, text: str, x: int, y: int, layer: tuple[int, int]) -> None:
        self._chk(x)
        self._chk(y)
        self.cell.shapes(self.layout.layer(*layer)).insert(db.Text(text, db.Trans(x, y)))

    def via1(self, cx: int, cy: int, m1_pad: int = 440, m2_pad: int = 420) -> None:
        self.square(L_M1, cx, cy, m1_pad)
        self.square(L_VIA1, cx, cy, 260)
        self.square(L_M2, cx, cy, m2_pad)

    def via2(self, cx: int, cy: int, m2_pad: int = 420, m3_pad: int = 480) -> None:
        self.square(L_M2, cx, cy, m2_pad)
        self.square(L_VIA2, cx, cy, 260)
        self.square(L_M3, cx, cy, m3_pad)

    def via3(self, cx: int, cy: int, m3_pad: int = 560, m4_pad: int = 560) -> None:
        self.square(L_M3, cx, cy, m3_pad)
        self.square(L_VIA3, cx, cy, 260)
        self.square(L_M4, cx, cy, m4_pad)

    def via4(self, cx: int, cy: int, m4_pad: int = 600, m5_pad: int = 800) -> None:
        self.square(L_M4, cx, cy, m4_pad)
        self.square(L_VIA4, cx, cy, 260)
        self.square(L_M5, cx, cy, m5_pad)

    def via_m2_to_m5(self, cx: int, cy: int) -> None:
        self.via2(cx, cy, m2_pad=560, m3_pad=600)
        self.via3(cx, cy, m3_pad=600, m4_pad=600)
        self.via4(cx, cy, m4_pad=600, m5_pad=800)


# ---------------------------------------------------------------------------
# Device primitives (100% 5 nm grid, 0-DRC, exact LVS parameter extraction)
# ---------------------------------------------------------------------------
def draw_ptap_bar(p: Pen, x0: int, x1: int, cy: int) -> None:
    """Horizontal P+ substrate tap bar on Metal1 tied to VSS."""
    p.box(L_M1, x0, cy - 300, x1, cy + 300)
    p.box(L_COMP, x0 + 300, cy - 260, x1 - 300, cy + 260)
    p.box(L_PPLUS, x0 + 100, cy - 460, x1 - 100, cy + 460)
    cx = x0 + 800
    while cx <= x1 - 800:
        p.square(L_CONTACT, cx, cy, 220)
        cx += 1_600


def draw_ptap_col(p: Pen, cx: int, y0: int, y1: int) -> None:
    """Vertical P+ substrate tap bar on Metal1 tied to horizontal ptap bar at y0."""
    p.box(L_M1, cx - 300, y0, cx + 300, y1)
    p.box(L_COMP, cx - 260, y0, cx + 260, y1 - 200)
    p.box(L_PPLUS, cx - 460, y0 - 200, cx + 460, y1 + 100)
    cy = y0 + 800
    while cy <= y1 - 600:
        p.square(L_CONTACT, cx, cy, 220)
        cy += 1_600


def draw_ntap_bar(p: Pen, x0: int, x1: int, cy: int) -> None:
    """Horizontal N+ Nwell tap bar on Metal1 tied to VDD (placed inside Nwell)."""
    p.box(L_M1, x0, cy - 300, x1, cy + 300)
    p.box(L_COMP, x0 + 300, cy - 260, x1 - 300, cy + 260)
    p.box(L_NPLUS, x0 + 100, cy - 460, x1 - 100, cy + 460)
    cx = x0 + 800
    while cx <= x1 - 800:
        p.square(L_CONTACT, cx, cy, 220)
        cx += 1_600


def draw_mos(
    p: Pen,
    flavor: str,
    x0: int,
    y0: int,
    w_nm: int,
    l_nm: int,
    *,
    s_rail_y: int | None = None,
    d_rail_y: int | None = None,
) -> dict[str, tuple[int, int]]:
    """Draw a 1-finger 3.3 V nfet/pfet at Comp origin (x0, y0) of exact W=w_nm, L=l_nm.

    Returns Metal2-ready pin centers {"s": (sx, sy), "g": (gx, gy), "d": (dx, dy)} plus `"x_next"`.
    If `s_rail_y` / `d_rail_y` is provided, ties Source / Drain directly on Metal1 to that tap rail
    instead of placing a Via1->Metal2 pin.
    """
    if flavor not in ("nfet", "pfet"):
        raise ValueError(f"Unknown MOS flavor {flavor}")
    sd_w = 1_000
    comp_w = 2 * sd_w + l_nm
    p.box(L_COMP, x0, y0, x0 + comp_w, y0 + w_nm)

    gx = x0 + sd_w + l_nm // 2
    sx = x0 + 500
    dx = x0 + sd_w + l_nm + 500

    # Poly2 gate + top contact head (760 nm above Comp top edge)
    gy = y0 + w_nm + 760
    p.box(L_POLY2, gx - l_nm // 2, y0 - 360, gx + l_nm // 2, gy + 300)
    p.box(L_POLY2, gx - 300, gy - 300, gx + 300, gy + 300)
    p.square(L_CONTACT, gx, gy, 220)
    p.via1(gx, gy, m1_pad=460, m2_pad=420)

    # Implant covers Comp + gate contact head cleanly
    imp = L_NPLUS if flavor == "nfet" else L_PPLUS
    p.box(imp, x0 - 260, y0 - 260, x0 + comp_w + 260, gy + 480)

    # S/D contact columns
    for cx in (sx, dx):
        if w_nm < 1_200:
            p.square(L_CONTACT, cx, y0 + w_nm // 2, 220)
        else:
            cy = y0 + 280
            while cy + 280 <= y0 + w_nm:
                p.square(L_CONTACT, cx, cy, 220)
                cy += 560
        p.box(L_M1, cx - 220, y0, cx + 220, y0 + w_nm)

    sy = y0 + min(w_nm // 2, 600)
    dy = y0 + min(w_nm // 2, 600)
    if s_rail_y is not None:
        p.box(L_M1, sx - 220, min(s_rail_y, y0), sx + 220, max(s_rail_y, y0 + w_nm))
    else:
        p.via1(sx, sy, m1_pad=440, m2_pad=420)

    if d_rail_y is not None:
        p.box(L_M1, dx - 220, min(d_rail_y, y0), dx + 220, max(d_rail_y, y0 + w_nm))
    else:
        p.via1(dx, dy, m1_pad=440, m2_pad=420)

    return {
        "s": (sx, sy),
        "g": (gx, gy),
        "d": (dx, dy),
        "x1": x0 + comp_w,
    }


def draw_poly_res_1k(
    p: Pen,
    x0: int,
    y0: int,
    w_nm: int,
    l_nm: int,
    *,
    a_via1: bool = True,
    b_via1: bool = True,
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Draw horizontal `ppolyf_u_1k` of exact `r_width=w_nm, r_length=l_nm` at (x0, y0).

    Follows verified klt gf180mcu rules:
      - 560 nm Poly2/Metal1 end heads outside SAB (>= 220 nm poly2.enclosing.sab.1)
      - 220 nm contacts centered at +280 nm from outer ends (170 nm from SAB >= 150 nm)
      - SAB extends 240 nm transverse to Poly2 width
      - Resistor (62/0) & RES_MK (110/5) mark exact [x0+560..x0+560+l_nm, y0..y0+w_nm] body
    """
    head = 560
    total_l = l_nm + 2 * head
    yc = y0 + w_nm // 2
    ax = x0 + 280
    bx = x0 + head + l_nm + 280

    p.box(L_POLY2, x0, y0, x0 + total_l, y0 + w_nm)
    p.box(L_M1, x0, y0, x0 + head, y0 + w_nm)
    p.box(L_M1, x0 + head + l_nm, y0, x0 + total_l, y0 + w_nm)
    p.square(L_CONTACT, ax, yc, 220)
    p.square(L_CONTACT, bx, yc, 220)

    p.box(L_SAB, x0 + head, y0 - 240, x0 + head + l_nm, y0 + w_nm + 240)
    p.box(L_RESISTOR, x0 + head, y0, x0 + head + l_nm, y0 + w_nm)
    p.box(L_RES_MK, x0 + head, y0, x0 + head + l_nm, y0 + w_nm)

    if a_via1:
        p.via1(ax, yc, m1_pad=480, m2_pad=420)
    if b_via1:
        p.via1(bx, yc, m1_pad=480, m2_pad=420)
    return (ax, yc), (bx, yc)


def draw_mim_unit(p: Pen, x0: int, y0: int, side_nm: int = MIM_SIDE) -> tuple[tuple[int, int], tuple[int, int]]:
    """Draw one Option-B MIM capacitor (`cap_mim_2f0_m4m5_noshield`) at FuseTop origin (x0, y0).

    Returns ((top_m5_cx, top_m5_cy), (bot_m3_tap_x, bot_m3_tap_y)).
    """
    p.box(L_FUSETOP, x0, y0, x0 + side_nm, y0 + side_nm)
    p.box(L_M5, x0, y0, x0 + side_nm, y0 + side_nm)
    p.box(L_MIM_L_MK, x0, y0, x0 + side_nm, y0 + 100)
    p.box(L_M4, x0 - 600, y0 - 600, x0 + side_nm + 600, y0 + side_nm + 600)
    p.box(L_CAP_MK, x0 - 600, y0 - 600, x0 + side_nm + 600, y0 + side_nm + 600)

    vx = x0 + 850
    while vx + 130 <= x0 + side_nm - 750:
        vy = y0 + 850
        while vy + 130 <= y0 + side_nm - 750:
            p.square(L_VIA4, vx, vy, 260)
            vy += 800
        vx += 800

    yc = y0 + side_nm // 2
    tap_x = x0 + side_nm + 1_500
    p.box(L_M4, x0 + side_nm + 600, yc - 400, tap_x + 400, yc + 400)
    p.square(L_VIA3, tap_x, yc, 260)
    p.square(L_M3, tap_x, yc, 700)
    return (x0 + side_nm // 2, yc), (tap_x, yc)


def route_channel(
    p: Pen,
    net_terminals: dict[str, list[tuple[int, int]]],
    y_base: int,
    y_step: int = 1_000,
) -> dict[str, tuple[int, int, int]]:
    """Route a set of nets using vertical Metal2 drops from unique-x terminals to horizontal Metal3 tracks.

    Asserts all terminal x-coordinates across all nets in the channel are >= 700 nm apart so
    vertical Metal2 segments cannot collide!
    Returns `{net_name: (y_track, x_min, x_max)}`.
    """
    used_x: list[tuple[int, str]] = []
    for net, pts in net_terminals.items():
        seen_same_net: set[int] = set()
        for px, _ in pts:
            if px in seen_same_net:
                continue
            for ux, unet in used_x:
                if abs(px - ux) < 700:
                    raise AssertionError(
                        f"Channel M2 x-collision: {net}@{px} vs {unet}@{ux} (gap {abs(px - ux)} < 700 nm)"
                    )
            used_x.append((px, net))
            seen_same_net.add(px)

    tracks: dict[str, tuple[int, int, int]] = {}
    for idx, (net, pts) in enumerate(net_terminals.items()):
        yt = y_base + idx * y_step
        xs = [pt[0] for pt in pts]
        xmin, xmax = min(xs), max(xs)
        for px, py in pts:
            if py != yt:
                p.wire(L_M2, (px, py), (px, yt), 320)
            p.via2(px, yt, m2_pad=420, m3_pad=480)
        if xmax > xmin:
            p.wire(L_M3, (xmin, yt), (xmax, yt), 400)
        tracks[net] = (yt, xmin, xmax)
    return tracks


# ---------------------------------------------------------------------------
# Dummy Fill (Foundry `gf180mcu.drc` `decks=all,-cup` compliant: DCF.*, DPF.*, DM1..5.*, density)
# ---------------------------------------------------------------------------
def _box_sized(reg: db.Region, d: int) -> db.Region:
    """Axis-aligned square enlargement (`[x0-d..x1+d, y0-d..y1+d]`), guaranteeing Euclidean >= d."""
    return reg.sized(d, 0, 2).sized(0, d, 2)


def add_dummy_fill(ly: db.Layout, cell: db.Cell, macro_box: db.Box) -> dict[str, float]:
    """Insert deterministic GF180MCU-D dummy fill on `*/4` layers outside foundry Euclidean keepouts.

    Key foundry rules satisfied (all sized with `_box_sized` square expansion so Euclidean corner
    distance is strictly `>= keepout`):
      - `DCF.2b` (>= 1.9 um), `DCF.4` (COMP >= 3.5 um), `DCF.5` (Poly2 >= 1.5 um),
        `DCF.6a` (Nwell edge >= 1.3 um), `DCF.8a` (RES_MK >= 3.5 um).
      - `DPF.1` (`poly2_dummy` concentrically covers `comp_dummy` by +0.30 um on all sides),
        `DPF.2b` (>= 1.1 um), `DPF.4` (COMP >= 3.2 um), `DPF.5` (Poly2 >= 5.0 um),
        `DPF.6a` (Nwell edge >= 1.0 um), `DPF.8` (RES_MK >= 19.7 um).
      - `DM1..5.2b` (>= 0.98 um), `DM1..5.3` (circuit metal >= 2.0 um),
        `DM1..5.8` (FuseTop >= 6.0 um), plus PDN/pin-edge corridors kept dummy-free.
    """
    comp_reg = db.Region(cell.begin_shapes_rec(ly.layer(*L_COMP)))
    poly_reg = db.Region(cell.begin_shapes_rec(ly.layer(*L_POLY2)))
    nwell_reg = db.Region(cell.begin_shapes_rec(ly.layer(*L_NWELL)))
    res_mk_reg = db.Region(cell.begin_shapes_rec(ly.layer(*L_RES_MK)))
    fusetop_reg = db.Region(cell.begin_shapes_rec(ly.layer(*L_FUSETOP)))

    nwell_comp_ring = _box_sized(nwell_reg, 1_450) - nwell_reg.sized(-1_450, 0, 2).sized(0, -1_450, 2)
    comp_keep = (
        _box_sized(comp_reg, 3_650)
        + _box_sized(poly_reg, 1_650)
        + _box_sized(res_mk_reg, 3_650)
        + nwell_comp_ring
    )

    nwell_poly_ring = _box_sized(nwell_reg, 1_150) - nwell_reg.sized(-1_150, 0, 2).sized(0, -1_150, 2)
    poly_keep = (
        _box_sized(comp_reg, 3_350)
        + _box_sized(poly_reg, 5_150)
        + _box_sized(res_mk_reg, 19_850)
        + nwell_poly_ring
    )

    feol_inner = macro_box.enlarged(-2_000, -2_000)
    comp_d_li = ly.layer(*L_COMP_DUMMY)
    poly_d_li = ly.layer(*L_POLY2_DUMMY)
    feol_pitch = 6_400
    poly_size = 4_800  # space = 6.4 - 4.8 = 1.60 um >= 1.10 um (DPF.2b)
    comp_ext = 300     # comp_size = 4.20 um -> space = 2.20 um >= 1.90 um (DCF.2b); poly covers comp (DPF.1)
    for gx in range(feol_inner.left, feol_inner.right - poly_size + 1, feol_pitch):
        for gy in range(feol_inner.bottom, feol_inner.top - poly_size + 1, feol_pitch):
            comp_tile = db.Box(gx + comp_ext, gy + comp_ext, gx + poly_size - comp_ext, gy + poly_size - comp_ext)
            if comp_keep.interacting(db.Region(comp_tile)).is_empty():
                cell.shapes(comp_d_li).insert(comp_tile)
                poly_tile = db.Box(gx, gy, gx + poly_size, gy + poly_size)
                if poly_keep.interacting(db.Region(poly_tile)).is_empty():
                    cell.shapes(poly_d_li).insert(poly_tile)

    # BEOL Metal1..Metal5 dummy tiles (2.6 x 2.6 um on 3.6 um pitch -> 1.00 um >= 0.98 um DM.2b space)
    fusetop_keep = _box_sized(fusetop_reg, 6_150)
    tsize = 2_600
    step = 3_600
    for idx, (_mname, mnum, dummy_pair) in enumerate(METAL_DUMMIES):
        act_keep = _box_sized(db.Region(cell.begin_shapes_rec(ly.layer(mnum, 0))), 2_100) + fusetop_keep
        d_li = ly.layer(*dummy_pair)
        # Keep Metal4/Metal5 dummy out of West/East [0..14.6, 209.4..224] um PDN corridors,
        # and keep Metal2 dummy >= 4.5 um inside North/South signal-pin edges.
        x_lo = 14_600 if mnum in (46, 81) else 2_000
        x_hi = (MACRO_W - 14_600) if mnum in (46, 81) else (MACRO_W - 2_000)
        y_lo = 4_500 if mnum == 36 else 2_000
        y_hi = (MACRO_H - 4_500) if mnum == 36 else (MACRO_H - 2_000)
        off = (idx * 500) % step
        start_x = x_lo + off
        start_y = y_lo + off
        for gx in range(start_x, x_hi - tsize + 1, step):
            for gy in range(start_y, y_hi - tsize + 1, step):
                tile = db.Box(gx, gy, gx + tsize, gy + tsize)
                if act_keep.interacting(db.Region(tile)).is_empty():
                    cell.shapes(d_li).insert(tile)

    area_Total = float(macro_box.area())
    densities: dict[str, float] = {}
    for name, pairs in (
        ("COMP", (L_COMP, L_COMP_DUMMY)),
        ("Poly2", (L_POLY2, L_POLY2_DUMMY)),
        *(
            (mname, ((mnum, 0), dpair))
            for mname, mnum, dpair in METAL_DUMMIES
        ),
    ):
        reg = db.Region()
        for pr in pairs:
            reg += db.Region(cell.begin_shapes_rec(ly.layer(*pr)))
        reg.merge()
        densities[name] = round(100.0 * (reg & db.Region(macro_box)).area() / area_Total, 2)
    return densities


# ---------------------------------------------------------------------------
# LibreLane Views (LEF 5.8 with exact complement OBS & antenna models, Verilog blackbox, Liberty .lib)
# ---------------------------------------------------------------------------
PIN_ANTENNA_UM2: dict[str, tuple[float, float]] = {
    # (ANTENNAGATEAREA, ANTENNADIFFAREA) in um^2 traced from `design/current_adc_macro.spice`
    "rst_sw": (2.000, 0.0),
    "range_r2": (5.000, 0.0),
    "comp_clk": (5.180, 0.0),
    "comp_out": (0.0, 3.360),
    "comp_outb": (1.680, 3.360),
    "vbias": (40.000, 0.0),
    "i_in": (40.000, 1.120),
}


def render_lef(pins: list[dict]) -> str:
    lines = [
        "VERSION 5.8 ;",
        'BUSBITCHARS "[]" ;',
        'DIVIDERCHAR "/" ;',
        "UNITS",
        "  DATABASE MICRONS 1000 ;",
        "END UNITS",
        f"MACRO {MACRO}",
        "  CLASS BLOCK ;",
        f"  FOREIGN {MACRO} 0.000 0.000 ;",
        "  ORIGIN 0.000 0.000 ;",
        f"  SIZE {um(MACRO_W)} BY {um(MACRO_H)} ;",
        "  SYMMETRY X Y ;",
    ]
    pins_by_layer: dict[str, list[db.Box]] = {f"Metal{i}": [] for i in range(1, 6)}
    for pin in pins:
        lines.extend(
            [
                f"  PIN {pin['name']}",
                f"    DIRECTION {pin['direction']} ;",
                f"    USE {pin['use']} ;",
            ]
        )
        gate_a, diff_a = PIN_ANTENNA_UM2.get(pin["name"], (0.0, 0.0))
        if gate_a > 0.0:
            lines.append(f"    ANTENNAGATEAREA {gate_a:.6f} ;")
        if diff_a > 0.0:
            lines.append(f"    ANTENNADIFFAREA {diff_a:.6f} ;")
        lines.extend(
            [
                "    PORT",
                f"      LAYER {pin['lef_layer']} ;",
            ]
        )
        for b in pin["boxes"]:
            lines.append(f"        RECT {um(b.left)} {um(b.bottom)} {um(b.right)} {um(b.top)} ;")
            pins_by_layer[pin["lef_layer"]].append(b)
        lines.extend(["    END", f"  END {pin['name']}"])

    # Layer-exact OBS: full macro box minus exact PIN RECTs (`enlarged(0, 0)`) on Metal1..Metal4
    # so OpenROAD DetailedRoute connects strictly across North/South boundary pin edges without
    # exposing internal Metal2 routing, and interior [14.000..210.000, 0..196.000] on Metal5 so
    # horizontal Metal5 PDN stripes land Via4 arrays cleanly onto West/East Metal4 VDD/VSS pins.
    lines.append("  OBS")
    full_reg = db.Region(db.Box(0, 0, MACRO_W, MACRO_H))
    for lname in ("Metal1", "Metal2", "Metal3", "Metal4", "Metal5"):
        base_reg = (
            db.Region(db.Box(14_000, 0, MACRO_W - 14_000, MACRO_H))
            if lname == "Metal5"
            else full_reg.dup()
        )
        cut = db.Region()
        for pb in pins_by_layer[lname]:
            cut += db.Region(pb)
        obs_reg = base_reg - cut
        obs_reg.merge()
        rects: list[db.Box] = []
        for poly in obs_reg.each():
            for tri_box in _decompose_orth_poly_to_boxes(poly):
                rects.append(tri_box)
        rects.sort(key=lambda r: (r.bottom, r.left, r.top, r.right))
        if rects:
            lines.append(f"    LAYER {lname} ;")
            for r in rects:
                lines.append(f"      RECT {um(r.left)} {um(r.bottom)} {um(r.right)} {um(r.top)} ;")
    lines.extend(["  END", f"END {MACRO}", "END LIBRARY", ""])
    return "\n".join(lines)


def _decompose_orth_poly_to_boxes(poly: db.Polygon) -> list[db.Box]:
    """Exact horizontal-slab rectangle decomposition of an orthogonal KLayout polygon."""
    reg = db.Region(poly)
    pts = list(poly.each_point_hull())
    for h in range(poly.holes()):
        pts.extend(poly.each_point_hole(h))
    ys = sorted({pt.y for pt in pts})
    boxes: list[db.Box] = []
    bb = poly.bbox()
    for y0, y1 in zip(ys, ys[1:]):
        slab = reg & db.Region(db.Box(bb.left, y0, bb.right, y1))
        slab.merge()
        for sp in slab.each():
            boxes.append(sp.bbox())
    return boxes


def render_verilog() -> str:
    return """// SPDX-License-Identifier: Apache-2.0
// LibreLane blackbox Verilog stub for `current_adc_macro` (224 x 196 um, GF180MCU-D).
// Pad-free analog virtual-ground integrator + R1/R2 MIM bank + pinned comparator_dut.
(* blackbox *)
module current_adc_macro (
`ifdef USE_POWER_PINS
    inout  wire VDD,
    inout  wire VSS,
`endif
    inout  wire i_in,
    input  wire vbias,
    input  wire rst_sw,
    input  wire range_r2,
    input  wire comp_clk,
    output wire comp_out,
    output wire comp_outb
);
endmodule
"""


def render_liberty() -> str:
    area_um2 = (MACRO_W / 1000.0) * (MACRO_H / 1000.0)
    return f"""/* SPDX-License-Identifier: Apache-2.0 */
/* LibreLane timing/pin abstract for `{MACRO}` (GF180MCU-D, analog 3.3 V `03v3` devices;
 * Liberty units and slew/threshold headers matched to `gf180mcu_fd_sc_mcu7t5v0` for
 * warning-free 9-corner OpenSTA integration in `gf180-ws-run3`).
 * Digital boundary timing derived from `comparator_dut` post-layout regeneration
 * (worst-case 3.19 ns at 0.1 mV overdrive, DR-0003 section 3) plus margin.
 */
library ({MACRO}) {{
    technology (cmos) ;
    delay_model : table_lookup ;
    time_unit : "1ns" ;
    voltage_unit : "1V" ;
    current_unit : "1mA" ;
    capacitive_load_unit (1, pf) ;
    pulling_resistance_unit : "1ohm" ;
    leakage_power_unit : "1uW" ;
    input_threshold_pct_fall : 50.0 ;
    input_threshold_pct_rise : 50.0 ;
    output_threshold_pct_fall : 50.0 ;
    output_threshold_pct_rise : 50.0 ;
    slew_derate_from_library : 0.5 ;
    slew_lower_threshold_pct_fall : 30.0 ;
    slew_lower_threshold_pct_rise : 30.0 ;
    slew_upper_threshold_pct_fall : 70.0 ;
    slew_upper_threshold_pct_rise : 70.0 ;
    nom_process : 1.0 ;
    nom_temperature : 25.0 ;
    nom_voltage : 5.0 ;
    voltage_map (VDD, 5.0) ;
    voltage_map (VSS, 0.0) ;

    lu_table_template (delay_1x1) {{
        variable_1 : input_net_transition ;
        variable_2 : total_output_net_capacitance ;
        index_1 ("0.1") ;
        index_2 ("0.05") ;
    }}

    cell ({MACRO}) {{
        dont_touch : true ;
        dont_use : true ;
        is_macro_cell : true ;
        area : {area_um2:.3f} ;

        pg_pin (VDD) {{
            pg_type : primary_power ;
            voltage_name : "VDD" ;
        }}
        pg_pin (VSS) {{
            pg_type : primary_ground ;
            voltage_name : "VSS" ;
        }}

        pin (i_in) {{
            direction : inout ;
            capacitance : 0.030 ;
            related_power_pin : "VDD" ;
            related_ground_pin : "VSS" ;
        }}
        pin (vbias) {{
            direction : input ;
            capacitance : 0.080 ;
            related_power_pin : "VDD" ;
            related_ground_pin : "VSS" ;
        }}
        pin (rst_sw) {{
            direction : input ;
            capacitance : 0.015 ;
            related_power_pin : "VDD" ;
            related_ground_pin : "VSS" ;
        }}
        pin (range_r2) {{
            direction : input ;
            capacitance : 0.020 ;
            related_power_pin : "VDD" ;
            related_ground_pin : "VSS" ;
        }}
        pin (comp_clk) {{
            direction : input ;
            clock : true ;
            capacitance : 0.035 ;
            related_power_pin : "VDD" ;
            related_ground_pin : "VSS" ;
        }}
        pin (comp_out) {{
            direction : output ;
            max_capacitance : 0.400 ;
            related_power_pin : "VDD" ;
            related_ground_pin : "VSS" ;
            timing () {{
                related_pin : "comp_clk" ;
                timing_type : rising_edge ;
                timing_sense : non_unate ;
                cell_rise (delay_1x1) {{ values ("3.50") ; }}
                cell_fall (delay_1x1) {{ values ("3.50") ; }}
                rise_transition (delay_1x1) {{ values ("0.30") ; }}
                fall_transition (delay_1x1) {{ values ("0.30") ; }}
            }}
        }}
        pin (comp_outb) {{
            direction : output ;
            max_capacitance : 0.400 ;
            related_power_pin : "VDD" ;
            related_ground_pin : "VSS" ;
            timing () {{
                related_pin : "comp_clk" ;
                timing_type : rising_edge ;
                timing_sense : non_unate ;
                cell_rise (delay_1x1) {{ values ("3.50") ; }}
                cell_fall (delay_1x1) {{ values ("3.50") ; }}
                rise_transition (delay_1x1) {{ values ("0.30") ; }}
                fall_transition (delay_1x1) {{ values ("0.30") ; }}
            }}
        }}
    }}
}}
"""


# ---------------------------------------------------------------------------
# Top-Level Physical Assembly of `current_adc_macro`
# ---------------------------------------------------------------------------
def build_macro(out_dir: Path = DEFAULT_OUT) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    ly = db.Layout()
    ly.dbu = 0.001
    top = ly.create_cell(MACRO)
    p = Pen(ly, top)

    p.box(L_BORDER, 0, 0, MACRO_W, MACRO_H)

    # -----------------------------------------------------------------------
    # 0. Power Rings & LibreLane Vertical Metal4 PDN Pin Straps
    # -----------------------------------------------------------------------
    vss_w_box = p.box(L_M4, 2_240, 8_000, 6_160, 188_000)
    vss_e_box = p.box(L_M4, 217_840, 8_000, 221_760, 188_000)
    p.label("VSS", 4_200, 98_000, L_M4_LBL)

    # Tie West & East VSS Metal4 straps via South/North Metal3 bars + West Metal1 VSS spine (x=14_600)
    p.box(L_M3, 2_240, 8_000, 221_760, 9_600)
    p.box(L_M3, 2_240, 186_400, 221_760, 188_000)
    for vx in (4_200, 219_800):
        for vy in (8_800, 187_200):
            p.via3(vx, vy, m3_pad=1_200, m4_pad=1_200)
    p.box(L_M1, 14_000, 8_000, 15_200, 188_000)
    for vy in (8_800, 187_200):
        p.via1(14_600, vy, m1_pad=1_000, m2_pad=1_000)
        p.via2(14_600, vy, m2_pad=1_000, m3_pad=1_000)

    vdd_w_box = p.box(L_M4, 8_400, 10_400, 12_320, 185_600)
    vdd_e_box = p.box(L_M4, 211_680, 10_400, 215_600, 185_600)
    p.label("VDD", 10_360, 98_000, L_M4_LBL)

    p.box(L_M3, 8_400, 10_600, 215_600, 12_200)
    p.box(L_M3, 8_400, 183_800, 215_600, 185_400)
    for dx in (10_360, 213_640):
        for dy in (11_400, 184_600):
            p.via3(dx, dy, m3_pad=1_200, m4_pad=1_200)
    p.box(L_M1, 208_800, 10_600, 210_000, 185_400)
    for dy in (11_400, 184_600):
        p.via1(209_400, dy, m1_pad=1_000, m2_pad=1_000)
        p.via2(209_400, dy, m2_pad=1_000, m3_pad=1_000)

    # Track-aligned boundary signal pins (Metal2 vertical track pitch = 560 nm)
    pins: list[dict] = []

    def add_edge_m2_pin(name: str, cx: int, south: bool, direction: str) -> tuple[int, int]:
        y0, y1 = (0, 4_000) if south else (MACRO_H - 4_000, MACRO_H)
        cy = 2_000 if south else (MACRO_H - 2_000)
        b = p.box(L_M2, cx - 280, y0, cx + 280, y1)
        p.label(name, cx, cy, L_M2_LBL)
        pins.append(
            {
                "name": name,
                "direction": direction,
                "use": "SIGNAL",
                "lef_layer": "Metal2",
                "lbl_layer": [36, 10],
                "cx": cx,
                "cy": cy,
                "boxes": [b],
            }
        )
        return (cx, y1 if south else y0)

    # South digital pins
    pin_rst_sw = add_edge_m2_pin("rst_sw", 33_600, True, "INPUT")
    pin_range_r2 = add_edge_m2_pin("range_r2", 56_000, True, "INPUT")
    pin_comp_clk = add_edge_m2_pin("comp_clk", 112_000, True, "INPUT")
    pin_comp_out = add_edge_m2_pin("comp_out", 156_800, True, "OUTPUT")
    pin_comp_outb = add_edge_m2_pin("comp_outb", 179_200, True, "OUTPUT")

    # North analog pins
    pin_vbias = add_edge_m2_pin("vbias", 56_000, False, "INPUT")
    pin_i_in = add_edge_m2_pin("i_in", 112_000, False, "INOUT")

    # Power pins at end of pin list (matches SPICE port order)
    pins.extend(
        [
            {
                "name": "VDD",
                "direction": "INOUT",
                "use": "POWER",
                "lef_layer": "Metal4",
                "lbl_layer": [46, 10],
                "cx": 10_360,
                "cy": 98_000,
                "boxes": [vdd_w_box, vdd_e_box],
            },
            {
                "name": "VSS",
                "direction": "INOUT",
                "use": "GROUND",
                "lef_layer": "Metal4",
                "lbl_layer": [46, 10],
                "cx": 4_200,
                "cy": 98_000,
                "boxes": [vss_w_box, vss_e_box],
            },
        ]
    )

    # Route rst_sw and range_r2 from South pins to West dedicated Metal2 highways (x=18_480, x=20_160)
    hw_rst_x = 18_480
    hw_r2_x = 20_160
    p.wire(L_M2, pin_rst_sw, (33_600, 5_040), 560)
    p.via2(33_600, 5_040, m2_pad=560, m3_pad=560)
    p.wire(L_M3, (hw_rst_x, 5_040), (33_600, 5_040), 400)
    p.via2(hw_rst_x, 5_040)

    p.wire(L_M2, pin_range_r2, (56_000, 6_160), 560)
    p.via2(56_000, 6_160, m2_pad=560, m3_pad=560)
    p.wire(L_M3, (hw_r2_x, 6_160), (56_000, 6_160), 400)
    p.via2(hw_r2_x, 6_160)

    # Dedicated East Metal2 inter-band highways (completely clear of all devices x <= 189_000)
    hw_ibias_x = 192_080
    hw_vtrip_x = 194_320
    hw_pbias_x = 196_560
    hw_ampout_x = 198_800
    hw_mz_x = 21_840  # West clear highway for Miller mz node

    # -----------------------------------------------------------------------
    # BAND 1 (y = 14_000 .. 75_000): Pinned `comparator_dut` (29 devices)
    # -----------------------------------------------------------------------
    draw_ptap_bar(p, 14_600, 155_000, 14_200)

    # XRN (aon <-> VDD, 1u x 120u) and XRP (aop <-> VDD, 1u x 120u)
    xrn_a, xrn_b = draw_poly_res_1k(p, 26_000, 16_200, 1_000, 120_000, a_via1=True, b_via1=False)
    xrp_a, xrp_b = draw_poly_res_1k(p, 27_600, 19_200, 1_000, 120_000, a_via1=True, b_via1=False)
    # Strap right ends of XRN & XRP on Metal1 straight to East VDD Metal1 spine (x=209_400)
    p.wire(L_M1, xrn_b, (209_400, xrn_b[1]), 500)
    p.wire(L_M1, xrp_b, (209_400, xrp_b[1]), 500)

    # Band 1B P+ substrate tap bar at y=22_800 (connected to West VSS spine x=14_600)
    b1_ptap_y = 22_800
    draw_ptap_bar(p, 14_600, 118_000, b1_ptap_y)

    c_nets: dict[str, list[tuple[int, int]]] = {
        k: []
        for k in (
            "ibias",
            "atail",
            "vinp",
            "vinn",
            "aon",
            "aop",
            "clk",
            "ltail",
            "mn",
            "mp",
            "qn",
            "qp",
            "sp",
            "sn",
            "na",
            "nb",
            "dout",
            "doutb",
        )
    }
    c_nets["aon"].append(xrn_a)
    c_nets["aop"].append(xrp_a)

    # Place 15 NMOS of comparator_dut left-to-right starting at x=29_500 (clear of xrn_a=26_280, xrp_a=27_880)
    cx = 29_500
    b1_ny0 = 25_200

    def place_b1_nmos(w_nm: int, l_nm: int, d_net: str, g_net: str, s_net: str | None) -> None:
        nonlocal cx
        m = draw_mos(
            p,
            "nfet",
            cx,
            b1_ny0,
            w_nm,
            l_nm,
            s_rail_y=b1_ptap_y if s_net is None else None,
        )
        c_nets[d_net].append(m["d"])
        c_nets[g_net].append(m["g"])
        if s_net is not None:
            c_nets[s_net].append(m["s"])
        cx = m["x1"] + 1_600

    place_b1_nmos(5_000, 4_000, "ibias", "ibias", None)     # XMB
    place_b1_nmos(10_000, 4_000, "atail", "ibias", None)    # XMT
    place_b1_nmos(30_000, 2_000, "aon", "vinp", "atail")    # XMIP (W=30u)
    # Vertical P+ tap column right next to 30u XMIP/XMIN so tap distance <= 4 um << 20 um!
    draw_ptap_col(p, cx + 200, b1_ptap_y, b1_ny0 + 30_000)
    cx += 2_000
    place_b1_nmos(30_000, 2_000, "aop", "vinn", "atail")    # XMIN (W=30u)
    place_b1_nmos(16_000, 500, "ltail", "clk", None)        # XMTL
    place_b1_nmos(8_000, 500, "mn", "aop", "ltail")         # XM1
    place_b1_nmos(8_000, 500, "mp", "aon", "ltail")         # XM2
    place_b1_nmos(6_000, 500, "qn", "qp", "mn")             # XM3
    place_b1_nmos(6_000, 500, "qp", "qn", "mp")             # XM4
    place_b1_nmos(2_000, 500, "sp", "qp", None)             # XIN1
    place_b1_nmos(2_000, 500, "sn", "qn", None)             # XIN2
    place_b1_nmos(2_000, 500, "dout", "sp", None)           # XA1N
    place_b1_nmos(2_000, 500, "dout", "doutb", None)        # XA2N
    place_b1_nmos(2_000, 500, "doutb", "sn", None)          # XB1N
    place_b1_nmos(2_000, 500, "doutb", "dout", None)        # XB2N

    # Place 12 PMOS of comparator_dut in Nwell on the right side of Band 1B
    b1_px0 = max(cx + 3_000, 122_000)
    b1_ntap_y = 24_200
    b1_py0 = 26_600
    # Nwell encloses all 12 PMOS + N+ tap bar extending to East VDD spine (x=209_400)
    p.box(L_NWELL, b1_px0 - 1_200, 23_200, 210_200, 39_500)
    draw_ntap_bar(p, b1_px0 - 600, 209_400, b1_ntap_y)

    px = b1_px0

    def place_b1_pmos(w_nm: int, l_nm: int, d_net: str, g_net: str, s_net: str | None) -> None:
        nonlocal px
        m = draw_mos(
            p,
            "pfet",
            px,
            b1_py0,
            w_nm,
            l_nm,
            s_rail_y=b1_ntap_y if s_net is None else None,
        )
        c_nets[d_net].append(m["d"])
        c_nets[g_net].append(m["g"])
        if s_net is not None:
            c_nets[s_net].append(m["s"])
        px = m["x1"] + 1_600

    place_b1_pmos(6_000, 500, "qn", "qp", None)         # XM5
    place_b1_pmos(6_000, 500, "qp", "qn", None)         # XM6
    place_b1_pmos(4_000, 500, "qn", "clk", None)        # XM7
    place_b1_pmos(4_000, 500, "qp", "clk", None)        # XM8
    place_b1_pmos(2_000, 500, "mn", "clk", None)        # XM9
    place_b1_pmos(2_000, 500, "mp", "clk", None)        # XM10
    place_b1_pmos(5_000, 500, "sp", "qp", None)         # XIP1
    place_b1_pmos(5_000, 500, "sn", "qn", None)         # XIP2
    place_b1_pmos(10_000, 500, "na", "sp", None)        # XA1P
    place_b1_pmos(10_000, 500, "dout", "doutb", "na")   # XA2P
    place_b1_pmos(10_000, 500, "nb", "sn", None)        # XB1P
    place_b1_pmos(10_000, 500, "doutb", "dout", "nb")   # XB2P

    # Connect comparator external highways/pins into c_nets before channel routing!
    # Check South pins x-coordinates (112_000, 156_800, 179_200): shift to clear columns if close to any device x
    # Wait: route South comp_clk/comp_out/comp_outb via short Metal3 jogs at y=7_280..13_100?
    # Better: assign dedicated clear East/mid x-columns or jog at y=57_000? No, let's jog at y=13_200 (above VDD M3 bar y=12_200, below y=14_200 ptap, where NO Metal3 exists!):
    # Actually at y=41_000..55_000 above the PMOS (x >= 112_000), there is NO Metal2 at all except at PMOS pins!
    # Even simpler: give comp_clk, dout, doutb dedicated x-columns on the right of XB2P (px .. 190_000)!
    clk_col_x = px + 800
    dout_col_x = px + 2_000
    doutb_col_x = px + 3_200
    if doutb_col_x >= hw_ibias_x - 1_000:
        raise AssertionError(f"Band 1 PMOS width overflowed: {doutb_col_x} vs {hw_ibias_x}")

    # Jog South pins (112_000, 156_800, 179_200) on Metal3 at y=4_480, 5_600, 6_720 (below South VSS M3 bar y=8_000!)
    # over to clk_col_x, dout_col_x, doutb_col_x on Metal2!
    for pin_pt, col_x, jy in (
        (pin_comp_clk, clk_col_x, 4_480),
        (pin_comp_out, dout_col_x, 5_600),
        (pin_comp_outb, doutb_col_x, 6_720),
    ):
        p.wire(L_M2, pin_pt, (pin_pt[0], jy), 560)
        p.via2(pin_pt[0], jy, m2_pad=560, m3_pad=560)
        p.wire(L_M3, (min(pin_pt[0], col_x), jy), (max(pin_pt[0], col_x), jy), 400)
        p.via2(col_x, jy)
    c_nets["clk"].append((clk_col_x, 4_480))
    c_nets["dout"].append((dout_col_x, 5_600))
    c_nets["doutb"].append((doutb_col_x, 6_720))

    # Inter-band highway anchor points for comparator_dut (`ibias`, `vinn` = v_trip, `vinp` = amp_out)
    b1_tracks_y0 = 58_000
    c_nets["ibias"].append((hw_ibias_x, b1_tracks_y0))
    c_nets["vinn"].append((hw_vtrip_x, b1_tracks_y0 + 3_000))
    c_nets["vinp"].append((hw_ampout_x, b1_tracks_y0 + 2_000))

    b1_tracks = route_channel(p, c_nets, y_base=b1_tracks_y0, y_step=900)
    # Highest Band-1 track is at 58_000 + 17*900 = 73_300!

    # -----------------------------------------------------------------------
    # BAND 2 (y = 75_500 .. 101_000): Bias Generator + VDD/2 Trip Divider + XC_trip
    # -----------------------------------------------------------------------
    b2_ptap_y = 76_000
    draw_ptap_bar(p, 14_600, 158_000, b2_ptap_y)

    b2_nets: dict[str, list[tuple[int, int]]] = {
        k: [] for k in ("p_bias", "bmid", "comp_ibias", "tm1", "bm1", "v_trip")
    }

    # 6 stacked horizontal ppolyf_u_1k resistors, staggered by +1_400 nm in x so every pin has unique x!
    # 1. XR_b1 (1u x 49u): p_bias <-> bmid
    rb1_a, rb1_b = draw_poly_res_1k(p, 26_000, 78_000, 1_000, 49_000)
    b2_nets["p_bias"].append(rb1_a)
    b2_nets["bmid"].append(rb1_b)

    # 2. XR_b2 (1u x 49u): bmid <-> VSS (tie left end directly on Metal1 down to b2_ptap_y VSS!)
    rb2_a, rb2_b = draw_poly_res_1k(p, 27_400, 80_800, 1_000, 49_000, a_via1=False, b_via1=True)
    p.wire(L_M1, rb2_a, (rb2_a[0], b2_ptap_y), 440)
    b2_nets["bmid"].append(rb2_b)

    # 3. XR_t1 (1u x 60u): tm1 <-> VDD (right end tied on Metal1 to Band-2 VDD spur!)
    rt1_a, rt1_b = draw_poly_res_1k(p, 28_800, 83_600, 1_000, 60_000, a_via1=True, b_via1=False)
    b2_nets["tm1"].append(rt1_a)

    # 4. XR_d1 (1u x 60u, interdigitated): v_trip <-> bm1
    rd1_a, rd1_b = draw_poly_res_1k(p, 30_200, 86_400, 1_000, 60_000)
    b2_nets["v_trip"].append(rd1_a)
    b2_nets["bm1"].append(rd1_b)

    # 5. XR_t2 (1u x 60u): tm1 <-> v_trip
    rt2_a, rt2_b = draw_poly_res_1k(p, 31_600, 89_200, 1_000, 60_000)
    b2_nets["tm1"].append(rt2_a)
    b2_nets["v_trip"].append(rt2_b)

    # 6. XR_d2 (1u x 60u): VSS <-> bm1 (left end drops on Metal1 to West VSS spine x=14_600!)
    rd2_a, rd2_b = draw_poly_res_1k(p, 33_000, 92_000, 1_000, 60_000, a_via1=False, b_via1=True)
    p.wire(L_M1, rd2_a, (14_600, rd2_a[1]), 480)
    b2_nets["bm1"].append(rd2_b)

    # Connect rt1_b (x = 28_800 + 560 + 60_000 + 280 = 89_640, y = 84_100) on Metal1 right to Band-2 N+ tap bar (VDD)!
    b2_ntap_y = 78_600
    p.box(L_NWELL, 102_000, 77_400, 210_200, 94_000)
    draw_ntap_bar(p, 102_600, 209_400, b2_ntap_y)
    p.wire(L_M1, rt1_b, (103_000, rt1_b[1]), 480)
    p.wire(L_M1, (103_000, rt1_b[1]), (103_000, b2_ntap_y), 480)

    # Bias PMOS devices XM_bref (10u/2u) & XM_bcomp (5u/2u) inside Band-2 Nwell
    mbref = draw_mos(p, "pfet", 106_000, 81_000, 10_000, 2_000, s_rail_y=b2_ntap_y)
    b2_nets["p_bias"].extend([mbref["d"], mbref["g"]])
    mbcomp = draw_mos(p, "pfet", mbref["x1"] + 2_000, 81_000, 5_000, 2_000, s_rail_y=b2_ntap_y)
    b2_nets["p_bias"].append(mbcomp["g"])
    b2_nets["comp_ibias"].append(mbcomp["d"])

    # XC_trip (19.440 x 19.440 um Option-B MIM decoupling cap on v_trip <-> VSS) at (164_000, 76_800)
    ctrip_top, ctrip_bot = draw_mim_unit(p, 164_000, 76_800, MIM_SIDE)
    # ctrip_bot is on Metal3 at (184_940, 86_520) -> drop via2+via1 at (156_000, 76_000) to b2_ptap_y VSS!
    p.wire(L_M3, ctrip_bot, (156_000, ctrip_bot[1]), 500)
    p.via2(156_000, ctrip_bot[1])
    p.wire(L_M2, (156_000, ctrip_bot[1]), (156_000, b2_ptap_y), 400)
    p.via1(156_000, b2_ptap_y)
    # ctrip_top (Metal5) steps left to x=159_500 and up to y=94_400 (clear of ctrip_bot Metal3 at y=86_520!)
    p.wire(L_M5, ctrip_top, (159_500, ctrip_top[1]), 800)
    p.wire(L_M5, (159_500, ctrip_top[1]), (159_500, 94_400), 800)
    p.via_m2_to_m5(159_500, 94_400)
    b2_nets["v_trip"].append((159_500, 94_400))

    # Highway connections for Band 2 (`comp_ibias` -> Band 1, `v_trip` -> Band 1, `p_bias` -> Band 3)
    b2_tracks_y0 = 96_200
    b2_nets["comp_ibias"].append((hw_ibias_x, b1_tracks["ibias"][0]))
    b2_nets["v_trip"].append((hw_vtrip_x, b1_tracks["vinn"][0]))
    b2_nets["p_bias"].append((hw_pbias_x, b2_tracks_y0))

    b2_tracks = route_channel(p, b2_nets, y_base=b2_tracks_y0, y_step=900)
    # Highest Band-2 track is 96_200 + 5*900 = 100_700!

    # -----------------------------------------------------------------------
    # BAND 3 (y = 102_500 .. 141_500): Integrating Amplifier + Low-Leakage Switches + Range Inverter
    # -----------------------------------------------------------------------
    b3_ptap_y = 103_200
    draw_ptap_bar(p, 14_600, 93_000, b3_ptap_y)

    b3_nets: dict[str, list[tuple[int, int]]] = {
        k: []
        for k in (
            "rst_sw",
            "range_r2",
            "range_r2_n",
            "p_bias",
            "tail",
            "vbias",
            "i_in",
            "n_mir",
            "s1_out",
            "mz",
            "c2_node",
            "amp_out",
        )
    }

    # Left half of Band 3 (x = 24_500 .. 94_000): 12 NMOS + XR_z (2u x 4u)
    ax = 24_500
    b3_ny0 = 105_600

    def place_b3_nmos(w_nm: int, l_nm: int, d_net: str, g_net: str, s_net: str | None) -> None:
        nonlocal ax
        m = draw_mos(
            p,
            "nfet",
            ax,
            b3_ny0,
            w_nm,
            l_nm,
            s_rail_y=b3_ptap_y if s_net is None else None,
        )
        b3_nets[d_net].append(m["d"])
        b3_nets[g_net].append(m["g"])
        if s_net is not None:
            b3_nets[s_net].append(m["s"])
        ax = m["x1"] + 1_400

    # DR-0002 Bias-2 low-leakage switches (W=1u, L=2u, bulk=VSS via b3_ptap_y)
    place_b3_nmos(1_000, 2_000, "amp_out", "rst_sw", "i_in")        # XM_rst
    place_b3_nmos(1_000, 2_000, "c2_node", "range_r2", "i_in")      # XM_range
    place_b3_nmos(1_000, 2_000, "amp_out", "range_r2_n", "c2_node") # XM_park
    place_b3_nmos(2_000, 500, "range_r2_n", "range_r2", None)       # XM_invn
    place_b3_nmos(8_000, 1_000, "n_mir", "n_mir", None)             # XM_n1a
    place_b3_nmos(8_000, 1_000, "s1_out", "n_mir", None)            # XM_n1b
    # Vertical P+ tap column before the six W=16u Stage-2 NMOS drivers
    draw_ptap_col(p, ax + 100, b3_ptap_y, b3_ny0 + 16_000)
    ax += 1_600
    for _ in range(6):
        place_b3_nmos(16_000, 1_000, "amp_out", "s1_out", None)     # XM_n2_0..5

    # Miller nulling resistor XR_z (ppolyf_u_1k, r_width=2u, r_length=4u): s1_out <-> mz
    rz_a, rz_b = draw_poly_res_1k(p, ax + 400, b3_ny0 + 1_000, 2_000, 4_000)
    b3_nets["s1_out"].append(rz_a)
    b3_nets["mz"].append(rz_b)
    ax = ax + 400 + 4_000 + 1_120 + 2_000

    # Right half of Band 3: 17 PMOS inside Nwell (with bottom AND top N+ well tap bars for <= 11 um tap distance!)
    b3_px0 = max(ax + 2_000, 97_000)
    b3_ntap_bot_y = 104_200
    b3_py0 = 106_400
    b3_ntap_top_y = 128_800
    p.box(L_NWELL, b3_px0 - 1_200, 103_200, 210_200, 129_800)
    draw_ntap_bar(p, b3_px0 - 600, 209_400, b3_ntap_bot_y)
    draw_ntap_bar(p, b3_px0 - 600, 209_400, b3_ntap_top_y)

    apx = b3_px0

    def place_b3_pmos(w_nm: int, l_nm: int, d_net: str, g_net: str, s_net: str | None) -> None:
        nonlocal apx
        m = draw_mos(
            p,
            "pfet",
            apx,
            b3_py0,
            w_nm,
            l_nm,
            s_rail_y=b3_ntap_bot_y if s_net is None else None,
        )
        b3_nets[d_net].append(m["d"])
        b3_nets[g_net].append(m["g"])
        if s_net is not None:
            b3_nets[s_net].append(m["s"])
        apx = m["x1"] + 1_300

    place_b3_pmos(4_000, 500, "range_r2_n", "range_r2", None)       # XM_invp
    place_b3_pmos(10_000, 2_000, "tail", "p_bias", None)            # XM_tail0
    place_b3_pmos(10_000, 2_000, "tail", "p_bias", None)            # XM_tail1
    # Common-centroid Stage-1 PMOS differential pair: A B B A A B B A (4 x 10u/1u per side)
    for side in ("inp", "inn", "inn", "inp", "inp", "inn", "inn", "inp"):
        if side == "inp":
            place_b3_pmos(10_000, 1_000, "s1_out", "vbias", "tail")
        else:
            place_b3_pmos(10_000, 1_000, "n_mir", "i_in", "tail")
    # Stage-2 PMOS load (6 x 20u/2u = 120u)
    for _ in range(6):
        place_b3_pmos(20_000, 2_000, "amp_out", "p_bias", None)     # XM_ld2_0..5

    if apx >= 186_000:
        raise AssertionError(f"Band 3 PMOS overflowed x={apx} >= 186_000")

    # Connect West/East highways into b3_nets
    b3_tracks_y0 = 131_200
    b3_nets["rst_sw"].append((hw_rst_x, 5_040))
    b3_nets["range_r2"].append((hw_r2_x, 6_160))
    b3_nets["p_bias"].append((hw_pbias_x, b2_tracks["p_bias"][0]))
    b3_nets["amp_out"].append((hw_ampout_x, b1_tracks["vinp"][0]))
    b3_nets["mz"].append((hw_mz_x, b3_tracks_y0 + 9 * 900))

    # Connect North vbias (x=56_000) and North i_in (x=112_000) pins!
    # Check if x=56_000 or x=112_000 is within 700 nm of any Band-3 device terminal x:
    # Instead of running straight down x=56_000/112_000 into Band 3's dense device x-columns,
    # pick clear dedicated columns for vbias (x=23_120) and i_in / c2_node (x=186_480, x=188_720)
    # and jog cleanly on Metal3 at y=190_400 (for vbias) and y=189_280 (for i_in)!
    hw_vbias_x = 23_120
    hw_c2_x = 186_480
    hw_iin_x = 188_720

    # North vbias pin (56_000, 192_000) -> M3 jog at y=190_400 -> hw_vbias_x down to Band 3!
    p.wire(L_M2, pin_vbias, (56_000, 190_400), 560)
    p.via2(56_000, 190_400, m2_pad=560, m3_pad=560)
    p.wire(L_M3, (hw_vbias_x, 190_400), (56_000, 190_400), 400)
    p.via2(hw_vbias_x, 190_400)
    b3_nets["vbias"].append((hw_vbias_x, 190_400))

    # North i_in pin (112_000, 192_000) -> M3 jog at y=189_280 -> hw_iin_x down to Band 3!
    p.wire(L_M2, pin_i_in, (112_000, 189_280), 560)
    p.via2(112_000, 189_280, m2_pad=560, m3_pad=560)
    p.wire(L_M3, (112_000, 189_280), (hw_iin_x, 189_280), 400)
    p.via2(hw_iin_x, 189_280)
    b3_nets["i_in"].append((hw_iin_x, 189_280))

    # c2_node anchor at (hw_c2_x, 162_800) from Band-4 MIM array
    b3_nets["c2_node"].append((hw_c2_x, 162_800))

    b3_tracks = route_channel(p, b3_nets, y_base=b3_tracks_y0, y_step=900)
    # Highest Band-3 track is 131_200 + 11*900 = 141_100!

    # -----------------------------------------------------------------------
    # BAND 4 (y = 142_800 .. 183_000): 12-Unit Matched Option-B MIM Bank (6 cols x 2 rows)
    #   - Col 0 ((0,0), (0,1)) : 2 units = XC_c1, XC_c2 (amp_out <-> mz, 1.541 pF)
    #   - Cols 1..4 Row 0 + Cols 1..4 Row 1 + Col 5 Row 0 (9 units) : XC_r2_0..8 (amp_out <-> c2_node, 6.935 pF)
    #   - Col 5 Row 1 ((5,1))  : 1 unit  = XC_r1 (amp_out <-> i_in, 0.771 pF)
    #   All 12 bottom plates share `amp_out` via two horizontal Metal3 trunks!
    # -----------------------------------------------------------------------
    mim_x0 = 26_000
    mim_pitch_x = 26_800
    mim_ys = (142_600, 163_800)  # Row 0 Metal4: 142_000..162_640; Row 1 Metal4: 163_200..183_840 -> wait: gap = 560 < 1200!
    # Adjust mim_ys so Metal4-to-Metal4 gap >= 1_600 nm AND Row 1 Metal3 tap clears North VDD M3 bar (183_800):
    # Note: Metal4 of Row 1 CAN overlap North Metal3 VDD/VSS bars vertically because Metal4 is on layer 46 while VDD/VSS ring bars are on Metal3 (layer 42), and West/East Metal4 VDD straps are at x<=12_320 and x>=211_680!
    mim_ys = (142_800, 164_800)  # Row 0 Metal4: 142_200..162_840; Row 1 Metal4: 164_200..184_840 (gap = 1_360 nm >= 1_200 nm!)

    top_pts: dict[tuple[int, int], tuple[int, int]] = {}
    bot_pts: dict[tuple[int, int], tuple[int, int]] = {}
    for r, my in enumerate(mim_ys):
        for c in range(6):
            mx = mim_x0 + c * mim_pitch_x
            tpt, bpt = draw_mim_unit(p, mx, my, MIM_SIDE)
            top_pts[(c, r)] = tpt
            bot_pts[(c, r)] = bpt

    # 1. Join all 12 bottom-plate Metal3 taps onto East `hw_ampout_x` (x = 198_800)
    y_bot0 = bot_pts[(0, 0)][1]
    y_bot1 = bot_pts[(0, 1)][1]
    p.wire(L_M3, (bot_pts[(0, 0)][0], y_bot0), (hw_ampout_x, y_bot0), 600)
    p.via2(hw_ampout_x, y_bot0)
    p.wire(L_M3, (bot_pts[(0, 1)][0], y_bot1), (hw_ampout_x, y_bot1), 600)
    p.via2(hw_ampout_x, y_bot1)
    p.wire(L_M2, (hw_ampout_x, b3_tracks["amp_out"][0]), (hw_ampout_x, y_bot1), 400)

    # 2. Col 0 (`(0,0)` & `(0,1)`) top plates = `mz` -> step left on Metal5 to `hw_mz_x` (21_840, 3_560 nm left of M4 25_400)
    p.wire(L_M5, top_pts[(0, 0)], top_pts[(0, 1)], 800)
    p.wire(L_M5, top_pts[(0, 0)], (hw_mz_x, y_bot0), 800)
    p.via_m2_to_m5(hw_mz_x, y_bot0)
    p.wire(L_M2, (hw_mz_x, b3_tracks["mz"][0]), (hw_mz_x, y_bot0), 360)

    # 3. Unit `(5, 1)` (Col 5, Row 1: x = 160_000..179_440, M4+tab ends at 181_340) top plate = `i_in` (`XC_r1`)
    # Step right on Metal5 at y_bot1 (174_520) to `hw_iin_x` (188_720, 7_380 nm right of M4 tab 181_340!)
    # Notice at (hw_iin_x, 189_280) `i_in` already runs vertically on Metal2 from Band 3 to y=189_280!
    # Wait: at y_bot1 (174_520), `amp_out` Metal3 bar crosses x = 46_940..198_800! So step `(5,1)` Metal5 UP to y=188_200
    # (`3_360 nm` above Row-1 Metal4 at 184_840, clear of ALL Metal3 bars!) and right to `hw_iin_x` (188_720)!
    iin_via_y = 181_000  # Wait: inside Row-1 Metal4 y? No! Put via at (hw_iin_x=188_720, y=181_000), which is 7_380 nm right of Col-5 Metal4 AND 6_480 nm above y_bot1 (174_520) AND 2_800 nm below North VDD Metal3 (183_800)!!
    p.wire(L_M5, top_pts[(5, 1)], (top_pts[(5, 1)][0], iin_via_y), 800)
    p.wire(L_M5, (top_pts[(5, 1)][0], iin_via_y), (hw_iin_x, iin_via_y), 800)
    p.via_m2_to_m5(hw_iin_x, iin_via_y)

    # 4. Remaining 9 units (`(1,0)..(5,0)` and `(1,1)..(4,1)`) top plates = `c2_node` (`XC_r2_0..8`)
    p.wire(L_M5, top_pts[(1, 0)], top_pts[(5, 0)], 800)
    p.wire(L_M5, top_pts[(1, 1)], top_pts[(4, 1)], 800)
    p.wire(L_M5, top_pts[(1, 0)], top_pts[(1, 1)], 800)
    p.wire(L_M5, top_pts[(4, 0)], top_pts[(4, 1)], 800)
    # Step right from `(5, 0)` on Metal5 to `(hw_c2_x=186_480, 162_800)` (`5_140 nm` right of Col-5 Metal4 tab 181_340,
    # and halfway between y_bot0=152_520 and y_bot1=174_520 so Metal3 is completely empty there!)
    p.wire(L_M5, top_pts[(5, 0)], (hw_c2_x, y_bot0), 800)
    p.wire(L_M5, (hw_c2_x, y_bot0), (hw_c2_x, 162_800), 800)
    p.via_m2_to_m5(hw_c2_x, 162_800)

    # 5. Grounded (`VSS`) Metal1 + Metal2 substrate shield bars beneath the Band-4 MIM bank
    #    (shields `amp_out` Metal4 bottom plates from substrate noise AND satisfies M1.4 / M2.4 > 30%
    #    inside the DM1.8 / DM2.8 6-um FuseTop dummy-metal exclusion zone; 8-um width << 30-um slotting).
    for sy0 in (144_000, 154_000, 164_000, 174_000):
        sy1 = sy0 + 8_000
        scy = sy0 + 4_000
        p.box(L_M1, 14_600, sy0, 183_000, sy1)
        p.box(L_M2, 25_500, sy0, 183_000, sy1)
        for svx in (26_500, 78_000, 130_000, 182_000):
            p.via1(svx, scy, m1_pad=1_000, m2_pad=1_000)

    # -----------------------------------------------------------------------
    # Dummy Fill + View Export
    # -----------------------------------------------------------------------
    densities = add_dummy_fill(ly, top, db.Box(0, 0, MACRO_W, MACRO_H))

    gds_path = out_dir / f"{MACRO}.gds"
    gds_sha = write_deterministic_gds(ly, gds_path)

    lef_path = out_dir / f"{MACRO}.lef"
    lef_path.write_text(render_lef(pins))

    v_path = out_dir / f"{MACRO}.v"
    v_path.write_text(render_verilog())

    lib_path = out_dir / f"{MACRO}.lib"
    lib_path.write_text(render_liberty())

    # Self-contained SPICE export view (inlining design/vendor/comparator.spice into design/current_adc_macro.spice,
    # with leaf `.subckt` definitions ordered before parent `.subckt` definitions so single-pass Netgen.LVS,
    # ngspice, and klt lvs all resolve comparator_dut_{analog,latch} without forward-reference placeholders).
    comp_spice = (REPO_ROOT / "design" / "vendor" / "comparator.spice").read_text()
    macro_spice_src = (REPO_ROOT / "design" / "current_adc_macro.spice").read_text()
    comp_subckts = {
        m.group(1): m.group(0)
        for m in re.finditer(r"^\.subckt\s+(\S+)\b.*?^\.ends\b[^\n]*", comp_spice, flags=re.MULTILINE | re.DOTALL)
    }
    ordered_comp_spice = "\n\n".join(
        [
            "* Vendored from design/vendor/comparator.spice (2AMLogic/gf180-comparator @ cc289f9b5237be377ef2224008f7a524d99616d4)",
            "* Subcircuits ordered leaf-first for single-pass Netgen.LVS compatibility.",
            comp_subckts["comparator_dut_analog"],
            comp_subckts["comparator_dut_latch"],
            comp_subckts["comparator_dut"],
        ]
    )
    combined_spice = macro_spice_src.replace('.include "vendor/comparator.spice"', ordered_comp_spice)
    spice_path = out_dir / f"{MACRO}.spice"
    spice_path.write_text(combined_spice)

    socket = {
        "schema": "klt.socket/1",
        "name": MACRO,
        "outline": {"x0": 0.0, "y0": 0.0, "x1": MACRO_W / 1000.0, "y1": MACRO_H / 1000.0},
        "pins": [
            {
                "name": pin["name"],
                "layer": pin["lbl_layer"],
                "x": pin["cx"] / 1000.0,
                "y": pin["cy"] / 1000.0,
            }
            for pin in pins
        ],
    }
    socket_path = out_dir / f"{MACRO}.socket.json"
    socket_path.write_text(json.dumps(socket, indent=2) + "\n")

    manifest = {
        "macro": MACRO,
        "pdk": "gf180mcuD (5LM, 11K Metal5, Option-B 2.0 fF/um^2 MIM)",
        "outline_um": [0.0, 0.0, MACRO_W / 1000.0, MACRO_H / 1000.0],
        "width_um": MACRO_W / 1000.0,
        "height_um": MACRO_H / 1000.0,
        "area_um2": round((MACRO_W * MACRO_H) / 1e6, 2),
        "area_mm2": round((MACRO_W * MACRO_H) / 1e12, 6),
        "spec_row13_area_target_mm2": 0.05,
        "fits_run3_se_open_slot_um": [404.0, 1274.0],
        "comparator_source": {
            "repo": "2AMLogic/gf180-comparator",
            "commit": "cc289f9b5237be377ef2224008f7a524d99616d4",
            "spice_sha256": hashlib.sha256(comp_spice.encode()).hexdigest(),
        },
        "gds_sha256": gds_sha,
        "device_counts": {
            "nfet_03v3": 27,
            "pfet_03v3": 31,
            "ppolyf_u_1k": 9,
            "cap_mim_2f0_m4m5_noshield": 13,
            "total": 80,
        },
        "capacitance_nominal_pf": {
            "unit_mim_19p44x19p44": 0.7706,
            "R1_direct": 0.7706,
            "R2_direct_10x": 7.7058,
            "miller_Cc_2x": 1.5412,
            "trip_filter_1x": 0.7706,
        },
        "density_pct": densities,
        "pins": [
            {
                "name": pin["name"],
                "direction": pin["direction"],
                "use": pin["use"],
                "layer": pin["lef_layer"],
                "center_um": [pin["cx"] / 1000.0, pin["cy"] / 1000.0],
            }
            for pin in pins
        ],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    m = build_macro(args.out)
    print(
        f"Generated {m['macro']}: {m['width_um']:.1f} x {m['height_um']:.1f} um "
        f"({m['area_mm2']:.6f} mm^2, {m['device_counts']['total']} devices, sha256={m['gds_sha256'][:16]}...)"
    )


if __name__ == "__main__":
    main()
