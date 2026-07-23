"""Resolve human-readable order values against assets owned by RENDER_NEW."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any


_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
_TEXTURE_CATALOGUES = ("metal_color", "pvc_color")
_TEXTURE_ALIASES = {
    "пвх астана": "пвх астана натуральный",
    "пвх дуб коньяк": "пвх дуб коньяк m",
    "пвх терракота": "пвх терракота софт",
}


def _label_key(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or "")).casefold().replace("ё", "е")
    text = re.sub(r"[^0-9a-zа-я]+", " ", text)
    return " ".join(text.split())


def _catalogue_texture(finish_dir: Path) -> Path | None:
    images = sorted(
        (
            path
            for path in finish_dir.iterdir()
            if path.is_file() and path.suffix.casefold() in _IMAGE_SUFFIXES
        ),
        key=lambda path: path.name.casefold(),
    )
    base_colors = [
        path
        for path in images
        if path.stem.casefold().endswith("_basecolor")
    ]
    candidates = base_colors or images
    if not candidates:
        return None
    if len(candidates) > 1:
        names = ", ".join(path.name for path in candidates[:5])
        raise ValueError(
            f"В каталоге отделки «{finish_dir.name}» найдено несколько "
            f"BaseColor-текстур: {names}"
        )
    return candidates[0]


def _texture_catalogue(texture_dir: Path) -> dict[str, list[Path]]:
    catalogue: dict[str, list[Path]] = {}
    for catalogue_name in _TEXTURE_CATALOGUES:
        catalogue_dir = texture_dir / catalogue_name
        if not catalogue_dir.is_dir():
            continue
        for finish_dir in sorted(
            (path for path in catalogue_dir.iterdir() if path.is_dir()),
            key=lambda path: path.name.casefold(),
        ):
            texture = _catalogue_texture(finish_dir)
            if texture is None:
                continue
            catalogue.setdefault(_label_key(finish_dir.name), []).append(texture)
    return catalogue


def resolve_texture_name(base_dir: str | Path, value: Any, field_name: str) -> str:
    """Return a RENDER_NEW-relative texture path for an order finish name."""
    base_dir = Path(base_dir).resolve()
    texture_dir = (base_dir / "textures").resolve()
    target = _label_key(value)
    if not target:
        raise ValueError(f"Не заполнено поле «{field_name}»")
    if not texture_dir.is_dir():
        raise ValueError(f"В RENDER_NEW отсутствует каталог текстур: {texture_dir}")

    requested = _TEXTURE_ALIASES.get(target, target)
    matches = _texture_catalogue(texture_dir).get(requested, [])
    if not matches:
        raise ValueError(
            f"В RENDER_NEW не найдена текстура для «{field_name}: {value}»"
        )

    if len(matches) > 1:
        names = ", ".join(path.as_posix() for path in matches[:5])
        raise ValueError(
            f"В RENDER_NEW найдено несколько текстур для «{field_name}: {value}»: {names}"
        )
    return matches[0].relative_to(base_dir).as_posix()


def _dxf_label(value: Any) -> str:
    label = unicodedata.normalize("NFKC", str(value or "")).strip()
    label = label.replace("/", "+")
    if label.casefold().endswith(".dxf"):
        label = label[:-4]
    return " ".join(label.split()).casefold()


def resolve_dxf_name(
    base_dir: str | Path,
    value: Any,
    side: str,
    field_name: str,
) -> str:
    """Resolve a drawing against the DXFs stored in RENDER_NEW/Pic."""
    base_dir = Path(base_dir).resolve()
    picture_dir = (base_dir / "Pic").resolve()
    side = str(side).casefold()
    if side not in {"out", "in"}:
        raise ValueError(f"Некорректная сторона DXF: {side}")

    label = _dxf_label(value)
    if not label:
        raise ValueError(f"Не заполнено поле «{field_name}»")
    if not picture_dir.is_dir():
        raise ValueError(
            f"В RENDER_NEW отсутствует каталог DXF: {picture_dir}"
        )

    expected_suffix = f"_{side}"
    requested = label if label.endswith(expected_suffix) else label + expected_suffix
    matches = [
        path
        for path in picture_dir.iterdir()
        if path.is_file()
        and path.suffix.casefold() == ".dxf"
        and _dxf_label(path.name) == requested
    ]
    if not matches:
        raise ValueError(
            f"В RENDER_NEW не найден DXF для «{field_name}: {value}»"
        )
    if len(matches) > 1:
        names = ", ".join(sorted(path.name for path in matches))
        raise ValueError(
            f"В RENDER_NEW найдено несколько DXF для «{field_name}: {value}»: {names}"
        )
    return matches[0].relative_to(base_dir).as_posix()
