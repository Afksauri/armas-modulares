"""
Generador maestro del entorno colaborativo Armas_Modulares (Blender 5.2+).
Crea:
  1. plantillas/template_enganches.blend (las 4 propuestas de sistemas de enganche lado a lado)
  2. equipo/<nombre>/arma_<nombre>.blend (fran, aurem, olaia, carles) (platano base dividido en 3 partes + UI navegador Unir/Separar incrustado)
  3. plantillas/selector_master.blend (escena ensambladora con Linked Libraries)
  4. web/assets/glb/*.glb (exportacion lista para el selector Three.js)
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PLANTILLAS_DIR = os.path.join(ROOT, "plantillas")
EQUIPO_DIR = os.path.join(ROOT, "equipo")
GLB_DIR = os.path.join(ROOT, "web", "assets", "glb")
NAV_UI_PATH = os.path.join(os.path.dirname(__file__), "arma_navigator_ui.py")

os.makedirs(PLANTILLAS_DIR, exist_ok=True)
os.makedirs(GLB_DIR, exist_ok=True)
# Integrantes del equipo: indice -> nombre (prefijo de piezas A0X)
MEMBERS = {1: "fran", 2: "aurem", 3: "olaia", 4: "carles"}


def member_blend_path(idx):
    name = MEMBERS[idx]
    return os.path.join(EQUIPO_DIR, name, f"arma_{name}.blend")


for _name in MEMBERS.values():
    os.makedirs(os.path.join(EQUIPO_DIR, _name), exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'
    scene.unit_settings.scale_length = 1.0


def make_material(name, base_color, metallic=0.1, roughness=0.45, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = 0.5
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def create_mesh_obj(name, bm, col, mats_list=None, location=(0, 0, 0), smooth=False):
    mesh = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    link_obj(obj, col)
    if mats_list:
        for m in mats_list:
            obj.data.materials.append(m)
    return obj


def add_box(bm, size_x, size_y, size_z, center=(0, 0, 0)):
    mat = Matrix.Translation(center) @ Matrix.Diagonal((size_x, size_y, size_z, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_cylinder_y(bm, radius1, radius2, depth, segments=24, center=(0, 0, 0)):
    rot = Matrix.Rotation(math.radians(90.0), 4, 'X')
    mat = Matrix.Translation(center) @ rot
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
        matrix=mat,
    )


def add_cylinder_x(bm, radius, depth, segments=16, center=(0, 0, 0)):
    rot = Matrix.Rotation(math.radians(90.0), 4, 'Y')
    mat = Matrix.Translation(center) @ rot
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=depth,
        matrix=mat,
    )


def add_label(text, location, col, mat):
    curve = bpy.data.curves.new(name=f"Txt_{text}", type='FONT')
    curve.body = text
    curve.align_x = 'CENTER'
    curve.size = 0.018
    curve.extrude = 0.0015
    obj = bpy.data.objects.new(f"Label_{text}", curve)
    obj.location = location
    obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    obj.data.materials.append(mat)
    link_obj(obj, col)
    return obj


# ==============================================================================
# CONSTRUCTORES DE LOS 4 SISTEMAS DE ENSAMBLAJE
# ==============================================================================

def build_joint_01_twist(col, offset_x=0.0, mats=None):
    bm_f = bmesh.new()
    add_cylinder_y(bm_f, 0.024, 0.026, 0.016, segments=32, center=(0, 0.008, 0))
    add_cylinder_y(bm_f, 0.026, 0.022, 0.010, segments=32, center=(0, 0.021, 0))
    for k in range(3):
        ang = math.radians(k * 120.0 + 30.0)
        add_box(bm_f, 0.008, 0.014, 0.008, center=(math.cos(ang) * 0.025, 0.009, math.sin(ang) * 0.025))
    obj_f = create_mesh_obj("J01_TwistLock_Hembra", bm_f, col, [mats["steel_dark"]], (offset_x, 0.0, 0.0))

    bm_m = bmesh.new()
    add_cylinder_y(bm_m, 0.022, 0.024, 0.014, segments=32, center=(0, -0.017, 0))
    add_cylinder_y(bm_m, 0.016, 0.016, 0.018, segments=28, center=(0, -0.002, 0))
    for k in range(3):
        ang = math.radians(k * 120.0)
        add_box(bm_m, 0.007, 0.006, 0.007, center=(math.cos(ang) * 0.019, 0.003, math.sin(ang) * 0.019))
    obj_m = create_mesh_obj("J01_TwistLock_Macho", bm_m, col, [mats["accent_amber"]], (offset_x, -0.015, 0.0))
    return obj_f, obj_m


def build_joint_02_slide(col, offset_x=0.0, mats=None):
    bm_f = bmesh.new()
    add_box(bm_f, 0.042, 0.022, 0.056, center=(0, 0.011, 0))
    add_box(bm_f, 0.008, 0.016, 0.052, center=(-0.017, -0.004, 0))
    add_box(bm_f, 0.008, 0.016, 0.052, center=(0.017, -0.004, 0))
    add_box(bm_f, 0.018, 0.012, 0.008, center=(0, 0.004, 0.031))
    obj_f = create_mesh_obj("J02_SlideLock_Hembra", bm_f, col, [mats["steel_dark"]], (offset_x, 0.0, 0.0))

    bm_m = bmesh.new()
    add_box(bm_m, 0.038, 0.014, 0.052, center=(0, -0.022, 0))
    add_box(bm_m, 0.024, 0.016, 0.046, center=(0, -0.007, 0))
    add_box(bm_m, 0.029, 0.008, 0.040, center=(0, -0.004, 0))
    obj_m = create_mesh_obj("J02_SlideLock_Macho", bm_m, col, [mats["accent_cyan"]], (offset_x, -0.015, 0.0))
    return obj_f, obj_m


def build_joint_03_pin(col, offset_x=0.0, mats=None):
    bm_f = bmesh.new()
    add_box(bm_f, 0.038, 0.010, 0.050, center=(0, 0.005, 0))
    add_box(bm_f, 0.034, 0.016, 0.044, center=(0, 0.018, 0))
    add_cylinder_x(bm_f, 0.0045, 0.046, segments=16, center=(0, 0.014, 0.013))
    add_cylinder_x(bm_f, 0.0045, 0.046, segments=16, center=(0, 0.014, -0.013))
    obj_f = create_mesh_obj("J03_PinLock_Hembra", bm_f, col, [mats["steel_dark"]], (offset_x, 0.0, 0.0))

    bm_m = bmesh.new()
    add_box(bm_m, 0.038, 0.010, 0.050, center=(0, -0.018, 0))
    add_box(bm_m, 0.016, 0.024, 0.038, center=(0, -0.002, 0))
    obj_m = create_mesh_obj("J03_PinLock_Macho", bm_m, col, [mats["accent_green"]], (offset_x, -0.015, 0.0))
    return obj_f, obj_m


def build_joint_04_mag(col, offset_x=0.0, mats=None):
    bm_f = bmesh.new()
    add_cylinder_y(bm_f, 0.024, 0.026, 0.014, segments=8, center=(0, 0.011, 0))
    add_cylinder_y(bm_f, 0.014, 0.014, 0.006, segments=16, center=(0, 0.002, 0))
    obj_f = create_mesh_obj("J04_MagLock_Hembra", bm_f, col, [mats["steel_dark"]], (offset_x, 0.0, 0.0))

    bm_e = bmesh.new()
    add_cylinder_y(bm_e, 0.019, 0.019, 0.004, segments=24, center=(0, -0.004, 0))
    obj_e = create_mesh_obj("J04_MagLock_Campo", bm_e, col, [mats["emissive_blue"]], (offset_x, -0.006, 0.0))

    bm_m = bmesh.new()
    add_cylinder_y(bm_m, 0.026, 0.024, 0.014, segments=8, center=(0, -0.022, 0))
    add_cylinder_y(bm_m, 0.014, 0.014, 0.006, segments=16, center=(0, -0.013, 0))
    obj_m = create_mesh_obj("J04_MagLock_Macho", bm_m, col, [mats["accent_purple"]], (offset_x, -0.015, 0.0))
    return obj_f, obj_m, obj_e


def export_objects_glb(objects, filepath):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
    )


def build_template_enganches():
    reset_scene()
    mats = {
        "steel_dark": make_material("Mat_Steel_Dark", (0.12, 0.13, 0.16), metallic=0.82, roughness=0.35),
        "accent_amber": make_material("Mat_Accent_Amber", (0.85, 0.45, 0.08), metallic=0.65, roughness=0.32),
        "accent_cyan": make_material("Mat_Accent_Cyan", (0.10, 0.58, 0.72), metallic=0.65, roughness=0.32),
        "accent_green": make_material("Mat_Accent_Green", (0.20, 0.62, 0.30), metallic=0.55, roughness=0.38),
        "accent_purple": make_material("Mat_Accent_Purple", (0.45, 0.25, 0.75), metallic=0.70, roughness=0.28),
        "emissive_blue": make_material("Mat_Emissive_Blue", (0.10, 0.75, 1.0), metallic=0.1, roughness=0.2, emission=(0.15, 0.85, 1.0), emission_strength=3.5),
        "label": make_material("Mat_Label", (0.92, 0.94, 0.96), metallic=0.0, roughness=0.5),
    }

    configs = [
        ("01_TwistLock_Bayoneta", -0.24, "01 TWIST-LOCK", "joint_01_twist.glb", build_joint_01_twist),
        ("02_SlideLock_ColaMilano", -0.08, "02 SLIDE-LOCK", "joint_02_slide.glb", build_joint_02_slide),
        ("03_PinLock_DoblePasador", 0.08, "03 PIN-LOCK", "joint_03_pin.glb", build_joint_03_pin),
        ("04_MagLock_Magnetico", 0.24, "04 MAG-LOCK", "joint_04_mag.glb", build_joint_04_mag),
    ]

    for col_name, ox, label_txt, glb_name, builder in configs:
        col = get_or_create_collection(col_name)
        objs = builder(col, offset_x=0.0, mats=mats)
        export_objects_glb(list(objs), os.path.join(GLB_DIR, glb_name))
        for o in objs:
            o.location.x += ox
        add_label(label_txt, (ox, 0.0, 0.055), col, mats["label"])

    out_path = os.path.join(PLANTILLAS_DIR, "template_enganches.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print(f"[OK] Guardado {out_path}")


# ==============================================================================
# PLATANO BASE DIVIDIDO EN 3 PARTES COMPATIBLES (CULATA / CAMARA / CANON)
# ==============================================================================

def _banana_profile(u):
    """
    Devuelve (z_center, radius_x, radius_z) a lo largo de u in [0.0, 1.0].
    Cortes exactos en u=0.33 (Culata|Camara) y u=0.67 (Camara|Canon) con z=0 y r=0.026 m
    para que cualquier parte de cualquier integrante encaje sin salto.
    """
    z_arc = -0.26 * (u - 0.33) * (u - 0.67)

    if u < 0.08:
        t = u / 0.08
        r = 0.007 + 0.005 * t
    elif u < 0.20:
        t = (u - 0.08) / 0.12
        r = 0.012 + 0.014 * (t * t * (3 - 2 * t))
    elif u <= 0.80:
        bulge = 0.003 * math.sin(math.pi * (u - 0.33) / 0.34) if 0.33 <= u <= 0.67 else 0.0
        r = 0.026 + max(0.0, bulge)
    elif u < 0.94:
        t = (u - 0.80) / 0.14
        r = 0.026 * (1.0 - 0.65 * (t * t))
    else:
        t = (u - 0.94) / 0.06
        r = 0.0091 * (1.0 - 0.55 * t)

    return z_arc, r * 0.92, r * 1.05


def build_banana_segment(u_start, u_end, y_origin, total_len=0.72, rings=18, segs=20, stem_tip_end=None):
    """
    Construye un tramo solido del platano con seccion pentagonal redondeada.
    Material slots:
      0 = piel del platano
      1 = pulpa en los cortes (planos de union)
      2 = tallo / punta oscura
    """
    bm = bmesh.new()
    ring_verts = []

    for i in range(rings + 1):
        t = i / rings
        u = u_start + (u_end - u_start) * t
        y = u * total_len - y_origin
        zc, rx, rz = _banana_profile(u)
        verts = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            dist_to_cut = min(abs(u - 0.33), abs(u - 0.67))
            ridge_strength = min(1.0, dist_to_cut / 0.06) * 0.06
            mod = 1.0 + ridge_strength * math.cos(5.0 * ang)
            vx = math.cos(ang) * rx * mod
            vz = zc + math.sin(ang) * rz * mod
            verts.append(bm.verts.new((vx, y, vz)))
        ring_verts.append((u, verts))

    for i in range(rings):
        u_mid = 0.5 * (ring_verts[i][0] + ring_verts[i + 1][0])
        r0 = ring_verts[i][1]
        r1 = ring_verts[i + 1][1]
        mat_idx = 2 if (u_mid < 0.075 or u_mid > 0.945) else 0
        for j in range(segs):
            jn = (j + 1) % segs
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx

    f_start = bm.faces.new(list(reversed(ring_verts[0][1])))
    f_start.material_index = 2 if stem_tip_end == "start" else 1

    f_end = bm.faces.new(ring_verts[-1][1])
    f_end.material_index = 2 if stem_tip_end == "end" else 1

    return bm


def embed_navigator_ui():
    with open(NAV_UI_PATH, "r", encoding="utf-8") as fh:
        code = fh.read()
    txt = bpy.data.texts.new("arma_navigator_ui.py")
    txt.from_string(code)
    txt.use_module = True


def build_member_banana(idx, cfg):
    reset_scene()
    prefix = f"A0{idx}"

    mat_peel = make_material(f"{prefix}_Piel_Platano", cfg["peel_color"], metallic=0.02, roughness=0.42)
    mat_pulp = make_material(f"{prefix}_Pulpa_Corte", (0.95, 0.89, 0.70), metallic=0.0, roughness=0.68)
    mat_tip = make_material(f"{prefix}_Tallo_Punta", (0.14, 0.11, 0.06), metallic=0.0, roughness=0.82)
    mats = [mat_peel, mat_pulp, mat_tip]

    total_len = 0.72
    y_cut1 = 0.33 * total_len  # 0.2376 m (origen 0,0,0)
    y_cut2 = 0.67 * total_len  # 0.4824 m
    cam_len = y_cut2 - y_cut1  # 0.2448 m

    # 1. CULATA (u: 0.00 -> 0.33, origen local en el corte delantero Y=0)
    col_stock = get_or_create_collection(f"{prefix}_Culata")
    bm_s = build_banana_segment(0.0, 0.33, y_origin=y_cut1, total_len=total_len, stem_tip_end="start")
    obj_stock = create_mesh_obj(f"{prefix}_Culata_Mesh", bm_s, col_stock, mats, location=(0, 0, 0), smooth=True)

    # 2. CAMARA (u: 0.33 -> 0.67, origen local en Y=0, crece hacia +Y hasta cam_len)
    col_cam = get_or_create_collection(f"{prefix}_Camara")
    bm_c = build_banana_segment(0.33, 0.67, y_origin=y_cut1, total_len=total_len, stem_tip_end=None)
    obj_cam = create_mesh_obj(f"{prefix}_Camara_Mesh", bm_c, col_cam, mats, location=(0, 0, 0), smooth=True)

    socket_canon = bpy.data.objects.new("Socket_Canon", None)
    socket_canon.empty_display_type = 'ARROWS'
    socket_canon.empty_display_size = 0.04
    socket_canon.location = (0.0, cam_len, 0.0)
    socket_canon.parent = obj_cam
    link_obj(socket_canon, col_cam)

    # 3. CANON (u: 0.67 -> 1.00, origen local en el corte trasero Y=0)
    col_bar = get_or_create_collection(f"{prefix}_Canon")
    bm_b = build_banana_segment(0.67, 1.0, y_origin=y_cut2, total_len=total_len, stem_tip_end="end")
    obj_bar = create_mesh_obj(f"{prefix}_Canon_Mesh", bm_b, col_bar, mats, location=(0, 0, 0), smooth=True)

    # Exportar los 3 GLB con origen limpio en (0,0,0) para Three.js
    export_objects_glb([obj_stock], os.path.join(GLB_DIR, f"{prefix}_Culata.glb"))
    export_objects_glb([obj_cam, socket_canon], os.path.join(GLB_DIR, f"{prefix}_Camara.glb"))
    export_objects_glb([obj_bar], os.path.join(GLB_DIR, f"{prefix}_Canon.glb"))

    # En el archivo .blend individual dejamos el Canon acoplado en Socket_Canon (estado UNIDO)
    obj_bar.location = (0.0, cam_len, 0.0)

    # Incrustar script navegador UI (N > Arma) con auto-arranque
    embed_navigator_ui()

    blend_path = member_blend_path(idx)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[OK] {MEMBERS[idx].capitalize()} (A0{idx}): {blend_path} (platano 3 partes + UI navegador) + 3 GLBs")


def build_selector_master():
    """Crea plantillas/selector_master.blend vinculando (Linked Libraries) los 4 archivos del equipo."""
    reset_scene()
    master_col = get_or_create_collection("Selector_Vinculado")

    for idx in range(1, 5):
        src_blend = member_blend_path(idx)
        prefix = f"A0{idx}"
        with bpy.data.libraries.load(src_blend, link=True, relative=True) as (data_from, data_to):
            data_to.collections = [c for c in data_from.collections if c.startswith(prefix)]

        ox = (idx - 2.5) * 0.16
        for col in data_to.collections:
            inst = bpy.data.objects.new(f"Inst_{col.name}", None)
            inst.instance_type = 'COLLECTION'
            inst.instance_collection = col
            inst.location = (ox, 0.0, 0.0)
            link_obj(inst, master_col)

    out_path = os.path.join(PLANTILLAS_DIR, "selector_master.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print(f"[OK] Guardado {out_path} con Linked Libraries")


def main():
    build_template_enganches()

    members = [
        {"peel_color": (0.95, 0.78, 0.10)},  # Fran (A01): Platano amarillo clasico
        {"peel_color": (0.62, 0.80, 0.16)},  # Aurem (A02): Platano verde-lima
        {"peel_color": (0.92, 0.56, 0.12)},  # Olaia (A03): Platano dorado-ambar
        {"peel_color": (0.68, 0.24, 0.42)},  # Carles (A04): Platano rojo/morado tropical
    ]
    for i, cfg in enumerate(members, start=1):
        build_member_banana(i, cfg)

    build_selector_master()
    print("[DONE] Entorno Armas_Modulares (platanos 3 partes + UI navegador) generado.")


if __name__ == "__main__":
    main()
