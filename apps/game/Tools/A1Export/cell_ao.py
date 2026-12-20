# 12/20 樹下那幾格（-1_-1、0_-1、-1_0、0_0）的貼圖物件：烘 AO 存進底色貼圖的 alpha（A1Lit _HERO：天光整個乘、太陽乘一半）。
# Blender 有全域光照，大樟樹下的樹幹、地面、攤子被樹冠擋住天空 → 暗；Unity 天光均勻 → 灰白。顏色不動。
import bpy, os, json, time
import numpy as np
t0 = time.time(); sc = bpy.context.scene
V3 = 'D:/chengtian/4-素材與快取/a1-scene/unity_a1_v3/'; OUT = 'D:/chengtian/4-素材與快取/a1-scene/unity_a1_cellao/'
os.makedirs(OUT, exist_ok=True)
L = json.load(open('D:/chengtian/4-素材與快取/a1-scene/zones/cellao_list.json'))
keep = {'CrownLeaves', 'CrownWood'}
for o in bpy.data.objects:
    if o.name not in keep: o.hide_render = True; o.hide_viewport = True
sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.cycles.samples = 48
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x in pf.devices: x.use = x.type == 'OPTIX'
except Exception as e: print('DEV', e)
sc.world.light_settings.distance = 6.0; sc.render.bake.margin = 8; sc.render.bake.use_selected_to_active = False
P = []
for r in L:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=V3 + r['fbx'])
    P += [(r, o) for o in bpy.data.objects if o not in before and o.type == 'MESH']
plain = bpy.data.materials.new('plain')
for r, o in P:
    o.data.materials.clear(); o.data.materials.append(plain)
for im in list(bpy.data.images):
    if im.users == 0: bpy.data.images.remove(im)
print('CA imported', len(P), f'{time.time()-t0:.0f}s', flush=True)
for r, o in P:
    fn = r['albedo'].rsplit('.', 1)[0] + '.png'
    if os.path.exists(OUT + fn): continue
    A = bpy.data.images.load(V3 + r['albedo']); W, H = A.size
    img = bpy.data.images.new('ao', W, H, alpha=False); img.colorspace_settings.name = 'Non-Color'
    m = bpy.data.materials.new('aom'); m.use_nodes = True; nt = m.node_tree
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
    old = list(o.data.materials); o.data.materials.clear(); o.data.materials.append(m)
    for p_ in o.data.polygons: p_.material_index = 0
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO', target='IMAGE_TEXTURES', use_selected_to_active=False)
    a = np.array(img.pixels[:], np.float32).reshape(-1, 4)[:, 0]
    c = np.array(A.pixels[:], np.float32).reshape(-1, 4)
    np.save(OUT + fn[:-4] + '_ao.npy', a.astype(np.float16))
    c[:, 3] = .2 + .8 * np.clip(a / .3, 0, 1) ** .7
    R = bpy.data.images.new('r', W, H, alpha=True); R.pixels.foreach_set(c.ravel())
    R.filepath_raw = OUT + fn; R.file_format = 'PNG'; R.save()
    used = a[a > .001]; print('CA', r['fbx'], W, 'ao mean', round(float(used.mean()), 3) if used.size else -1, f'{time.time()-t0:.0f}s', flush=True)
    for im in (A, img, R): bpy.data.images.remove(im)
print('CA DONE', flush=True)
