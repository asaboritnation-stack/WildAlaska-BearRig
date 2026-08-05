# -*- coding: utf-8 -*-
"""Terreno irregular + adaptacion procedural de la marcha.

El ciclo plano ya es correcto: arco, rodadura y tiempos estan verificados. Esta
capa NO lo reescribe, le suma un delta:

  - cada pie se planta UNA vez al inicio de su apoyo, en el punto donde el
    raycast toca el terreno, y se queda ahi todo el apoyo. Raycastear cada frame
    y pegar el pie lo haria patinar en cuanto el terreno suba o baje bajo el.
  - en vuelo el desplazamiento vertical interpola entre el punto que abandona y
    el que va a pisar.
  - el pie rota para alinearse con la normal del terreno.
  - el cuerpo sigue la media de apoyos, con cabeceo y alabeo segun la diferencia
    delante-detras e izquierda-derecha.
"""
import bpy, math, os
from mathutils import Vector, Matrix

OUT_DIR = r"C:\Users\sabo_\Downloads\bear_rig"
d2r = math.radians

GAITS = {
    "OSO_Caminar": dict(n=80, cycle=40, duty=0.60,
                        phases={"BL": 0.00, "FL": 0.18, "BR": 0.50, "FR": 0.68}),
    "OSO_Trotar":  dict(n=72, cycle=24, duty=0.45,
                        phases={"FL": 0.00, "BR": 0.00, "FR": 0.50, "BL": 0.50}),
    "OSO_Galopar": dict(n=54, cycle=18, duty=0.32,
                        phases={"BL": 0.00, "BR": 0.12, "FL": 0.45, "FR": 0.57}),
}
CTRL = {"FL": "ctrlF_L", "FR": "ctrlF_R", "BL": "ctrlB_L", "BR": "ctrlB_R"}
TIP = {"FL": "frontpaw_L", "FR": "frontpaw_R", "BL": "backpaw_L", "BR": "backpaw_R"}
TOP = {"FL": "humerus_L", "FR": "humerus_R", "BL": "femur_L", "BR": "femur_R"}
CHAIN = {"FL": ("humerus_L", "radius_L"), "FR": ("humerus_R", "radius_R"),
         "BL": ("femur_L", "tibia_L"), "BR": ("femur_R", "tibia_R")}

# amplitud contenida: el terreno no puede exigir mas de lo que la cadena alcanza
BODY_FOLLOW = 1.00      # cuanto del terreno sigue el cuerpo
PITCH_GAIN = 14.0       # grados por metro de desnivel delante-detras
ROLL_GAIN = 10.0        # grados por metro de desnivel izquierda-derecha


def height(x, y):
    return (0.055 * math.sin(y * 2.4)
            + 0.035 * math.cos(x * 3.0 + y * 1.6)
            + 0.025 * math.sin(y * 5.0 + 1.2)
            - 0.025 * y)


def build_terrain(half=9.0, cell=0.09):
    n = int(half * 2 / cell)
    verts, faces = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            x = -half + i * cell
            y = -half + j * cell
            verts.append((x, y, height(x, y)))
    w = n + 1
    for j in range(n):
        for i in range(n):
            a = j * w + i
            faces.append((a, a + 1, a + w + 1, a + w))
    me = bpy.data.meshes.new("terrain_mesh")
    ob = bpy.data.objects.new("TERRAIN", me)
    bpy.context.scene.collection.objects.link(ob)
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("terreno")
    mat.use_nodes = True
    b = mat.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (0.34, 0.33, 0.30, 1)
        b.inputs["Roughness"].default_value = 0.95
    mat.diffuse_color = (0.40, 0.39, 0.36, 1)
    me.materials.append(mat)
    zs = [v[2] for v in verts]
    print(f"[TERRENO] {len(faces)} caras  z de {min(zs)*100:+.1f} a {max(zs)*100:+.1f} cm")
    return ob


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def cast(terrain, x, y):
    """Raycast vertical CONTRA EL TERRENO.

    scene.ray_cast traza contra todo lo que haya en la escena: desde arriba lo
    primero que encuentra es el lomo del propio oso, y las pisadas salian a
    +137 cm sobre un terreno que no pasa de +29. Hay que acotar al objeto.
    """
    ok, loc, nor, _ = terrain.ray_cast(Vector((x, y, 6.0)),
                                       Vector((0, 0, -1)), distance=30.0)
    if ok:
        return loc.z, nor.copy()
    return 0.0, Vector((0, 0, 1))


