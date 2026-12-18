# 12/18 大樟樹葉色：透光太強又偏黃，遠看像螢光花椰菜 → 壓深、偏橄欖綠、加深淺變化和遠處霧氣。只改材質，不動樹形。village_zones.py 的 tree3 旗標
m = bpy.data.materials['Leaf.002']; N, L = m.node_tree.nodes, m.node_tree.links
mx = {n.name: n for n in N}; mx['Mix (Legacy)'].inputs['Color2'].default_value = (.84, .86, .70, 1); mx['Mix (Legacy).001'].inputs['Color2'].default_value = (1.08, 1.04, .66, 1); mx['Mix Shader.001'].inputs['Factor'].default_value = .24
hs = mx['Hue/Saturation/Value']; hs.inputs['Value'].default_value = 1.15; hs.inputs['Saturation'].default_value = .95
pos = N.new('ShaderNodeNewGeometry').outputs['Position']; nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .22; nz.inputs['Detail'].default_value = 3; L.new(pos, nz.inputs['Vector'])
rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .38; rp.color_ramp.elements[0].color = (.62, .66, .55, 1); rp.color_ramp.elements[1].position = .66; rp.color_ramp.elements[1].color = (1.0, 1.0, .9, 1); L.new(nz.outputs['Fac'], rp.inputs[0])
mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1
src = mx['Mix (Legacy)'].outputs[0]; tg = [l.to_socket for l in src.links]; L.new(src, mu.inputs[6]); L.new(rp.outputs[0], mu.inputs[7])
for t in tg: L.new(mu.outputs[2], t)
# 不加 AirFog：一千萬面的葉子加了會多吃 5 GB，算圖被記憶體保護停掉
print('T3 DONE', flush=True)
