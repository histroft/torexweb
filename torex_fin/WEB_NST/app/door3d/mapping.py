"""Convert fields from the “Основная” tab to RENDER_NEW parameters.

There is intentionally no crosswalk here. Drawing and texture labels are sent
unchanged so RENDER_NEW resolves them against its own DXF and texture
catalogues. STL names are resolved like the desktop GUI.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any, Iterable


_GENERIC_FURNITURE_WORDS = {"хкр", "мон", "бн", "3d", "ручка"}
_WORD_ALIASES = {
    "белая": "светлый",
    "белое": "светлый",
    "белый": "светлый",
    "светлая": "светлый",
    "светлое": "светлый",
    "светлый": "светлый",
    "серая": "серый",
    "серое": "серый",
    "темная": "темный",
    "темное": "темный",
    "черная": "черный",
    "черное": "черный",
    "коричневая": "коричневый",
}


class AssetResolutionError(ValueError):
    pass


def _number(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _required_dimension(value: Any, field_name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise AssetResolutionError(
            f"На вкладке «Основная» некорректно заполнено поле «{field_name}»"
        ) from exc
    if number <= 0:
        raise AssetResolutionError(
            f"На вкладке «Основная» некорректно заполнено поле «{field_name}»"
        )
    return number


def _flag(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().casefold() not in {"", "0", "false", "нет", "none"}
    return bool(value)


def _required_text(value: Any, field_name: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise AssetResolutionError(
            f"На вкладке «Основная» не заполнено поле «{field_name}»"
        )
    return text


def _optional_finish(value: Any) -> str | None:
    text = str(value or "").strip()
    normalized = text.casefold().strip(" -")
    if (
        not text
        or normalized in {
            "",
            "выбрать",
            "no_data",
            "none",
        }
        or re.fullmatch(r"\d+(?:[.,]\d+)?", text)
    ):
        return None
    return text


def _opening(order_value: Any) -> tuple[str, int]:
    value = str(order_value or "").strip().upper().replace(" ", "")
    if not value:
        raise AssetResolutionError("На вкладке «Основная» не выбрана сторона петель")
    is_left = "L" in value or "ЛЕВ" in value or value.startswith("Л")
    is_right = "R" in value or "ПРАВ" in value or value.startswith("П")
    if not is_left and not is_right:
        raise AssetResolutionError(f"Не удалось определить сторону петель: {order_value}")
    return ("L" if is_left else "R"), (3 if "3" in value or "СП" in value else 2)


def _words(value: Any, ignored: set[str] | None = None) -> tuple[str, ...]:
    text = unicodedata.normalize("NFKC", str(value or "")).casefold().replace("ё", "е")
    text = re.sub(r"\.(jpg|jpeg|png|stl)$", "", text)
    text = re.sub(r"\(\d+\)", " ", text)
    text = re.sub(r"_\d{6}$", " ", text)
    text = re.sub(r"[^0-9a-zа-я]+", " ", text)
    ignored = ignored or set()
    result = []
    for word in text.split():
        if word in ignored or (len(word) == 1 and word in {"т", "ч", "с", "p"}):
            continue
        result.append(_WORD_ALIASES.get(word, word))
    return tuple(result)


def _asset_files(directory: Path, suffixes: set[str]) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(
        (path for path in directory.iterdir()
         if path.is_file() and path.suffix.casefold() in suffixes),
        key=lambda path: path.name.casefold(),
    )


def _resolve_named_asset(
    value: Any,
    files: Iterable[Path],
    module_dir: Path,
    ignored_words: set[str],
    field_name: str,
) -> str:
    files = list(files)
    target = set(_words(value, ignored_words))
    if not target:
        raise AssetResolutionError(f"На вкладке «Основная» не заполнено поле «{field_name}»")

    ranked = []
    for path in files:
        candidate = set(_words(path.stem, ignored_words))
        if not candidate:
            continue
        intersection = len(target & candidate)
        union = len(target | candidate)
        exact = target == candidate
        coverage = intersection / len(target)
        score = (1000 if exact else 0) + coverage * 100 + (intersection / union) * 10
        ranked.append((score, coverage, path))

    ranked.sort(key=lambda item: (-item[0], item[2].name.casefold()))
    if not ranked or ranked[0][1] < 0.6:
        search_dir = files[0].parent if files else module_dir
        raise AssetResolutionError(
            f"Для «{field_name}: {value}» не найден файл ассета в {search_dir}"
        )

    best_score = ranked[0][0]
    tied = [item for item in ranked if abs(item[0] - best_score) < 1e-9]
    if len(tied) > 1:
        names = ", ".join(item[2].name for item in tied[:5])
        raise AssetResolutionError(
            f"Для «{field_name}: {value}» найдено несколько равных ассетов: {names}"
        )
    return ranked[0][2].relative_to(module_dir).as_posix()


def _resolve_handle(value: Any, module_dir: Path) -> str:
    files = _asset_files(module_dir / "furniture" / "handles", {".stl"})
    return _resolve_named_asset(
        value, files, module_dir, _GENERIC_FURNITURE_WORDS, "Фурнитура"
    )


def _resolve_frame(model: Any, width: float, height: float, module_dir: Path) -> str | None:
    model_name = str(model or "").upper().replace(" ", "")
    width_int = int(round(width))
    height_int = int(round(height))
    if "S.OMEGA" in model_name or "SOMEGA" in model_name:
        relative = Path("frame/S_OMEGA") / f"S.Omega_Delta_H{height_int}_B{width_int}.stl"
    elif "DELTA" in model_name:
        relative = Path("frame/DELTA") / f"Gasparini_E5_H{height_int}_B{width_int}.stl"
    else:
        return None
    if not (module_dir / relative).is_file():
        raise AssetResolutionError(
            f"Не найден STL коробки для {model}, {width_int}×{height_int}: {relative.as_posix()}"
        )
    return relative.as_posix()


def _peephole(order: dict[str, Any], module_dir: Path) -> tuple[str | None, str]:
    position = "side-left" if _flag(order.get("peep_offset")) else "center"
    if not _flag(order.get("peep")):
        return None, position
    candidates = (
        Path("furniture/Glaz_103.stl"),
        Path("peep/Glaz_103.stl"),
    )
    for relative in candidates:
        if (module_dir / relative).is_file():
            return relative.as_posix(), position
    raise AssetResolutionError("Для выбранного глазка не найден Glaz_103.stl")


def build_params(
    order: dict[str, Any],
    module_dir: str | Path,
) -> tuple[dict[str, Any], list[str]]:
    module_dir = Path(module_dir).resolve()
    width = _required_dimension(
        order.get("01_Ширина") or order.get("width"), "Ширина"
    )
    height = _required_dimension(
        order.get("02_Высота") or order.get("height"), "Высота"
    )
    side, hinge_count = _opening(order.get("03_Петли"))
    texture_out = _required_text(
        order.get("04_Лицо (цвет)"), "Наружная отделка (цвет)"
    )
    texture_in = _required_text(
        order.get("06_Внутр. отделка (цвет)"), "Внутренняя отделка (цвет)"
    )
    drawing_out = _required_text(
        order.get("05_Лицо (рисунок)"), "Наружный рисунок"
    )
    drawing_in = _required_text(
        order.get("07_Внутр. отделка (рисунок)"), "Внутренний рисунок"
    )
    furniture_name = _required_text(order.get("08_Фурнитура"), "Фурнитура")
    model_name = str(order.get("model") or "")
    has_panel_casing = "PP" in model_name.upper() or "NEXT" in model_name.upper()
    trim_finish = (
        _optional_finish(order.get("11_Обналичка (цвет)"))
        or texture_out
    )
    handle_stl = _resolve_handle(furniture_name, module_dir)
    frame_stl = _resolve_frame(model_name, width, height, module_dir)
    peephole_stl, peephole_pos = _peephole(order, module_dir)

    params = {
        "dxf_name": drawing_out,
        "dxf_name_inner": drawing_in,
        "scale_dxf": True,
        "texture_name": texture_out,
        "texture_name_inner": texture_in,
        "furniture_name": furniture_name,
        "width": width,
        "height": height,
        "pff": _number(order.get("pff"), 85.0),
        "zff": _number(order.get("zff"), 85.0),
        "vff": _number(order.get("vff"), 85.0),
        "side": side,
        "frame_metal": bool(frame_stl) and not has_panel_casing,
        "frame_stl": frame_stl,
        "frame_finish_name": trim_finish if has_panel_casing else texture_out,
        # Наличник — единый элемент: его отделка не зависит от стороны двери.
        # Внутренняя отделка полотна при этом по-прежнему берётся из texture_in.
        "frame_inner_finish_name": trim_finish,
        "frame_finish": None if frame_stl else "steel",
        "handle_stl": handle_stl,
        "handle_finish": "chrome",
        "plate_stl": None,
        "plate_finish": "chrome",
        "plate_stl2": None,
        "plate_finish2": "chrome",
        "latch_stl": None,
        "latch_finish": "chrome",
        "hinge_stl": "furniture/pelta.stl",
        "hinge_finish": "chrome",
        "hinge_count": hinge_count,
        "peephole_stl": peephole_stl,
        "peephole_finish": "chrome",
        "peephole_pos": peephole_pos,
        "wall_texture_path": "decor/wall3.jpg",
        "floor_texture_path": "decor/floor.jpg",
        "wall_texture_path_inner": "decor/wall.jpg",
        "floor_texture_path_inner": "decor/floor.jpg",
        "render_config": "max",
    }
    return params, []
