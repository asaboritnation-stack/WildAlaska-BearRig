# -*- coding: utf-8 -*-
"""Rig definitivo del oso: esqueleto plantigrado + IK + skinning."""
import bpy, math, os
from mathutils import Vector

OUT_DIR = r"C:\Users\sabo_\Downloads\bear_rig"
os.makedirs(OUT_DIR, exist_ok=True)

# =====================================================================
#  ESQUELETO   (oso mira a -Y, arriba +Z, izquierda +X)
#  nombre: (head, tail, parent, connect, deform)
# =====================================================================
B = {}
L = {}

# --- controles (no deforman) ---
B["root"] = ((0, 0.60, 0.0), (0, 0.10, 0.0), None, False, False)
B["COG"]  = ((0, 0.40, 1.10), (0, 0.40, 1.42), "root", False, False)

# --- columna ---
B["pelvis"]   = ((0, 0.40, 1.10), (0, 0.72, 1.04), "COG",      False, True)
B["spine_01"] = ((0, 0.40, 1.10), (0, 0.15, 1.13), "COG",      False, True)
B["spine_02"] = ((0, 0.15, 1.13), (0,-0.10, 1.14), "spine_01", True,  True)
B["spine_03"] = ((0,-0.10, 1.14), (0,-0.35, 1.13), "spine_02", True,  True)
B["spine_04"] = ((0,-0.35, 1.13), (0,-0.58, 1.10), "spine_03", True,  True)
B["chest"]    = ((0,-0.58, 1.10), (0,-0.76, 1.02), "spine_04", True,  True)
B["neck_01"]  = ((0,-0.76, 1.02), (0,-0.86, 0.97), "chest",    True,  True)
B["neck_02"]  = ((0,-0.86, 0.97), (0,-0.95, 0.93), "neck_01",  True,  True)
B["head"]     = ((0,-0.95, 0.93), (0,-1.18, 0.87), "neck_02",  True,  True)
B["jaw"]      = ((0,-1.08, 0.82), (0,-1.30, 0.73), "head",     False, True)
B["tail_01"]  = ((0, 0.76, 1.06), (0, 0.84, 1.02), "pelvis",   False, True)
B["tail_02"]  = ((0, 0.84, 1.02), (0, 0.88, 0.97), "tail_01",  True,  True)

L["ear"] = ((0.15,-0.96, 1.05), (0.22,-0.93, 1.18), "head", False, True)

# --- masas blandas (jiggle) ---
# Huesos hoja dentro de la carne. No los mueve el animador: su desplazamiento
# se hornea como muelle amortiguado que persigue a su padre (10_bake_jiggle.py).
# En huesos y no en soft body porque asi viaja por FBX a UE.
B["jiggle_belly"]   = ((0,-0.06, 0.58), (0,-0.06, 0.45), "spine_03", False, True)
B["jiggle_brisket"] = ((0,-0.58, 0.72), (0,-0.58, 0.61), "chest",    False, True)
L["jiggle_jowl"]    = ((0.085,-1.04, 0.79), (0.105,-1.12, 0.73), "head",   False, True)
L["jiggle_thigh"]   = ((0.26, 0.50, 0.76), (0.29, 0.56, 0.64),   "pelvis", False, True)

# --- pata delantera (plantigrada) ---
# Codo desplazado hacia atras respecto a la linea hombro->carpo: alarga la
# cadena a 725 mm sin mover sus extremos. Con el codo en -0.31/0.47 la cadena
# medía 679 mm para una distancia recta de 639 mm = 94% de extension en reposo,
# sin margen: cualquier subida del cuerpo sobreextendia el IK y despegaba el pie.
L["scapula"]  = ((0.14,-0.40, 1.09), (0.20,-0.52, 0.76), "chest",   False, True)
L["humerus"]  = ((0.20,-0.52, 0.76), (0.21,-0.26, 0.50), "scapula", True,  True)
L["radius"]   = ((0.21,-0.26, 0.50), (0.215,-0.33, 0.15), "humerus",True,  True)
L["carpus"]   = ((0.215,-0.33, 0.15), (0.215,-0.40, 0.05), "radius",True,  True)
L["frontpaw"] = ((0.215,-0.40, 0.05), (0.215,-0.55, 0.03), "carpus",True,  True)

# --- pata trasera (calcaneo apoyado) ---
# Misma correccion: rodilla mas adelantada -> cadena 915 mm sobre 805 mm rectos.
L["femur"]    = ((0.19, 0.58, 1.00), (0.21, 0.40, 0.58), "pelvis", False, True)
L["tibia"]    = ((0.21, 0.40, 0.58), (0.23, 0.66, 0.20), "femur",  True,  True)
L["tarsus"]   = ((0.23, 0.66, 0.20), (0.235, 0.74, 0.05), "tibia", True,  True)
L["backpaw"]  = ((0.235, 0.74, 0.05), (0.235, 0.44, 0.03), "tarsus",True, True)

