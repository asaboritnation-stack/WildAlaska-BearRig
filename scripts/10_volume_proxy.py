# -*- coding: utf-8 -*-
"""Proxy de volumen de pelaje.

Malla desplazada segun la longitud de pelo por zona. Representa la silueta REAL
que tendra el oso con pelaje, para que la actuacion se planifique sobre ella y
no sobre la piel desnuda. Sin esto se calculan contactos y siluetas que el
pelaje despues contradice.

Deforma con el mismo armature y los mismos pesos, asi que sigue la animacion.
"""
import bpy, bmesh, os
from mathutils import Vector

OUT_DIR = r"C:\Users\sabo_\Downloads\bear_rig"


def smooth(a, b, x):
    t = (x - a) / (b - a) if b != a else 0.0
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def fur_length(co):
    """Longitud de pelo en metros segun la zona anatomica."""
    x, y, z = co.x, co.y, co.z
    # Base por altura: el lomo lleva el pelo mas largo, el vientre menos.
    base = 0.030 + 0.095 * smooth(0.15, 1.15, z)
    # Cabeza y hocico: pelo notablemente mas corto.
    head = 1.0 - 0.70 * smooth(-0.90, -1.30, y)
    # Extremidades: pelo corto, sobre todo de rodilla para abajo.
    leg = 1.0 - 0.45 * smooth(0.70, 0.30, z) * smooth(0.13, 0.24, abs(x))
    # Orejas: geometria fina y alta. Con la longitud del lomo (123 mm) las dos
    # caras se cruzan y la oreja se invierte. La zona se acota a z alto Y muy
    # adelantado, para no tocar la cruz, que si lleva pelo largo.
    ear = 1.0 - 0.75 * smooth(0.98, 1.08, z) * smooth(-0.85, -0.95, y)
    return base * head * leg * ear


def build():
    src = bpy.data.objects["black_bear"]

    # Idempotencia: sin esto, reejecutar deja FUR_VOLUME.001, .002...
    for o in [o for o in bpy.data.objects if o.name.startswith("FUR_VOLUME")]:
        bpy.data.objects.remove(o, do_unlink=True)

    bm = bmesh.new()
    bm.from_mesh(src.data)
    bm.verts.ensure_lookup_table()
    bm.normal_update()

    # --- quedarse solo con la isla mayor ---
    # La malla tiene 42 islas: ojos, dientes y garras. Desplazarlas hacia fuera
    # abultaria los ojos. El proxy solo necesita la piel.
    seen, islands = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        islands.append(comp)
    islands.sort(key=len, reverse=True)
    keep = sorted(v.index for v in islands[0])
    keepset = set(keep)

    # Mapa explicito viejo->nuevo. NO se asume que los indices de la isla mayor
    # queden contiguos tras borrar: si el mapa se adivina, los pesos acaban en
    # vertices equivocados y el proxy se deforma mal.
    old2new = {o: i for i, o in enumerate(keep)}

    verts, stats = [], []
    for o in keep:
        v = bm.verts[o]
        d = fur_length(v.co)
        stats.append(d)
        verts.append(tuple(v.co + v.normal * d))

    faces = []
    for f in bm.faces:
        idx = [v.index for v in f.verts]
        if all(i in keepset for i in idx):
            faces.append(tuple(old2new[i] for i in idx))
    bm.free()

    me = bpy.data.meshes.new("fur_volume_mesh")
    ob = bpy.data.objects.new("FUR_VOLUME", me)
    bpy.context.scene.collection.objects.link(ob)
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True

    print(f"[PROXY] islas descartadas: {len(islands)-1}  verts {len(verts)}  caras {len(faces)}")
    print(f"[PROXY] pelo min {min(stats)*1000:.0f} mm  max {max(stats)*1000:.0f} mm  "
          f"medio {sum(stats)/len(stats)*1000:.0f} mm")

    # --- mismos pesos y mismo armature: sigue la animacion ---
    for g in src.vertex_groups:
        ob.vertex_groups.new(name=g.name)
    transferred = 0
    for o in keep:
        sv = src.data.vertices[o]
        ni = old2new[o]
        for g in sv.groups:
            ob.vertex_groups[g.group].add([ni], g.weight, 'REPLACE')
            transferred += 1
    print(f"[PROXY] pesos transferidos: {transferred} en {len(ob.vertex_groups)} grupos")

    arm = bpy.data.objects["BEAR_RIG"]
    ob.parent = arm
    m = ob.modifiers.new("Armature", 'ARMATURE')
    m.object = arm

    # material fantasma
    mat = bpy.data.materials.new("fur_volume_ghost")
    mat.use_nodes = True
    nt = mat.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.85, 0.62, 0.25, 1.0)
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 0.16
    bsdf.inputs["Roughness"].default_value = 0.95
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    mat.diffuse_color = (0.85, 0.62, 0.25, 0.22)
    me.materials.append(mat)

    ob.hide_render = True          # apagado por defecto
    ob.hide_viewport = False
    print("[PROXY] FUR_VOLUME creado (hide_render=True; enciendelo para ver la silueta)")
    return ob


build()
bpy.ops.wm.save_mainfile()   # guarda en el archivo abierto, sea cual sea
print("[OK] guardado con el proxy de volumen")


