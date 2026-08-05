# -*- coding: utf-8 -*-
"""Detector de saltos (segunda diferencia) sobre cualquier .blend con el rig."""
import bpy

GAITS = {"OSO_Caminar": 80, "OSO_Trotar": 72, "OSO_Galopar": 54}
TIP = {"FL": "frontpaw_L", "FR": "frontpaw_R", "BL": "backpaw_L", "BR": "backpaw_R"}

arm = bpy.data.objects["BEAR_RIG"]
scn = bpy.context.scene


def assign(act):
    ad = arm.animation_data
    ad.action = act
    if hasattr(ad, "action_slot"):
        s = list(act.slots)
        if s:
            ad.action_slot = s[0]


print("===== SALTOS (segunda diferencia del extremo del pie) =====")
for name, n in GAITS.items():
    act = bpy.data.actions.get(name)
    if act is None:
        continue
    assign(act)
    scn.frame_start, scn.frame_end = 1, n
    traj = {k: [] for k in TIP}
    for f in range(1, n + 1):
        scn.frame_set(f)
        bpy.context.view_layer.update()
        for k, b in TIP.items():
            traj[k].append(arm.pose.bones[b].tail.copy())
    pops = []
    for k, s in traj.items():
        a = [(s[i + 1] - 2 * s[i] + s[i - 1]).length for i in range(1, len(s) - 1)]
        med = sorted(a)[len(a) // 2]
        for i, v in enumerate(a):
            if v > max(med * 8.0, 0.025):
                pops.append((k, i + 2, v))
    pops.sort(key=lambda e: -e[2])
    if pops:
        print(f"  {name}: {len(pops)} saltos, peor {pops[0][2]*1000:.0f} mm "
              f"({pops[0][0]} frame {pops[0][1]})")
        for k, f, v in pops[:4]:
            print(f"      {k} frame {f}: {v*1000:.0f} mm")
    else:
        print(f"  {name}: ninguno")
