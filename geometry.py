"""
Геометрические функции для построения двери
Взяты из оригинального final_door.py
"""
import os
import math
import numpy as np
import open3d as o3d
from typing import List, Tuple, Optional
from collections import defaultdict
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# Импортируем константы из config
from config import (
    PROFILE_Z_MM, CENTER_Z_MM,
    GROOVE_WIDTH_MM, GROOVE_RAISE_MM
)


# ═══════════════════════════════════════════════════════════════
#  ВСЕ ФУНКЦИИ ИЗ ОРИГИНАЛЬНОГО ФАЙЛА
# ═══════════════════════════════════════════════════════════════

def reconstruct_panel_rects(panel_lines_raw):
    """Восстанавливает прямоугольники из линий слоя PANEL"""

    def r2(v):
        return round(v, 1)

    h = [(x1, y1, x2, y2) for x1, y1, x2, y2 in panel_lines_raw if abs(y2 - y1) < 0.5]
    v = [(x1, y1, x2, y2) for x1, y1, x2, y2 in panel_lines_raw if abs(x2 - x1) < 0.5]
    h_by_xr = defaultdict(list)
    for x1, y1, x2, y2 in h:
        h_by_xr[(r2(min(x1, x2)), r2(max(x1, x2)))].append(r2(y1))
    v_by_yr = defaultdict(list)
    for x1, y1, x2, y2 in v:
        v_by_yr[(r2(min(y1, y2)), r2(max(y1, y2)))].append(r2(x1))
    rects = []
    for (xmin, xmax), ys in h_by_xr.items():
        for i, ymin in enumerate(sorted(set(ys))):
            for ymax in sorted(set(ys))[i + 1:]:
                vk = (ymin, ymax)
                if vk in v_by_yr:
                    xv = sorted(v_by_yr[vk])
                    if xmin in xv and xmax in xv:
                        rects.append((xmin, ymin, xmax, ymax))
    return rects


def group_rects_into_panels(rects):
    """Группирует прямоугольники в панели"""
    cy_groups = [];
    used = [False] * len(rects)
    for i, r in enumerate(rects):
        if used[i]: continue
        cy_i = (r[1] + r[3]) / 2
        group = [r];
        used[i] = True
        for j in range(i + 1, len(rects)):
            if not used[j] and abs((rects[j][1] + rects[j][3]) / 2 - cy_i) < 50:
                group.append(rects[j]);
                used[j] = True
        cy_groups.append(group)

    final_groups = []
    for cy_group in cy_groups:
        col_map = defaultdict(list)
        for r in cy_group:
            cx = (r[0] + r[2]) / 2
            matched = None
            for key_cx in col_map:
                if abs(key_cx - cx) < 100:
                    matched = key_cx;
                    break
            col_map[matched if matched is not None else cx].append(r)
        for col_rects in col_map.values():
            col_rects.sort(key=lambda r: (r[2] - r[0]) * (r[3] - r[1]), reverse=True)
            final_groups.append(col_rects)
    return final_groups


