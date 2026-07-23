"""Export selected furniture meshes from committed .blend files to OBJ/MTL.

Run with Blender, not CPython:
    blender --background --python scripts/export_furniture_assets.py -- furniture
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy


_OUTPUT_ALIASES = {
    "Handle_Pava LDР42-1CP-8 TECH)_cr.blend": "Handle_Pava_LD42-1CP-8_TECH_cr.obj",
    "brn_Fuaro DEF 4286 RL BL-24 (к_96c7699_cr.blend": "brn_Fuaro_DEF_4286_RL_BL24_cr.obj",
    "Nakl_shtok_Apecs DP-15-K-CR(29554)+ Ве_677072_cr.blend": "Nakl_shtok_Apecs_DP15_CR_677072_cr.obj",
    "Nakl_shtok_Apecs DP-15-K-CR(29554)+ Ве_721dab_bl.blend": "Nakl_shtok_Apecs_DP15_CR_721dab_bl.obj",
    "Nakl_shtok_Apecs DP-15-K-CR(29554)+ Ве_721dab_cr.blend": "Nakl_shtok_Apecs_DP15_CR_721dab_cr.obj",
}


def _arguments() -> tuple[Path, bool]:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    furniture_dir = Path(argv[0] if argv else "furniture").resolve()
    return furniture_dir, "--force" in argv


def _has_faces(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        return False
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        return any(line.startswith("f ") for line in stream)


def main() -> int:
    furniture_dir, force = _arguments()
    if not furniture_dir.is_dir():
        print(f"ERROR: furniture directory does not exist: {furniture_dir}")
        return 2

    failures: list[str] = []
    exported = 0
    for blend_path in sorted(furniture_dir.glob("*.blend")):
        obj_path = blend_path.with_name(
            _OUTPUT_ALIASES.get(blend_path.name, blend_path.with_suffix(".obj").name)
        )
        if not force and _has_faces(obj_path):
            print(f"SKIP: {obj_path.name}")
            continue

        bpy.ops.wm.open_mainfile(filepath=str(blend_path))
        selected_meshes = [
            obj for obj in bpy.context.selected_objects if obj.type == "MESH"
        ]
        if not selected_meshes:
            selected_meshes = [
                obj
                for obj in bpy.context.scene.objects
                if obj.type == "MESH"
                and any(collection.name == "0" for collection in obj.users_collection)
            ]
            for obj in selected_meshes:
                obj.select_set(True)
        for obj in bpy.context.selected_objects:
            if obj.type != "MESH":
                obj.select_set(False)

        if not selected_meshes:
            failures.append(f"{blend_path.name}: no selected mesh")
            print(f"ERROR: {failures[-1]}")
            continue

        materials = []
        for index, obj in enumerate(selected_meshes):
            obj.name = f"asset_{index:03d}"
            for slot in obj.material_slots:
                if slot.material and slot.material not in materials:
                    materials.append(slot.material)
        for index, material in enumerate(materials):
            material.name = f"material_{index:03d}"

        result = bpy.ops.wm.obj_export(
            filepath=str(obj_path),
            check_existing=False,
            export_selected_objects=True,
            export_materials=True,
            export_triangulated_mesh=True,
            apply_modifiers=True,
        )
        if "FINISHED" not in result or not _has_faces(obj_path):
            failures.append(f"{blend_path.name}: OBJ export failed")
            print(f"ERROR: {failures[-1]}")
            continue

        exported += 1
        print(
            f"EXPORTED: {blend_path.name} -> {obj_path.name} "
            f"({len(selected_meshes)} selected mesh object(s))"
        )

    print(f"Exported {exported} asset(s); failures: {len(failures)}")
    if failures:
        print("\n".join(failures))
        return 1
    return 0


raise SystemExit(main())
