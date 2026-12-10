"""
Aplica o retira el Skin de Grafiti Vandalizado en Spray ("THIS WEAPON KILLS ICONS")
en cualquier archivo .blend del equipo o sobre selector_master.blend.

Importa (append) el Node Group NG_Skin_Grafiti_Spray y la coleccion de proyectores
96_Skin_Grafiti_Proyectores desde equipo/fran/arma_fran.blend y los conecta de forma
no destructiva a los materiales de la escena.

Uso:
  blender --background equipo/aurem/arma_aurem.blend --python scripts/apply_grafiti_skin.py
  blender --background equipo/aurem/arma_aurem.blend --python scripts/apply_grafiti_skin.py -- --save
  blender --background equipo/aurem/arma_aurem.blend --python scripts/apply_grafiti_skin.py -- --remove --save
"""
import os
import sys
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SOURCE_BLEND = os.path.join(ROOT, "equipo", "fran", "arma_fran.blend")
NG_NAME = "NG_Skin_Grafiti_Spray"
COL_NAME = "96_Skin_Grafiti_Proyectores"
SKIP_MATS = {"Mat_Blockout_Arcilla", "Mat_Ref_Guias", "A01_Interior_Canon"}


def remove_skin():
    """Restaura conexiones originales de materiales y elimina los nodos/proyectores del skin."""
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            m_grime = nt.nodes.get("Mix_Skin_Grime")
            m_spray = nt.nodes.get("Mix_Skin_Spray")
            first_bc = m_grime or m_spray
            if first_bc:
                for lk in list(bsdf.inputs["Base Color"].links):
                    nt.links.remove(lk)
                if first_bc.inputs["A"].is_linked:
                    nt.links.new(first_bc.inputs["A"].links[0].from_socket, bsdf.inputs["Base Color"])
                else:
                    bsdf.inputs["Base Color"].default_value = tuple(first_bc.inputs["A"].default_value)

            m_rough = nt.nodes.get("Mix_Skin_Rough")
            if m_rough:
                for lk in list(bsdf.inputs["Roughness"].links):
                    nt.links.remove(lk)
                if m_rough.inputs["A"].is_linked:
                    nt.links.new(m_rough.inputs["A"].links[0].from_socket, bsdf.inputs["Roughness"])
                else:
                    bsdf.inputs["Roughness"].default_value = float(m_rough.inputs["A"].default_value)

            m_metal = nt.nodes.get("Mix_Skin_Metal")
            if m_metal:
                for lk in list(bsdf.inputs["Metallic"].links):
                    nt.links.remove(lk)
                if m_metal.inputs["A"].is_linked:
                    nt.links.new(m_metal.inputs["A"].links[0].from_socket, bsdf.inputs["Metallic"])
                else:
                    bsdf.inputs["Metallic"].default_value = float(m_metal.inputs["A"].default_value)

        for n in list(nt.nodes):
            if n.name.startswith(("Mix_Skin_", "Skin_Grafiti_Node", "Math_Skin_")):
                nt.nodes.remove(n)

    col = bpy.data.collections.get(COL_NAME)
    if col is not None:
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        if col.name in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.unlink(col)
        bpy.data.collections.remove(col)


def _ensure_skin_assets():
    ng = bpy.data.node_groups.get(NG_NAME)
    col = bpy.data.collections.get(COL_NAME)
    if ng is not None and col is not None:
        return ng

    if not os.path.exists(SOURCE_BLEND):
        raise FileNotFoundError(f"No se encuentra el archivo fuente {SOURCE_BLEND}")

    with bpy.data.libraries.load(SOURCE_BLEND, link=False) as (data_from, data_to):
        if ng is None and NG_NAME in data_from.node_groups:
            data_to.node_groups = [NG_NAME]
        if col is None and COL_NAME in data_from.collections:
            data_to.collections = [COL_NAME]

    col = bpy.data.collections.get(COL_NAME)
    if col is not None and col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    return bpy.data.node_groups.get(NG_NAME)


