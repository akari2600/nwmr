"""Orient the mall to true Houston cardinal directions and block out the 9500 Hempstead Rd plot.

Can be imported during assembly (`scripts/mall/assemble.py`) or run standalone:
  blender --background --factory-startup --disable-autoexec "model/Northwest Mall.blend" \
    --python-exit-code 1 --python scripts/mall/site.py -- --save
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
SITE_JSON = ROOT / "plans" / "survey" / "site.json"

SITE_COL_NAME = "L    SITE    /    9500 Hempstead Rd (True North)"
FRAME_NAME = "00   Mall plan frame   /   True North"


def _srgb_hex(hex_str: str) -> tuple[float, float, float, float]:
    vals = []
    for i in (0, 2, 4):
        c = int(hex_str[i : i + 2], 16) / 255.0
        vals.append(((c + 0.055) / 1.055) ** 2.4)
    return (vals[0], vals[1], vals[2], 1.0)


def _get_or_make_mat(
    name: str,
    hex_a: str,
    rough: float = 0.88,
    metal: float = 0.0,
    pattern: tuple[str, float] | None = None,
):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.diffuse_color = _srgb_hex(hex_a)
    m.use_nodes = True
    nt = m.node_tree
    nd = nt.nodes
    nd.clear()
    out = nd.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    bs = nd.new("ShaderNodeBsdfPrincipled")
    bs.location = (0, 0)
    bs.inputs["Base Color"].default_value = _srgb_hex(hex_a)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    if pattern:
        hex_b, scale = pattern
        tc = nd.new("ShaderNodeTexCoord")
        tc.location = (-820, 0)
        noise = nd.new("ShaderNodeTexNoise")
        noise.location = (-580, 0)
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 5.0
        ramp = nd.new("ShaderNodeValToRGB")
        ramp.location = (-320, 0)
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = _srgb_hex(hex_a)
        ramp.color_ramp.elements[1].position = 0.75
        ramp.color_ramp.elements[1].color = _srgb_hex(hex_b)
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    return m


def _poly_signed_area(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def _add_prism_bmesh(bm: bmesh.types.BMesh, pts_xy: list[tuple[float, float]], z0: float, z1: float, mat_idx: int) -> None:
    if len(pts_xy) < 3:
        return
    pts = list(pts_xy)
    if _poly_signed_area(pts) < 0:
        pts.reverse()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    try:
        f_top = bm.faces.new(top)
        f_top.material_index = mat_idx
    except ValueError:
        pass
    try:
        f_bot = bm.faces.new(list(reversed(bot)))
        f_bot.material_index = mat_idx
    except ValueError:
        pass
    for i in range(n):
        j = (i + 1) % n
        try:
            f_side = bm.faces.new((bot[i], bot[j], top[j], top[i]))
            f_side.material_index = mat_idx
        except ValueError:
            pass


def _add_ribbon_bmesh(
    bm: bmesh.types.BMesh,
    pts_xy: list[tuple[float, float]],
    width: float,
    z0: float,
    z1: float,
    mat_idx: int,
) -> None:
    """Extrude a clean mitered ribbon along a 2D polyline."""
    if len(pts_xy) < 2:
        return
    hw = width * 0.5
    left_pts: list[tuple[float, float]] = []
    right_pts: list[tuple[float, float]] = []

    vecs = []
    for i in range(len(pts_xy) - 1):
        dx = pts_xy[i + 1][0] - pts_xy[i][0]
        dy = pts_xy[i + 1][1] - pts_xy[i][1]
        length = math.hypot(dx, dy)
        if length < 1e-4:
            continue
        vecs.append((pts_xy[i], pts_xy[i + 1], dx / length, dy / length))
    if not vecs:
        return

    clean_pts = [vecs[0][0]] + [v[1] for v in vecs]
    dirs = [(v[2], v[3]) for v in vecs]

    for i, (px, py) in enumerate(clean_pts):
        if i == 0:
            ux, uy = dirs[0]
            nx, ny = -uy, ux
            scale = hw
        elif i == len(clean_pts) - 1:
            ux, uy = dirs[-1]
            nx, ny = -uy, ux
            scale = hw
        else:
            u1x, u1y = dirs[i - 1]
            u2x, u2y = dirs[i]
            n1x, n1y = -u1y, u1x
            n2x, n2y = -u2y, u2x
            bx, by = n1x + n2x, n1y + n2y
            blen = math.hypot(bx, by)
            if blen < 1e-4:
                nx, ny = n1x, n1y
                scale = hw
            else:
                nx, ny = bx / blen, by / blen
                denom = max(0.35, nx * n1x + ny * n1y)
                scale = min(hw * 2.2, hw / denom)
        left_pts.append((px + nx * scale, py + ny * scale))
        right_pts.append((px - nx * scale, py - ny * scale))

    for i in range(len(clean_pts) - 1):
        quad = [right_pts[i], right_pts[i + 1], left_pts[i + 1], left_pts[i]]
        _add_prism_bmesh(bm, quad, z0, z1, mat_idx)


def _add_curb_ring(
    bm: bmesh.types.BMesh,
    pts_xy: list[tuple[float, float]],
    curb_width: float,
    z0: float,
    z1: float,
    mat_idx: int,
) -> None:
    if len(pts_xy) < 3:
        return
    closed = list(pts_xy) + [pts_xy[0]]
    _add_ribbon_bmesh(bm, closed, curb_width, z0, z1, mat_idx)


def _add_box_bmesh(
    bm: bmesh.types.BMesh,
    cx: float,
    cy: float,
    w: float,
    d: float,
    angle_rad: float,
    z0: float,
    z1: float,
    mat_idx: int,
) -> None:
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    hw, hd = w * 0.5, d * 0.5
    corners = []
    for lx, ly in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)):
        corners.append((cx + lx * c - ly * s, cy + lx * s + ly * c))
    _add_prism_bmesh(bm, corners, z0, z1, mat_idx)


def _emit_mesh(col, name: str, bm: bmesh.types.BMesh, mats: list):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    me.update()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


def _plan_to_world(x: float, y: float, bearing_deg: float) -> tuple[float, float]:
    rad = math.radians(-bearing_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (x * c - y * s, x * s + y * c)


def apply_site_orientation_and_plot(site_json_path: Path = SITE_JSON) -> None:
    data = json.loads(site_json_path.read_text(encoding="utf-8"))
    bearing_deg = float(data["bearing_deg_cw_from_north"])
    origin_lat, origin_lon = data["origin_lat_lon"]
    rot_z = math.radians(-bearing_deg)

    # Remove any previous site blockout objects (keeping the mall plan frame if already present)
    existing_col = bpy.data.collections.get(SITE_COL_NAME)
    frame_obj = bpy.data.objects.get(FRAME_NAME)

    if existing_col is not None:
        for obj in list(existing_col.objects):
            if obj is frame_obj:
                continue
            bpy.data.objects.remove(obj, do_unlink=True)
    else:
        existing_col = bpy.data.collections.new(SITE_COL_NAME)

    site_col = existing_col

    # Link site collection into every scene in the .blend file
    for sc in bpy.data.scenes:
        if site_col.name not in sc.collection.children:
            sc.collection.children.link(site_col)
        sc["MallBearingDeg"] = bearing_deg
        sc["SiteOriginLatLon"] = f"{origin_lat:.6f}, {origin_lon:.6f}"
        sc["Coordinates"] = (
            f"1 Blender unit = 1 foot. True-North world frame (+X East, +Y North); "
            f"mall plan rotated {bearing_deg:.2f} deg CW from North (parallel to Hempstead Rd)."
        )

    # Create or update the mall plan frame root empty
    if frame_obj is None:
        frame_obj = bpy.data.objects.new(FRAME_NAME, None)
        frame_obj.empty_display_type = "ARROWS"
        frame_obj.empty_display_size = 60.0
        site_col.objects.link(frame_obj)
    elif frame_obj.name not in site_col.objects:
        site_col.objects.link(frame_obj)

    frame_obj.location = (0.0, 0.0, 0.0)
    frame_obj.rotation_euler = (0.0, 0.0, rot_z)
    frame_obj.scale = (1.0, 1.0, 1.0)

    # Parent all unparented mall objects (excluding site collection objects) to frame_obj
    # with identity matrix_parent_inverse so local coordinates, door pivot angles, and
    # Scene 00 archived camera keyframes remain untouched.
    site_objs = set(site_col.all_objects)
    parented_count = 0
    for obj in bpy.data.objects:
        if obj in site_objs or obj is frame_obj:
            continue
        if obj.parent is None:
            obj.parent = frame_obj
            obj.matrix_parent_inverse = Matrix.Identity(4)
            parented_count += 1

    # Materials (procedural only — zero external image dependencies)
    mat_asphalt = _get_or_make_mat("Site   /   Parking lot asphalt", "595c60", rough=0.90, pattern=("474a4e", 0.04))
    mat_road = _get_or_make_mat("Site   /   Roadway asphalt", "3f4246", rough=0.88, pattern=("34373b", 0.05))
    mat_curb = _get_or_make_mat("Site   /   Concrete curb & islands", "b8b2a6", rough=0.82, pattern=("a39c90", 0.12))
    mat_verge = _get_or_make_mat("Site   /   Houston grass verge", "5f6f4c", rough=0.94, pattern=("4d5b3e", 0.06))
    mat_highway = _get_or_make_mat("Site   /   Highway deck concrete", "9f9b93", rough=0.80, pattern=("8b877f", 0.08))
    mat_pier = _get_or_make_mat("Site   /   Highway piers", "7d7a74", rough=0.85)
    mat_ballast = _get_or_make_mat("Site   /   Rail corridor ballast", "696158", rough=0.95, pattern=("585149", 0.15))
    mat_stripe = _get_or_make_mat("Site   /   Pavement striping", "c8c2b4", rough=0.78)
    mat_outparcel = _get_or_make_mat("Site   /   Outparcel blockout", "aba396", rough=0.78, pattern=("999083", 0.08))
    mat_canopy = _get_or_make_mat("Site   /   Outparcel canopy", "c4bfb6", rough=0.55, metal=0.15)

    # 1. Main ~61-acre wedge parking lot + perimeter curb
    parcel_pts = [(float(x), float(y)) for x, y in data["parcel_ft"]]
    bm_lot = bmesh.new()
    _add_prism_bmesh(bm_lot, parcel_pts, -0.35, -0.215, 0)
    _add_curb_ring(bm_lot, parcel_pts, 4.0, -0.24, -0.165, 1)
    _emit_mesh(site_col, "Site   /   Northwest Mall parcel (61 ac)", bm_lot, [mat_asphalt, mat_curb])

    # 2. Entrance A landscaped entry boulevard medians & parking lot aisle stripes (clipped inside parcel)
    def _inside_parcel(px: float, py: float, margin: float = 40.0) -> bool:
        # Ray-casting point-in-polygon + simple edge distance margin check
        inside = False
        n = len(parcel_pts)
        for i in range(n):
            x1, y1 = parcel_pts[i]
            x2, y2 = parcel_pts[(i + 1) % n]
            if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-12) + x1):
                inside = not inside
            # Distance to segment
            dx, dy = x2 - x1, y2 - y1
            l2 = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (l2 + 1e-12)))
            if math.hypot(px - (x1 + t * dx), py - (y1 + t * dy)) < margin:
                return False
        return inside

    bm_islands = bmesh.new()
    plan_angle = math.radians(-bearing_deg)
    # Entrance A boulevard runs along plan X = 0.5 from Y = 295 out toward W 18th St
    for side in (-1, 1):
        cx, cy = _plan_to_world(0.5 + side * 38.0, 495.0, bearing_deg)
        _add_box_bmesh(bm_islands, cx, cy, 14.0, 360.0, plan_angle, -0.22, -0.155, 0)
        _add_box_bmesh(bm_islands, cx, cy, 10.0, 354.0, plan_angle, -0.155, -0.125, 1)

    # Indicative parking-aisle striping bands clipped inside the parcel boundary
    stripe_runs = [
        (360.0, -560.0, -85.0),
        (440.0, -560.0, -85.0),
        (520.0, -560.0, -85.0),
        (600.0, -460.0, -85.0),
        (360.0, 85.0, 560.0),
        (440.0, 85.0, 520.0),
        (520.0, 85.0, 440.0),
        (-290.0, -640.0, 660.0),
        (-370.0, -640.0, 660.0),
        (-450.0, -640.0, 620.0),
    ]
    for row_y, x_start, x_end in stripe_runs:
        step = 20.0
        cur_start = None
        x = x_start
        while x <= x_end + 1e-6:
            wx, wy = _plan_to_world(x, row_y, bearing_deg)
            ok = _inside_parcel(wx, wy, margin=45.0)
            if ok and cur_start is None:
                cur_start = x
            elif not ok and cur_start is not None:
                if x - step - cur_start >= 40.0:
                    mx, my = _plan_to_world(0.5 * (cur_start + x - step), row_y, bearing_deg)
                    _add_box_bmesh(bm_islands, mx, my, (x - step) - cur_start, 2.2, plan_angle, -0.215, -0.205, 2)
                cur_start = None
            x += step
        if cur_start is not None and (x_end - cur_start) >= 40.0:
            mx, my = _plan_to_world(0.5 * (cur_start + x_end), row_y, bearing_deg)
            _add_box_bmesh(bm_islands, mx, my, x_end - cur_start, 2.2, plan_angle, -0.215, -0.205, 2)

    _emit_mesh(
        site_col,
        "Site   /   Entry medians & parking aisles",
        bm_islands,
        [mat_curb, mat_verge, mat_stripe],
    )

    # 3. Bounding roadways (surface streets at grade + elevated I-610 / US-290 interchange)
    # Apply tiny vertical micro-offsets per road segment so intersections never produce
    # coplanar black Z-fighting triangles in Cycles or WebGL.
    bm_roads = bmesh.new()
    bm_hwy = bmesh.new()
    surf_idx = 0
    hwy_idx = 0
    for road_name, segments in data["roads"].items():
        for seg in segments:
            pts = [(float(x), float(y)) for x, y in seg["pts"]]
            width = float(seg["width_ft"])
            elev = float(seg["elev_ft"])
            if elev <= 0.1:
                z_road = -0.244 + (surf_idx % 23) * 0.0005
                z_curb = -0.256 + (surf_idx % 23) * 0.0002
                surf_idx += 1
                _add_ribbon_bmesh(bm_roads, pts, width, -0.35, z_road, 0)
                _add_ribbon_bmesh(bm_roads, pts, width + 6.0, -0.36, z_curb, 1)
            else:
                z_deck = elev + (hwy_idx % 13) * 0.08
                hwy_idx += 1
                _add_ribbon_bmesh(bm_hwy, pts, width, z_deck - 3.5, z_deck, 0)
                for idx in range(0, len(pts), max(1, len(pts) // 3)):
                    px, py = pts[idx]
                    if -1400 <= px <= 1600 and -1400 <= py <= 1300:
                        _add_box_bmesh(bm_hwy, px, py, 10.0, 10.0, 0.0, -0.35, z_deck - 3.45, 1)

    _emit_mesh(site_col, "Site   /   Surface roadways (W 18th, Hempstead, 610 Frontage)", bm_roads, [mat_road, mat_curb])
    _emit_mesh(site_col, "Site   /   I-610 & US-290 elevated interchange", bm_hwy, [mat_highway, mat_pier])

    # 4. Union Pacific rail corridor parallel to Hempstead Rd
    bm_rail = bmesh.new()
    for r_idx, r in enumerate(data["rail"]):
        pts = [(float(x), float(y)) for x, y in r["pts"]]
        _add_ribbon_bmesh(bm_rail, pts, float(r["width_ft"]), -0.35, -0.222 + r_idx * 0.001, 0)
    _emit_mesh(site_col, "Site   /   UP Eureka rail corridor", bm_rail, [mat_ballast])

    # 5. NE corner outparcel blockout (4401 W 18th St / Shell pad)
    bm_out = bmesh.new()
    for op in data["outparcels"]:
        pts = [(float(x), float(y)) for x, y in op["pts"]]
        h = float(op["height_ft"])
        if op.get("canopy"):
            _add_prism_bmesh(bm_out, pts, h - 2.5, h, 1)
            # Canopy support columns
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            _add_box_bmesh(bm_out, cx, cy, 4.0, 4.0, 0.0, -0.22, h - 2.4, 0)
        else:
            _add_prism_bmesh(bm_out, pts, -0.22, h, 0)
    _emit_mesh(site_col, "Site   /   NE corner outparcel blockout", bm_out, [mat_outparcel, mat_canopy])

    # 6. True-North overhead site camera (not a numbered View/Cut scene, used for site verification)
    cam_data = bpy.data.cameras.get("Site   /   True north aerial") or bpy.data.cameras.new(
        "Site   /   True north aerial"
    )
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 3200.0
    cam_data.clip_start = 1.0
    cam_data.clip_end = 8000.0
    cam_obj = bpy.data.objects.new("Site   /   True north aerial", cam_data)
    cam_obj.location = (0.0, -100.0, 2600.0)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    site_col.objects.link(cam_obj)

    bpy.context.view_layer.update()
    print(
        f"Applied True-North site orientation ({bearing_deg:.2f} deg CW; parented {parented_count} roots) "
        f"and built 9500 Hempstead Rd plot blockout.",
        flush=True,
    )


def _main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="Save the modified .blend file in place.")
    parser.add_argument("--out", help="Optional output .blend path.")
    args = parser.parse_args(argv)

    apply_site_orientation_and_plot()

    bpy.context.preferences.filepaths.save_version = 0
    if args.out:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.out).resolve()), compress=True)
        print(f"Saved {args.out}", flush=True)
    elif args.save:
        bpy.ops.wm.save_mainfile(compress=True)
        print(f"Saved {bpy.data.filepath}", flush=True)


if __name__ == "__main__":
    _main()
else:
    # When executed via assemble.py's module('site') helper
    apply_site_orientation_and_plot()