def make_raised_panel_meshes(groups, scale, door_thickness, min_x_mm, min_y_mm,
                             door_width, door_height):
    """Создает меши для рельефных панелей"""

    def to_m(x_mm, y_mm):
        return (x_mm - min_x_mm) * scale, (y_mm - min_y_mm) * scale

    def z_m(z_mm):
        return door_thickness + z_mm * 0.001

    def uv(x, y):
        return x / door_width, y / door_height

    def _mesh_with_uv(verts_np, tris_np):
        verts_np = np.asarray(verts_np, dtype=np.float64)
        tris_np = np.asarray(tris_np, dtype=np.int32)
        if len(tris_np):
            tri_vertices = verts_np[tris_np]
            twice_area = np.linalg.norm(
                np.cross(
                    tri_vertices[:, 1] - tri_vertices[:, 0],
                    tri_vertices[:, 2] - tri_vertices[:, 0],
                ),
                axis=1,
            )
            # Некоторые технологические DXF содержат рамки с общей
            # горизонтальной/вертикальной стороной. Нулевая грань ничего
            # не рисует, но способна испортить нормали соседнего профиля.
            tris_np = tris_np[twice_area > 1e-12]
        m = o3d.geometry.TriangleMesh()
        m.vertices = o3d.utility.Vector3dVector(verts_np)
        m.triangles = o3d.utility.Vector3iVector(tris_np)
        uvs = []
        for tri in tris_np:
            for vi in tri:
                vx, vy = verts_np[vi][0], verts_np[vi][1]
                uvs.append(uv(vx, vy))
        m.triangle_uvs = o3d.utility.Vector2dVector(np.array(uvs, dtype=np.float64))
        m.compute_vertex_normals()
        return m

    def _contains(parent, child, tolerance_mm=0.1):
        """Проверяет строгое вложение прямоугольника, не считая совпадение."""
        return (
            child[0] >= parent[0] - tolerance_mm
            and child[1] >= parent[1] - tolerance_mm
            and child[2] <= parent[2] + tolerance_mm
            and child[3] <= parent[3] + tolerance_mm
            and any(
                abs(parent[index] - child[index]) > tolerance_mm
                for index in range(4)
            )
        )

    def _flat_center_with_holes(rect, holes, z):
        """Строит плоский центр панели без coplanar-перекрытий с дочерними панелями."""
        x0, y0 = to_m(rect[0], rect[1])
        x1, y1 = to_m(rect[2], rect[3])
        holes_m = []
        for hole in holes:
            hx0, hy0 = to_m(hole[0], hole[1])
            hx1, hy1 = to_m(hole[2], hole[3])
            holes_m.append((
                max(x0, hx0), max(y0, hy0),
                min(x1, hx1), min(y1, hy1),
            ))

        xs = sorted({x0, x1, *(value for hole in holes_m for value in (hole[0], hole[2]))})
        ys = sorted({y0, y1, *(value for hole in holes_m for value in (hole[1], hole[3]))})
        verts = []
        tris = []
        vertex_index = 0

        def inside_hole(cx, cy):
            return any(
                hx0 <= cx <= hx1 and hy0 <= cy <= hy1
                for hx0, hy0, hx1, hy1 in holes_m
            )

        for xi in range(len(xs) - 1):
            for yi in range(len(ys) - 1):
                cell_x0, cell_x1 = xs[xi], xs[xi + 1]
                cell_y0, cell_y1 = ys[yi], ys[yi + 1]
                if inside_hole(
                    (cell_x0 + cell_x1) * 0.5,
                    (cell_y0 + cell_y1) * 0.5,
                ):
                    continue
                verts.extend([
                    [cell_x0, cell_y0, z],
                    [cell_x1, cell_y0, z],
                    [cell_x1, cell_y1, z],
                    [cell_x0, cell_y1, z],
                ])
                tris.extend([
                    [vertex_index, vertex_index + 1, vertex_index + 2],
                    [vertex_index, vertex_index + 2, vertex_index + 3],
                ])
                vertex_index += 4

        if not tris:
            return None
        return _mesh_with_uv(
            np.asarray(verts, dtype=np.float64),
            np.asarray(tris, dtype=np.int32),
        )

    def _hole_side_wall(rect, z_bottom, z_top):
        """Закрывает перепад высоты между центром родителя и внешним контуром дочерней панели."""
        if abs(z_top - z_bottom) <= 1e-12:
            return None

        x0, y0 = to_m(rect[0], rect[1])
        x1, y1 = to_m(rect[2], rect[3])
        verts = np.array([
            [x0, y0, z_bottom], [x1, y0, z_bottom],
            [x1, y1, z_bottom], [x0, y1, z_bottom],
            [x0, y0, z_top], [x1, y0, z_top],
            [x1, y1, z_top], [x0, y1, z_top],
        ], dtype=np.float64)
        tris = np.array([
            [0, 1, 5], [0, 5, 4],
            [1, 2, 6], [1, 6, 5],
            [2, 3, 7], [2, 7, 6],
            [3, 0, 4], [3, 4, 7],
        ], dtype=np.int32)
        return _mesh_with_uv(verts, tris)

    all_meshes = []
    for group in groups:
        n = len(group)
        z_levels = [z_m(PROFILE_Z_MM[k] if k < len(PROFILE_Z_MM) else -18.0) for k in range(n)]
        z_center = z_m(CENTER_Z_MM)

        for k in range(n - 1):
            outer = group[k];
            inner = group[k + 1]
            z_out = z_levels[k];
            z_in = z_levels[k + 1]
            ox0, oy0 = to_m(outer[0], outer[1])
            ox1, oy1 = to_m(outer[2], outer[3])
            ix0, iy0 = to_m(inner[0], inner[1])
            ix1, iy1 = to_m(inner[2], inner[3])
            gaps = (ix0 - ox0, ox1 - ix1, iy0 - oy0, oy1 - iy1)
            # На некоторых DXF соседние рамки разделены всего 3,5 мм.
            # Фиксированный bevel 5 мм пересекал внешний контур и создавал
            # инвертированные треугольники.
            b = max(0.0, min(0.005, 0.5 * min(gaps)))
            verts = np.array([
                [ox0, oy0, z_out], [ox1, oy0, z_out], [ox1, oy1, z_out], [ox0, oy1, z_out],
                [ix0 - b, iy0 - b, z_out], [ix1 + b, iy0 - b, z_out], [ix1 + b, iy1 + b, z_out],
                [ix0 - b, iy1 + b, z_out],
                [ix0, iy0, z_in], [ix1, iy0, z_in], [ix1, iy1, z_in], [ix0, iy1, z_in],
            ], dtype=np.float64)
            tris = np.array([
                [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7],
                [4, 5, 9], [4, 9, 8], [5, 6, 10], [5, 10, 9], [6, 7, 11], [6, 11, 10], [7, 4, 8], [7, 8, 11],
            ], dtype=np.int32)
            all_meshes.append(_mesh_with_uv(verts, tris))

        inn = group[-1]
        contained_groups = [
            other_group
            for other_group in groups
            if other_group is not group and _contains(inn, other_group[0])
        ]
        child_groups = [
            child_group
            for child_group in contained_groups
            if not any(
                ancestor_group is not child_group
                and _contains(ancestor_group[0], child_group[0])
                for ancestor_group in contained_groups
            )
        ]
        # В части технологических DXF последовательные рамки слегка сдвинуты
        # и не вложены друг в друга (например, D13_in). Вырезаем объединение
        # всех их контуров: иначе выступивший внутренний прямоугольник остаётся
        # coplanar с центром родителя и снова вызывает z-fighting.
        child_rects = [
            child_rect
            for child_group in child_groups
            for child_rect in child_group
        ]
        center_mesh = _flat_center_with_holes(inn, child_rects, z_center)
        if center_mesh is not None:
            all_meshes.append(center_mesh)

        child_outer_z = z_m(PROFILE_Z_MM[0] if PROFILE_Z_MM else 0.0)
        for child_group in child_groups:
            # У одиночной дочерней панели такая стенка уже строится её собственным
            # переходом к центральной плоскости; повторная грань дала бы z-fighting.
            if len(child_group) == 1:
                continue
            side_wall = _hole_side_wall(child_group[0], z_center, child_outer_z)
            if side_wall is not None:
                all_meshes.append(side_wall)

        if abs(z_center - z_levels[-1]) > 1e-5:
            ix0, iy0 = to_m(inn[0], inn[1])
            ix1, iy1 = to_m(inn[2], inn[3])
            zt = z_levels[-1]
            wv = np.array([
                [ix0, iy0, zt], [ix1, iy0, zt], [ix1, iy1, zt], [ix0, iy1, zt],
                [ix0, iy0, z_center], [ix1, iy0, z_center], [ix1, iy1, z_center], [ix0, iy1, z_center],
            ], dtype=np.float64)
            wt = np.array([
                [0, 4, 5], [0, 5, 1], [1, 5, 6], [1, 6, 2], [2, 6, 7], [2, 7, 3], [3, 7, 4], [3, 4, 0],
            ], dtype=np.int32)
            all_meshes.append(_mesh_with_uv(wv, wt))

    return all_meshes


