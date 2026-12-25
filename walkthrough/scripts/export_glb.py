"""Export the tracked (or specified) Northwest Mall .blend model to a meter-scaled Draco GLB.

Usage:
  blender --background --python walkthrough/scripts/export_glb.py
  blender --background --python walkthrough/scripts/export_glb.py -- --blend "exports/Northwest Mall.blend"
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "walkthrough" / "public" / "models" / "northwest-mall.glb"
UV_SCALE_METERS = 3.048  # 1 UV unit = 10 ft (~3.048 m)

MASTER = ROOT / "model" / "Northwest Mall.blend"
DROP_COLLECTION_PREFIXES = ("C    CAMERAS", "D ", "E ", "K ")
DROP_COLLECTION_KEYWORDS = ("registration", "survey", "camera", "vector", "wall study")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export Northwest Mall .blend to GLB")
    parser.add_argument("positional_blend", nargs="?", default=None, help="Optional .blend file path")
    parser.add_argument("--blend", default=None, help="Explicit .blend file path")
    parser.add_argument("--walls", help="Optional separate wall overlay for a partial model")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output .glb path")
    parser.add_argument("--no-draco", action="store_true", help="Disable Draco mesh compression")
    return parser.parse_args(argv)


def should_drop_collection(col) -> bool:
    if col.hide_render:
        return True
    name_low = col.name.lower()
    # Keep standalone interior wall study root collection ('G    PLAN    /    Walls in survey feet')
    if col.name.startswith("G ") and "walls" in name_low:
        return False
    if any(col.name.startswith(p) for p in DROP_COLLECTION_PREFIXES):
        return True
    if any(k in name_low for k in DROP_COLLECTION_KEYWORDS):
        if "exterior" in name_low or "center court" in name_low or "mall" in name_low:
            return False
        return True
    return False


def collect_hidden_objects() -> set:
    hidden = set()

    def walk(col, parent_dropped: bool):
        dropped = parent_dropped or should_drop_collection(col)
        if dropped:
            for obj in col.objects:
                hidden.add(obj)
        for child in col.children:
            walk(child, dropped)

    for top in bpy.context.scene.collection.children:
        walk(top, False)

    for obj in bpy.data.objects:
        if obj.hide_render or obj.type in {"CAMERA", "LIGHT", "SPEAKER", "LIGHT_PROBE"}:
            hidden.add(obj)
    return hidden


def bake_renderable_meshes(hidden_objs: set):
    dg = bpy.context.evaluated_depsgraph_get()
    keep_types = {"MESH", "FONT", "CURVE", "SURFACE"}

    # Only bake objects actually linked into the active scene (ignores unlinked library leftovers)
    scene_objs = list(bpy.context.scene.objects)
    targets = [o for o in scene_objs if o not in hidden_objs and o.type in keep_types]
    new_objs = []

    for obj in targets:
        world_mat = obj.matrix_world.copy()
        eval_obj = obj.evaluated_get(dg)
        try:
            me = bpy.data.meshes.new_from_object(eval_obj, preserve_all_data_layers=True, depsgraph=dg)
        except Exception:
            continue

        # Skip point clouds / wire-only helpers with no faces
        if len(me.polygons) == 0:
            bpy.data.meshes.remove(me)
            continue

        is_font = obj.type == "FONT"
        prefix = "Sign_" if is_font else ""
        clean_name = f"{prefix}{obj.name}" if not obj.name.startswith(prefix) else obj.name
        me.name = f"Baked_{clean_name}"
        baked = bpy.data.objects.new(clean_name, me)
        baked.matrix_world = world_mat
        new_objs.append(baked)

    # Clear all old objects & collections, link baked meshes into scene root
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        if obj not in new_objs:
            bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for baked in new_objs:
        scene.collection.objects.link(baked)

    return new_objs


def is_glazing_material(mat) -> bool:
    if mat is None:
        return False
    low = mat.name.lower()
    return mat.name.startswith("GLASS") or "shop windows" in low


def extract_architectural_lights(to_meters: float) -> list[dict]:
    """Extract and spatially cluster Blender's interior & porch architectural lights into meter coordinates."""
    raw = []
    for obj in bpy.context.scene.objects:
        if obj.type != "LIGHT" or obj.hide_render:
            continue
        ld = obj.data
        if ld.type == "SUN":
            continue
        wp = obj.matrix_world.translation
        # Convert Blender Z-up feet -> Three.js Y-up meters
        pos = [wp.x * to_meters, wp.z * to_meters, -wp.y * to_meters]
        col_name = obj.users_collection[0].name.lower() if obj.users_collection else ""
        if "porch" in col_name:
            zone = "porch"
            cluster_r = 4.0
        elif "food court" in col_name:
            zone = "foodcourt"
            cluster_r = 3.8
        elif "interior lighting" in col_name:
            zone = "court"
            cluster_r = 3.8
        else:
            zone = "concourse"
            cluster_r = 5.2

        energy = float(getattr(ld, "energy", 50.0))
        if energy <= 0.1:
            continue
        color = [float(ld.color[0]), float(ld.color[1]), float(ld.color[2])]
        raw.append(
            {
                "pos": pos,
                "energy": energy,
                "color": color,
                "zone": zone,
                "cluster_r": cluster_r,
                "type": ld.type,
            }
        )

    # Sort descending by energy so brightest anchor lights seed each cluster cleanly
    raw.sort(key=lambda item: item["energy"], reverse=True)
    clusters = []
    for item in raw:
        placed = False
        r2 = item["cluster_r"] ** 2
        p = item["pos"]
        for cl in clusters:
            if cl["zone"] != item["zone"]:
                continue
            dx = cl["pos"][0] - p[0]
            dy = cl["pos"][1] - p[1]
            dz = cl["pos"][2] - p[2]
            if dx * dx + dy * dy + dz * dz <= r2:
                w0 = cl["energy"]
                w1 = item["energy"]
                wt = w0 + w1
                cl["pos"] = [
                    (cl["pos"][0] * w0 + p[0] * w1) / wt,
                    (cl["pos"][1] * w0 + p[1] * w1) / wt,
                    (cl["pos"][2] * w0 + p[2] * w1) / wt,
                ]
                cl["color"] = [
                    (cl["color"][0] * w0 + item["color"][0] * w1) / wt,
                    (cl["color"][1] * w0 + item["color"][1] * w1) / wt,
                    (cl["color"][2] * w0 + item["color"][2] * w1) / wt,
                ]
                cl["energy"] = wt
                cl["count"] += 1
                placed = True
                break
        if not placed:
            clusters.append(
                {
                    "pos": list(p),
                    "color": list(item["color"]),
                    "energy": item["energy"],
                    "zone": item["zone"],
                    "count": 1,
                }
            )

    # Format cleanly for JSON
    result = []
    for cl in clusters:
        result.append(
            {
                "pos": [round(v, 2) for v in cl["pos"]],
                "color": [round(c, 3) for c in cl["color"]],
                "energy": round(cl["energy"], 1),
                "zone": cl["zone"],
                "count": cl["count"],
            }
        )
    print(f"Extracted {len(raw)} Blender lights -> {len(result)} spatial clusters.")
    return result


