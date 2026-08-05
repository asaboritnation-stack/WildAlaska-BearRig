# -*- coding: utf-8 -*-
"""Verifica que el pie apoyado no se deslice ni atraviese el suelo."""
import bpy

CYCLE = 40
DUTY = 0.68
PHASE = {"BL": 0.00, "FL": 0.18, "BR": 0.50, "FR": 0.68}
TIP = {"FL": "frontpaw_L", "FR": "frontpaw_R", "BL": "backpaw_L", "BR": "backpaw_R"}
HEEL = {"BL": "tarsus_L", "BR": "tarsus_R"}

arm = bpy.data.objects["BEAR_RIG"]
scn = bpy.context.scene
M = arm.matrix_world

samples = {k: [] for k in PHASE}
zmin_all = {}

for f in range(1, scn.frame_end + 1):
    scn.frame_set(f)
    for leg, ph in PHASE.items():
        t = ((f - 1) / float(CYCLE) + ph) % 1.0
        stance = t < DUTY
        tip = M @ arm.pose.bones[TIP[leg]].tail
        samples[leg].append((f, stance, tip.copy()))
        zmin_all.setdefault(leg, []).append(tip.z)

print("\n===== DESLIZAMIENTO DE LA PATA APOYADA =====")
print("(deriva en Y del extremo del pie mientras esta en contacto)")
worst = 0.0
for leg in ("FL", "FR", "BL", "BR"):
    runs = []
    cur = []
    for f, st, p in samples[leg]:
        if st:
            cur.append((f, p))
        else:
            if len(cur) > 3:
                runs.append(cur)
            cur = []
    if len(cur) > 3:
        runs.append(cur)
    for r in runs:
        # ignora los extremos: ahi el pie rueda sobre talon/dedos a proposito
        core = r[max(1, int(len(r) * 0.20)):int(len(r) * 0.75)]
        if len(core) < 3:
            continue
        ys = [p.y for _, p in core]
        drift = max(ys) - min(ys)
        worst = max(worst, drift)
        print(f"  {leg}  frames {core[0][0]:3d}-{core[-1][0]:3d}  "
              f"deriva Y = {drift*1000:6.1f} mm")

print(f"\n  PEOR DERIVA (fase plana de apoyo) = {worst*1000:.1f} mm")
print(f"  referencia: zancada = 1050 mm, oso = 2240 mm de largo")

print("\n===== PENETRACION DEL SUELO =====")
for leg in ("FL", "FR", "BL", "BR"):
    zs = zmin_all[leg]
    print(f"  {leg}  z minimo del extremo del pie = {min(zs)*1000:+.1f} mm")
for leg, bone in HEEL.items():
    zs = []
    for f in range(1, scn.frame_end + 1):
        scn.frame_set(f)
        zs.append((M @ arm.pose.bones[bone].tail).z)
    print(f"  {leg}  z minimo del TALON            = {min(zs)*1000:+.1f} mm")

print("\n===== ALTURA DE DESPEJE EN VUELO =====")
for leg in ("FL", "FR", "BL", "BR"):
    sw = [p.z for f, st, p in samples[leg] if not st]
    if sw:
        print(f"  {leg}  despeje maximo = {max(sw)*1000:.0f} mm")
