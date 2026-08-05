# -*- coding: utf-8 -*-
import bpy, os, importlib.util

HERE = r"C:\Users\sabo_\AppData\Local\Temp\claude\C--Users-sabo-\c8506bbb-8257-4d85-8aa0-9959bcae23ad\scratchpad"
spec = importlib.util.spec_from_file_location("setup_scene", os.path.join(HERE, "setup_scene.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)

OUT = r"C:\Users\sabo_\Downloads\bear_rig\check_gaits"
os.makedirs(OUT, exist_ok=True)

GAITS = [("OSO_Caminar", 1.000, 40, [6, 20, 34]),
         ("OSO_Trotar",  1.300, 24, [3, 11, 19]),
         ("OSO_Galopar", 0.975, 18, [2, 8, 14])]

S.build_ground(); S.build_lights()
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
sh.show_shadows = True; sh.shadow_intensity = 0.30
sh.show_cavity = True; sh.cavity_type = 'BOTH'
scn.display.render_aa = '8'
scn.render.resolution_x, scn.render.resolution_y = 540, 400

bear = bpy.data.objects['black_bear']
for m in bear.data.materials:
    if m:
        m.diffuse_color = (0.22, 0.20, 0.19, 1.0)

arm = bpy.data.objects["BEAR_RIG"]
cam = S.build_camera("tres")

for name, stride, cycle, frames in GAITS:
    act = bpy.data.actions.get(name)
    ad = arm.animation_data
    ad.action = act
    if hasattr(ad, "action_slot"):
        s = list(act.slots)
        if s:
            ad.action_slot = s[0]
    for f in frames:
        scn.frame_set(f)
        cam.location = (4.4, -3.4 - stride * (f - 1) / float(cycle), 1.55)
        scn.render.filepath = os.path.join(OUT, f"{name}_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
        print(">>>", name, f)
print("LISTO")
