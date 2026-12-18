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
# 名單由 open3_calc.py 從 OV1–OV3 三個鏡頭算出來（擋房子次數 4 次以上），看得到的屋頂取樣點 736 → 794
tot = []
for k in ('0:018', '3:114', '1:010', '2:012', '3:094', '1:106', '3:019', '3:105', '2:084', '2:014', '3:018', '2:110', '0:021', '3:020', '0:020'):
    a, b = k.split(':'); L_, C_ = [bpy.data.objects.get('Bamboo_Clump%s_%s.%s' % (a, t, b)) for t in ('Leaves', 'Culms')]
    if not L_ or not C_ or (L_.matrix_world.translation.xy - C_.matrix_world.translation.xy).length > .6: print('O3 mismatch', k, L_ and L_.matrix_world.translation, C_ and C_.matrix_world.translation, flush=True); continue
    for q in (L_, C_): q.hide_render = True; q.hide_viewport = True
    tot.append((k, [round(t) for t in L_.matrix_world.translation.xy]))
print('O3 hidden', len(tot), tot, 'DONE', flush=True)