def normalize_materials() -> dict:
    ramps = {}
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        nodes = nt.nodes
        links = nt.links

        is_clear_glass = is_glazing_material(mat)
        has_transparent = any(n.type == "BSDF_TRANSPARENT" for n in nodes)

        if is_clear_glass or has_transparent:
            is_shop_win = "shop windows" in mat.name.lower() or "glazing proxy" in mat.name.lower()
            nodes.clear()
            out = nodes.new("ShaderNodeOutputMaterial")
            bsdf = nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (0.72, 0.80, 0.84, 1.0) if is_shop_win else (0.80, 0.88, 0.94, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.06 if is_shop_win else 0.04
            bsdf.inputs["IOR"].default_value = 1.52
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = 0.28 if is_shop_win else 0.20
            links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
            continue

        bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue

        # Capture procedural noise+ColorRamp stops before unlinking so Three.js reproduces exact Cycles variation
        base_input = bsdf.inputs["Base Color"]
        if base_input.is_linked:
            has_image = any(n.type == "TEX_IMAGE" for n in nodes)
            if not has_image:
                ramp = next((n for n in nodes if n.type == "VALTORGB"), None)
                noise = next((n for n in nodes if n.type == "TEX_NOISE"), None)
                c0 = list(mat.diffuse_color[:3])
                c1 = list(mat.diffuse_color[:3])
                if ramp and len(ramp.color_ramp.elements) >= 2:
                    c0 = list(ramp.color_ramp.elements[0].color[:3])
                    c1 = list(ramp.color_ramp.elements[-1].color[:3])
                    mid = ((c0[0] + c1[0]) * 0.5, (c0[1] + c1[1]) * 0.5, (c0[2] + c1[2]) * 0.5, 1.0)
                else:
                    mid = tuple(mat.diffuse_color[:3]) + (1.0,)

                scale_val = float(noise.inputs["Scale"].default_value) if noise else 2.0
                ramps[mat.name] = {
                    "c0": [round(v, 4) for v in c0],
                    "c1": [round(v, 4) for v in c1],
                    "scale": round(scale_val, 3),
                    "roughness": round(float(bsdf.inputs["Roughness"].default_value), 3),
                    "metallic": round(float(bsdf.inputs["Metallic"].default_value), 3),
                }
                for link in list(base_input.links):
                    links.remove(link)
                base_input.default_value = mid
    print(f"Captured {len(ramps)} procedural Blender material ramps.")
    return ramps


def apply_scale_and_cubic_uvs(objs):
    # Detect Blender unit scale (Exterior-2025 & Interior-Court both use 1 BU = 1 ft -> scale_length = 0.3048)
    scale_len = bpy.context.scene.unit_settings.scale_length
    to_meters = scale_len if scale_len and scale_len > 0 else 1.0
    print(f"Scene unit scale_length = {to_meters:.4f} (1 BU -> {to_meters:.4f} m)")

    total_tris = 0
    for obj in objs:
        world_mat = obj.matrix_world.copy()
        obj.matrix_world = Matrix.Identity(4)
        me = obj.data

        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(world_mat)
        if abs(to_meters - 1.0) > 1e-6:
            bm.transform(Matrix.Scale(to_meters, 4))

        # Give thin Food Court downlight lenses just over one 14-bit Draco step (~3.2 cm) of downward clearance
        # so safe 14-bit quantization never snaps them onto the dark metal housing behind them
        lens_mat_indices = {
            i for i, m in enumerate(me.materials)
            if m is not None and "milky fluorescent" in m.name.lower()
        }
        if lens_mat_indices:
            lens_verts = {v for f in bm.faces if f.material_index in lens_mat_indices for v in f.verts}
            for v in lens_verts:
                v.co.z -= 0.032

        bm.normal_update()

        has_uv = len(bm.loops.layers.uv) > 0
        if not has_uv:
            uv_layer = bm.loops.layers.uv.verify()
            for face in bm.faces:
                n = face.normal
                ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                for loop in face.loops:
                    co = loop.vert.co
                    if az >= ax and az >= ay:
                        u, v = co.x / UV_SCALE_METERS, co.y / UV_SCALE_METERS
                    elif ax >= ay and ax >= az:
                        u, v = co.y / UV_SCALE_METERS, co.z / UV_SCALE_METERS
                    else:
                        u, v = co.x / UV_SCALE_METERS, co.z / UV_SCALE_METERS
                    loop[uv_layer].uv = (u, v)

        bm.to_mesh(me)
        bm.free()
        me.update()
        total_tris += sum(max(1, len(p.vertices) - 2) for p in me.polygons)

    return total_tris


def split_mixed_glazing(objs):
    """Separate glass faces out of mixed opaque+glass meshes so 100% of glazing lands in Mall_Glazing.

    This ensures sunlight passes cleanly through Entrance A/B/C glass doors, the Food Court rotunda
    dome, and storefront windows, and keeps Mall_Architecture 100% opaque for GTAO & shadow maps.
    """
    scene = bpy.context.scene
    extra_glass = []
    split_count = 0

    for obj in list(objs):
        me = obj.data
        mats = list(me.materials)
        if not mats:
            continue
        glass_indices = {i for i, m in enumerate(mats) if is_glazing_material(m)}
        if not glass_indices or len(glass_indices) == len(mats):
            continue

        # Check if object actually has BOTH glass and non-glass polygons
        bm = bmesh.new()
        bm.from_mesh(me)
        glass_faces = [f for f in bm.faces if f.material_index in glass_indices]
        opaque_faces = [f for f in bm.faces if f.material_index not in glass_indices]
        if not glass_faces or not opaque_faces:
            bm.free()
            continue

        # Build a separate mesh containing ONLY the glass faces
        bm_glass = bm.copy()
        to_del_glass = [f for f in bm_glass.faces if f.material_index not in glass_indices]
        bmesh.ops.delete(bm_glass, geom=to_del_glass, context="FACES")

        # Remap material indices on glass mesh to compact list of glazing materials
        sorted_gi = sorted(glass_indices)
        remap_g = {old_i: new_i for new_i, old_i in enumerate(sorted_gi)}
        for f in bm_glass.faces:
            f.material_index = remap_g[f.material_index]

        glass_me = bpy.data.meshes.new(f"{obj.name}_Glazing_Mesh")
        for old_i in sorted_gi:
            glass_me.materials.append(mats[old_i])
        bm_glass.to_mesh(glass_me)
        bm_glass.free()
        glass_me.update()

        glass_obj = bpy.data.objects.new(f"GlassSplit_{obj.name}", glass_me)
        scene.collection.objects.link(glass_obj)
        extra_glass.append(glass_obj)

        # Delete glass faces from the original opaque mesh
        bmesh.ops.delete(bm, geom=glass_faces, context="FACES")
        bm.to_mesh(me)
        bm.free()
        me.update()
        split_count += 1

    if split_count:
        print(f"Separated glazing faces out of {split_count} mixed-material meshes into Mall_Glazing.")
    return objs + extra_glass


def classify_object(obj) -> str:
    name = obj.name
    if name.startswith("GlassSplit_"):
        return "Mall_Glazing"
    if name.startswith("Sign_"):
        return "Mall_Signage"
    if "Hex fasteners" in name:
        return "Mall_Fasteners"
    if name.startswith("Study base"):
        return "Mall_Site"
    if "Individual lights" in name:
        return "Mall_Glazing"
    # Check if every assigned material is clear/shop glazing
    mats = [m for m in obj.data.materials if m is not None]
    if mats and all(is_glazing_material(m) for m in mats):
        return "Mall_Glazing"
    return "Mall_Architecture"


def merge_by_bucket(objs):
    """Merge baked meshes into 5 semantic buckets so GLB has minimal Draco tasks and GPU draw calls."""
    buckets = {}
    for obj in objs:
        key = classify_object(obj)
        buckets.setdefault(key, []).append(obj)

    scene = bpy.context.scene
    merged_objs = []

    for bucket_name, group in buckets.items():
        if len(group) == 1:
            group[0].name = bucket_name
            merged_objs.append(group[0])
            continue

        bpy.ops.object.select_all(action="DESELECT")
        for o in group:
            o.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        bpy.ops.object.join()
        joined = bpy.context.view_layer.objects.active
        joined.name = bucket_name
        joined.data.name = f"{bucket_name}_Mesh"
        merged_objs.append(joined)

    # Clean orphaned mesh data blocks
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)

    return merged_objs


