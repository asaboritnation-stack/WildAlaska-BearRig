# -*- coding: utf-8 -*-
"""Compara la deformacion en los frames peores, con y sin Corrective Smooth."""
import bpy, os, math, importlib.util

HERE = r"C:\Users\sabo_\AppData\Local\Temp\claude\C--Users-sabo-\c8506bbb-8257-4d85-8aa0-9959bcae23ad\scratchpad"
spec = importlib.util.spec_from_file_location("setup_scene", os.path.join(HERE, "setup_scene.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)

OUT = r"C:\Users\sabo_\Downloads\bear_rig\skin"
os.makedirs(OUT, exist_ok=True)

# (accion, frame, zancada, ciclo, etiqueta)
CASES = [("OSO_Caminar", 31, 1.000, 40, "caminar_f31"),
         ("OSO_Trotar",  43, 1.300, 24, "trotar_f43"),
         ("OSO_Galopar", 27, 0.975, 18, "galopar_f27")]

S.build_lights()
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading
sh.light = 'STUDIO'
sh.color_type = 'SINGLE'
sh.single_color = (0.55, 0.55, 0.57)
sh.show_shadows = False
sh.show_cavity = True                 # el cavity delata pliegues y colapsos
sh.cavity_type = 'BOTH'
sh.curvature_ridge_factor = 2.0
sh.curvature_valley_factor = 2.0
scn.display.render_aa = '16'
scn.render.resolution_x, scn.render.resolution_y = 620, 500
scn.render.image_settings.media_type = 'IMAGE'
scn.render.image_settings.file_format = 'PNG'

terr = bpy.data.objects.get("TERRAIN")
if terr:
    terr.hide_render = True
proxy = bpy.data.objects.get("FUR_VOLUME")
if proxy:
    proxy.hide_render = True

bear = bpy.data.objects["black_bear"]
arm = bpy.data.objects["BEAR_RIG"]
cs = bear.modifiers.get("PielDeslizante")
print("modificadores:", [m.name for m in bear.modifiers])


def assign(act):
    ad = arm.animation_data
    ad.action = act
    if hasattr(ad, "action_slot"):
        s = list(act.slots)
        if s:
            ad.action_slot = s[0]


cam = S.build_camera("tres")
for name, f, stride, cycle, tag in CASES:
    act = bpy.data.actions.get(name)
    if act is None:
        continue
    assign(act)
    scn.frame_set(f)
    dy = -stride * (f - 1) / float(cycle)
    # mas cerca para que se vea la superficie
    cam.location = (2.9, -2.3 + dy, 1.25)
    for state, on in (("sin", False), ("con", True)):
        if cs:
            cs.show_render = on
            cs.show_viewport = on
        scn.render.filepath = os.path.join(OUT, f"{tag}_{state}.png")
        bpy.ops.render.render(write_still=True)
        print(">>>", tag, state)
print("LISTO")
