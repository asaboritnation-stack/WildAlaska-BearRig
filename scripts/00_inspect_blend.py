import bpy

print("\n===== ESCENA =====")
sc = bpy.context.scene
print("unit_system :", sc.unit_settings.system)
print("scale_length:", sc.unit_settings.scale_length)
print("fps         :", sc.render.fps)
print("frame range :", sc.frame_start, "-", sc.frame_end)

print("\n===== OBJETOS =====")
for ob in bpy.data.objects:
    d = ob.dimensions
    print(f"\n[{ob.type}] {ob.name}")
    print(f"  dims  : X={d.x:.4f}  Y={d.y:.4f}  Z={d.z:.4f}")
    print(f"  loc   : {tuple(round(v,3) for v in ob.location)}")
    print(f"  scale : {tuple(round(v,3) for v in ob.scale)}")
    if ob.type == 'MESH':
        me = ob.data
        tri = quad = ngon = 0
        for p in me.polygons:
            n = len(p.vertices)
            if n == 3: tri += 1
            elif n == 4: quad += 1
            else: ngon += 1
        print(f"  verts : {len(me.vertices)}")
        print(f"  polys : {len(me.polygons)}  (tri={tri} quad={quad} ngon={ngon})")
        print(f"  uvmaps: {[u.name for u in me.uv_layers]}")
        print(f"  vgroups({len(ob.vertex_groups)}): {[g.name for g in ob.vertex_groups][:40]}")
        sk = me.shape_keys
        print(f"  shapekeys: {[k.name for k in sk.key_blocks] if sk else 'NINGUNA'}")
        print(f"  mods  : {[(m.type, m.name) for m in ob.modifiers]}")
        print(f"  mats  : {[m.name if m else None for m in me.materials]}")
    if ob.type == 'ARMATURE':
        arm = ob.data
        print(f"  BONES ({len(arm.bones)}):")
        for b in arm.bones:
            print(f"    - {b.name}  parent={b.parent.name if b.parent else None}")

print("\n===== RESUMEN =====")
print("meshes    :", len([o for o in bpy.data.objects if o.type == 'MESH']))
print("armatures :", len([o for o in bpy.data.objects if o.type == 'ARMATURE']))
print("actions   :", [a.name for a in bpy.data.actions])
print("images    :", [(i.name, i.size[0], i.size[1], i.packed_file is not None) for i in bpy.data.images])