def composite_walls_overlay(overlay_path: Path, has_interior_court: bool):
    """Append non-overlapping concourse & tenant walls from a standalone Walls study into the main mall scene."""
    if any(c.name.startswith("G ") and "walls" in c.name.lower() for c in bpy.data.collections):
        print("Primary blend already includes Walls collection; skipping overlay.")
        return 0

    print(f"Compositing wall study overlay: {overlay_path}")
    with bpy.data.libraries.load(str(overlay_path), link=False) as (data_from, data_to):
        target_cols = [c for c in data_from.collections if c.startswith("G ") and "walls" in c.lower()]
        data_to.collections = target_cols

    added = 0
    skipped = 0
    overlay_root = bpy.data.collections.new("G    OVERLAY    /    Mall Walls")
    bpy.context.scene.collection.children.link(overlay_root)

    for top_col in data_to.collections:
        if top_col is None:
            continue
        for sub in top_col.children:
            if sub.hide_render:
                continue
            # Skip outer perimeter walls (Exterior shell already has full 20 ft perimeter walls)
            if sub.name.startswith("04 "):
                continue
            is_common_floor = sub.name.startswith("08 ")
            is_unit_floor = sub.name.startswith("07 ")
            for obj in list(sub.objects):
                if obj.hide_render or obj.type != "MESH" or not obj.data.polygons:
                    continue
                if has_interior_court and not is_common_floor:
                    # Use matrix_basis (since appended objects aren't linked to view_layer yet)
                    m_local = obj.matrix_basis
                    corners = [m_local @ Vector(c) for c in obj.bound_box]
                    cx = sum(v.x for v in corners) / len(corners)
                    cy = sum(v.y for v in corners) / len(corners)
                    # Skip walls/glazing inside the already-detailed Center Court + immediate concourse zone
                    in_court_core = (-162.0 <= cx <= 178.0) and (-52.0 <= cy <= 105.0)
                    # Keep outer unit floor plates, skip only floors directly under the Center Court tiles
                    if is_unit_floor:
                        if (-45.0 <= cx <= 45.0) and (-55.0 <= cy <= 60.0):
                            skipped += 1
                            continue
                    elif in_court_core:
                        skipped += 1
                        continue
                overlay_root.objects.link(obj)
                added += 1

    # Open the two temporary sightline-blocker walls at X = ±155 ft in Center Court so the wings connect cleanly
    if has_interior_court and added > 0:
        for obj in list(bpy.data.objects):
            if obj.type == "MESH" and obj.name.startswith("Sightline limits"):
                bm = bmesh.new()
                bm.from_mesh(obj.data)
                to_del = [f for f in bm.faces if abs(f.calc_center_median().x) > 150.0]
                if to_del:
                    bmesh.ops.delete(bm, geom=to_del, context="FACES")
                    bm.to_mesh(obj.data)
                    obj.data.update()
                bm.free()

    print(f"Composited {added} wall/floor objects from overlay (skipped {skipped} overlapping Center Court items).")
    return added


