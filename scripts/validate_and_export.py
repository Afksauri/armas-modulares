"""
Validador y exportador para cada integrante del equipo Armas_Modulares.
Uso:
  blender --background equipo/integrante_01/arma_01.blend --python scripts/validate_and_export.py -- A01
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

print(f"[DONE] Validacion y exportacion completadas para {prefix}.")
