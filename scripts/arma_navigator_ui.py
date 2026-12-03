"""
Panel interactivo 'Arma' (barra lateral N) incrustado en cada .blend individual.
Inspirado en el selector de triptico: permite navegar entre las 3 partes
(Culata, Camara, Canon), alternar entre vista UNIDA y SEPARADA, entrar en
Sculpt Mode con orbita sincronizada y exportar los 3 .glb para Three.js.
"""

import os
import bpy
from mathutils import Vector

_last_active_name = None
SEPARATION_DIST = 0.095  # 9.5 cm de separacion al pulsar Separar


def _detect_prefix():
    for col in bpy.data.collections:
        for suffix in ("_Culata", "_Camara", "_Canon"):
            if col.name.endswith(suffix):
                return col.name[: -len(suffix)]
    return "A01"


def _get_part_objects(prefix=None):
    prefix = prefix or _detect_prefix()
    stock = bpy.data.objects.get(f"{prefix}_Culata_Mesh")
    cam = bpy.data.objects.get(f"{prefix}_Camara_Mesh")
    barrel = bpy.data.objects.get(f"{prefix}_Canon_Mesh")
    socket = bpy.data.objects.get("Socket_Canon")
    return prefix, stock, cam, barrel, socket


def _world_bbox_center(obj):
    if obj is None:
        return Vector((0.0, 0.0, 0.0))
    if obj.type == 'MESH' and obj.bound_box:
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        return sum(corners, Vector((0.0, 0.0, 0.0))) / 8.0
    return obj.matrix_world.translation.copy()


def _is_separated():
    _, stock, _, _, _ = _get_part_objects()
    return bool(stock and abs(stock.location.y) > 0.01)


def _set_assembly_state(separate=False):
    _, stock, cam, barrel, socket = _get_part_objects()
    socket_y = socket.location.y if socket else 0.2448
    sep = SEPARATION_DIST if separate else 0.0

    if cam:
        cam.location = Vector((0.0, 0.0, 0.0))
    if stock:
        stock.location = Vector((0.0, -sep, 0.0))
    if barrel:
        barrel.location = Vector((0.0, socket_y + sep, 0.0))


def _focus_part(obj_name, enter_sculpt=False, isolate=False):
    obj = bpy.data.objects.get(obj_name)
    if not obj:
        return

    active = bpy.context.view_layer.objects.active
    if active and active.mode != 'OBJECT':
        try:
            bpy.ops.object.mode_set(mode='OBJECT')
        except Exception:
            pass

    _, stock, cam, barrel, _ = _get_part_objects()
    parts = [p for p in (stock, cam, barrel) if p is not None]

    for p in parts:
        p.hide_viewport = (isolate and p != obj)
        p.hide_select = False

    for o in bpy.context.view_layer.objects:
        o.select_set(False)

    obj.hide_viewport = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    if enter_sculpt and obj.type == 'MESH':
        obj.data.use_mirror_x = True
        try:
            bpy.ops.object.mode_set(mode='SCULPT')
        except Exception:
            pass

    center = _world_bbox_center(obj)
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                for s in a.spaces:
                    if s.type == 'VIEW_3D' and s.region_3d:
                        if s.region_3d.view_perspective == 'CAMERA':
                            s.region_3d.view_perspective = 'PERSP'
                        s.region_3d.view_location = center
                        s.region_3d.view_distance = 0.42


def auto_sync_active_part_timer():
    global _last_active_name
    try:
        active = bpy.context.view_layer.objects.active
        if active and active.name != _last_active_name:
            prev_name = _last_active_name
            _last_active_name = active.name
            if prev_name is not None and active.type == 'MESH':
                for o in bpy.context.view_layer.objects:
                    if o != active and o.select_get():
                        o.select_set(False)
                if not active.select_get():
                    active.select_set(True)
                center = _world_bbox_center(active)
                for w in bpy.context.window_manager.windows:
                    for a in w.screen.areas:
                        if a.type == 'VIEW_3D':
                            for s in a.spaces:
                                if s.type == 'VIEW_3D' and s.region_3d:
                                    s.region_3d.view_location = center
    except Exception:
        pass
    return 0.15


class ARMA_OT_toggle_assembly(bpy.types.Operator):
    bl_idname = "arma.toggle_assembly"
    bl_label = "Unir o Separar Partes"
    bl_description = "Alterna entre ver el arma toda junta (unida) o dividida en 3 partes (separada)"
    separate: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        _set_assembly_state(separate=self.separate)
        return {'FINISHED'}


class ARMA_OT_focus_part(bpy.types.Operator):
    bl_idname = "arma.focus_part"
    bl_label = "Navegar a Parte"
    bl_description = "Selecciona esta parte y centra la camara en ella"
    target_name: bpy.props.StringProperty()
    sculpt_mode: bpy.props.BoolProperty(default=False)
    isolate: bpy.props.BoolProperty(default=False)

    def execute(self, context):
        _focus_part(self.target_name, enter_sculpt=self.sculpt_mode, isolate=self.isolate)
        return {'FINISHED'}


