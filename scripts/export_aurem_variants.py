"""
Exportador dedicado para las variantes de Aurem (arma2.blend -> A02, arma4.blend -> A02B).
Normaliza metaballs, escalas negativas, pivotes y materiales procedurales en memoria
sin modificar los .blend de origen.

Uso:
  blender --background equipo/aurem/arma_aurem_v2.blend --python scripts/export_aurem_variants.py -- A02
  blender --background equipo/aurem/arma_aurem_v4.blend --python scripts/export_aurem_variants.py -- A02B
"""

import os
import sys
import bpy
import bmesh
from mathutils import Vector

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
prefix = args[0] if args else "A02"

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GLB_DIR = os.path.join(ROOT, "web", "assets", "glb")
os.makedirs(GLB_DIR, exist_ok=True)


def _rebuild_principled(mat, base_color, metallic=0.0, roughness=0.5, alpha=1.0,
                        emission_color=None, emission_strength=0.0, backface_culling=True,
                        image=None):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5

    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-320, 0)
        tex.image = image
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    elif emission_color is not None and emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if alpha < 0.999 and hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    mat.use_backface_culling = backface_culling


def _prepare_materials_and_images():
    # Redimensionar texturas > 512 px en memoria para mantener GLB ligeros en web
    for img in bpy.data.images:
        if img.size[0] > 512 or img.size[1] > 512:
            try:
                img.scale(512, 512)
            except Exception as exc:
                print(f"[WARN] No se pudo escalar imagen '{img.name}': {exc}")

    screen_img = next((im for im in bpy.data.images if "stadium" in im.name.lower()), None)

    overrides = {
        "Amethyst": dict(
            base_color=(0.42, 0.16, 0.78, 1.0),
            metallic=0.15,
            roughness=0.18,
            emission_color=(0.28, 0.08, 0.55, 1.0),
            emission_strength=0.25,
            backface_culling=True,
        ),
        "Neon Color Shift Acrylic": dict(
            base_color=(0.58, 0.08, 0.85, 1.0),
            metallic=0.10,
            roughness=0.14,
            alpha=0.78,
            emission_color=(0.22, 0.04, 0.45, 1.0),
            emission_strength=0.35,
            backface_culling=False,
        ),
        "Blue Metallic Car Paint": dict(
            base_color=(0.025, 0.065, 0.18, 1.0),
            metallic=0.92,
            roughness=0.24,
            backface_culling=True,
        ),
        "Champagne Metallic Car Paint": dict(
            base_color=(0.76, 0.58, 0.34, 1.0),
            metallic=0.92,
            roughness=0.26,
            backface_culling=True,
        ),
        "Anime Power Effect": dict(
            base_color=(1.0, 0.06, 0.06, 1.0),
            metallic=0.0,
            roughness=0.35,
            alpha=0.82,
            emission_color=(1.0, 0.04, 0.04, 1.0),
            emission_strength=1.6,
            backface_culling=False,
        ),
        "Screen low pitch procedural": dict(
            base_color=(0.18, 0.49, 1.0, 1.0),
            metallic=0.0,
            roughness=0.22,
            emission_color=(0.18, 0.49, 1.0, 1.0),
            emission_strength=1.2,
            backface_culling=True,
            image=screen_img,
        ),
        "Black Oxide Steel": dict(
            base_color=(0.06, 0.065, 0.075, 1.0),
            metallic=0.88,
            roughness=0.34,
            backface_culling=True,
        ),
        "Hammered Copper": dict(
            base_color=(0.72, 0.36, 0.22, 1.0),
            metallic=0.92,
            roughness=0.30,
            backface_culling=True,
        ),
        "Forged Carbon Fiber": dict(
            base_color=(0.09, 0.09, 0.10, 1.0),
            metallic=0.12,
            roughness=0.28,
            backface_culling=True,
        ),
        "Anodized Brushed Titanium": dict(
            base_color=(0.35, 0.38, 0.43, 1.0),
            metallic=0.90,
            roughness=0.28,
            backface_culling=True,
        ),
        "Frosted Smoke Glass": dict(
            base_color=(0.16, 0.19, 0.22, 1.0),
            metallic=0.0,
            roughness=0.32,
            alpha=0.35,
            backface_culling=False,
        ),
    }

    for mat in bpy.data.materials:
        if mat.name in overrides:
            _rebuild_principled(mat, **overrides[mat.name])
            continue
        if not mat.use_nodes or not mat.node_tree:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            if "Transmission Weight" in bsdf.inputs:
                for lk in list(bsdf.inputs["Transmission Weight"].links):
                    mat.node_tree.links.remove(lk)
                bsdf.inputs["Transmission Weight"].default_value = 0.0
            if "Coat Weight" in bsdf.inputs:
                for lk in list(bsdf.inputs["Coat Weight"].links):
                    mat.node_tree.links.remove(lk)
                bsdf.inputs["Coat Weight"].default_value = 0.0
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.5
        mat.use_backface_culling = True


