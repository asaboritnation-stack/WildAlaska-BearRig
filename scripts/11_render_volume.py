# -*- coding: utf-8 -*-
"""Comparativa: piel desnuda vs silueta con volumen de pelaje."""
import bpy, os, math, importlib.util

HERE = r"C:\Users\sabo_\AppData\Local\Temp\claude\C--Users-sabo-\c8506bbb-8257-4d85-8aa0-9959bcae23ad\scratchpad"
spec = importlib.util.spec_from_file_location("setup_scene", os.path.join(HERE, "setup_scene.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)

OUT = r"C:\Users\sabo_\Downloads\bear_rig\volume"
os.makedirs(OUT, exist_ok=True)

S.build_ground(); S.build_lights()
scn = bpy.context.scene
scn.render.engine = 'CYCLES'
scn.cycles.device = 'CPU'
scn.cycles.samples = 24
scn.cycles.use_denoising = True
scn.cycles.max_bounces = 3
scn.cycles.transparent_max_bounces = 16
scn.render.resolution_x, scn.render.resolution_y = 700, 520
scn.render.image_settings.media_type = 'IMAGE'
scn.render.image_settings.file_format = 'PNG'

proxy = bpy.data.objects.get("FUR_VOLUME")
arm = bpy.data.objects["BEAR_RIG"]
act = bpy.data.actions["OSO_Caminar"]
ad = arm.animation_data
ad.action = act
if hasattr(ad, "action_slot"):
    s = list(act.slots)
    if s:
        ad.action_slot = s[0]

FRAME = 20
scn.frame_set(FRAME)

for kind, ox, oy, oz in (("lateral", 7.0, -0.25, 1.68), ("tres", 4.4, -3.4, 1.55)):
    cam = S.build_camera(kind)
    dy = -1.00 * (FRAME - 1) / 40.0
    cam.location = (ox, oy + dy, oz)
    for tag, show in (("sin_pelaje", False), ("con_volumen", True)):
        if proxy:
            proxy.hide_render = not show
        scn.render.filepath = os.path.join(OUT, f"{kind}_{tag}.png")
        print(">>>", kind, tag)
        bpy.ops.render.render(write_still=True)
print("LISTO", OUT)
