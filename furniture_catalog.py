"""Server-side mapping from Torex furniture codes to RENDER_NEW assets."""

from __future__ import annotations

from pathlib import Path
from typing import Any


# This catalogue is derived from RENDER_NEW/StartRender.py.  File names were
# corrected where the committed catalogue did not match the committed .blend
# source name.
_FURNITURE_SETS = {
    "ХКР_МОН_ALFA": (
        "Handle_INSPECTOR 93_cr.obj",
        "Nakl_cyl_ Intecron_MOH-L F_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_so_sht_Intecron_cr.obj",
    ),
    "ХКР_МОН 3D_ALFA": (
        "Handle_Apecs H-1582_cr.obj",
        "Nakl_suv_so_sht_Intecron_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_so_sht_Intecron_cr.obj",
    ),
    "ЧКВ_AP15_AP15": (
        "Handle_Apecs H-1582_bl.obj",
        "Nakl_shtok_Apecs DP-15_bl.obj",
        "Pov_75mm_Apecs TT-1516.mini_bl.obj",
        "Nakl_cyl_Avers DP-15.mini_bl.obj",
    ),
    "ХКР_МОН_BOSTON": (
        "Handle_BOSTON AR SN_CP-3_cr.obj",
        "Nakl_cyl_ Intecron_MOH-L F_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_so_sht_Intecron_cr.obj",
    ),
    "ХКР_БН МОН_ALFA": (
        "Handle_INSPECTOR 93_cr.obj",
        "brn_pustotelaya_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_so_sht_Intecron_cr.obj",
    ),
    "ХКР_БН МОН_BOSTON": (
        "Handle_BOSTON AR SN_CP-3_cr.obj",
        "brn_pustotelaya_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_so_sht_Intecron_cr.obj",
    ),
    "ЧКВ_БН AP15_AP15": (
        "Handle_Apecs H-1582_bl.obj",
        "brn_Avers Pro 50_11-DP-15_bl.obj",
        "Pov_75mm_Apecs TT-1516.mini_bl.obj",
        "Nakl_cyl_Avers DP-15.mini_bl.obj",
    ),
    "ХКВ_БН TORXL_TORXL": (
        "Handle_Apecs H-1582_cr.obj",
        "brn_Avers Pro 50_11-DP-15_cr.obj",
        "Pov_75mm_Apecs TT-1516-8_75-CRS_cr.obj",
        "Nakl_suv_s_avt_sht_Apecs_cr.obj",
    ),
    "ХКВ_TORXL_TORXL": (
        "Handle_Apecs H-1582_cr.obj",
        "Nakl_shtok_Fuaro ESC 486_cr.obj",
        "Pov_75mm_Apecs TT-1516-8_75-CRS_cr.obj",
        "Nakl_suv_s_avt_sht_Apecs_cr.obj",
    ),
    "ХКР_МОН 3D_LARGO": (
        "Handle_LARGO RM SN_CP_cr.obj",
        "Nakl_suv_Intecron_MOH-3D_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_Krit_Kl_C13_22_cr.obj",
    ),
    "ХКР_БН КлС _LARGO": (
        "Handle_LARGO RM SN_CP_cr.obj",
        "brn_26_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_Krit_Kl_C13_cr.obj",
    ),
    "ХКР_МОН 3D_PAVA": (
        "Handle_Pava_LD42-1CP-8_TECH_cr.obj",
        "Nakl_suv_Intecron_MOH-3D_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_Krit_Kl_C13_cr.obj",
    ),
    "ХКР_БН КлС_PAVA": (
        "Handle_Pava_LD42-1CP-8_TECH_cr.obj",
        "brn_26_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_Krit_Kl_C13_cr.obj",
    ),
    "ХКР_МОН_PAVA": (
        "Handle_Pava_LD42-1CP-8_TECH_cr.obj",
        "Nakl_suv_Intecron_MOH-3D_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_Krit_Kl_C13_cr.obj",
    ),
    "ЧКВ_USS_SKY": (
        "Handle_Armadillo SKY USS BL-26_bl.obj",
        "Nakl_suv_Armadillo PS Protector_USS BL_bl.obj",
        "Pov_75mm_Armadilo BKW8_USS BL-26_bl.obj",
        "Nakl_suv_Armadillo PS Protector_USS BL_bl.obj",
    ),
    "ЧКВ_БН USS_SKY": (
        "Handle_Armadillo SKY USS BL-26_bl.obj",
        "brn_Armadillo Protector_USS BL (42983)_bl.obj",
        "Pov_75mm_Armadilo BKW8_USS BL-26_bl.obj",
        "Nakl_suv_Armadillo PS Protector_USS BL_bl.obj",
    ),
    "ХКВ_БН USS_SKY": (
        "Handle_Armadillo SKY USS BL-26_cr.obj",
        "brn_Armadillo Protector_USS BL _cr.obj",
        "Pov_75mm_Armadilo BKW8_USS BL-26_cr.obj",
        "Nakl_suv_Armadillo PS Protector_USS BL_cr.obj",
    ),
    "ХКР_БН КлС_KEA": (
        "Handle_KEA (20341)_cr.obj",
        "brn_26_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_Krit_Kl_C13_cr.obj",
    ),
    "ХКР_БН КлС_HOPPE": (
        "Handle_Hoppe vitoria (65892)_cr.obj",
        "brn_26_cr.obj",
        "Pov_50mm_plast_cr.obj",
        "Nakl_suv_Krit_Kl_C13_22_cr.obj",
    ),
}

_FIELDS = ("handle_path", "plate_path", "latch_path", "plate_path2")


def _normalise(value: Any) -> str:
    return "".join(str(value or "").strip().casefold().split())


_NORMALISED_SETS = {_normalise(key): files for key, files in _FURNITURE_SETS.items()}


def resolve_furniture_set(value: Any, base_dir: str | Path) -> dict[str, str] | None:
    """Return absolute paths for a known Torex furniture-set abbreviation."""
    files = _NORMALISED_SETS.get(_normalise(value))
    if not files:
        return None
    furniture_dir = Path(base_dir).resolve() / "furniture"
    return {
        field: str((furniture_dir / filename).resolve())
        for field, filename in zip(_FIELDS, files)
    }
