# -*- coding: utf-8 -*-
"""Piel deslizante: la escapula viaja por debajo del cuero.

El delta mush (Corrective Smooth) se probo y se descarto: medido y mirado,
ondulaba el lomo en vez de mejorarlo, porque suaviza un cage de 5.270 caras que
luego subdivide el Subsurf. Ademas nunca iba a producir deslizamiento: es un
corrector de artefactos, no una capa de piel.

Lo que si lo produce es reducir cuanto sigue la piel a la escapula. En un oso la
escapula recorre varios centimetros bajo un cuero suelto que apenas acompana.
Se pasa parte del peso de scapula_L/R al torax: el hueso conserva su recorrido
completo, la piel encima solo una fraccion. Es edicion de pesos, asi que viaja
por FBX.
"""
import bpy, math, sys
from mathutils import Vector

SLIDE = 4.0          # fraccion del movimiento de la escapula que sigue la piel
RECEIVER = "chest"

bear = bpy.data.objects["black_bear"]
arm = bpy.data.objects["BEAR_RIG"]
scn = bpy.context.scene


def assign(act):
    ad = arm.animation_data
    ad.action = act
    if hasattr(ad, "action_slot"):
        s = list(act.slots)
        if s:
            ad.action_slot = s[0]


def scapula_verts():
    """Vertices con peso en alguna escapula, y su peso total ahi."""
    gi = {g.name: g.index for g in bear.vertex_groups}
    idx = [gi[n] for n in ("scapula_L", "scapula_R") if n in gi]
    out = {}
    for v in bear.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in idx)
        if w > 1e-4:
            out[v.index] = w
    return out


def measure(tag, verts):
    """Recorrido de la piel sobre la escapula frente al del hueso.

    Medido en el marco del TORAX, no del root. Respecto al root, el movimiento
    comun del cuerpo (balanceo, cabeceo, avance) domina y tapa por completo el
    diferencial de la escapula: antes y despues salian identicos. La escapula
    cuelga del torax, asi que es ahi donde su recorrido propio es visible.
    """
    act = bpy.data.actions.get("OSO_Caminar")
    assign(act)
    n = 80
    skin, bone = [], []
    for f in range(1, n + 1, 2):
        scn.frame_set(f)
        bpy.context.view_layer.update()
        inv = arm.pose.bones["chest"].matrix.inverted()
        ob = bear.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ob.to_mesh()
        pos = Vector((0, 0, 0))
        for i in verts:
            if i < len(me.vertices):
                pos += me.vertices[i].co
        pos /= max(1, len(verts))
        ob.to_mesh_clear()
        skin.append(inv @ pos)
        bone.append(inv @ arm.pose.bones["scapula_L"].tail)

    def rng(a):
        return max((p - q).length for p in a for q in a)
    rs, rb = rng(skin), rng(bone)
    print(f"  [{tag}] recorrido del hueso {rb*1000:5.1f} mm   "
          f"de la piel {rs*1000:5.1f} mm   ratio {rs/max(1e-6, rb)*100:.0f}%")
    return rs, rb


# ---- quitar el delta mush descartado ----
cs = bear.modifiers.get("PielDeslizante")
if cs:
    bear.modifiers.remove(cs)
    print("[PIEL] Corrective Smooth eliminado:", [m.name for m in bear.modifiers])

# el subsurf no cambia el analisis y multiplica el coste
subsurf = [m for m in bear.modifiers if m.type == 'SUBSURF']
for m in subsurf:
    m.show_viewport = False

# Guarda de idempotencia: transferir pesos NO es reversible, y una segunda
# pasada aplicaria SLIDE al cuadrado sin avisar.
if bear.get("skin_slide_applied"):
    print(f"[PIEL] ya aplicado (SLIDE={bear['skin_slide_applied']}), no se repite")
    sys.exit()

sv = scapula_verts()
print(f"[PIEL] {len(sv)} vertices con peso de escapula")
measure("antes", list(sv))

# ---- transferir peso de escapula al torax ----
gi = {g.name: g.index for g in bear.vertex_groups}
if RECEIVER not in gi:
    print("!! falta el grupo", RECEIVER)
    sys.exit()
moved = 0.0
for name in ("scapula_L", "scapula_R"):
    if name not in gi:
        continue
    g = bear.vertex_groups[name]
    rec = bear.vertex_groups[RECEIVER]
    for v in bear.data.vertices:
        w = 0.0
        cur = 0.0
        for gr in v.groups:
            if gr.group == gi[name]:
                w = gr.weight
            elif gr.group == gi[RECEIVER]:
                cur = gr.weight
        if w <= 1e-4:
            continue
        # SLIDE<1 aparta peso de la escapula (mas deslizamiento);
        # SLIDE>1 se lo devuelve quitandoselo al torax (la paletilla se marca).
        new_w = min(1.0, w * SLIDE)
        delta = new_w - w
        if delta > 0:
            delta = min(delta, cur)          # no se puede robar mas del que hay
            new_w = w + delta
        g.add([v.index], new_w, 'REPLACE')
        rec.add([v.index], max(0.0, cur - delta), 'REPLACE')
        moved += abs(delta)
print(f"[PIEL] peso movido entre escapula y {RECEIVER}: {moved:.1f} "
      f"(SLIDE={SLIDE})")

bear["skin_slide_applied"] = SLIDE
measure("despues", list(sv))

for m in subsurf:
    m.show_viewport = True
bpy.ops.wm.save_mainfile()
print("[OK] guardado")



