"""Resolve and cache small previews for RENDER_NEW textures."""

from __future__ import annotations

import hashlib
import importlib.util
import os
import threading
from functools import lru_cache
from pathlib import Path
from types import ModuleType

from PIL import Image, ImageOps, UnidentifiedImageError

from app.door3d.scene_catalog import SCENE_ASSETS
from config import Config


_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
_THUMBNAIL_SIZE = (112, 72)
_THUMBNAIL_VERSION = 3


def _renderer_root() -> Path:
    root = Path(Config.MODULE_3D_DIR).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Каталог RENDER_NEW не найден: {root}")
    return root


def _safe_renderer_asset(relative_path: str, expected_directory: str) -> Path:
    root = _renderer_root()
    relative = Path(str(relative_path or "").replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Некорректный путь к текстуре")

    expected_root = (root / expected_directory).resolve()
    target = (root / relative).resolve()
    try:
        target.relative_to(expected_root)
    except ValueError as exc:
        raise ValueError("Текстура находится вне разрешённого каталога") from exc

    if not target.is_file() or target.suffix.casefold() not in _IMAGE_SUFFIXES:
        raise FileNotFoundError(f"Текстура не найдена: {relative.as_posix()}")
    return target


@lru_cache(maxsize=4)
def _load_asset_resolver(module_path: str) -> ModuleType:
    resolver_path = Path(module_path) / "asset_resolver.py"
    if not resolver_path.is_file():
        raise FileNotFoundError(f"Резолвер RENDER_NEW не найден: {resolver_path}")
    spec = importlib.util.spec_from_file_location(
        "_webnst_render_new_asset_resolver",
        resolver_path,
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Не удалось загрузить резолвер: {resolver_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resolve_scene_texture(asset: str) -> Path:
    asset = str(asset or "")
    if asset not in SCENE_ASSETS:
        raise ValueError("Неизвестная текстура стены или пола")
    return _safe_renderer_asset(asset, "decor")


def resolve_finish_texture(name: str) -> Path:
    name = str(name or "").strip()
    if not name:
        raise ValueError("Не указано название отделки")
    root = _renderer_root()
    resolver = _load_asset_resolver(str(root))
    relative_path = resolver.resolve_texture_name(
        root,
        name,
        "Предпросмотр отделки",
    )
    return _safe_renderer_asset(relative_path, "textures")


def thumbnail_path(source: Path) -> Path:
    source = source.resolve()
    stat = source.stat()
    cache_key = hashlib.sha256(
        (
            f"{_THUMBNAIL_VERSION}|{source}|"
            f"{stat.st_mtime_ns}|{stat.st_size}"
        ).encode("utf-8")
    ).hexdigest()[:24]
    cache_dir = Path(Config.BASE_DIR) / "temp" / "texture-previews"
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / f"{cache_key}.webp"
    if target.is_file():
        return target

    temporary = target.with_name(
        f".{target.name}.{os.getpid()}.{threading.get_ident()}.tmp"
    )
    try:
        with Image.open(source) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
            image = ImageOps.fit(
                image,
                _THUMBNAIL_SIZE,
                method=Image.Resampling.LANCZOS,
            )
            image.save(
                temporary,
                format="WEBP",
                lossless=True,
                method=4,
            )
        temporary.replace(target)
    except (OSError, UnidentifiedImageError):
        temporary.unlink(missing_ok=True)
        raise
    return target