def _inject_into_material(mat, ng, intensity=1.0):
    if not mat.node_tree or mat.library is not None:
        return False
    nt = mat.node_tree
    if nt.nodes.get("Skin_Grafiti_Node") is not None:
        return False
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return False

    skin_node = nt.nodes.new("ShaderNodeGroup")
    skin_node.name = "Skin_Grafiti_Node"
    skin_node.node_tree = ng
    skin_node.location = (bsdf.location.x - 620, bsdf.location.y - 360)
    skin_node.inputs["Intensidad_Skin"].default_value = intensity

    mix_grime = nt.nodes.new("ShaderNodeMix")
    mix_grime.name = "Mix_Skin_Grime"
    mix_grime.data_type = 'RGBA'
    mix_grime.location = (bsdf.location.x - 360, bsdf.location.y + 120)
    mix_grime.inputs["B"].default_value = (0.004, 0.0038, 0.003, 1.0)
    bc_in = bsdf.inputs["Base Color"]
    if bc_in.is_linked:
        nt.links.new(bc_in.links[0].from_socket, mix_grime.inputs["A"])
    else:
        mix_grime.inputs["A"].default_value = tuple(bc_in.default_value)
    nt.links.new(skin_node.outputs["Grime_Mask"], mix_grime.inputs["Factor"])

    mix_spray = nt.nodes.new("ShaderNodeMix")
    mix_spray.name = "Mix_Skin_Spray"
    mix_spray.data_type = 'RGBA'
    mix_spray.location = (bsdf.location.x - 160, bsdf.location.y + 120)
    nt.links.new(mix_grime.outputs["Result"], mix_spray.inputs["A"])
    nt.links.new(skin_node.outputs["Spray_Color"], mix_spray.inputs["B"])
    nt.links.new(skin_node.outputs["Spray_Mask"], mix_spray.inputs["Factor"])
    nt.links.new(mix_spray.outputs["Result"], bc_in)

    grime_r = nt.nodes.new("ShaderNodeMath")
    grime_r.name = "Math_Skin_GrimeRough"
    grime_r.operation = 'MULTIPLY'
    grime_r.use_clamp = True
    grime_r.inputs[1].default_value = 0.65
    grime_r.location = (bsdf.location.x - 520, bsdf.location.y - 160)
    nt.links.new(skin_node.outputs["Grime_Mask"], grime_r.inputs[0])

    math_r = nt.nodes.new("ShaderNodeMath")
    math_r.name = "Math_Skin_RoughMask"
    math_r.operation = 'MAXIMUM'
    math_r.use_clamp = True
    math_r.location = (bsdf.location.x - 360, bsdf.location.y - 120)
    nt.links.new(skin_node.outputs["Spray_Mask"], math_r.inputs[0])
    nt.links.new(grime_r.outputs["Value"], math_r.inputs[1])

    mix_rough = nt.nodes.new("ShaderNodeMix")
    mix_rough.name = "Mix_Skin_Rough"
    mix_rough.data_type = 'FLOAT'
    mix_rough.location = (bsdf.location.x - 160, bsdf.location.y - 120)
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        nt.links.new(r_in.links[0].from_socket, mix_rough.inputs["A"])
    else:
        mix_rough.inputs["A"].default_value = float(r_in.default_value)
    nt.links.new(skin_node.outputs["Roughness_Target"], mix_rough.inputs["B"])
    nt.links.new(math_r.outputs["Value"], mix_rough.inputs["Factor"])
    nt.links.new(mix_rough.outputs["Result"], r_in)

    mix_metal = nt.nodes.new("ShaderNodeMix")
    mix_metal.name = "Mix_Skin_Metal"
    mix_metal.data_type = 'FLOAT'
    mix_metal.location = (bsdf.location.x - 160, bsdf.location.y - 280)
    m_in = bsdf.inputs["Metallic"]
    if m_in.is_linked:
        nt.links.new(m_in.links[0].from_socket, mix_metal.inputs["A"])
    else:
        mix_metal.inputs["A"].default_value = float(m_in.default_value)
    mix_metal.inputs["B"].default_value = 0.0
    nt.links.new(skin_node.outputs["Spray_Mask"], mix_metal.inputs["Factor"])
    nt.links.new(mix_metal.outputs["Result"], m_in)
    return True


def apply_skin(intensity=1.0, make_local_linked=False):
    ng = _ensure_skin_assets()
    if ng is None:
        raise RuntimeError(f"No se pudo cargar {NG_NAME} desde {SOURCE_BLEND}")

    if make_local_linked:
        for mat in list(bpy.data.materials):
            if mat.library is not None and mat.name not in SKIP_MATS:
                mat.make_local()

    applied = 0
    for mat in bpy.data.materials:
        if mat.name in SKIP_MATS or mat.name.startswith("M_"):
            continue
        if _inject_into_material(mat, ng, intensity=intensity):
            applied += 1
            print(f"[SKIN] Aplicado a {mat.name}")
    return applied


def main():
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else []
    do_remove = "--remove" in args
    do_save = "--save" in args
    do_local = "--make-local" in args

    if do_remove:
        remove_skin()
        print("[OK] Skin Grafiti retirado.")
    else:
        n = apply_skin(intensity=1.0, make_local_linked=do_local)
        print(f"[OK] Skin Grafiti aplicado a {n} materiales.")

    if do_save and bpy.data.filepath:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
        print(f"[OK] Guardado {bpy.data.filepath}")


if __name__ == "__main__":
    main()
