# -*- coding: utf-8 -*-
"""Auto-calibra la zancada de cada marcha al alcance real del IK y construye."""
import bpy, math, os
from mathutils import Vector

OUT_DIR = r"C:\Users\sabo_\Downloads\bear_rig"
FPS = 30
d2r = math.radians
SAFE = 0.995          # la cadena alcanza; al 100% solo va recta (real en despegue)

GAITS = {
    "OSO_Caminar": dict(
        cycles=2, cycle=40, stride=1.00, duty=0.60,
        phases={"BL": 0.00, "FL": 0.18, "BR": 0.50, "FR": 0.68},
        lift_f=0.100, lift_b=0.115,
        sway=0.042, roll=4.2, bob=0.019, bob_freq=2, bob_peak=0.39,
        yaw=2.4, pitch=1.6, pitch_freq=2,
        spine_yaw=1.5, spine_pitch=0.0, spine_pitch_peak=0.0,
        scap=12.0, head_yaw=3.2, neck_yaw=2.4, toe_off=14.0, heel=6.0),
    "OSO_Trotar": dict(
        cycles=3, cycle=24, stride=1.30, duty=0.45,
        phases={"FL": 0.00, "BR": 0.00, "FR": 0.50, "BL": 0.50},
        lift_f=0.150, lift_b=0.165,
        sway=0.012, roll=1.6, bob=0.042, bob_freq=2, bob_peak=0.475,
        yaw=1.0, pitch=2.2, pitch_freq=2,
        spine_yaw=0.8, spine_pitch=2.0, spine_pitch_peak=0.475,
        scap=15.0, head_yaw=1.4, neck_yaw=1.0, toe_off=20.0, heel=8.0),
    # El galope sobreextendia por el balanceo vertical, no por la zancada:
    # el cuerpo subia 85 mm mientras las delanteras seguian apoyadas.
    "OSO_Galopar": dict(
        cycles=3, cycle=18, stride=1.50, duty=0.32,
        phases={"BL": 0.00, "BR": 0.12, "FL": 0.45, "FR": 0.57},
        lift_f=0.230, lift_b=0.255,
        sway=0.010, roll=1.2, bob=0.070, bob_freq=1, bob_peak=0.94, bob_pow=3,
        # cabeceo NEGATIVO: al caer del vuelo el frente baja y las manos
        # alcanzan el suelo. En positivo el hombro subia 136 mm justo al plantar
        # y ninguna zancada podia arreglarlo.
        yaw=0.8, pitch=-3.5, pitch_freq=1,
        spine_yaw=0.6, spine_pitch=-3.2, spine_pitch_peak=0.94,
        scap=18.0, head_yaw=1.0, neck_yaw=0.8, toe_off=24.0, heel=9.0),
}

CTRL = {"FL": "ctrlF_L", "FR": "ctrlF_R", "BL": "ctrlB_L", "BR": "ctrlB_R"}
SCAP = {"FL": "scapula_L", "FR": "scapula_R"}
TOP = {"FL": "humerus_L", "FR": "humerus_R", "BL": "femur_L", "BR": "femur_R"}
CHAIN = {"FL": ("humerus_L", "radius_L"), "FR": ("humerus_R", "radius_R"),
         "BL": ("femur_L", "tibia_L"), "BR": ("femur_R", "tibia_R")}
SPINE = ["spine_02", "spine_03", "spine_04", "chest"]


def smoothstep(u):
    return u * u * (3.0 - 2.0 * u)


def bobwave(t, peak, freq, power):
    """Onda vertical del cuerpo. power=1 es una cosenoide simple; power>1
    concentra la subida en un pico estrecho y mantiene el cuerpo bajo el resto
    del ciclo. En galope eso es lo fisico: el cuerpo no flota durante el apoyo,
    se lanza en el despegue. Con cosenoide simple subia 84 mm mientras las manos
    seguian en el suelo y el IK no daba la longitud."""
    c = math.cos(2.0 * math.pi * freq * (t - peak))
    if power == 1:
        return c
    return 2.0 * (((c + 1.0) * 0.5) ** power) - 1.0


