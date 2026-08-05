import bpy, bmesh
from mathutils import Vector

ob = bpy.data.objects['black_bear']
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.verts.ensure_lookup_table()
V = [v.co.copy() for v in bm.verts]

xs = [c.x for c in V]; ys = [c.y for c in V]; zs = [c.z for c in V]
XMIN, XMAX = min(xs), max(xs)
YMIN, YMAX = min(ys), max(ys)
ZMIN, ZMAX = min(zs), max(zs)
print(f"BBOX  X[{XMIN:.3f},{XMAX:.3f}]  Y[{YMIN:.3f},{YMAX:.3f}]  Z[{ZMIN:.3f},{ZMAX:.3f}]")
print("Frente = -Y (ojos en Y=-1.147).  Cola = +Y")

# ---------- 1. PATAS: clusters de contacto ----------
thr = ZMIN + (ZMAX - ZMIN) * 0.05
ground = [c for c in V if c.z <= thr]
ymid = (YMAX + YMIN) / 2.0
paws = {}
for name, fx, fy in (("FL", +1, -1), ("FR", -1, -1), ("BL", +1, +1), ("BR", -1, +1)):
    sel = [c for c in ground
           if (c.x > 0) == (fx > 0) and ((c.y < ymid) == (fy < 0))]
    if not sel:
        continue
    cx = sum(c.x for c in sel)/len(sel)
    cy = sum(c.y for c in sel)/len(sel)
    cz = min(c.z for c in sel)
    paws[name] = Vector((cx, cy, cz))
    print(f"PATA {name}: n={len(sel):4d}  centro=({cx:+.4f}, {cy:+.4f}, {cz:+.4f})  "
          f"Yrange=[{min(c.y for c in sel):+.3f},{max(c.y for c in sel):+.3f}]")

# ---------- 2. TRAZADO DE PIERNA ----------
def trace_leg(start, zmax_trace, radius=0.20, steps=18):
    """Sigue el eje de la pierna hacia arriba siguiendo el centroide local."""
    out = []
    cx, cy = start.x, start.y
    z0 = start.z
    for i in range(steps + 1):
        z = z0 + (zmax_trace - z0) * i / steps
        band = [c for c in V if abs(c.z - z) < 0.035
                and ((c.x - cx)**2 + (c.y - cy)**2) ** 0.5 < radius]
        if len(band) < 4:
            out.append((z, None, None, 0))
            continue
        nx = sum(c.x for c in band)/len(band)
        ny = sum(c.y for c in band)/len(band)
        # ancho de la seccion = grosor de la pierna
        w = max(c.x for c in band) - min(c.x for c in band)
        d = max(c.y for c in band) - min(c.y for c in band)
        out.append((z, nx, ny, max(w, d)))
        cx, cy = nx, ny
    return out

for name in ("FL", "BL"):
    if name not in paws:
        continue
    print(f"\n--- TRAZADO PIERNA {name} (z, x, y, grosor) ---")
    for z, x, y, w in trace_leg(paws[name], 0.95):
        if x is None:
            print(f"  z={z:.3f}   (sin datos)")
        else:
            print(f"  z={z:.3f}  x={x:+.4f}  y={y:+.4f}  grosor={w:.4f}")

# ---------- 3. COLUMNA: cortes en Y ----------
print("\n--- CORTES DEL TORSO EN Y (y, centroide z, z_max, z_min, ancho X) ---")
NY = 26
for i in range(NY + 1):
    y = YMIN + (YMAX - YMIN) * i / NY
    band = [c for c in V if abs(c.y - y) < 0.05]
    if len(band) < 6:
        print(f"  y={y:+.3f}   (vacio)")
        continue
    czm = sum(c.z for c in band)/len(band)
    zt = max(c.z for c in band)
    zb = min(c.z for c in band)
    wx = max(c.x for c in band) - min(c.x for c in band)
    print(f"  y={y:+.3f}  z_cent={czm:.4f}  z_top={zt:.4f}  z_bot={zb:.4f}  ancho={wx:.4f}  n={len(band)}")

# ---------- 4. CABEZA ----------
eyeL = [c for c in V if c.x > 0.03 and c.y < -1.05 and c.z > 0.80]
eyeR = [c for c in V if c.x < -0.03 and c.y < -1.05 and c.z > 0.80]
def ctr(s):
    return Vector((sum(c.x for c in s)/len(s), sum(c.y for c in s)/len(s), sum(c.z for c in s)/len(s))) if s else None
print("\n--- CABEZA ---")
print("ojo L aprox :", [f"{v:+.4f}" for v in ctr(eyeL)] if eyeL else "-")
print("ojo R aprox :", [f"{v:+.4f}" for v in ctr(eyeR)] if eyeR else "-")
nose = [c for c in V if c.y < YMIN + 0.06]
print("punta hocico:", [f"{v:+.4f}" for v in ctr(nose)])
head = [c for c in V if c.y < -0.95]
print("centro cabeza:", [f"{v:+.4f}" for v in ctr(head)], f"n={len(head)}")

# ---------- 5. OREJAS ----------
ears = [c for c in V if c.z > 1.15]
print("\n--- ZONA ALTA (z>1.15) ---")
if ears:
    print(f"n={len(ears)}  Y[{min(c.y for c in ears):+.3f},{max(c.y for c in ears):+.3f}]  "
          f"X[{min(c.x for c in ears):+.3f},{max(c.x for c in ears):+.3f}]  "
          f"Z[{min(c.z for c in ears):+.3f},{max(c.z for c in ears):+.3f}]")
    eL = [c for c in ears if c.x > 0]
    eR = [c for c in ears if c.x < 0]
    print("oreja L:", [f"{v:+.4f}" for v in ctr(eL)] if eL else "-", f"n={len(eL)}")
    print("oreja R:", [f"{v:+.4f}" for v in ctr(eR)] if eR else "-", f"n={len(eR)}")

bm.free()
