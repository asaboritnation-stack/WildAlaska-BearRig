# -*- coding: utf-8 -*-
"""Exporta el oso a FBX con las tres marchas como takes, listo para UE."""
import bpy, os

OUT = r"C:\Users\sabo_\Downloads\bear_rig\export"
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "OSO_rig_locomocion.fbx")

arm = bpy.data.objects["BEAR_RIG"]
bear = bpy.data.objects["black_bear"]

bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
bear.select_set(True)
bpy.context.view_layer.objects.active = arm

print("acciones a exportar:", [a.name for a in bpy.data.actions])

bpy.ops.export_scene.fbx(
    filepath=path,
    use_selection=True,
    object_types={'ARMATURE', 'MESH'},
    use_armature_deform_only=True,   # fuera controles IK: la animacion va horneada
    add_leaf_bones=False,            # UE no los quiere
    bake_anim=True,
    bake_anim_use_all_actions=True,  # una take por marcha
    bake_anim_use_nla_strips=False,
    bake_anim_simplify_factor=0.0,
    use_mesh_modifiers=False,        # malla base de 5.270 quads, sin subdividir
    mesh_smooth_type='FACE',
    axis_forward='-Z',
    axis_up='Y',
    global_scale=1.0,
    path_mode='COPY',
    embed_textures=True,
)
print("[FBX]", path, os.path.getsize(path) // 1024, "KB")