# --- controles IK ---
# head = efector final de la cadena;  orientacion IDENTICA al hueso del pie,
# para que el Copy Rotation en espacio de mundo sea neutro en reposo.
L["ctrlF"] = ((0.215,-0.33, 0.15), (0.215,-0.40, 0.05), "root", False, False)
L["ctrlB"] = ((0.23,  0.66, 0.20), (0.235, 0.74, 0.05), "root", False, False)

LEG_BONES = ["humerus", "radius", "femur", "tibia",
             "carpus", "tarsus", "ctrlF", "ctrlB"]

def mirror(p):
    return (-p[0], p[1], p[2])

# =====================================================================
def build():
    scn = bpy.context.scene
    bear = bpy.data.objects['black_bear']

    arm_data = bpy.data.armatures.new("bear_armature")
    arm = bpy.data.objects.new("BEAR_RIG", arm_data)
    scn.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    made = {}
    def add(name, head, tail, deform):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        made[name] = b

    for n, (h, t, p, c, d) in B.items():
        add(n, h, t, d)
    for n, (h, t, p, c, d) in L.items():
        add(n + "_L", h, t, d)
        add(n + "_R", mirror(h), mirror(t), d)

    def link(name, pname, connect):
        if pname is not None:
            made[name].parent = made[pname]
            made[name].use_connect = connect

    for n, (h, t, p, c, d) in B.items():
        link(n, p, c)
    for n, (h, t, p, c, d) in L.items():
        link(n + "_L", (p + "_L") if p in L else p, c)
        link(n + "_R", (p + "_R") if p in L else p, c)

    # roll: eje Z del hueso hacia +Y global => bisagra sobre X global
    for base in LEG_BONES:
        for s in ("_L", "_R"):
            made[base + s].align_roll(Vector((0, 1, 0)))

    bpy.ops.object.mode_set(mode='OBJECT')

    # ---------- IK ----------
    pb = arm.pose.bones
    def add_ik(bone, target, chain):
        c = pb[bone].constraints.new('IK')
        c.target = arm
        c.subtarget = target
        c.chain_count = chain
        c.use_tail = True

    for s in ("_L", "_R"):
        add_ik("radius" + s, "ctrlF" + s, 2)
        add_ik("tibia" + s, "ctrlB" + s, 2)
        # bisagra pura en codo y rodilla; solo anti-torsion arriba
        for b in ("radius" + s, "tibia" + s):
            pb[b].lock_ik_y = True
            pb[b].lock_ik_z = True
        for b in ("humerus" + s, "femur" + s):
            pb[b].lock_ik_y = True

    # ---------- ORIENTACION DEL PIE ----------
    # Sin esto el pie hereda el giro del antebrazo/tibia que resuelve el IK:
    # rota mientras esta apoyado y arrastra los dedos por el suelo.
    # El pie debe obedecer al control, no a la pata.
    def foot_lock(foot, ctrl):
        c = pb[foot].constraints.new('COPY_ROTATION')
        c.target = arm
        c.subtarget = ctrl
        c.target_space = 'WORLD'
        c.owner_space = 'WORLD'
        c.mix_mode = 'REPLACE'

    for s in ("_L", "_R"):
        foot_lock("carpus" + s, "ctrlF" + s)
        foot_lock("tarsus" + s, "ctrlB" + s)

    print(f"[RIG] huesos: {len(arm_data.bones)}  deform: "
          f"{len([b for b in arm_data.bones if b.use_deform])}")

    # ---------- SKINNING ----------
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    bear.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    try:
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')
        print("[SKIN] pesos automaticos OK")
    except Exception as e:
        print("[SKIN] fallo heat weighting:", e, "-> envelope")
        bpy.ops.object.parent_set(type='ARMATURE_ENVELOPE')

    # armature ANTES del subsurf
    names = [m.name for m in bear.modifiers]
    print("[SKIN] modificadores:", names)
    for i, m in enumerate(bear.modifiers):
        if m.type == 'ARMATURE' and i != 0:
            bpy.context.view_layer.objects.active = bear
            bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
            print("[SKIN] armature movido al indice 0")
            break
    print("[SKIN] orden final:", [m.name for m in bear.modifiers])

    vg = [g.name for g in bear.vertex_groups]
    print(f"[SKIN] grupos de vertices: {len(vg)}")
    return arm, bear


arm, bear = build()
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "bear_rigged.blend"))
print("[OK] guardado:", os.path.join(OUT_DIR, "bear_rigged.blend"))