def _convert_metaballs_in_collection(col):
    metas = [o for o in list(col.objects) if o.type == "META"]
    if not metas:
        return
    deps = bpy.context.evaluated_depsgraph_get()
    created = []
    for o in metas:
        if o.hide_render:
            continue
        oe = o.evaluated_get(deps)
        me = oe.to_mesh()
        if me and len(me.polygons) > 0:
            new_me = bpy.data.meshes.new_from_object(oe)
            new_obj = bpy.data.objects.new(f"{o.name}_Mesh", new_me)
            new_obj.matrix_world = o.matrix_world.copy()
            col.objects.link(new_obj)
            created.append(new_obj)
            print(f"[INFO] Metaball '{o.name}' convertido a malla ({len(new_me.polygons)} polys)")
        if me:
            oe.to_mesh_clear()

    for o in metas:
        col.objects.unlink(o)


def _normalize_mesh_scale_and_normals(obj):
    if obj.type != "MESH":
        return
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    sx, sy, sz = obj.scale
    needs_scale = (
        abs(sx - 1.0) > 1e-4 or abs(sy - 1.0) > 1e-4 or abs(sz - 1.0) > 1e-4
    )
    had_negative = (sx * sy * sz) < 0.0
    if needs_scale:
        _deselect_all()
        obj.hide_viewport = False
        obj.hide_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if had_negative:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
    if len(obj.data.uv_layers) > 1:
        keep = next((u.name for u in obj.data.uv_layers if u.active_render), obj.data.uv_layers[0].name)
        for u in list(obj.data.uv_layers):
            if u.name != keep:
                obj.data.uv_layers.remove(u)


def _is_banana_only(obj):
    if obj.type != "MESH" or not obj.data.polygons:
        return False
    banana = {"A02_Piel_Platano", "A02_Pulpa_Corte", "A02_Tallo_Punta"}
    mats = {
        obj.data.materials[p.material_index].name
        for p in obj.data.polygons
        if p.material_index < len(obj.data.materials) and obj.data.materials[p.material_index]
    }
    return bool(mats) and mats.issubset(banana)


def _deselect_all():
    act = bpy.context.view_layer.objects.active
    if act and act.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)


def _export_collection(src_col_name, out_name):
    col = bpy.data.collections.get(src_col_name)
    if col is None:
        raise RuntimeError(f"Falta la coleccion '{src_col_name}'")

    _convert_metaballs_in_collection(col)

    objs = [o for o in col.all_objects if not o.hide_render and not _is_banana_only(o)]
    if not objs:
        raise RuntimeError(f"La coleccion '{src_col_name}' no tiene objetos renderizables")

    for o in objs:
        if o.type == "MESH":
            _normalize_mesh_scale_and_normals(o)
        elif o.type == "EMPTY":
            o.scale = (1.0, 1.0, 1.0)

    if src_col_name == "A02_Canon":
        canon_ref = next((o for o in objs if "A02_Canon_Mesh" in o.name), objs[0])
        offset = canon_ref.location.copy()
        if offset.length < 1e-4:
            offset = Vector((0.0, 0.2132, 0.0))
        for o in objs:
            o.location = o.location - offset

    _deselect_all()
    for o in objs:
        o.hide_viewport = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    out_glb = os.path.join(GLB_DIR, f"{out_name}.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_image_format="JPEG",
        export_jpeg_quality=82,
    )
    size_mb = os.path.getsize(out_glb) / (1024 * 1024)
    print(f"[OK] Exportado {out_glb} ({size_mb:.2f} MB, {len(objs)} objs)")


_prepare_materials_and_images()
for src, suffix in (("A02_Culata", "Culata"), ("A02_Camara", "Camara"), ("A02_Canon", "Canon")):
    _export_collection(src, f"{prefix}_{suffix}")

print(f"[DONE] Exportacion Aurem completada para prefijo {prefix}")