def toe_lift(deg):
    """Cuanto sube el tobillo para que los dedos no atraviesen el suelo
    al rotar el pie 'deg' grados hacia abajo. Derivado del brazo real."""
    a = d2r(deg)
    return 0.22 * math.sin(a) + 0.15 * (1.0 - math.cos(a))


def heel_lift(deg):
    a = d2r(deg)
    return 0.08 * math.sin(a) + 0.15 * (1.0 - math.cos(a))


def gait_offset(t, cfg, stride, lift, is_rear):
    duty = cfg["duty"]
    half = stride * duty / 2.0
    t = t % 1.0
    # La rodadura del pie es C1-continua en las dos costuras apoyo<->vuelo.
    # Antes la rampa de talon era lineal (codo de velocidad al plantar y al
    # llegar a plano) y el vuelo terminaba en -6 grados fijos mientras el apoyo
    # arrancaba en -heel: en galope eso son 3 grados de salto de posicion.
    # Medido: 139 mm de discontinuidad en la punta del pie.
    heel = cfg["heel"]
    toe = cfg["toe_off"]
    if t < duty:                                   # APOYO
        s = t / duty
        dy = -half + s * 2.0 * half
        arc = 0.0
        if s < 0.18:
            pitch = -heel * (1.0 - smoothstep(s / 0.18))
        elif s > 0.72:
            pitch = toe * smoothstep((s - 0.72) / 0.28)
        else:
            pitch = 0.0
    else:                                          # VUELO
        u = (t - duty) / (1.0 - duty)
        # Hermite con pendiente igual a la del apoyo en AMBOS extremos.
        # Con smoothstep la curva salia con pendiente cero, y como en apoyo el
        # pie esta quieto en el mundo (su desplazamiento local avanza al ritmo
        # del cuerpo), al despegar adquiria de golpe toda la velocidad de avance:
        # un salto medido de 52 mm en la punta del pie. Igualar pendientes hace
        # que el pie salga del suelo y aterrice con velocidad relativa nula.
        m = stride * (1.0 - duty)
        h00 = 2 * u ** 3 - 3 * u ** 2 + 1
        h10 = u ** 3 - 2 * u ** 2 + u
        h01 = -2 * u ** 3 + 3 * u ** 2
        h11 = u ** 3 - u ** 2
        dy = h00 * half + h01 * (-half) + (h10 + h11) * m
        # sin^2 y no sin^0.85: un exponente menor que 1 tiene pendiente INFINITA
        # en u=0, o sea que el pie despegaba con velocidad vertical ilimitada.
        # sin^2 sube y baja con pendiente nula en las dos costuras.
        arc = lift * math.sin(math.pi * u) ** 2
        if u < 0.45:                               # relaja el despegue
            a = smoothstep(u / 0.45)
            pitch = toe * (1.0 - a) + (-0.6 * heel) * a
        else:                                      # prepara el talon
            a = smoothstep((u - 0.45) / 0.55)
            pitch = (-0.6 * heel) * (1.0 - a) + (-heel) * a

    # La compensacion depende SOLO del angulo actual del pie, nunca de la fase.
    # Antes se aplicaba en apoyo y se reseteaba a 0 al entrar en vuelo, mientras
    # el pie seguia rotado en despegue: los dedos atravesaban el suelo justo ahi.
    if pitch > 0.0:
        comp = toe_lift(pitch)
    elif is_rear:
        comp = heel_lift(-pitch)
    else:
        comp = 0.0
    return dy, arc + comp, pitch


def assign(obj, act):
    ad = obj.animation_data or obj.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot"):
        s = list(act.slots)
        if s:
            ad.action_slot = s[0]


