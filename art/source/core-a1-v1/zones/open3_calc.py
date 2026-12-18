# 12/18 高空看村子：溪水套霧氣、疏掉擋住房子的竹叢（隱藏，不刪）。village_zones.py 的 open3 旗標，從 l52 接著做
AF_ = next(n.node_tree for n in bpy.data.materials['Ground'].node_tree.nodes if n.type == 'GROUP' and any(l.to_node.type == 'OUTPUT_MATERIAL' for l in n.outputs[0].links)); na = 0
for k in ('Water', 'MILL_Fall', 'W2_Fall', 'V_Foam', 'ZN03_Foam', 'CREEK_Boulder', 'ISL_Boulder', 'V_BankStone', 'V_CreekCobble'):
    m = bpy.data.materials.get(k)
    if not m or m.get('air'): continue
    N, L = m.node_tree.nodes, m.node_tree.links; p = next((n for n in N if n.type == 'BSDF_PRINCIPLED' and n.outputs[0].is_linked), None)
    if not p: print('O3 skip', k, flush=True); continue
    tg = [l.to_socket for l in p.outputs[0].links]; g = N.new('ShaderNodeGroup'); g.node_tree = AF_; L.new(p.outputs[0], g.inputs[0]); m['air'] = 1; na += 1
    for t in tg: L.new(g.outputs[0], t)
print('O3 air', AF_.name, na, flush=True)
HS = []
for o in bpy.data.objects:
    if o.type == 'EMPTY' or o.parent is None:
        if o.name.startswith(('HOUSE_', 'ANNEX_')):
            P = [q.matrix_world @ Vector(c) for q in o.children_recursive if q.type == 'MESH' and not q.hide_render for c in q.bound_box]
            if P: x0, x1, y0, y1, z1 = min(p.x for p in P), max(p.x for p in P), min(p.y for p in P), max(p.y for p in P), max(p.z for p in P); HS.append((o.name, x0, x1, y0, y1, z1))
print('O3 houses', len(HS), flush=True); CAMS = [Vector(SHOTS[k][0]) for k in ('D_OV1', 'D_OV2', 'D_OV3')]; tot = []
for it in range(4):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); cnt = {}; vis = al = 0
    for nm, x0, x1, y0, y1, z1 in HS:
        for cam in CAMS:
            for u in (.15, .38, .62, .85):
                for v in (.2, .5, .8):
                    t = Vector((x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z1 * .72)); d = t - cam; h = sc.ray_cast(dg, cam, d.normalized(), distance=d.length - 1.5); al += 1
                    if not h[0]: vis += 1
                    elif h[4] and re.match(r'(Bamboo_Clump|V_Bamboo|V_Grove)', h[4].name): k = h[4].name; cnt[k] = cnt.get(k, 0) + 1
    top = sorted(cnt.items(), key=lambda t: -t[1])[:8]; print('O3 pass', it, 'visible', vis, '/', al, top, flush=True)
    if it == 3: break
    for k, c in top:
        if c < 4: continue
        for n_ in {k, k.replace('_Leaves', '_Culms'), k.replace('_Culms', '_Leaves')}:
            q = bpy.data.objects.get(n_)
            if q: q.hide_render = True; q.hide_viewport = True; tot.append((n_, [round(t) for t in q.matrix_world.translation.xy]))
print('O3 hidden', len(tot), tot, 'DONE', flush=True)