def assign(arm, act):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot"):
        s = list(act.slots)
        if s:
            ad.action_slot = s[0]


def adapt(arm, name, cfg, terrain):
    act = bpy.data.actions.get(name)
    if act is None:
        return
    assign(arm, act)
    scn = bpy.context.scene
    scn.frame_start, scn.frame_end = 1, cfg["n"]
    pb = arm.pose.bones
    dg = bpy.context.evaluated_depsgraph_get()
    n, cyc, duty = cfg["n"], cfg["cycle"], cfg["duty"]

    # ---- PASADA 1: leer el ciclo plano ----
    world = {k: [] for k in CTRL}
    loc0 = {k: [] for k in CTRL}
    rot0 = {k: [] for k in CTRL}
    cog0, cogr0 = [], []
    for f in range(1, n + 1):
        scn.frame_set(f)
        bpy.context.view_layer.update()
        for k, b in CTRL.items():
            world[k].append(pb[b].matrix.translation.copy())
            loc0[k].append(pb[b].location.copy())
            rot0[k].append(Vector(pb[b].rotation_euler))
        cog0.append(pb["COG"].location.copy())
        cogr0.append(Vector(pb["COG"].rotation_euler))

    def stance(k, f):
        return (((f - 1) / float(cyc) - cfg["phases"][k]) % 1.0) < duty

    # ---- plantadas: un raycast por pisada, no uno por frame ----
    dz = {k: [0.0] * n for k in CTRL}
    nor = {k: [Vector((0, 0, 1))] * n for k in CTRL}
    plants = {}
    for k in CTRL:
        st = [stance(k, f) for f in range(1, n + 1)]
        starts = [i for i in range(n) if st[i] and (i == 0 or not st[i - 1])]
        if not starts:
            starts = [0]
        ev = []
        for s in starts:
            p = world[k][s]
            z, nv = cast(terrain, p.x, p.y)
            ev.append((s, z, nv))

        # Pisadas sinteticas en los bordes. Sin ellas, el primer vuelo no tiene
        # pisada anterior y el ultimo no tiene siguiente: el codigo usaba la
        # actual como si fuera ambas y el pie entraba en cuadro a una altura
        # que no era la del terreno bajo el. Eso es un salto visible al aparecer.
        if not st[0]:
            p0 = world[k][0]
            z0, n0 = cast(terrain, p0.x, p0.y)
            ev.insert(0, (-1, z0, n0))
        pl = world[k][n - 1]
        zl, nl = cast(terrain, pl.x, pl.y)
        ev.append((n + 1, zl, nl))
        plants[k] = [e for e in ev if 0 <= e[0] < n]

        # apoyo: constante en la pisada actual. vuelo: interpola a la siguiente.
        for i in range(n):
            cur = 0
            for j, (s, z, nv) in enumerate(ev):
                if i >= s:
                    cur = j
            s, z, nv = ev[cur]
            if st[i]:
                dz[k][i] = z
                nor[k][i] = nv
            else:
                nxt = ev[cur + 1] if cur + 1 < len(ev) else ev[cur]
                lift_start = max(0, s)
                for j in range(max(0, s), n):
                    if not st[j]:
                        lift_start = j
                        break
                span = max(1, nxt[0] - lift_start)
                u = smoothstep((i - lift_start) / float(span))
                dz[k][i] = z * (1 - u) + nxt[1] * u
                nor[k][i] = (nv * (1 - u) + nxt[2] * u).normalized()

    # ---- cuerpo: sigue la media de apoyos ----
    body, pitch, roll = [], [], []
    for i in range(n):
        f = i + 1
        wts, tot = {}, 0.0
        for k in CTRL:
            w = 1.0 if stance(k, f) else 0.25
            wts[k] = w
            tot += w
        avg = sum(dz[k][i] * wts[k] for k in CTRL) / tot
        fr = (dz["FL"][i] + dz["FR"][i]) * 0.5
        bk = (dz["BL"][i] + dz["BR"][i]) * 0.5
        lf = (dz["FL"][i] + dz["BL"][i]) * 0.5
        rt = (dz["FR"][i] + dz["BR"][i]) * 0.5
        body.append(avg * BODY_FOLLOW)
        pitch.append(-(fr - bk) * PITCH_GAIN)
        roll.append(-(lf - rt) * ROLL_GAIN)

    def smooth_series(a, passes=2):
        for _ in range(passes):
            a = [(a[max(0, i - 1)] + 2 * a[i] + a[min(len(a) - 1, i + 1)]) / 4.0
                 for i in range(len(a))]
        return a
    body = smooth_series(body)
    pitch = smooth_series(pitch)
    roll = smooth_series(roll)

    # ---- PASADA 2: escribir ----
    Rc = {k: pb[b].bone.matrix_local.to_3x3() for k, b in CTRL.items()}
    Rcog = pb["COG"].bone.matrix_local.to_3x3()
    for i in range(n):
        f = i + 1
        for k, b in CTRL.items():
            pbb = pb[b]
            pbb.location = loc0[k][i] + Rc[k].inverted() @ Vector((0, 0, dz[k][i]))
            # orientacion mundial = alinear con la normal, sobre la rodadura plana
            align = Vector((0, 0, 1)).rotation_difference(nor[k][i]).to_matrix()
            basis = (Rc[k].inverted() @ align @ Rc[k]
                     @ Matrix.Rotation(rot0[k][i].x, 3, 'X'))
            pbb.rotation_euler = basis.to_euler('XYZ')
            pbb.keyframe_insert("location", frame=f)
            pbb.keyframe_insert("rotation_euler", frame=f)
        pb["COG"].location = cog0[i] + Rcog.inverted() @ Vector((0, 0, body[i]))
        pb["COG"].rotation_euler = (cogr0[i].x + d2r(pitch[i]),
                                    cogr0[i].y + d2r(roll[i]),
                                    cogr0[i].z)
        pb["COG"].keyframe_insert("location", frame=f)
        pb["COG"].keyframe_insert("rotation_euler", frame=f)

    # ---- PASADA 3: alivio de alcance ----
    # El terreno anade demanda vertical que la cadena puede no dar. En vez de
    # estimarla, se mide: cuanto se pasa cada pata apoyada, y se baja el cuerpo
    # exactamente eso. Bajar comprime las otras patas, y comprimir el IK si sabe.
    SAFE = 0.985
    chain = {k: arm.data.bones[a].length + arm.data.bones[b].length
             for k, (a, b) in CHAIN.items()}
    relief = [0.0] * n
    for it in range(4):
        need = [0.0] * n
        worst = 0.0
        for i in range(n):
            f = i + 1
            scn.frame_set(f)
            bpy.context.view_layer.update()
            for k in CTRL:
                if not stance(k, f):
                    continue
                d = (pb[CTRL[k]].head - pb[TOP[k]].head).length
                worst = max(worst, d / chain[k])
                over = d - SAFE * chain[k]
                if over > need[i]:
                    need[i] = over
        if max(need) < 1e-4:
            break
        need = smooth_series(need, passes=2)
        relief = [relief[i] + need[i] * 1.35 for i in range(n)]   # sobre-relaja
        for i in range(n):
            f = i + 1
            pb["COG"].location = (cog0[i] + Rcog.inverted()
                                  @ Vector((0, 0, body[i] - relief[i])))
            pb["COG"].keyframe_insert("location", frame=f)
    if max(relief) > 1e-5:
        print(f"  [{name}] alivio de alcance: hasta {max(relief)*1000:.1f} mm "
              f"de descenso del cuerpo ({it+1} iteraciones)")

    zs = [z for k in CTRL for (_, z, _) in plants[k]]
    print(f"  [{name}] pisadas {sum(len(plants[k]) for k in CTRL)}  "
          f"desnivel pisado {min(zs)*100:+.1f} a {max(zs)*100:+.1f} cm")


