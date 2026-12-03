"""
Captura la secuencia tutorial completa de la interfaz real de Blender 5.2
(panel N > Arma en arma_fran.blend) sin popups de seguridad, con calibracion
automatica de botones y orbita suave de camara para humanos.

Uso obligatorio con -y (--enable-autoexec) y --enable-event-simulate:
  blender.exe -y --enable-event-simulate --window-geometry 0 0 1920 1080 equipo/fran/arma_fran.blend --python scripts/record_ui_gif.py
"""

import glob
import json
import math
import os
import sys
import bpy
from mathutils import Euler, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
FRAMES_DIR = os.path.join(ROOT, "renders", "gif_frames")
CAL_DIR = os.path.join(FRAMES_DIR, "cal")
RAW_DIR = os.path.join(FRAMES_DIR, "raw")
os.makedirs(CAL_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
import arma_navigator_ui

if not hasattr(bpy.types, "ARMA_PT_navigator_panel"):
    arma_navigator_ui.register()

FPS_MULT = 2
FPS = 12 * FPS_MULT
TOTAL_FRAMES = 256 * FPS_MULT
PITCH_RAD = math.radians(66.0)
YAW_STEP = 0.042 / FPS_MULT

# Timeline de 8 pasos explicativos + eventos exactos de clic
STEPS = [
    {
        "step_id": 1,
        "start": 0 * FPS_MULT,
        "end": 26 * FPS_MULT - 1,
        "badge": "PASO 1 / 8",
        "title": "Panel N > Arma",
        "subtitle": "Abre arma_<tu_nombre>.blend y pulsa N: el plátano base arranca unido y listo.",
    },
    {
        "step_id": 2,
        "start": 26 * FPS_MULT,
        "end": 60 * FPS_MULT - 1,
        "badge": "PASO 2 / 8",
        "title": "Clic en SEPARAR",
        "subtitle": "Separa las 3 partes 9,5 cm para modelar cada corte con comodidad.",
    },
    {
        "step_id": 3,
        "start": 60 * FPS_MULT,
        "end": 92 * FPS_MULT - 1,
        "badge": "PASO 3 / 8",
        "title": "1. Culata",
        "subtitle": "Salta al módulo trasero y centra automáticamente la cámara y la órbita.",
    },
    {
        "step_id": 4,
        "start": 92 * FPS_MULT,
        "end": 124 * FPS_MULT - 1,
        "badge": "PASO 4 / 8",
        "title": "2. Cámara",
        "subtitle": "Pasa al cuerpo central, donde va el punto de unión Socket_Canon.",
    },
    {
        "step_id": 5,
        "start": 124 * FPS_MULT,
        "end": 156 * FPS_MULT - 1,
        "badge": "PASO 5 / 8",
        "title": "3. Cañón",
        "subtitle": "Enfoca el módulo delantero manteniendo alineado el eje de montaje.",
    },
    {
        "step_id": 6,
        "start": 156 * FPS_MULT,
        "end": 198 * FPS_MULT - 1,
        "badge": "PASO 6 / 8",
        "title": "Aislar y Sculpt rápido",
        "subtitle": "El icono ojo aísla la pieza; el pincel entra directo a Sculpt con simetría X.",
    },
    {
        "step_id": 7,
        "start": 198 * FPS_MULT,
        "end": 228 * FPS_MULT - 1,
        "badge": "PASO 7 / 8",
        "title": "Ver Completa y UNIR",
        "subtitle": "Muestra todo y vuelve a encajar las 3 partes exactas para revisar el arma.",
    },
    {
        "step_id": 8,
        "start": 228 * FPS_MULT,
        "end": 256 * FPS_MULT - 1,
        "badge": "PASO 8 / 8",
        "title": "Exportar a la Web (Three.js)",
        "subtitle": "Un clic guarda A01_Culata, A01_Camara y A01_Canon (.glb) listos para el visor.",
        "toast": "Exportados: A01_Culata.glb · A01_Camara.glb · A01_Canon.glb",
        "toast_start": 238 * FPS_MULT,
        "toast_end": 256 * FPS_MULT - 1,
    },
]

CLICK_EVENTS = [
    {"frame": 36 * FPS_MULT, "button": "SEPARAR", "label": "SEPARAR"},
    {"frame": 70 * FPS_MULT, "button": "culata", "label": "1. Culata"},
    {"frame": 102 * FPS_MULT, "button": "camara", "label": "2. Camara"},
    {"frame": 134 * FPS_MULT, "button": "canon", "label": "3. Canon"},
    {"frame": 166 * FPS_MULT, "button": "camara_isolate", "label": "Aislar"},
    {"frame": 184 * FPS_MULT, "button": "camara_sculpt", "label": "Sculpt"},
    {"frame": 205 * FPS_MULT, "button": "view_all", "label": "Ver Arma Completa"},
    {"frame": 215 * FPS_MULT, "button": "UNIR", "label": "UNIR"},
    {"frame": 237 * FPS_MULT, "button": "export_glbs", "label": "Exportar GLB"},
]

CAL_STATES = [
    ("cal_unir.png", False, None),
    ("cal_sep.png", True, None),
    ("cal_culata.png", False, "A01_Culata_Mesh"),
    ("cal_camara.png", False, "A01_Camara_Mesh"),
    ("cal_canon.png", False, "A01_Canon_Mesh"),
]

_state = {
    "phase": "setup_0",
    "cal_idx": 0,
    "cal_wait": False,
    "frame": 0,
    "yaw": math.radians(50.0),
    "cam_loc": Vector((0.0, 0.24, -0.015)),
    "cam_dist": 0.80,
    "target_loc": Vector((0.0, 0.24, -0.015)),
    "target_dist": 0.80,
    "ui_region": None,
    "win_w": 1920,
    "win_h": 1080,
    "tab_scan_offsets": list(range(360, 905, 26)),
    "tab_scan_idx": 0,
}


def _clean_dir_pngs(folder):
    for p in glob.glob(os.path.join(folder, "*.png")):
        try:
            os.remove(p)
        except OSError:
            pass


def _get_view3d():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                space = a.spaces.active
                ui_reg = next((r for r in a.regions if r.type == 'UI'), None)
                return w, a, space, ui_reg
    return None, None, None, None


def _clear_selection():
    active = bpy.context.view_layer.objects.active
    if active and active.mode != 'OBJECT':
        try:
            bpy.ops.object.mode_set(mode='OBJECT')
        except Exception:
            pass
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None


def _apply_cal_state(separate, target_name):
    _clear_selection()
    bpy.ops.arma.toggle_assembly(separate=separate)
    for prefix_name in ("A01_Culata_Mesh", "A01_Camara_Mesh", "A01_Canon_Mesh"):
        obj = bpy.data.objects.get(prefix_name)
        if obj:
            obj.hide_viewport = False
    if target_name:
        obj = bpy.data.objects.get(target_name)
        if obj:
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
    bpy.ops.arma.view_all()


def _set_camera_direct(space, loc, dist, yaw):
    if space and space.region_3d:
        if space.region_3d.view_perspective == 'CAMERA':
            space.region_3d.view_perspective = 'PERSP'
        space.region_3d.view_location = loc
        space.region_3d.view_distance = dist
        space.region_3d.view_rotation = Euler((PITCH_RAD, 0.0, yaw), 'XYZ').to_quaternion()


def _run_frame_action(frame, space):
    full_offset = Vector((0.0, 0.0, -0.015))
    if frame == 36 * FPS_MULT:
        _clear_selection()
        bpy.ops.arma.toggle_assembly(separate=True)
        bpy.ops.arma.view_all()
        _state["target_loc"] = space.region_3d.view_location.copy() + full_offset
        _state["target_dist"] = 0.96
    elif frame == 70 * FPS_MULT:
        bpy.ops.arma.focus_part(target_name="A01_Culata_Mesh", sculpt_mode=False, isolate=False)
        _state["target_loc"] = space.region_3d.view_location.copy()
        _state["target_dist"] = 0.44
    elif frame == 102 * FPS_MULT:
        bpy.ops.arma.focus_part(target_name="A01_Camara_Mesh", sculpt_mode=False, isolate=False)
        _state["target_loc"] = space.region_3d.view_location.copy()
        _state["target_dist"] = 0.44
    elif frame == 134 * FPS_MULT:
        bpy.ops.arma.focus_part(target_name="A01_Canon_Mesh", sculpt_mode=False, isolate=False)
        _state["target_loc"] = space.region_3d.view_location.copy()
        _state["target_dist"] = 0.44
    elif frame == 166 * FPS_MULT:
        bpy.ops.arma.focus_part(target_name="A01_Camara_Mesh", sculpt_mode=False, isolate=True)
        _state["target_loc"] = space.region_3d.view_location.copy()
        _state["target_dist"] = 0.42
    elif frame == 184 * FPS_MULT:
        bpy.ops.arma.focus_part(target_name="A01_Camara_Mesh", sculpt_mode=True, isolate=False)
        space.show_region_toolbar = True
        _state["target_loc"] = space.region_3d.view_location.copy()
        _state["target_dist"] = 0.42
    elif frame == 205 * FPS_MULT:
        space.show_region_toolbar = False
        bpy.ops.arma.view_all()
        _state["target_loc"] = space.region_3d.view_location.copy() + full_offset
        _state["target_dist"] = 0.92
    elif frame == 215 * FPS_MULT:
        _clear_selection()
        bpy.ops.arma.toggle_assembly(separate=False)
        bpy.ops.arma.view_all()
        _state["target_loc"] = space.region_3d.view_location.copy() + full_offset
        _state["target_dist"] = 0.80
    elif frame == 237 * FPS_MULT:
        bpy.ops.arma.export_glbs()
        _clear_selection()


def _write_metadata():
    meta = {
        "width": _state["win_w"],
        "height": _state["win_h"],
        "fps": FPS,
        "total_frames": TOTAL_FRAMES,
        "ui_region": _state["ui_region"],
        "steps": STEPS,
        "click_events": CLICK_EVENTS,
        "calibration_dir": CAL_DIR,
        "raw_dir": RAW_DIR,
    }
    meta_path = os.path.join(FRAMES_DIR, "metadata.json")
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, ensure_ascii=False)
    print(f"[OK] metadata.json escrito en {meta_path}")


