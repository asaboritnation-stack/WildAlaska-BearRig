# -*- coding: utf-8 -*-
"""Reimporta el FBX y comprueba que llegan huesos, malla y las tres takes."""
import bpy, os

path = r"C:\Users\sabo_\Downloads\bear_rig\export\OSO_rig_locomocion.fbx"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=path)

print("\n===== FBX REIMPORTADO =====")
arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print("armatures:", [o.name for o in arms])
print("mallas   :", [(o.name, len(o.data.polygons)) for o in meshes])
for a in arms:
    bones = a.data.bones
    print(f"huesos   : {len(bones)}")
    ctrl = [b.name for b in bones if b.name.startswith(('ctrl', 'root', 'COG'))]
    print(f"  de control que sobrevivieron: {ctrl}")
    key = [b.name for b in bones if b.name in
           ('tarsus_L', 'backpaw_L', 'scapula_L', 'carpus_L', 'humerus_L')]
    print(f"  huesos clave presentes: {sorted(key)}")
for o in meshes:
    print(f"grupos de vertices en {o.name}: {len(o.vertex_groups)}")
print("acciones :", sorted(a.name for a in bpy.data.actions))
print("materiales:", [m.name for m in bpy.data.materials])
print("imagenes :", [i.name for i in bpy.data.images if i.size[0] > 0])
