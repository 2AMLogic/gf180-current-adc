#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Shared `layout/toolchain.json` capability check imported by layout runners."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TOOLCHAIN_PATH = HERE / "toolchain.json"


def check_klt_capabilities(klt_bin: str | None = None) -> dict:
    cfg = json.loads(TOOLCHAIN_PATH.read_text())
    exe = klt_bin or shutil.which("klt") or str(Path(sys.executable).with_name("klt"))
    proc = subprocess.run([exe, "version", "--format", "json"], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Failed to query `{exe} version --format json` (exit {proc.returncode}).\n"
            f"Install pinned klt via: uv tool install \"{cfg['klt_install']}\""
        )
    ver = json.loads(proc.stdout)
    available = {cmd["name"] for cmd in ver.get("commands", [])}
    missing = [c for c in cfg["klt_required_commands"] if c not in available]
    if missing:
        raise RuntimeError(
            f"Installed klt ({ver.get('git_commit')}) is missing required commands {missing}.\n"
            f"Reinstall via: uv tool install \"{cfg['klt_install']}\""
        )
    return {"klt": exe, "version": ver, "pin": cfg}