def _tick():
    w, a, space, ui_reg = _get_view3d()
    if not w or not a or not space:
        return 0.2

    phase = _state["phase"]

    if phase == "setup_0":
        _clean_dir_pngs(CAL_DIR)
        _clean_dir_pngs(RAW_DIR)
        bpy.context.preferences.use_preferences_save = False
        bpy.context.preferences.view.ui_scale = 0.80
        if len(w.screen.areas) > 1:
            with bpy.context.temp_override(window=w, area=a):
                bpy.ops.screen.screen_full_area(use_hide_panels=False)
        _state["phase"] = "setup_1"
        return 0.4

    if phase == "setup_1":
        if not hasattr(bpy.types, "ARMA_PT_navigator_panel"):
            arma_navigator_ui.register()
        space.show_region_ui = True
        space.show_region_toolbar = False
        space.shading.type = 'MATERIAL'
        if hasattr(space.shading, "studiolight_background_alpha"):
            space.shading.studiolight_background_alpha = 0.0
        space.overlay.show_floor = True
        space.overlay.show_axis_x = True
        space.overlay.show_axis_y = True
        space.overlay.show_relationship_lines = False
        if ui_reg and ui_reg.active_panel_category != "Arma":
            try:
                ui_reg.active_panel_category = "Arma"
            except Exception:
                pass
        if ui_reg and ui_reg.active_panel_category != "Arma":
            _state["tab_scan_idx"] = 0
            _state["phase"] = "setup_scan"
            return 0.2
        _state["phase"] = "setup_2"
        return 0.35

    if phase == "setup_scan":
        if ui_reg and ui_reg.active_panel_category == "Arma":
            _state["phase"] = "setup_2"
            return 0.25
        idx = _state["tab_scan_idx"]
        offsets = _state["tab_scan_offsets"]
        if not ui_reg or idx >= len(offsets):
            _state["phase"] = "setup_2"
            return 0.1
        cx = int(ui_reg.x + ui_reg.width - 14)
        cy = int(w.height - offsets[idx])
        if 20 < cy < w.height - 20:
            w.event_simulate(type='MOUSEMOVE', value='NOTHING', x=cx, y=cy)
            w.event_simulate(type='LEFTMOUSE', value='PRESS', x=cx, y=cy)
            w.event_simulate(type='LEFTMOUSE', value='RELEASE', x=cx, y=cy)
        _state["tab_scan_idx"] += 1
        return 0.12

    if phase == "setup_2":
        if ui_reg:
            print(f"[INFO] active_panel_category = {ui_reg.active_panel_category}")
            if ui_reg.active_panel_category != "Arma":
                raise RuntimeError(f"No se pudo activar la pestana Arma (actual={ui_reg.active_panel_category})")
        _state["win_w"] = w.width
        _state["win_h"] = w.height
        if ui_reg:
            _state["ui_region"] = {
                "x0": int(ui_reg.x),
                "y0": int(w.height - (ui_reg.y + ui_reg.height)),
                "x1": int(ui_reg.x + ui_reg.width),
                "y1": int(w.height - ui_reg.y),
            }
            print(f"[INFO] ui_region = {_state['ui_region']} (win={w.width}x{w.height})")

        # Preparar primer estado de calibracion
        fname, sep, tgt = CAL_STATES[0]
        _apply_cal_state(sep, tgt)
        _set_camera_direct(space, Vector((0.0, 0.24, -0.015)), 0.80, _state["yaw"])
        a.tag_redraw()
        _state["phase"] = "calibrate"
        _state["cal_idx"] = 0
        _state["cal_wait"] = True
        return 0.25

    if phase == "calibrate":
        idx = _state["cal_idx"]
        fname, sep, tgt = CAL_STATES[idx]
        if not _state["cal_wait"]:
            _apply_cal_state(sep, tgt)
            _set_camera_direct(space, Vector((0.0, 0.24, -0.015)), 0.80, _state["yaw"])
            a.tag_redraw()
            _state["cal_wait"] = True
            return 0.18

        cal_path = os.path.join(CAL_DIR, fname)
        with bpy.context.temp_override(window=w, area=a):
            bpy.ops.screen.screenshot(filepath=cal_path)
        print(f"[CAL] {fname}")
        _state["cal_wait"] = False
        _state["cal_idx"] += 1
        if _state["cal_idx"] >= len(CAL_STATES):
            # Restaurar estado inicial limpio para el frame 0
            _apply_cal_state(False, None)
            _state["cam_loc"] = space.region_3d.view_location.copy() + Vector((0.0, 0.0, -0.015))
            _state["cam_dist"] = 0.80
            _state["target_loc"] = _state["cam_loc"].copy()
            _state["target_dist"] = 0.80
            _set_camera_direct(space, _state["cam_loc"], _state["cam_dist"], _state["yaw"])
            a.tag_redraw()
            _state["phase"] = "wait_record"
            return 0.25
        return 0.05

    if phase == "wait_record":
        _state["phase"] = "record"
        return 0.15

    # Fase de grabacion principal
    frame = _state["frame"]
    with bpy.context.temp_override(window=w, area=a):
        _run_frame_action(frame, space)

    _state["cam_loc"] = _state["cam_loc"].lerp(_state["target_loc"], 0.15)
    _state["cam_dist"] = _state["cam_dist"] + (_state["target_dist"] - _state["cam_dist"]) * 0.15
    _state["yaw"] += YAW_STEP
    _set_camera_direct(space, _state["cam_loc"], _state["cam_dist"], _state["yaw"])
    a.tag_redraw()

    frame_path = os.path.join(RAW_DIR, f"frame_{frame:04d}.png")
    with bpy.context.temp_override(window=w, area=a):
        bpy.ops.screen.screenshot(filepath=frame_path)

    if frame % 64 == 0 or frame == TOTAL_FRAMES - 1:
        print(f"[REC] frame {frame}/{TOTAL_FRAMES - 1}")

    _state["frame"] += 1
    if _state["frame"] >= TOTAL_FRAMES:
        _write_metadata()
        bpy.ops.wm.quit_blender()
        return None
    return 0.04


bpy.app.timers.register(_tick, first_interval=1.0)
