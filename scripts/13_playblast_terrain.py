# -*- coding: utf-8 -*-
"""Playblast sobre terreno irregular."""
import bpy, os, math, importlib.util

HERE = r"C:\Users\sabo_\AppData\Local\Temp\claude\C--Users-sabo-\c8506bbb-8257-4d85-8aa0-9959bcae23ad\scratchpad"
spec = importlib.util.spec_from_file_location("setup_scene", os.path.join(HERE, "setup_scene.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)

OUT = r"C:\Users\sabo_\Downloads\bear_rig\video"
os.makedirs(OUT, exist_ok=True)

GAITS = [("OSO_Caminar", 80, 1.000, 40), ("OSO_Trotar", 72, 1.300, 24)]

S.build_lights()          # el terreno ya existe en el archivo
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
sh.show_shadows = True; sh.shadow_intensity = 0.30
sh.show_cavity = True; sh.cavity_type = 'BOTH'
scn.display.render_aa = '8'

bear = bpy.data.objects['black_bear']
for m in bear.data.materials:
    if m:
        m.diffuse_color = (0.22, 0.20, 0.19, 1.0)
terr = bpy.data.objects.get("TERRAIN")
if terr:
    for m in terr.data.materials:
        if m:
            m.diffuse_color = (0.46, 0.44, 0.40, 1.0)
proxy = bpy.data.objects.get("FUR_VOLUME")
if proxy:
    proxy.hide_render = True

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
        continue
    assign(act)
    scn.frame_start, scn.frame_end = 1, nframes
    cam = S.build_camera("tres")
    for f in range(1, nframes + 1):
        dy = -stride * (f - 1) / float(cycle)
        cam.location = (4.4, -3.4 + dy, 1.55)
        cam.keyframe_insert("location", frame=f)
    scn.render.resolution_x, scn.render.resolution_y = 840, 620
    scn.render.image_settings.media_type = 'VIDEO'
    scn.render.image_settings.file_format = 'FFMPEG'
    scn.render.ffmpeg.format = 'MPEG4'
    scn.render.ffmpeg.codec = 'H264'
    scn.render.ffmpeg.constant_rate_factor = 'HIGH'
    scn.render.filepath = os.path.join(OUT, f"terreno_{name.lower()}.mp4")
    print(f">>>> {name} sobre terreno")
    bpy.ops.render.render(animation=True)
    cam.animation_data_clear()

# contact sheet
scn.render.image_settings.media_type = 'IMAGE'
scn.render.image_settings.file_format = 'PNG'
scn.render.resolution_x, scn.render.resolution_y = 620, 460
CH = r"C:\Users\sabo_\Downloads\bear_rig\check_terrain"
os.makedirs(CH, exist_ok=True)
assign(bpy.data.actions["OSO_Caminar"])
cam = S.build_camera("lateral")
for f in (10, 30, 50, 70):
    scn.frame_set(f)
    dy = -1.0 * (f - 1) / 40.0
    cam.location = (7.0, -0.25 + dy, 1.68)
    scn.render.filepath = os.path.join(CH, f"terreno_{f:03d}.png")
    bpy.ops.render.render(write_still=True)
    print(">>> still", f)
print("LISTO")