def make_groove_meshes(panel_lines_raw, scale, door_thickness, min_x_mm, min_y_mm,
                       door_width, door_height,
                       groove_width_mm=GROOVE_WIDTH_MM, raise_mm=GROOVE_RAISE_MM):
    """Создает меши для groove-валиков"""

    def to_m(x_mm, y_mm):
        return (x_mm - min_x_mm) * scale, (y_mm - min_y_mm) * scale

    half_w = (groove_width_mm * 0.5) * scale
    z0 = door_thickness
    z1 = door_thickness + raise_mm * 0.001

    def uv(xm, ym):
        return [xm / door_width, ym / door_height]

    all_meshes = []
    for (x1, y1, x2, y2) in panel_lines_raw:
        ax, ay = to_m(x1, y1)
        bx, by = to_m(x2, y2)
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        if L < 1e-6:
            continue
        ux, uy = dx / L, dy / L
        px, py = -uy, ux

        c0 = (ax + px * half_w, ay + py * half_w)
        c1 = (ax - px * half_w, ay - py * half_w)
        c2 = (bx - px * half_w, by - py * half_w)
        c3 = (bx + px * half_w, by + py * half_w)

        verts = np.array([
            [c0[0], c0[1], z0], [c1[0], c1[1], z0],
            [c2[0], c2[1], z0], [c3[0], c3[1], z0],
            [c0[0], c0[1], z1], [c1[0], c1[1], z1],
            [c2[0], c2[1], z1], [c3[0], c3[1], z1],
        ], dtype=np.float64)

        tris = np.array([
            [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
            [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6],
            [3, 0, 4], [3, 4, 7],
        ], dtype=np.int32)

        m = o3d.geometry.TriangleMesh()
        m.vertices = o3d.utility.Vector3dVector(verts)
        m.triangles = o3d.utility.Vector3iVector(tris)
        uvs = []
        for tri in tris:
            for vi in tri:
                uvs.append(uv(verts[vi][0], verts[vi][1]))
        m.triangle_uvs = o3d.utility.Vector2dVector(np.array(uvs, dtype=np.float64))
        m.compute_vertex_normals()
        all_meshes.append(m)

    return all_meshes


def make_door_front_with_holes(door_width, door_height, door_thickness,
                               groups, scale, min_x_mm, min_y_mm, texture_path):
    """Создает переднюю грань с отверстиями под панели"""
    t = door_thickness;
    W = door_width;
    H = door_height

    def to_m(x_mm, y_mm):
        return (x_mm - min_x_mm) * scale, (y_mm - min_y_mm) * scale

    outer_m = []
    for group in groups:
        r = group[0]
        x0, y0 = to_m(r[0], r[1]);
        x1, y1 = to_m(r[2], r[3])
        outer_m.append((x0, y0, x1, y1))

    def in_panel(cx, cy):
        for px0, py0, px1, py1 in outer_m:
            if px0 <= cx <= px1 and py0 <= cy <= py1: return True
        return False

    all_xs = sorted(set([0.0, W] + [v for r in outer_m for v in [r[0], r[2]]]))
    all_ys = sorted(set([0.0, H] + [v for r in outer_m for v in [r[1], r[3]]]))
    verts_list = [];
    tris_list = [];
    uv_list = [];
    vi = 0
    for xi in range(len(all_xs) - 1):
        for yi in range(len(all_ys) - 1):
            x0c, x1c = all_xs[xi], all_xs[xi + 1]
            y0c, y1c = all_ys[yi], all_ys[yi + 1]
            if in_panel((x0c + x1c) / 2, (y0c + y1c) / 2): continue
            verts_list += [[x0c, y0c, t], [x1c, y0c, t], [x1c, y1c, t], [x0c, y1c, t]]
            tris_list += [[vi, vi + 1, vi + 2], [vi, vi + 2, vi + 3]]
            uv_list += [
                [x0c / W, y0c / H], [x1c / W, y0c / H], [x1c / W, y1c / H],
                [x0c / W, y0c / H], [x1c / W, y1c / H], [x0c / W, y1c / H],
            ]
            vi += 4
    if not verts_list: return None
    mesh = o3d.geometry.TriangleMesh()
    mesh.vertices = o3d.utility.Vector3dVector(np.array(verts_list, dtype=np.float64))
    mesh.triangles = o3d.utility.Vector3iVector(np.array(tris_list, dtype=np.int32))
    mesh.triangle_uvs = o3d.utility.Vector2dVector(np.array(uv_list, dtype=np.float64))
    mesh.compute_vertex_normals()
    return mesh


def make_door_front_plain(door_width, door_height, door_thickness, texture_path):
    """Создает сплошную переднюю грань"""
    W = door_width;
    H = door_height;
    t = door_thickness
    verts = np.array([[0, 0, t], [W, 0, t], [W, H, t], [0, H, t]], dtype=np.float64)
    tris = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
    uv_list = [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]
    mesh = o3d.geometry.TriangleMesh()
    mesh.vertices = o3d.utility.Vector3dVector(verts)
    mesh.triangles = o3d.utility.Vector3iVector(tris)
    mesh.triangle_uvs = o3d.utility.Vector2dVector(np.array(uv_list, dtype=np.float64))
    mesh.compute_vertex_normals()
    return mesh


def make_floor(door_width, door_height, door_thickness,
               floor_width_m=6.0, floor_depth_m=4.0,
               floor_texture_path=None, tile_u=4.0, tile_v=4.0):
    """Создает пол"""
    cx = door_width / 2
    x0 = cx - floor_width_m / 2;
    x1 = cx + floor_width_m / 2
    z0 = 0.0;
    z1 = floor_depth_m
    y = -0.001
    verts = np.array([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], dtype=np.float64)
    tris = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
    uv_list = [[0.0, 0.0], [tile_u, 0.0], [tile_u, tile_v], [0.0, 0.0], [tile_u, tile_v], [0.0, tile_v]]
    m = o3d.geometry.TriangleMesh()
    m.vertices = o3d.utility.Vector3dVector(verts)
    m.triangles = o3d.utility.Vector3iVector(tris)
    m.triangle_uvs = o3d.utility.Vector2dVector(np.array(uv_list, dtype=np.float64))
    m.paint_uniform_color([0.75, 0.65, 0.55])
    m.compute_vertex_normals()
    return m


def make_wall(door_width, door_height, door_thickness,
              wall_width_m=6.0, wall_height_m=3.0,
              wall_texture_path=None, tile_u=3.0, tile_v=2.0, z=0.023):
    """Создает стену"""
    cx = door_width / 2
    x0 = cx - wall_width_m / 2
    x1 = cx + wall_width_m / 2
    H = wall_height_m
    dx0, dx1 = 0.0, door_width
    dy0, dy1 = 0.0, door_height

    def uv(x, y):
        return [(x - x0) * tile_u / wall_width_m, y * tile_v / H]

    verts = np.array([
        [x0, 0, z], [x1, 0, z], [x1, H, z], [x0, H, z],
        [dx0, dy0, z], [dx1, dy0, z], [dx1, dy1, z], [dx0, dy1, z],
        [x0, dy1, z], [x1, dy1, z], [dx0, H, z], [dx1, H, z],
    ], dtype=np.float64)

    uvs = np.array([uv(x, y) for x, y, _ in verts])
    tris = np.array([
        [0, 1, 5], [0, 5, 4], [0, 4, 7], [0, 7, 8],
        [5, 1, 9], [5, 9, 6], [8, 7, 10], [8, 10, 3],
        [6, 9, 2], [6, 2, 11], [7, 6, 11], [7, 11, 10],
    ], dtype=np.int32)

    uv_list = []
    for tri in tris:
        for vi in tri:
            uv_list.append(uvs[vi])

    m = o3d.geometry.TriangleMesh()
    m.vertices = o3d.utility.Vector3dVector(verts)
    m.triangles = o3d.utility.Vector3iVector(tris)
    m.triangle_uvs = o3d.utility.Vector2dVector(np.array(uv_list, dtype=np.float64))
    m.paint_uniform_color([0.88, 0.84, 0.78])
    m.compute_vertex_normals()
    return m


def make_casing_bar(x0, y0, z0, length, along_x, cw, cd, ct, color):
    """Создает планку наличника"""
    EPS = 0.0005
    if along_x:
        verts = np.array([
            [x0, y0, z0 - ct + EPS], [x0 + length, y0, z0 - ct + EPS],
            [x0 + length, y0 + cw, z0 - ct + EPS], [x0, y0 + cw, z0 - ct + EPS],
            [x0, y0, z0 + cd], [x0 + length, y0, z0 + cd],
            [x0 + length, y0 + cw, z0 + cd], [x0, y0 + cw, z0 + cd],
        ], dtype=np.float64)
    else:
        verts = np.array([
            [x0, y0, z0 - ct + EPS], [x0 + cw, y0, z0 - ct + EPS],
            [x0 + cw, y0 + length, z0 - ct + EPS], [x0, y0 + length, z0 - ct + EPS],
            [x0, y0, z0 + cd], [x0 + cw, y0, z0 + cd],
            [x0 + cw, y0 + length, z0 + cd], [x0, y0 + length, z0 + cd],
        ], dtype=np.float64)
    tris = np.array([
        [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
        [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
        [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7],
    ], dtype=np.int32)
    m = o3d.geometry.TriangleMesh()
    m.vertices = o3d.utility.Vector3dVector(verts)
    m.triangles = o3d.utility.Vector3iVector(tris)
    m.paint_uniform_color(list(color))
    m.compute_vertex_normals()
    return m


def make_flat_quad(p0, p1, p2, p3, color):
    """Создает двусторонний плоский прямоугольник"""
    verts = np.array([p0, p1, p2, p3, p0, p1, p2, p3], dtype=np.float64)
    tris = np.array([
        [0, 1, 2], [0, 2, 3],
        [4, 6, 5], [4, 7, 6],
    ], dtype=np.int32)
    m = o3d.geometry.TriangleMesh()
    m.vertices = o3d.utility.Vector3dVector(verts)
    m.triangles = o3d.utility.Vector3iVector(tris)
    m.paint_uniform_color(list(color))
    m.compute_vertex_normals()
    return m


def make_metal_frame(frame_stl_path, door_width, door_height, door_thickness,
                     frame_scale: float, texture_path: Optional[str],
                     frame_rotation_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
                     extra_y_180=False, z_offset=0.0):
    """Загружает и позиционирует STL коробку"""
    if not frame_stl_path or not os.path.exists(frame_stl_path):
        print(f"⚠ STL коробки не найден: {frame_stl_path}")
        return None

    m = o3d.io.read_triangle_mesh(frame_stl_path)
    if m.is_empty():
        print(f"⚠ STL коробки пустой")
        return None

    bb = m.get_axis_aligned_bounding_box()
    center = (np.array(bb.min_bound) + np.array(bb.max_bound)) / 2.0
    m.translate(-center)

    R = o3d.geometry.get_rotation_matrix_from_xyz(np.radians([-90.0, 180.0, 90.0]))
    m.rotate(R, center=[0, 0, 0])

    rx, ry, rz = frame_rotation_deg
    if abs(rx) > 0.01 or abs(ry) > 0.01 or abs(rz) > 0.01:
        R2 = o3d.geometry.get_rotation_matrix_from_xyz(np.radians([rx, ry, rz]))
        m.rotate(R2, center=[0, 0, 0])

    m.scale(frame_scale, center=[0, 0, 0])

    bb2 = m.get_axis_aligned_bounding_box()
    mn2 = np.array(bb2.min_bound);
    mx2 = np.array(bb2.max_bound)
    tx = door_width / 2.0 - (mn2[0] + mx2[0]) / 2.0
    ty = -mn2[1] - 0.04
    tz = -mx2[2] + 0.045
    m.translate([tx, ty, tz])

    if extra_y_180:
        c = m.get_axis_aligned_bounding_box().get_center()
        Rflip = o3d.geometry.get_rotation_matrix_from_xyz(np.radians([0.0, 180.0, 0.0]))
        m.rotate(Rflip, center=c)

    if abs(z_offset) > 1e-9:
        m.translate([0.0, 0.0, z_offset])

    m.paint_uniform_color([0.8, 0.8, 0.8])  # Базовый цвет, будет перекрыт текстурой
    m.compute_vertex_normals()
    return m


# ═══════════════════════════════════════════════════════════════
#  ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ═══════════════════════════════════════════════════════════════

def load_stl(path):
    """
    Загружает STL файл.
    Для Windows с кириллицей создает копию во временной папке.
    """
    import tempfile
    import shutil
    import time

    if not path or not os.path.exists(path):
        print(f"⚠ STL не найден: {path}")
        return None

    # Нормализуем путь
    path = os.path.normpath(path)

    # Пробуем загрузить напрямую
    try:
        m = o3d.io.read_triangle_mesh(path)
        if not m.is_empty():
            return m
    except:
        pass

    # Создаем временную копию с латинским именем
    tmp_name = None
    try:
        # Создаем временный файл
        with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as tmp:
            tmp_name = tmp.name

        # Копируем содержимое
        shutil.copy2(path, tmp_name)

        # Загружаем из временного файла
        m = o3d.io.read_triangle_mesh(tmp_name)

        if m.is_empty():
            print(f"⚠ STL пустой: {path}")
            return None

        # Удаляем временный файл с задержкой
        def delayed_delete():
            import time
            time.sleep(0.5)
            try:
                os.unlink(tmp_name)
            except:
                pass

        import threading
        threading.Thread(target=delayed_delete, daemon=True).start()

        return m

    except Exception as e:
        print(f"⚠ Ошибка загрузки STL: {e}")
        if tmp_name and os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except:
                pass
        return None


def rot(mesh, rx, ry, rz):
    """Поворачивает меш"""
    R = o3d.geometry.get_rotation_matrix_from_xyz(np.radians([rx, ry, rz]))
    mesh.rotate(R, center=[0, 0, 0])
    return mesh


def bbox(mesh):
    """Возвращает bounding box меша"""
    b = mesh.get_axis_aligned_bounding_box()
    return b.min_bound, b.max_bound
