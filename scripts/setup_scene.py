# -*- coding: utf-8 -*-
"""Suelo, luz y camara de seguimiento para evaluar la caminata."""
import bpy, math
from mathutils import Vector

STRIDE = 1.05
CYCLE  = 40


def build_checker_geo(half=15.0, cell=0.5):
    """Damero como geometria real: se ve igual en Cycles y en Workbench."""
    n = int(half * 2 / cell)
    verts, faces, mats = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            verts.append((-half + i * cell, -half + j * cell, 0.0))
    w = n + 1
    for j in range(n):
        for i in range(n):
            a = j * w + i
            faces.append((a, a + 1, a + w + 1, a + w))
            mats.append((i + j) % 2)
    me = bpy.data.meshes.new("checker")
    ob = bpy.data.objects.new("GROUND", me)
    bpy.context.scene.collection.objects.link(ob)
    me.from_pydata(verts, [], faces)
    me.update()

    for name, rgb in (("piso_claro", (0.62, 0.63, 0.66)),
                      ("piso_oscuro", (0.34, 0.35, 0.38))):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*rgb, 1)
            bsdf.inputs["Roughness"].default_value = 0.85
        m.diffuse_color = (*rgb, 1)          # color que usa Workbench
        me.materials.append(m)
    for k, p in enumerate(me.polygons):
        p.material_index = mats[k]
    me.update()
    return ob


def build_ground():
    return build_checker_geo()


def _unused_ground():
    me = bpy.data.meshes.new("ground")
    ob = bpy.data.objects.new("GROUND_OLD", me)
    S = 30.0
    me.from_pydata([(-S, -S, 0), (S, -S, 0), (S, S, 0), (-S, S, 0)], [], [(0, 1, 2, 3)])
    me.update()

    m = bpy.data.materials.new("ground_mat")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapn = nt.nodes.new("ShaderNodeMapping")
    mapn.inputs['Scale'].default_value = (S * 2, S * 2, 1)
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs['Scale'].default_value = 1.0
    chk.inputs['Color1'].default_value = (0.30, 0.30, 0.32, 1)
    chk.inputs['Color2'].default_value = (0.20, 0.20, 0.22, 1)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs['Roughness'].default_value = 0.9
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(coord.outputs['Generated'], mapn.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'], chk.inputs['Vector'])
    nt.links.new(chk.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    me.materials.append(m)
    return ob


def build_lights():
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o, do_unlink=True)
    key = bpy.data.lights.new("key", type='SUN')
    key.energy = 3.2
    key.angle = math.radians(3)
    ko = bpy.data.objects.new("KEY", key)
    bpy.context.scene.collection.objects.link(ko)
    ko.rotation_euler = (math.radians(58), 0, math.radians(35))

    fill = bpy.data.lights.new("fill", type='SUN')
    fill.energy = 1.0
    fo = bpy.data.objects.new("FILL", fill)
    bpy.context.scene.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(70), 0, math.radians(-120))


def build_camera(kind="lateral"):
    for o in list(bpy.data.objects):
        if o.type == 'CAMERA':
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("CAM", cd)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    if kind == "lateral":
        cd.type = 'ORTHO'
        cd.ortho_scale = 3.4
        cam.rotation_euler = (math.radians(82), 0, math.radians(90))   # 8 grados de picada
        cam.location = (7.0, -0.25, 1.68)
    else:                                   # tres cuartos
        cd.type = 'PERSP'
        cd.lens = 50
        cam.rotation_euler = (math.radians(80), 0, math.radians(55))
        cam.location = (4.4, -3.4, 1.55)
    return cam


def follow(cam, frame, kind="lateral"):
    """Reencuadra la camara siguiendo el avance del oso."""
    p = (frame - 1) / float(CYCLE)
    dy = -STRIDE * p
    if kind == "lateral":
        cam.location = (7.0, -0.25 + dy, 1.68)
    else:
        cam.location = (4.4, -3.4 + dy, 1.55)


def setup_render(engine_samples=20, rx=1000, ry=720):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = engine_samples
    scn.cycles.use_denoising = True
    scn.cycles.max_bounces = 3
    scn.render.resolution_x = rx
    scn.render.resolution_y = ry
    scn.render.resolution_percentage = 100
    scn.render.film_transparent = False
    world = scn.world
    if world is None:
        world = bpy.data.worlds.new("W")
        scn.world = world
    return scn
