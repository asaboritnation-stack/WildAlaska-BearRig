import bpy, bmesh

ob = bpy.data.objects['black_bear']
bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
V = [v.co.copy() for v in bm.verts]

def band_z(xlo, xhi, ylo, yhi, z, tol=0.025):
    return [c for c in V if xlo <= c.x <= xhi and ylo <= c.y <= yhi and abs(c.z - z) < tol]

print("=========== PATA DELANTERA IZQ (x 0.08..0.40) ===========")
print(" z      ymin    ymax    ycen   n")
z = 0.0
while z <= 1.05:
    b = band_z(0.08, 0.40, -0.75, 0.02, z)
    if len(b) >= 3:
        ys = [c.y for c in b]
        print(f"{z:5.2f}  {min(ys):+.3f}  {max(ys):+.3f}  {sum(ys)/len(ys):+.3f}  {len(b):4d}")
    else:
        print(f"{z:5.2f}   ---")
    z += 0.05

print("\n=========== PATA TRASERA IZQ (x 0.08..0.42) ===========")
print(" z      ymin    ymax    ycen   n")
z = 0.0
while z <= 1.15:
    b = band_z(0.08, 0.42, 0.15, 0.95, z)
    if len(b) >= 3:
        ys = [c.y for c in b]
        print(f"{z:5.2f}  {min(ys):+.3f}  {max(ys):+.3f}  {sum(ys)/len(ys):+.3f}  {len(b):4d}")
    else:
        print(f"{z:5.2f}   ---")
    z += 0.05

print("\n=========== PERFIL SAGITAL (|x|<0.10)  y -> z_top / z_bot ===========")
print("   y      z_top   z_bot   n")
y = -1.40
while y <= 0.90:
    b = [c for c in V if abs(c.x) < 0.10 and abs(c.y - y) < 0.035]
    if len(b) >= 3:
        zs = [c.z for c in b]
        print(f"{y:+6.2f}   {max(zs):.3f}   {min(zs):.3f}  {len(b):4d}")
    else:
        print(f"{y:+6.2f}    ---")
    y += 0.06

print("\n=========== ANCHO DEL CUERPO POR Y (z 0.6..1.2) ===========")
y = -1.20
while y <= 0.90:
    b = [c for c in V if abs(c.y - y) < 0.05 and 0.55 < c.z < 1.25]
    if len(b) >= 3:
        xs = [c.x for c in b]
        print(f"y={y:+.2f}  xmax={max(xs):+.3f}  n={len(b)}")
    y += 0.10

bm.free()
