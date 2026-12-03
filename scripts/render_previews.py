"""
Renderiza vistas previas de estudio en Blender 5.2 para:
  1. plantillas/template_enganches.blend -> renders/01_cuatro_enganches.png
  2. plantillas/selector_master.blend    -> renders/02_selector_master_blender.png
  3. equipo/integrante_01/arma_01.blend  -> renders/03_platano_unido.png (estado UNIDO)
  4. equipo/integrante_01/arma_01.blend  -> renders/04_platano_separado.png (estado SEPARADO)
"""

import os
import sys
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PLANTILLAS_DIR = os.path.join(ROOT, "plantillas")
EQUIPO_DIR = os.path.join(ROOT, "equipo")
RENDERS_DIR = os.path.join(ROOT, "renders")
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
os.makedirs(RENDERS_DIR, exist_ok=True)

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
import arma_navigator_ui


def setup_studio_and_render(blend_path, out_png, cam_loc, target_loc, lens=45.0, separate_state=None):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene

    if separate_state is not None:
        arma_navigator_ui._set_assembly_state(separate=separate_state)

    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = out_png

    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.04, 0.05, 0.07, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = lens
    cam_data.clip_start = 0.01
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = cam_loc
    direction = Vector(target_loc) - Vector(cam_loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    lights = [
        ("KeyLight", 'AREA', (0.7, -0.6, 0.8), 65.0, (1.0, 0.97, 0.93)),
        ("FillLight", 'AREA', (-0.8, -0.4, 0.4), 28.0, (0.75, 0.88, 1.0)),
        ("RimLight", 'AREA', (0.1, 0.9, 0.6), 42.0, (0.60, 0.85, 1.0)),
    ]
    for name, ltype, loc, energy, col in lights:
        ldata = bpy.data.lights.new(name, type=ltype)
        ldata.energy = energy
        ldata.color = col
        ldata.size = 0.6
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        ldir = Vector(target_loc) - Vector(loc)
        lobj.rotation_euler = ldir.to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lobj)

    bpy.ops.render.render(write_still=True)
    print(f"[OK] Render guardado: {out_png}")


def main():
    setup_studio_and_render(
        os.path.join(PLANTILLAS_DIR, "template_enganches.blend"),
        os.path.join(RENDERS_DIR, "01_cuatro_enganches.png"),
        cam_loc=(0.0, -0.86, 0.24),
        target_loc=(0.0, 0.0, 0.018),
        lens=42.0,
    )
    setup_studio_and_render(
        os.path.join(PLANTILLAS_DIR, "selector_master.blend"),
        os.path.join(RENDERS_DIR, "02_selector_master_blender.png"),
        cam_loc=(0.55, -0.82, 0.62),
        target_loc=(0.0, 0.10, 0.0),
        lens=36.0,
    )
    arma1 = os.path.join(EQUIPO_DIR, "integrante_01", "arma_01.blend")
    setup_studio_and_render(
        arma1,
        os.path.join(RENDERS_DIR, "03_platano_unido.png"),
        cam_loc=(0.82, -0.18, 0.28),
        target_loc=(0.0, 0.11, 0.0),
        lens=40.0,
        separate_state=False,
    )
    setup_studio_and_render(
        arma1,
        os.path.join(RENDERS_DIR, "04_platano_separado.png"),
        cam_loc=(1.05, -0.22, 0.34),
        target_loc=(0.0, 0.11, 0.0),
        lens=40.0,
        separate_state=True,
    )


if __name__ == "__main__":
    main()