class ARMA_OT_view_all(bpy.types.Operator):
    bl_idname = "arma.view_all"
    bl_label = "Ver Arma Completa"
    bl_description = "Muestra las 3 partes y encuadra el arma completa"

    def execute(self, context):
        active = context.view_layer.objects.active
        if active and active.mode != 'OBJECT':
            try:
                bpy.ops.object.mode_set(mode='OBJECT')
            except Exception:
                pass
        _, stock, cam, barrel, _ = _get_part_objects()
        parts = [p for p in (stock, cam, barrel) if p is not None]
        for p in parts:
            p.hide_viewport = False
        center = sum((_world_bbox_center(p) for p in parts), Vector((0, 0, 0))) / max(1, len(parts))
        for w in context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == 'VIEW_3D':
                    for s in a.spaces:
                        if s.type == 'VIEW_3D' and s.region_3d:
                            if s.region_3d.view_perspective == 'CAMERA':
                                s.region_3d.view_perspective = 'PERSP'
                            s.region_3d.view_location = center
                            s.region_3d.view_distance = 0.85
        return {'FINISHED'}


class ARMA_OT_export_glbs(bpy.types.Operator):
    bl_idname = "arma.export_glbs"
    bl_label = "Exportar mis 3 GLB (Web)"
    bl_description = "Exporta Culata, Camara y Canon a web/assets/glb/ con pivotes limpios en (0,0,0)"

    def execute(self, context):
        if not bpy.data.filepath:
            self.report({'WARNING'}, "Guarda el archivo .blend antes de exportar.")
            return {'CANCELLED'}

        was_sep = _is_separated()
        prefix, stock, cam, barrel, socket = _get_part_objects()
        root_dir = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), "..", ".."))
        glb_dir = os.path.join(root_dir, "web", "assets", "glb")
        os.makedirs(glb_dir, exist_ok=True)

        for o in (stock, cam, barrel):
            if o is not None:
                o.hide_viewport = False
                o.location = Vector((0.0, 0.0, 0.0))

        exports = [
            (f"{prefix}_Culata.glb", [stock]),
            (f"{prefix}_Camara.glb", [o for o in (cam, socket) if o is not None]),
            (f"{prefix}_Canon.glb", [barrel]),
        ]
        for fname, objs in exports:
            objs = [o for o in objs if o is not None]
            if not objs:
                continue
            bpy.ops.object.select_all(action='DESELECT')
            for o in objs:
                o.select_set(True)
            context.view_layer.objects.active = objs[0]
            bpy.ops.export_scene.gltf(
                filepath=os.path.join(glb_dir, fname),
                export_format='GLB',
                use_selection=True,
                export_yup=True,
                export_apply=True,
            )

        _set_assembly_state(separate=was_sep)
        self.report({'INFO'}, f"Exportados 3 GLB de {prefix} a web/assets/glb/")
        return {'FINISHED'}


class ARMA_PT_navigator_panel(bpy.types.Panel):
    bl_label = "Navegador Arma Modular"
    bl_idname = "ARMA_PT_navigator_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Arma"

    def draw(self, context):
        layout = self.layout
        prefix, stock, cam, barrel, _ = _get_part_objects()
        active = context.view_layer.objects.active
        act_name = active.name if active else "Ninguna"
        separated = _is_separated()

        box_st = layout.box()
        box_st.label(text=f"Modulo: {prefix} | {'SEPARADA' if separated else 'UNIDA'}", icon='MOD_BUILD')
        box_st.label(text=f"Activa: {act_name}", icon='OBJECT_DATA')

        box_assem = layout.box()
        box_assem.label(text="Ensamblaje en visor:", icon='LINKED')
        row = box_assem.row(align=True)
        row.scale_y = 1.45
        op_join = row.operator("arma.toggle_assembly", text="UNIR", icon='SNAP_ON', depress=not separated)
        op_join.separate = False
        op_sep = row.operator("arma.toggle_assembly", text="SEPARAR", icon='UNLINKED', depress=separated)
        op_sep.separate = True

        box_nav = layout.box()
        box_nav.label(text="Navegar por las 3 partes:", icon='SOLO_ON')
        parts = [
            ("1. Culata", f"{prefix}_Culata_Mesh"),
            ("2. Camara", f"{prefix}_Camara_Mesh"),
            ("3. Canon",  f"{prefix}_Canon_Mesh"),
        ]
        for label, obj_nm in parts:
            is_curr = (act_name == obj_nm)
            row_p = box_nav.row(align=True)
            row_p.scale_y = 1.3
            op = row_p.operator(
                "arma.focus_part",
                text=label,
                icon='RADIOBUT_ON' if is_curr else 'MESH_CAPSULE',
                depress=is_curr,
            )
            op.target_name = obj_nm
            op.sculpt_mode = False
            op.isolate = False

            op_sc = row_p.operator("arma.focus_part", text="", icon='SCULPTMODE_HLT')
            op_sc.target_name = obj_nm
            op_sc.sculpt_mode = True
            op_sc.isolate = False

            op_iso = row_p.operator("arma.focus_part", text="", icon='HIDE_OFF')
            op_iso.target_name = obj_nm
            op_iso.sculpt_mode = False
            op_iso.isolate = True

        layout.separator()
        col_all = layout.column(align=True)
        col_all.scale_y = 1.3
        col_all.operator("arma.view_all", text="Ver Arma Completa (3 Partes)", icon='VIEWZOOM')
        col_all.operator("arma.export_glbs", text="Exportar mis 3 GLB (Three.js)", icon='EXPORT')


CLASSES = (
    ARMA_OT_toggle_assembly,
    ARMA_OT_focus_part,
    ARMA_OT_view_all,
    ARMA_OT_export_glbs,
    ARMA_PT_navigator_panel,
)


def register():
    for cls in CLASSES:
        try:
            bpy.utils.register_class(cls)
        except Exception:
            pass
    if not bpy.app.timers.is_registered(auto_sync_active_part_timer):
        bpy.app.timers.register(auto_sync_active_part_timer, persistent=True)


if __name__ == "__main__":
    register()
