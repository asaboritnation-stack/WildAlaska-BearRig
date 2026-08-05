import bpy, bmesh
from mathutils import Vector

ob = bpy.data.objects['black_bear']
me = ob.data

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()

# --- islas conectadas ---
seen = set()
islands = []
for v in bm.verts:
    if v.index in seen:
        continue
    stack = [v]
    comp = []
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

print("\n===== ISLAS DE GEOMETRIA =====")
print("total islas:", len(islands))
islands.sort(key=len, reverse=True)
for i, comp in enumerate(islands[:15]):
    xs = [v.co.x for v in comp]; ys = [v.co.y for v in comp]; zs = [v.co.z for v in comp]
    cx = sum(xs)/len(xs); cy = sum(ys)/len(ys); cz = sum(zs)/len(zs)
    print(f"  isla {i:2d}: {len(comp):5d} verts  "
          f"size=({max(xs)-min(xs):.3f},{max(ys)-min(ys):.3f},{max(zs)-min(zs):.3f})  "
          f"centro=({cx:.3f},{cy:.3f},{cz:.3f})")

# --- pose / apoyo en suelo ---
zs = [v.co.z for v in bm.verts]
zmin, zmax = min(zs), max(zs)
print("\n===== POSE =====")
print(f"Z min = {zmin:.4f}   Z max = {zmax:.4f}   altura = {zmax-zmin:.4f}")
ys = [v.co.y for v in bm.verts]
print(f"Y min = {min(ys):.4f}   Y max = {max(ys):.4f}   largo  = {max(ys)-min(ys):.4f}")

thr = zmin + (zmax - zmin) * 0.04
ground = [v for v in bm.verts if v.co.z <= thr]
print(f"\nverts en contacto con suelo (4% inferior): {len(ground)}")
q = {'front_L': 0, 'front_R': 0, 'back_L': 0, 'back_R': 0}
ymid = (max(ys) + min(ys)) / 2
for v in ground:
    fb = 'front' if v.co.y > ymid else 'back'
    lr = 'L' if v.co.x > 0 else 'R'
    q[f'{fb}_{lr}'] += 1
print("distribucion por cuadrante:", q)
apoyos = sum(1 for k in q if q[k] > 5)
print(f"-> puntos de apoyo detectados: {apoyos}  =>",
      "CUADRUPEDO" if apoyos >= 4 else "BIPEDO / SENTADO")

# --- simetria en X ---
tol = 0.001
coords = {}
for v in bm.verts:
    coords[(round(v.co.x,3), round(v.co.y,3), round(v.co.z,3))] = True
mirrored = sum(1 for v in bm.verts
               if (round(-v.co.x,3), round(v.co.y,3), round(v.co.z,3)) in coords)
print(f"\n===== SIMETRIA X =====")
print(f"verts con espejo exacto: {mirrored}/{len(bm.verts)}  ({100*mirrored/len(bm.verts):.1f}%)")

# --- subsurf ---
print("\n===== SUBSURF =====")
for m in ob.modifiers:
    if m.type == 'SUBSURF':
        print(f"  viewport levels : {m.levels}")
        print(f"  render levels   : {m.render_levels}")
        base = len(me.polygons)
        print(f"  cage            : {base} polys")
        print(f"  -> nivel 1      : ~{base*4} polys")
        print(f"  -> nivel 2      : ~{base*16} polys")
        print(f"  -> nivel {m.render_levels} (render): ~{base*(4**m.render_levels)} polys")

bm.free()
