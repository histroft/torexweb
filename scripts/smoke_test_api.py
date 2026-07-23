"""Run one synchronous RENDER_NEW API smoke test without opening a TCP port."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from api_server import app  # noqa: E402


def main() -> int:
    payload = {
        "dxf_name": "D26",
        "dxf_name_inner": "D26",
        "scale_dxf": True,
        "texture_name": "ПВХ Бьянко",
        "texture_name_inner": "ФМ Американский орех",
        "frame_finish_name": "колоре неро",
        "frame_inner_finish_name": "колоре графит",
        "furniture_name": "ХКР_МОН 3D_LARGO",
        "width": 950,
        "height": 2050,
        "pff": 85,
        "zff": 85,
        "vff": 85,
        "side": "R",
        "frame_metal": True,
        "frame_stl": "frame/S_OMEGA/S.Omega_Delta_H2050_B950.stl",
        "hinge_stl": "furniture/pelta.stl",
        "hinge_count": 3,
        "peephole_stl": "furniture/Glaz_103.stl",
        "peephole_pos": "center",
        "wall_texture_path": "decor/wall3.jpg",
        "floor_texture_path": "decor/floor.jpg",
        "wall_texture_path_inner": "decor/wall.jpg",
        "floor_texture_path_inner": "decor/floor.jpg",
        "render_config": "min",
    }

    with app.test_client() as client:
        response = client.post("/render", json=payload)
        result = response.get_json()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if response.status_code != 200 or not result or not result.get("success"):
            return 1

        for side in ("out", "in"):
            image_response = client.get(result["images"][side])
            if image_response.status_code != 200:
                print(f"Failed to download {side}: HTTP {image_response.status_code}")
                return 1
            destination = ROOT / "temp" / f"smoke_{side}.png"
            destination.write_bytes(image_response.data)
            with Image.open(destination) as image:
                print(
                    f"{side}: {len(image_response.data)} bytes, "
                    f"{image.width}x{image.height}, {image.format}"
                )
                if image.format != "PNG" or image.width != 1280 or image.height != 1280:
                    return 1
    return 0


raise SystemExit(main())
