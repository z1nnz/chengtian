# 12/18 攤子再散開（他說「攤子也再散開一點」）：廣場擴大後外圈多了 3.5 m → 攤子沿廣場中心往外再推，越外圈推越多（最多 2.2 m），
# 之後跑 gap1 確認每個離房子都還有 1.6 m 以上。village_zones.py 的 stall2 旗標，從 l57 接著做
from mathutils import Vector as _V, Matrix as _M
_C0 = _V((0, -6)); _mv = []
for o in bpy.data.objects:
    if o.parent is None and o.name.startswith(('MARKET_', 'MARKETP_')) and 'Lines' not in o.name:
        p = o.matrix_world.translation; v = p.xy - _C0; r = v.length
        if r < 11: continue
        d = min(2.2, 2.2 * (r - 11) / 8); n = v.normalized() * d
        nz = ground_z(p.x + n.x, p.y + n.y) - ground_z(p.x, p.y)
        o.matrix_world = _M.Translation((n.x, n.y, nz)) @ o.matrix_world; _mv.append((o.name, round(d, 2)))
bpy.context.view_layer.update(); print('ST2 moved', _mv, flush=True)
exec(compile(open(ZD + 'gap1.py', encoding='utf-8').read(), 'gap1.py', 'exec'))
