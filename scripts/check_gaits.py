# -*- coding: utf-8 -*-
"""Verifica deslizamiento, penetracion y ALCANCE del IK en las tres marchas."""
import bpy

CFG = {
    "OSO_Caminar": dict(cycle=40, n=80, duty=0.60,
                        phases={"BL": 0.00, "FL": 0.18, "BR": 0.50, "FR": 0.68}),
    "OSO_Trotar":  dict(cycle=24, n=72, duty=0.45,
                        phases={"FL": 0.00, "BR": 0.00, "FR": 0.50, "BL": 0.50}),
    "OSO_Galopar": dict(cycle=18, n=54, duty=0.32,
                        phases={"BL": 0.00, "BR": 0.12, "FL": 0.45, "FR": 0.57}),
}
TIP = {"FL": "frontpaw_L", "FR": "frontpaw_R", "BL": "backpaw_L", "BR": "backpaw_R"}
CTRL = {"FL": "ctrlF_L", "FR": "ctrlF_R", "BL": "ctrlB_L", "BR": "ctrlB_R"}
ROOTB = {"FL": "humerus_L", "FR": "humerus_R", "BL": "femur_L", "BR": "femur_R"}
CHAIN = {"FL": ("humerus_L", "radius_L"), "FR": ("humerus_R", "radius_R"),
         "BL": ("femur_L", "tibia_L"),    "BR": ("femur_R", "tibia_R")}

arm = bpy.data.objects["BEAR_RIG"]
M = arm.matrix_world
scn = bpy.context.scene

reach_len = {}
for leg, (b1, b2) in CHAIN.items():
    reach_len[leg] = arm.data.bones[b1].length + arm.data.bones[b2].length

print("\nLONGITUD DE CADENA IK")
for leg in ("FL", "BL"):
    print(f"  {leg}: {reach_len[leg]*1000:.0f} mm")

for act_name, cfg in CFG.items():
    act = bpy.data.actions.get(act_name)
    if act is None:
        print(f"\n!! falta la accion {act_name}")
        continue
    ad = arm.animation_data
    ad.action = act
    if hasattr(ad, "action_slot"):
        slots = list(act.slots)
        if slots:
            ad.action_slot = slots[0]
    scn.frame_start, scn.frame_end = 1, cfg["n"]

    data = {k: [] for k in cfg["phases"]}
    for f in range(1, cfg["n"] + 1):
        scn.frame_set(f)
        for leg, ph in cfg["phases"].items():
            t = ((f - 1) / float(cfg["cycle"]) - ph) % 1.0
            stance = t < cfg["duty"]
            tip = M @ arm.pose.bones[TIP[leg]].tail
            top = M @ arm.pose.bones[ROOTB[leg]].head
            tgt = M @ arm.pose.bones[CTRL[leg]].head
            data[leg].append((f, stance, tip.copy(), (tgt - top).length))

    print(f"\n================ {act_name} ================")

    # --- deslizamiento ---
    worst = 0.0
    for leg in ("FL", "FR", "BL", "BR"):
        runs, cur = [], []
        for f, st, tip, _ in data[leg]:
            if st:
                cur.append((f, tip))
            else:
                if len(cur) > 4:
                    runs.append(cur)
                cur = []
        if len(cur) > 4:
            runs.append(cur)
        for r in runs:
            core = r[max(1, int(len(r) * 0.22)):max(2, int(len(r) * 0.75))]
            if len(core) < 3:
                continue
            ys = [p.y for _, p in core]
            worst = max(worst, max(ys) - min(ys))
    print(f"  deslizamiento peor (fase plana)  = {worst*1000:6.1f} mm")

    # --- penetracion ---
    zmin = min(p.z for leg in data for _, _, p, _ in data[leg])
    print(f"  z minimo del extremo del pie     = {zmin*1000:+6.1f} mm")

    # --- alcance del IK ---
    print("  ALCANCE (distancia articulacion->objetivo vs cadena):")
    for leg in ("FL", "FR", "BL", "BR"):
        L = reach_len[leg]
        dmax = max(d for _, _, _, d in data[leg])
        over = [f for f, st, _, d in data[leg] if st and d > L * 0.999]
        pct = dmax / L * 100
        flag = "  <-- SOBREEXTENDIDA" if over else ""
        print(f"    {leg}: max {dmax*1000:5.0f} mm / {L*1000:.0f} mm = {pct:5.1f}%"
              f"   frames en tope apoyando: {len(over):2d}{flag}")