def build(arm, name, cfg, stride):
    pb = arm.pose.bones
    cycle, n = cfg["cycle"], cfg["cycle"] * cfg["cycles"]
    duty, peak, sp_pk = cfg["duty"], cfg["bob_peak"], cfg["spine_pitch_peak"]
    half = stride * duty / 2.0

    for b in (["COG", "pelvis", "neck_01", "neck_02", "head", "tail_01", "root"]
              + SPINE + list(SCAP.values()) + list(CTRL.values())):
        pb[b].rotation_mode = 'XYZ'

    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act

    Rroot = pb["root"].bone.matrix_local.to_3x3().inverted()
    Rcog = pb["COG"].bone.matrix_local.to_3x3().inverted()
    Rc = {k: pb[v].bone.matrix_local.to_3x3().inverted() for k, v in CTRL.items()}

    for f in range(1, n + 1):
        p = (f - 1) / float(cycle)
        t = p % 1.0
        pb["root"].location = Rroot @ Vector((0.0, -stride * p, 0.0))
        pb["root"].keyframe_insert("location", frame=f)

        bp = cfg.get("bob_pow", 1)
        pb["COG"].location = Rcog @ Vector((
            cfg["sway"] * math.cos(2 * math.pi * (t - peak)), 0.0,
            cfg["bob"] * bobwave(t, peak, cfg["bob_freq"], bp)))
        pb["COG"].rotation_euler = (
            d2r(cfg["pitch"] * bobwave(t, peak, cfg["pitch_freq"], bp)),
            d2r(-cfg["roll"] * math.cos(2 * math.pi * (t - peak))),
            d2r(cfg["yaw"] * math.sin(2 * math.pi * (t - peak))))
        pb["COG"].keyframe_insert("location", frame=f)
        pb["COG"].keyframe_insert("rotation_euler", frame=f)

        pb["pelvis"].rotation_euler = (
            d2r(-cfg["spine_pitch"] * 0.8 * math.cos(2 * math.pi * (t - sp_pk))), 0,
            d2r(-1.73 * cfg["spine_yaw"] * math.sin(2 * math.pi * (t - peak))))
        pb["pelvis"].keyframe_insert("rotation_euler", frame=f)

        for i, nm in enumerate(SPINE):
            pb[nm].rotation_euler = (
                d2r(cfg["spine_pitch"] * math.cos(2 * math.pi * (t - sp_pk - 0.04 * i))), 0,
                d2r(cfg["spine_yaw"] * math.sin(2 * math.pi * (t - peak - 0.06 * (i + 1)))))
            pb[nm].keyframe_insert("rotation_euler", frame=f)

        hl = 0.10
        pf = cfg["pitch_freq"]
        pb["neck_01"].rotation_euler = (
            d2r(1.4 * math.cos(2 * math.pi * pf * (t - peak - hl))), 0,
            d2r(-cfg["neck_yaw"] * math.sin(2 * math.pi * (t - peak - hl))))
        pb["neck_02"].rotation_euler = (
            d2r(1.2 * math.cos(2 * math.pi * pf * (t - peak - hl))), 0,
            d2r(-0.9 * cfg["neck_yaw"] * math.sin(2 * math.pi * (t - peak - hl))))
        pb["head"].rotation_euler = (
            d2r(-1.8 * math.cos(2 * math.pi * pf * (t - peak - 2 * hl))), 0,
            d2r(-cfg["head_yaw"] * math.sin(2 * math.pi * (t - peak - 2 * hl))))
        for nm in ("neck_01", "neck_02", "head"):
            pb[nm].keyframe_insert("rotation_euler", frame=f)
        pb["tail_01"].rotation_euler = (d2r(3.0 * math.sin(4 * math.pi * t)), 0, 0)
        pb["tail_01"].keyframe_insert("rotation_euler", frame=f)

        for leg, ph in cfg["phases"].items():
            rear = leg[0] == "B"
            dy, dz, fp = gait_offset(t - ph, cfg, stride,
                                     cfg["lift_b"] if rear else cfg["lift_f"], rear)
            c = CTRL[leg]
            pb[c].location = Rc[leg] @ Vector((0.0, dy, dz))
            pb[c].rotation_euler = (d2r(fp), 0, 0)
            pb[c].keyframe_insert("location", frame=f)
            pb[c].keyframe_insert("rotation_euler", frame=f)
            if leg in SCAP:
                pb[SCAP[leg]].rotation_euler = (d2r(cfg["scap"] * (dy / half)), 0, 0)
                pb[SCAP[leg]].keyframe_insert("rotation_euler", frame=f)
    return act, n


