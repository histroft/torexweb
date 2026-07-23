"""Exercise the real WEB_NST -> HTTP -> RENDER_NEW integration."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "torex_fin" / "WEB_NST"
API_URL = "http://127.0.0.1:5010"


def _wait_for_api(process: subprocess.Popen, timeout: float = 30.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Render API exited with code {process.returncode}")
        try:
            with urlopen(f"{API_URL}/health", timeout=1) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.2)
    raise TimeoutError("Render API did not become healthy")


def main() -> int:
    api_env = os.environ.copy()
    api_env.update(
        {
            "RENDER_HOST": "127.0.0.1",
            "RENDER_PORT": "5010",
            "RENDER_BASE_DIR": str(ROOT),
            "PYTHONIOENCODING": "utf-8",
            "PYTHONUTF8": "1",
        }
    )
    process = subprocess.Popen(
        [str(ROOT / ".venv" / "Scripts" / "python.exe"), str(ROOT / "api_server.py")],
        cwd=ROOT,
        env=api_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        _wait_for_api(process)
        os.environ["RENDER_API_URL"] = API_URL
        os.environ["MODULE_3D_DIR"] = str(ROOT)
        os.environ["RESULT_3D_DIR"] = str(ROOT / "temp" / "torex-smoke-results")
        sys.path.insert(0, str(WEB_DIR))

        from app.door3d.runner import get_status, image_path, start_job

        order = {
            "model": "S.OMEGA PP",
            "01_Ширина": "950",
            "02_Высота": "2050",
            "03_Петли": "3R",
            "04_Лицо (цвет)": "ПВХ Бьянко",
            "05_Лицо (рисунок)": "D26",
            "06_Внутр. отделка (цвет)": "ФМ Американский орех",
            "07_Внутр. отделка (рисунок)": "D26",
            "08_Фурнитура": "ХКР_МОН 3D_LARGO",
            "11_Обналичка (цвет)": "колоре неро",
            "peep": True,
            "peep_offset": False,
            "pff": 85,
            "zff": 85,
            "vff": 85,
        }
        job_id, unmapped = start_job(order, {"render_config": "min"})
        deadline = time.monotonic() + 180.0
        status = get_status(job_id)
        while status.get("status") == "running" and time.monotonic() < deadline:
            time.sleep(0.25)
            status = get_status(job_id)

        print(json.dumps(status, ensure_ascii=False, indent=2))
        print(f"unmapped={unmapped}")
        if status.get("status") != "done":
            return 1

        for side in ("out", "in"):
            path = Path(image_path(job_id, side))
            with Image.open(path) as image:
                print(f"{side}: {path}, {image.width}x{image.height}, {image.format}")
                if image.format != "PNG" or image.size != (1280, 1280):
                    return 1
        return 0
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


raise SystemExit(main())
