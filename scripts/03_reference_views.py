import bpy, math, os

OUT = r"C:\Users\sabo_\Downloads\bear_rig\ref"
os.makedirs(OUT, exist_ok=True)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 24
sc.cycles.use_denoising = True
sc.render.film_transparent = False
sc.render.image_settings.file_format = 'PNG'

# centro del oso
ob = bpy.data.objects['black_bear']
cx, cy, cz = -0.0015, -0.251, 0.661

# borrar camaras existentes
for o in list(bpy.data.objects):
    if o.type == 'CAMERA':
        bpy.data.objects.remove(o, do_unlink=True)

def make_cam(name, loc, rot, scale):
    cam_data = bpy.data.cameras.new(name)
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = scale
    cam = bpy.data.objects.new(name, cam_data)
    sc.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = rot
    return cam

D = 6.0
views = [
    ("01_lateral", (cx + D, cy, cz), (math.radians(90), 0, math.radians(90)), 2.5, 1000, 1000),
    ("02_frontal", (cx, cy - D, cz), (math.radians(90), 0, 0),                1.7, 800, 1000),
    ("03_superior",(cx, cy, cz + D), (0, 0, 0),                               2.5, 800, 1000),
    ("04_trasera", (cx, cy + D, cz), (math.radians(90), 0, math.radians(180)),1.7, 800, 1000),
]

for name, loc, rot, scale, rx, ry in views:
    cam = make_cam(name, loc, rot, scale)
    sc.camera = cam
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(OUT, name + ".png")
    print(">>> renderizando", name)
    bpy.ops.render.render(write_still=True)
    print(">>> listo:", sc.render.filepath)

print("TODAS LAS VISTAS LISTAS EN", OUT)
