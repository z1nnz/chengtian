# 12/20 完整網格的顏色重轉：原本最近點會抓到簡化網格裡沒用到的點（顏色 0）→ 草一片黑。改從匯出的簡化 FBX（沒有空點）轉。
import bpy, numpy as np, glob, os
from mathutils import kdtree
D = 'D:/chengtian/4-素材與快取/a1-scene/unity_a1_scat/'
def imp(p):
    bpy.ops.object.select_all(action='DESELECT'); bpy.ops.import_scene.fbx(filepath=p); return bpy.context.selected_objects[0]
for hp in sorted(glob.glob(D + 'A1K_*_HI.fbx')):
    lp = hp.replace('_HI.fbx', '.fbx')
    lo = imp(lp); hi = imp(hp)
    lm = lo.data; c = np.empty(len(lm.loops) * 4, np.float32); lm.color_attributes[0].data.foreach_get('color', c); c = c.reshape(-1, 4)
    lv = np.array([l.vertex_index for l in lm.loops])
    vc = np.zeros((len(lm.vertices), 4)); vn = np.zeros(len(lm.vertices)); np.add.at(vc, lv, c); np.add.at(vn, lv, 1)
    kt = kdtree.KDTree(int((vn > 0).sum()))
    for i in np.nonzero(vn)[0]: kt.insert(lm.vertices[i].co, int(i))
    kt.balance(); vc /= np.maximum(vn, 1)[:, None]
    hm = hi.data; hl = np.array([l.vertex_index for l in hm.loops])
    hv = np.array([kt.find(v.co)[1] for v in hm.vertices])
    hc = vc[hv[hl]].astype(np.float32); hc[:, 3] = 1
    ca = hm.color_attributes[0]; ca.data.foreach_set('color', hc.ravel())
    bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); bpy.context.view_layer.objects.active = hi
    bpy.ops.export_scene.fbx(filepath=hp, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', use_mesh_modifiers=False,
                             add_leaf_bones=False, bake_anim=False, path_mode='STRIP', colors_type='SRGB', apply_scale_options='FBX_SCALE_ALL')
    print('HR', os.path.basename(hp), np.round(c[:, :3].mean(0), 3), np.round(hc[:, :3].mean(0), 3), flush=True)
    for o in (lo, hi): me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