def main():
    args = parse_args()
    explicit = args.blend or args.positional_blend
    def model_path(filename):
        path = Path(filename).expanduser()
        if not path.is_absolute():
            path = ROOT / path
        if not path.is_file():
            raise FileNotFoundError(f"Missing {path}. Run git lfs pull or supply a model.")
        with path.open("rb") as file:
            if file.read(7) == b"version":
                raise RuntimeError(f"{path.name} is a Git LFS pointer. Run git lfs pull.")
        return path.resolve()

    blend_path = model_path(explicit or MASTER)
    overlay_path = model_path(args.walls) if args.walls else None
    out_path = Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Opening: {blend_path}")
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))

    mat_names = [m.name for m in bpy.data.materials]
    has_interior_court = any("limestone" in n.lower() or "court   /" in n.lower() for n in mat_names)

    overlay_count = 0
    if overlay_path is not None:
        overlay_count = composite_walls_overlay(overlay_path, has_interior_court)

    scale_len = bpy.context.scene.unit_settings.scale_length
    to_meters = scale_len if scale_len and scale_len > 0 else 1.0
    mall_bearing_deg = float(bpy.context.scene.get("MallBearingDeg", 0.0))
    clustered_lights = extract_architectural_lights(to_meters)

    hidden = collect_hidden_objects()
    baked_objs = bake_renderable_meshes(hidden)
    material_ramps = normalize_materials()
    total_tris = apply_scale_and_cubic_uvs(baked_objs)
    baked_objs = split_mixed_glazing(baked_objs)
    merged_objs = merge_by_bucket(baked_objs)

    bpy.context.view_layer.update()

    # Export GLB (Draco enabled by default for fast loading even with high-detail interior geometry)
    export_kwargs = dict(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
    )
    if not args.no_draco:
        export_kwargs.update(
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
            export_draco_position_quantization=14,
            export_draco_normal_quantization=10,
            export_draco_texcoord_quantization=12,
        )

    bpy.ops.export_scene.gltf(**export_kwargs)

    size_bytes = out_path.stat().st_size
    manifest_path = out_path.parent / "model-manifest.json"
    rel_blend = str(blend_path.relative_to(ROOT)) if blend_path.is_relative_to(ROOT) else blend_path.name
    rel_overlay = (
        str(overlay_path.relative_to(ROOT))
        if overlay_path and overlay_path.is_relative_to(ROOT)
        else (overlay_path.name if overlay_path else None)
    )
    manifest = {
        "sourceBlend": rel_blend,
        "sourceName": blend_path.name,
        "overlayBlend": rel_overlay,
        "overlayObjectCount": overlay_count,
        "sourceModifiedIso": dt.datetime.fromtimestamp(blend_path.stat().st_mtime).isoformat(timespec="seconds"),
        "exportedAtIso": dt.datetime.now().isoformat(timespec="seconds"),
        "meshCount": len(merged_objs),
        "sourceMeshCount": len(baked_objs),
        "triangleCount": total_tris,
        "materialCount": len(bpy.data.materials),
        "sizeBytes": size_bytes,
        "dracoCompressed": not args.no_draco,
        "hasInteriorCourt": has_interior_court,
        "mallBearingDeg": round(mall_bearing_deg, 4),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    lights_path = out_path.parent / "mall-lights.json"
    lights_path.write_text(json.dumps(clustered_lights, indent=2) + "\n")

    ramps_path = out_path.parent / "material-ramps.json"
    ramps_path.write_text(json.dumps(material_ramps, indent=2) + "\n")

    print(
        f"Exported {out_path.name} ({size_bytes / (1024 * 1024):.2f} MB, "
        f"{len(merged_objs)} merged buckets from {len(baked_objs)} meshes, "
        f"{total_tris:,} tris, interiorCourt={has_interior_court}, overlay={overlay_count})"
    )


if __name__ == "__main__":
    main()
