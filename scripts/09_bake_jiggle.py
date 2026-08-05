# -*- coding: utf-8 -*-
"""Hornea el movimiento secundario de la carne como muelle amortiguado.

Cada hueso de jiggle persigue con retardo la posicion que tendria si fuera
rigido a su padre. Se integra un muelle amortiguado sobre la aceleracion real
del cuerpo, frame a frame, y el resultado se escribe como claves de traslacion.
Al ser animacion de hueso, viaja por FBX; una soft body no.
"""
import bpy, math, os
from mathutils import Vector

OUT_DIR = r"C:\Users\sabo_\Downloads\bear_rig"
FPS = 30
DT = 1.0 / FPS

# hueso -> (rigidez, ratio de amortiguacion, desplazamiento maximo en metros)
# La frecuencia natural es sqrt(k)/2pi. Con k=140 el vientre resonaba a 1,88 Hz,
# casi exactamente la frecuencia del galope (1,67 Hz): la amplitud se disparaba y
# el recorte la dejaba pegada al tope todo el ciclo, que lee como rigido, no como
# carne. Rigidez mas alta lo saca de resonancia y ademas es lo fisico: la grasa
# no es tan elastica. El tope queda como red de seguridad, no como regimen normal.
JIGGLE = {
    "jiggle_belly":    (300.0, 0.34, 0.075),   # 2,76 Hz  masa grande y suelta
    "jiggle_brisket":  (430.0, 0.36, 0.050),   # 3,30 Hz
    "jiggle_jowl_L":   (620.0, 0.40, 0.034),   # 3,96 Hz  ligera y rapida
    "jiggle_jowl_R":   (620.0, 0.40, 0.034),
    "jiggle_thigh_L":  (470.0, 0.36, 0.045),   # 3,45 Hz
    "jiggle_thigh_R":  (470.0, 0.36, 0.045),
}
# Sin sesgo de gravedad: la malla ya esta esculpida con la carne colgando.
# Anadirlo lo contaria dos veces.

ACTIONS = {"OSO_Caminar": 80, "OSO_Trotar": 72, "OSO_Galopar": 54}


def assign(obj, act):
    ad = obj.animation_data or obj.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot"):
        s = list(act.slots)
        if s:
            ad.action_slot = s[0]


def get_fcurves(obj):
    """Compatible con acciones clasicas y con slots/channelbags de Blender 4.4+."""
    ad = obj.animation_data
    act = ad.action
    if hasattr(act, "fcurves"):
        try:
            return list(act.fcurves), act
        except Exception:
            pass
    out = []
    slot = getattr(ad, "action_slot", None)
    for layer in act.layers:
        for strip in layer.strips:
            cb = None
            try:
                cb = strip.channelbag(slot) if slot else None
            except Exception:
                cb = None
            if cb is None:
                for c in getattr(strip, "channelbags", []):
                    out.append((c, list(c.fcurves)))
            else:
                out.append((cb, list(cb.fcurves)))
    return out, act


def clear_jiggle_curves(arm, names):
    """Borra claves de jiggle previas.

    Sin esto, al re-ejecutar el horneado 'frame_set' restaura las claves ya
    escritas, la pasada 1 las mide como si fueran movimiento del cuerpo y el
    muelle se acumula sobre si mismo.
    """
    data, act = get_fcurves(arm)
    removed = 0
    if data and isinstance(data[0], tuple):
        for holder, curves in data:
            for fc in curves:
                if any(f'["{n}"]' in fc.data_path for n in names):
                    holder.fcurves.remove(fc)
                    removed += 1
    else:
        for fc in list(data):
            if any(f'["{n}"]' in fc.data_path for n in names):
                act.fcurves.remove(fc)
                removed += 1
    if removed:
        print(f"     (borradas {removed} curvas de jiggle previas)")


def bake(arm, act_name, nframes):
    act = bpy.data.actions.get(act_name)
    if act is None:
        print("!! falta", act_name)
        return
    assign(arm, act)
    clear_jiggle_curves(arm, list(JIGGLE))
    scn = bpy.context.scene
    scn.frame_start, scn.frame_end = 1, nframes
    pb = arm.pose.bones

    names = [n for n in JIGGLE if n in pb]
    for n in names:
        pb[n].rotation_mode = 'XYZ'
        pb[n].location = (0.0, 0.0, 0.0)

    # ---- PASADA 1: trayectoria rigida de referencia ----
    # Se descuenta el avance del root: el muelle debe correr en el marco que
    # viaja con el animal. Perseguir posicion en espacio de mundo produce un
    # retardo constante por la mera velocidad de traslacion, y eso es falso:
    # la carne se retrasa por ACELERACION, no por avanzar a velocidad constante.
    P = {n: [] for n in names}
    R = {n: [] for n in names}
    for f in range(1, nframes + 1):
        scn.frame_set(f)
        bpy.context.view_layer.update()
        base = pb["root"].matrix.translation.copy()
        for n in names:
            P[n].append(pb[n].matrix.translation - base)
            R[n].append(pb[n].matrix.to_3x3().copy())

    # ---- PASADA 2: integrar el muelle y escribir claves ----
    report = {}
    clipped = {}
    for n in names:
        k, ratio, cap = JIGGLE[n]
        c = 2.0 * ratio * math.sqrt(k)

        # dos vueltas previas: asientan el estado para que el ciclo cierre
        X = P[n][0].copy()
        V = Vector((0.0, 0.0, 0.0))
        for _ in range(2):
            for i in range(nframes):
                a = (P[n][i] - X) * k - V * c
                V = V + a * DT
                X = X + V * DT

        offs, nclip = [], 0
        for i in range(nframes):
            a = (P[n][i] - X) * k - V * c
            V = V + a * DT
            X = X + V * DT
            d = X - P[n][i]
            if d.length > cap:                     # nunca se rompe la silueta
                d = d.normalized() * cap
                nclip += 1
            offs.append(d.copy())

        report[n] = max(d.length for d in offs)
        clipped[n] = nclip
        for i, d in enumerate(offs):
            pb[n].location = R[n][i].inverted() @ d
            pb[n].keyframe_insert("location", frame=i + 1)

    print(f"  [{act_name}] amplitud maxima (mm) / frames recortados de {nframes}:")
    for n in sorted(report):
        flag = "  <-- SATURA" if clipped[n] > nframes * 0.15 else ""
        print(f"     {n:16s} {report[n]*1000:5.1f}   clip={clipped[n]:3d}{flag}")


arm = bpy.data.objects["BEAR_RIG"]
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
faltan = [n for n in JIGGLE if n not in arm.pose.bones]
if faltan:
    print("!! huesos de jiggle ausentes:", faltan)
for a, n in ACTIONS.items():
    bake(arm, a, n)
assign(arm, bpy.data.actions["OSO_Caminar"])
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, ACTIONS["OSO_Caminar"]
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "bear_locomotion.blend"))
print("[OK] jiggle horneado en las tres marchas")

