# -*- coding: utf-8 -*-
import bpy, os, math, importlib.util

HERE = r"C:\Users\sabo_\AppData\Local\Temp\claude\C--Users-sabo-\c8506bbb-8257-4d85-8aa0-9959bcae23ad\scratchpad"
spec = importlib.util.spec_from_file_location("setup_scene", os.path.join(HERE, "setup_scene.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)

OUT = r"C:\Users\sabo_\Downloads\bear_rig\video"
os.makedirs(OUT, exist_ok=True)

# (accion, frames, zancada, ciclo)
GAITS = [("OSO_Caminar", 80, 1.000, 40),
         ("OSO_Trotar",  72, 1.300, 24),
         ("OSO_Galopar", 54, 0.975, 18)]

S.build_ground(); S.build_lights()
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
sh.show_shadows = True; sh.shadow_intensity = 0.30
sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.curvature_ridge_factor = 0.9; sh.curvature_valley_factor = 0.9
scn.display.render_aa = '8'

bear = bpy.data.objects['black_bear']
for m in bear.data.materials:
    if m:
        m.diffuse_color = (0.22, 0.20, 0.19, 1.0)

arm = bpy.data.objects["BEAR_RIG"]


def assign(act):
    ad = arm.animation_data
    ad.action = act
    if hasattr(ad, "action_slot"):
        s = list(act.slots)
        if s:
            ad.action_slot = s[0]


for name, nframes, stride, cycle in GAITS:
    act = bpy.data.actions.get(name)
    if act is None:
        print("!! falta", name); continue
    assign(act)
    scn.frame_start, scn.frame_end = 1, nframes

    cam = S.build_camera("tres")
    for f in range(1, nframes + 1):
        dy = -stride * (f - 1) / float(cycle)
        cam.location = (4.4, -3.4 + dy, 1.55)
        cam.keyframe_insert("location", frame=f)

    scn.render.resolution_x, scn.render.resolution_y = 840, 620
    scn.render.resolution_percentage = 100
    scn.render.image_settings.media_type = 'VIDEO'
    scn.render.image_settings.file_format = 'FFMPEG'
    scn.render.ffmpeg.format = 'MPEG4'
    scn.render.ffmpeg.codec = 'H264'
    scn.render.ffmpeg.constant_rate_factor = 'HIGH'
    out = os.path.join(OUT, f"{name.lower()}.mp4")
    scn.render.filepath = out
    print(f">>>> {name}: {nframes} frames")
    bpy.ops.render.render(animation=True)
    cam.animation_data_clear()
    print(f">>>> HECHO {out}")

print("PLAYBLASTS LISTOS")
