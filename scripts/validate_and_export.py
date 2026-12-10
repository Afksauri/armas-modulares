"""
Validador y exportador para cada integrante del equipo Armas_Modulares.
Uso:
  blender --background equipo/fran/arma_fran.blend --python scripts/validate_and_export.py -- A01
"""

import os
import sys
import bpy
from mathutils import Vector

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
prefix = args[0] if args else "A01"

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GLB_DIR = os.path.join(ROOT, "web", "assets", "glb")
os.makedirs(GLB_DIR, exist_ok=True)

required = [f"{prefix}_Culata", f"{prefix}_Camara", f"{prefix}_Canon"]
errors = []

for col_name in required:
    col = bpy.data.collections.get(col_name)
    if col is None:
        errors.append(f"Falta la coleccion '{col_name}'")
        continue
    objs = list(col.all_objects)
    if not objs:
        errors.append(f"La coleccion '{col_name}' esta vacia")
        continue
    for o in objs:
        if o.type == 'MESH':
            sx, sy, sz = o.scale
            if abs(sx - 1.0) > 1e-3 or abs(sy - 1.0) > 1e-3 or abs(sz - 1.0) > 1e-3:
                errors.append(f"Objeto '{o.name}' no tiene Scale (1,1,1): {tuple(round(v,3) for v in o.scale)}")
    if col_name.endswith("Camara"):
        if not any(o.name == "Socket_Canon" and o.type == 'EMPTY' for o in objs):
            errors.append(f"En '{col_name}' falta el Empty 'Socket_Canon'")

if errors:
    print("[ERROR] Validacion fallida:")
    for e in errors:
        print("  -", e)
    sys.exit(1)

def _bypass_skin_for_export():
    saved = []
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bsdf:
            continue
        m_grime = nt.nodes.get("Mix_Skin_Grime")
        m_spray = nt.nodes.get("Mix_Skin_Spray")
        m_rough = nt.nodes.get("Mix_Skin_Rough")
        m_metal = nt.nodes.get("Mix_Skin_Metal")
        if not (m_spray or m_grime):
            continue
        snap = {}
        for sock_name, mix_first in (
            ("Base Color", m_grime or m_spray),
            ("Roughness", m_rough),
            ("Metallic", m_metal),
        ):
            if mix_first is None:
                continue
            bsdf_in = bsdf.inputs[sock_name]
            snap[sock_name] = bsdf_in.links[0].from_socket if bsdf_in.is_linked else None
            a_in = mix_first.inputs["A"]
            for lk in list(bsdf_in.links):
                nt.links.remove(lk)
            if a_in.is_linked:
                nt.links.new(a_in.links[0].from_socket, bsdf_in)
            elif sock_name == "Base Color":
                bsdf_in.default_value = tuple(a_in.default_value)
            else:
                bsdf_in.default_value = float(a_in.default_value)
        saved.append((nt, bsdf, snap))
    return saved


def _restore_skin_after_export(saved):
    for nt, bsdf, snap in saved:
        for sock_name, orig_from in snap.items():
            bsdf_in = bsdf.inputs[sock_name]
            for lk in list(bsdf_in.links):
                nt.links.remove(lk)
            if orig_from is not None:
                nt.links.new(orig_from, bsdf_in)


saved_skin = _bypass_skin_for_export()
try:
    for col_name in required:
        col = bpy.data.collections[col_name]
        objs = list(col.all_objects)

        # Guardar location de las mallas (por si el .blend esta en estado UNIDO o SEPARADO)
        # y exportar centrado en (0,0,0) local para Three.js
        saved_locs = {}
        for o in objs:
            if o.type == 'MESH':
                saved_locs[o] = o.location.copy()
                o.location = Vector((0.0, 0.0, 0.0))

        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        out_glb = os.path.join(GLB_DIR, f"{col_name}.glb")
        bpy.ops.export_scene.gltf(
            filepath=out_glb,
            export_format='GLB',
            use_selection=True,
            export_yup=True,
            export_apply=True,
        )

        for o, loc in saved_locs.items():
            o.location = loc

        print(f"[OK] Exportado {out_glb}")
finally:
    _restore_skin_after_export(saved_skin)

print(f"[DONE] Validacion y exportacion completadas para {prefix}.")
