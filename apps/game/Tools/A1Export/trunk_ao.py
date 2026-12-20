# 12/20 大樟樹樹幹：Unity 天光均勻 → 樹冠下的樹幹灰白；Blender 被樹冠擋住天空所以暗褐。
# 匯入已匯出的 A1B_CrownWood_k.fbx（同 UV），連樹冠一起當遮擋烘 AO，乘進底色貼圖。
import bpy, sys, os, time
import numpy as np
t0 = time.time(); sc = bpy.context.scene
V3 = 'D:/chengtian/4-素材與快取/a1-scene/unity_a1_v3/'; OUT = 'D:/chengtian/4-素材與快取/a1-scene/unity_a1_crown/'
os.makedirs(OUT, exist_ok=True)
keep = {o.name for o in bpy.data.objects if o.name.startswith('CrownLeaves')}
for o in bpy.data.objects:
    if o.name not in keep: o.hide_render = True; o.hide_viewport = True
sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.cycles.samples = 64
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x in pf.devices: x.use = x.type == 'OPTIX'
except Exception as e: print('DEV', e)
sc.world.light_settings.distance = 6.0
pieces = []
for k in range(4):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=V3 + f'A1B_CrownWood_{k}.fbx')
    new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    pieces += [(k, o) for o in new]
print('TA pieces', [(k, o.name, len(o.data.polygons)) for k, o in pieces], flush=True)
sc.render.bake.margin = 8; sc.render.bake.use_selected_to_active = False
for k, o in pieces:
    alb = V3 + f'A1B_CrownWood_{k}_Albedo.jpg'
    img = bpy.data.images.new(f'ao{k}', 4096, 4096, alpha=False); img.colorspace_settings.name = 'Non-Color'
    m = bpy.data.materials.new(f'aom{k}'); m.use_nodes = True; nt = m.node_tree
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
    o.data.materials.clear(); o.data.materials.append(m)
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO', target='IMAGE_TEXTURES', use_selected_to_active=False)
    a = np.array(img.pixels[:], np.float32).reshape(-1, 4)[:, 0]
    A = bpy.data.images.load(alb); A.colorspace_settings.name = 'sRGB'
    assert tuple(A.size) == (4096, 4096), A.size
    c = np.array(A.pixels[:], np.float32).reshape(-1, 4)
    np.save(OUT + f'trunk_ao_{k}.npy', a.astype(np.float16))
    c[:, 3] = .2 + .8 * np.clip(a / .3, 0, 1) ** .7   # 12/20 v2：顏色不動；alpha = AO（A1Lit _HERO 讀 alpha：天光整個乘、太陽乘一半）
    R = bpy.data.images.new(f'r{k}', 4096, 4096, alpha=True); R.pixels.foreach_set(c.ravel())
    R.filepath_raw = OUT + f'A1B_CrownWood_{k}_Albedo.png'; R.file_format = 'PNG'; R.save()
    used = a[a > 0.001]; print('TA', k, 'ao mean', float(used.mean()) if used.size else -1, f'{time.time()-t0:.0f}s', flush=True)
print('TA DONE', flush=True)
