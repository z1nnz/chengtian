# Channel preview: sunk into a ground with a trench, player-height views. Same light as kit/render_item.py.
#   blender -b --factory-startup -P preview_channel.py -- <out dir> <tag> <glb> [<glb> ...]   (several glbs are chained along +X by their end socket)
import bpy, sys, os, math
from mathutils import Vector
AV = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG, GLBS = AV[0], AV[1], AV[2:]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
x = 0
for g in GLBS:
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=g); new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.parent is None: o.location.x += x
        if o.type == 'MESH' and ('LOD1' in o.name or 'LOD2' in o.name or 'Collision' in o.name): o.hide_render = True
    x += 4
IW, WT = 1.0, .35
gm = bpy.data.materials.new('soil'); gm.use_nodes = True
B = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); B.inputs['Base Color'].default_value = (.16, .13, .09, 1); B.inputs['Roughness'].default_value = .95
xs = -2 - 6; xe = x - 2 + 6
for sgn in (1, -1):
    bpy.ops.mesh.primitive_cube_add(size=1); b = bpy.context.object
    y0 = IW / 2 + WT - .02; b.scale = (xe - xs, 8, .6); b.location = ((xs + xe) / 2, sgn * (y0 + 4), -.3); b.data.materials.append(gm)
bpy.ops.mesh.primitive_cube_add(size=1); b = bpy.context.object; b.scale = (xe - xs, IW + 2 * WT, .4); b.location = ((xs + xe) / 2, 0, -.45 - .12 - .2); b.data.materials.append(gm)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'CUDA'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('CPU', e)
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .74, .9, 1); bg.inputs[1].default_value = .75
s = bpy.data.lights.new('Sun', 'SUN'); s.energy = 5; s.angle = .02; s.color = (1, .95, .86)
so = bpy.data.objects.new('Sun', s); so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38)); sc.collection.objects.link(so)
cd = bpy.data.cameras.new('C'); co = bpy.data.objects.new('C', cd); sc.collection.objects.link(co); sc.camera = co
sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
mid = (x - 4) / 2
views = {'player': ((-4.2, 2.3, 1.6), (mid + 1.5, -.1, -.35), 35), 'end': ((-4.6, 0, .9), (mid, 0, -.3), 40),
         'top': ((mid + .6, 2.6, 2.6), (mid, 0, -.3), 40), 'close': ((-1.3, .95, .55), (-.2, -.3, -.35), 40)}
for k, (p, t, lens) in views.items():
    co.location = p; cd.lens = lens
    co.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{k}.png'); bpy.ops.render.render(write_still=True)
print('PREVIEW DONE')