def measure(arm, cfg, n, chain):
    """Peor ratio alcance/cadena estando apoyado, y z minimo del pie."""
    scn = bpy.context.scene
    scn.frame_start, scn.frame_end = 1, n
    M = arm.matrix_world
    worst, zmin = 0.0, 1e9
    who = (None, None, None)
    TIP = {"FL": "frontpaw_L", "FR": "frontpaw_R",
           "BL": "backpaw_L", "BR": "backpaw_R"}
    for f in range(1, n + 1):
        scn.frame_set(f)
        for leg, ph in cfg["phases"].items():
            t = ((f - 1) / float(cfg["cycle"]) - ph) % 1.0
            tip = M @ arm.pose.bones[TIP[leg]].tail
            zmin = min(zmin, tip.z)
            if t < cfg["duty"]:
                top = M @ arm.pose.bones[TOP[leg]].head
                tgt = M @ arm.pose.bones[CTRL[leg]].head
                r = (tgt - top).length / chain[leg]
                if r > worst:
                    worst = r
                    who = (leg, f, round(t / cfg["duty"], 2), round(top.z, 3))
    return worst, zmin, who


arm = bpy.data.objects["BEAR_RIG"]
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
chain = {k: arm.data.bones[a].length + arm.data.bones[b].length
         for k, (a, b) in CHAIN.items()}
print("CADENAS:", {k: round(v * 1000) for k, v in chain.items()})

# Barrido descendente: la relacion zancada->alcance NO es monotona (el balanceo
# del cuerpo pesa tanto como la zancada), asi que una busqueda binaria converge
# a un minimo falso. Se prueba de mayor a menor y se toma la primera que pasa.
final = {}
for name, cfg in GAITS.items():
    print(f"\n--- calibrando {name} (zancada objetivo {cfg['stride']:.2f}) ---")
    best_stride = None
    for k in range(10):
        s = cfg["stride"] * (1.0 - 0.05 * k)
        act, n = build(arm, "_tmp", cfg, s)
        assign(arm, act)
        ratio, zmin, who = measure(arm, cfg, n, chain)
        ok = ratio <= SAFE
        print(f"   zancada {s:.3f} -> alcance {ratio*100:5.1f}%  "
              f"z_pie {zmin*1000:+6.1f} mm  peor={who}  {'OK' if ok else ''}")
        bpy.data.actions.remove(act)
        if ok:
            best_stride = s
            break
    if best_stride is None:
        best_stride = cfg["stride"] * 0.30
        print("   !! no converge: se usa el 30% de la zancada objetivo")
    final[name] = best_stride
    print(f"   => ZANCADA FINAL {best_stride:.3f} m")

# reconstruir definitivo
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
info = {}
for name, cfg in GAITS.items():
    act, n = build(arm, name, cfg, final[name])
    info[name] = n
    speed = final[name] / (cfg["cycle"] / float(FPS))
    print(f"[{name}] {n} frames  zancada {final[name]:.2f} m  duty {cfg['duty']:.2f}"
          f"  -> {speed:.2f} m/s")

assign(arm, bpy.data.actions["OSO_Caminar"])
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = info["OSO_Caminar"]
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "bear_locomotion.blend"))
print("[OK] guardado bear_locomotion.blend")

