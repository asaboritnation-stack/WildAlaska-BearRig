# -*- coding: utf-8 -*-
"""Mide la calidad de deformacion del skinning.

El colapso de skinning no se ve en un render de tres cuartos: se ve en axila,
ingle y base del cuello, y solo en ciertos frames. Se mide:
  - volumen de la malla por frame (el colapso pierde volumen)
  - compresion de area por cara respecto al reposo (localiza el punto exacto)
"""
import bpy, bmesh, sys
from mathutils import Vector

GAITS = {"OSO_Caminar": 80, "OSO_Trotar": 72, "OSO_Galopar": 54}
STEP = 2

arm = bpy.data.objects["BEAR_RIG"]
bear = bpy.data.objects["black_bear"]
scn = bpy.context.scene

# el subsurf solo suaviza; lo que interesa es la deformacion del cage
subsurf = [m for m in bear.modifiers if m.type == 'SUBSURF']
for m in subsurf:
    m.show_viewport = False


def assign(act):
    ad = arm.animation_data
    ad.action = act
    if hasattr(ad, "action_slot"):
        s = list(act.slots)
        if s:
            ad.action_slot = s[0]


def eval_mesh():
    dg = bpy.context.evaluated_depsgraph_get()
    ob = bear.evaluated_get(dg)
    me = ob.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    vol = bm.calc_volume(signed=False)
    areas = [f.calc_area() for f in bm.faces]
    cents = [f.calc_center_median().copy() for f in bm.faces]
    bm.free()
    ob.to_mesh_clear()
    return vol, areas, cents


def zone(p):
    x, y, z = p
    if y < -0.95:
        return "cabeza/cuello"
    if z > 0.95:
        return "lomo"
    if y < -0.35 and z < 0.80:
        return "axila/pecho"
    if y > 0.35 and z < 0.85:
        return "ingle/muslo"
    if z < 0.45:
        return "extremidad baja"
    return "flanco"


def run(tag):
    print(f"\n===== {tag} =====")
    scn.frame_set(1)
    bpy.context.view_layer.update()
    rest_vol, rest_areas, _ = eval_mesh()
    for name, n in GAITS.items():
        act = bpy.data.actions.get(name)
        if act is None:
            continue
        assign(act)
        vols, worst, worst_at = [], 1.0, None
        # Solo se consideran caras con area de reposo relevante: una cara que ya
        # era una astilla puede comprimirse al 2% sin que eso sea un colapso.
        med_rest = sorted(rest_areas)[len(rest_areas) // 2]
        minA = med_rest * 0.25
        for f in range(1, n + 1, STEP):
            scn.frame_set(f)
            bpy.context.view_layer.update()
            # El oso AVANZA: hay que llevar los centros al marco del animal
            # antes de clasificar la zona, o el hocico acaba etiquetado de lomo.
            base = arm.pose.bones["root"].matrix.translation.copy()
            vol, areas, cents = eval_mesh()
            vols.append(vol)
            for i, a in enumerate(areas):
                if i >= len(rest_areas) or rest_areas[i] < minA:
                    continue
                r = a / rest_areas[i]
                if r < worst:
                    worst = r
                    worst_at = (f, cents[i] - base, rest_areas[i])
        vmin, vmax = min(vols), max(vols)
        print(f"  {name}:")
        print(f"     volumen {vmin:.4f} a {vmax:.4f} m3  "
              f"(variacion {(vmax-vmin)/rest_vol*100:+.1f}% del reposo {rest_vol:.4f})")
        if worst_at:
            f, p, ra = worst_at
            print(f"     peor compresion: {worst*100:.1f}% del area de reposo "
                  f"(cara de {ra*1e4:.1f} cm2) en frame {f}")
            print(f"        zona {zone(p)}  local ({p.x:+.2f},{p.y:+.2f},{p.z:+.2f})")


run("SIN correccion")

if "--fix" in sys.argv:
    cs = bear.modifiers.new("PielDeslizante", 'CORRECTIVE_SMOOTH')
    cs.smooth_type = 'LENGTH_WEIGHTED'
    cs.factor = 0.55
    cs.iterations = 12
    cs.use_only_smooth = False
    cs.use_pin_boundary = False
    # detras del armature, delante del subsurf
    names = [m.name for m in bear.modifiers]
    idx = names.index("PielDeslizante")
    target = names.index("Armature") + 1 if "Armature" in names else 1
    if idx != target:
        bpy.context.view_layer.objects.active = bear
        bpy.ops.object.modifier_move_to_index(modifier="PielDeslizante", index=target)
    print("\n[PIEL] Corrective Smooth anadido:",
          [m.name for m in bear.modifiers])
    run("CON correccion")
    for m in subsurf:
        m.show_viewport = True
    bpy.ops.wm.save_mainfile()
    print("[OK] guardado")
else:
    for m in subsurf:
        m.show_viewport = True
