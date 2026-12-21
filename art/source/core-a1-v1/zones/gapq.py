import bpy, json, math
from mathutils import Vector
def rt(o):
    while o.parent: o = o.parent
    return o
H = {}; S = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    r = rt(o); n = r.name
    if n.startswith(('HOUSE', 'ANNEX')): H.setdefault(n, [r, []])[1].append(o)
    elif n.startswith(('MARKET_', 'MARKETP_')): S.setdefault(n, [r, []])[1].append(o)
def fp(root, objs):
    iv = root.matrix_world.inverted(); b = [1e9, -1e9, 1e9, -1e9]
    for o in objs:
        for c in o.bound_box:
            p = iv @ (o.matrix_world @ Vector(c)); b = [min(b[0], p.x), max(b[1], p.x), min(b[2], p.y), max(b[3], p.y)]
    M = root.matrix_world; cs = [M @ Vector((x, y, 0)) for x, y in ((b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3]))]
    return [(round(c.x, 2), round(c.y, 2)) for c in cs]
out = {'h': {k: fp(*v) for k, v in H.items()}, 's': {k: fp(*v) for k, v in S.items()}}
json.dump(out, open('D:/chengtian/4-素材與快取/a1-scene/zones/gap.json', 'w'))
print('GQ', len(H), len(S))