def verify(arm, terrain):
    scn = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    chain = {k: arm.data.bones[a].length + arm.data.bones[b].length
             for k, (a, b) in CHAIN.items()}
    print("\n===== VERIFICACION SOBRE TERRENO =====")
    for name, cfg in GAITS.items():
        act = bpy.data.actions.get(name)
        if act is None:
            continue
        assign(arm, act)
        n, cyc, duty = cfg["n"], cfg["cycle"], cfg["duty"]
        scn.frame_start, scn.frame_end = 1, n
        # Se mide solo la FASE PLANA del apoyo (s entre 0,25 y 0,70). Fuera de
        # ella el pie rueda sobre talon y dedos a proposito, y contarlo mezclaria
        # rodadura legitima con error de colocacion.
        gap, gap_all, reach_worst = [], [], 0.0
        anchors = {k: [] for k in CTRL}
        for f in range(1, n + 1):
            scn.frame_set(f)
            bpy.context.view_layer.update()
            for k in CTRL:
                t = ((f - 1) / float(cyc) - cfg["phases"][k]) % 1.0
                if t >= duty:
                    anchors[k].append(None)
                    continue
                s = t / duty
                tip = arm.pose.bones[TIP[k]].tail
                gz, _ = cast(terrain, tip.x, tip.y)
                gap_all.append(tip.z - gz)
                d = (arm.pose.bones[CTRL[k]].head
                     - arm.pose.bones[TOP[k]].head).length
                reach_worst = max(reach_worst, d / chain[k])
                if 0.25 <= s <= 0.70:
                    gap.append(tip.z - gz)
                    # el patinaje se mide en el TOBILLO: es lo que el IK fija.
                    # medirlo en la punta contaria el giro del pie como arrastre.
                    anchors[k].append(arm.pose.bones[CTRL[k]].head.copy())
                else:
                    anchors[k].append(None)

        slide_worst = 0.0
        for k in CTRL:
            cur = []
            for e in anchors[k] + [None]:
                if e is None:
                    if len(cur) > 2:
                        xs = [p.x for p in cur]
                        ys = [p.y for p in cur]
                        slide_worst = max(slide_worst,
                                          max(xs) - min(xs), max(ys) - min(ys))
                    cur = []
                else:
                    cur.append(e)
        # ---- detector de saltos ----
        # Un tiron de un frame no se ve en un contact sheet pero si en video.
        # Se mide el desplazamiento por frame de cada pie y del cuerpo, y se
        # compara con la mediana: un pico muy por encima es un salto.
        traj = {k: [] for k in CTRL}
        cog = []
        for f in range(1, n + 1):
            scn.frame_set(f)
            bpy.context.view_layer.update()
            for k in CTRL:
                traj[k].append(arm.pose.bones[TIP[k]].tail.copy())
            cog.append(arm.pose.bones["COG"].head.copy())
        # Se mide la SEGUNDA diferencia, no la velocidad. Una pata en vuelo se
        # mueve rapido y eso es correcto; lo que delata un tiron es la
        # discontinuidad, no la rapidez. Comparar velocidades contra la mediana
        # marcaba como salto casi todo el vuelo, porque la mediana esta dominada
        # por los frames de apoyo, que valen cero.
        def accel(series):
            return [(series[i + 1] - 2 * series[i] + series[i - 1]).length
                    for i in range(1, len(series) - 1)]

        pops = []
        for k, series in list(traj.items()) + [("COG", cog)]:
            a = accel(series)
            if len(a) < 5:
                continue
            med = sorted(a)[len(a) // 2]
            for i, v in enumerate(a):
                if v > max(med * 8.0, 0.025):
                    pops.append((k, i + 2, v))
        pops.sort(key=lambda e: -e[2])

        print(f"  {name}:")
        if pops:
            print(f"     !! SALTOS DETECTADOS: {len(pops)}")
            for k, f, v in pops[:6]:
                print(f"        {k} entre frame {f} y {f+1}: {v*1000:.0f} mm")
        else:
            print("     saltos de un frame: ninguno")
        print(f"     separacion pie-terreno (fase plana) {min(gap)*1000:+.1f} a "
              f"{max(gap)*1000:+.1f} mm   [reposo = +30,0]")
        print(f"     separacion en todo el apoyo         {min(gap_all)*1000:+.1f} a "
              f"{max(gap_all)*1000:+.1f} mm   (incluye rodadura)")
        print(f"     patinaje del tobillo {slide_worst*1000:5.1f} mm     "
              f"alcance IK {reach_worst*100:.1f}%")


arm = bpy.data.objects["BEAR_RIG"]
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='POSE')
terrain = build_terrain()
for nm, cfg in GAITS.items():
    adapt(arm, nm, cfg, terrain)
verify(arm, terrain)
assign(arm, bpy.data.actions["OSO_Caminar"])
bpy.context.scene.frame_end = GAITS["OSO_Caminar"]["n"]
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "bear_terrain.blend"))
print("[OK] guardado bear_terrain.blend")


