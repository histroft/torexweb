#!/usr/bin/env python3
"""Isolated JSON entry point between the HTTP API and RENDER_NEW."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import fields
from pathlib import Path
from typing import Any

from main import DoorParams, generate_door


_ALIASES = {
    "handle_stl": "handle_path",
    "peephole_stl": "peephole_path",
    "plate_stl": "plate_path",
    "plate_stl2": "plate_path2",
    "latch_stl": "latch_path",
}

_REMOVED_FIELDS = {
    "handle_finish",
    "peephole_finish",
    "plate_finish",
    "plate_finish2",
    "latch_finish",
}


def prepare_params(raw: dict[str, Any]) -> DoorParams:
    """Translate the former render-main schema to RENDER_NEW DoorParams."""
    data = dict(raw)
    for old_name, new_name in _ALIASES.items():
        old_value = data.pop(old_name, None)
        if data.get(new_name) in (None, "") and old_value not in (None, ""):
            data[new_name] = old_value

    for name in _REMOVED_FIELDS:
        data.pop(name, None)

    for name in ("pff", "zff", "vff"):
        data.setdefault(name, 85.0)

    if not data.get("frame_inner_finish"):
        data["frame_inner_finish"] = data.get("frame_finish")
    if data.get("hinge_finish") in (None, "", "chrome", "steel"):
        data["hinge_finish"] = data.get("frame_inner_finish")

    render_config = str(data.get("render_config", "max")).lower()
    data["render_config"] = "min" if render_config == "min" else "max"

    accepted = {field.name for field in fields(DoorParams)}
    filtered = {key: value for key, value in data.items() if key in accepted}
    return DoorParams(**filtered)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="RENDER_NEW HTTP adapter")
    parser.add_argument("--json_params", required=True, help="UTF-8 JSON parameter file")
    parser.add_argument("--api_mode", action="store_true", help="Compatibility flag")
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    params_path = Path(args.json_params).resolve()
    raw = json.loads(params_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("JSON parameters must be an object")

    params = prepare_params(raw)
    results = generate_door(params)
    missing = [
        side
        for side in ("out", "in")
        if side not in results
        or not Path(f"{params.output_path}_{side}.png").is_file()
        or Path(f"{params.output_path}_{side}.png").stat().st_size == 0
    ]
    if missing:
        raise RuntimeError(f"RENDER_NEW did not produce PNG for: {', '.join(missing)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:
        print(f"RENDER_NEW adapter error: {exc}", file=sys.stderr)
        raise SystemExit(1)
