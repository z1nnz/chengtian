# 試做的格子併進 Unity 版面：拿掉那幾格舊的 A1C_/A1B_ 紀錄（散布 A1S_、遠山樹 A1F_ 不動），加上新的；用到的檔案複製進 Unity（被蓋掉的先備份）
import json, os, shutil, sys
src, cells, bak = sys.argv[1], set(sys.argv[2].split(',')), sys.argv[3]
U = 'D:/chengtian/1-進行中/unity63-main/apps/game/Assets/YunJing/Models/A1'
L = json.load(open(os.path.join(U, 'A1_layout.json'), encoding='utf-8'))
T = json.load(open(os.path.join(src, 'A1_layout.json'), encoding='utf-8'))
os.makedirs(bak, exist_ok=True)
if not os.path.exists(os.path.join(bak, 'A1_layout.json')): shutil.copy(os.path.join(U, 'A1_layout.json'), os.path.join(bak, 'A1_layout.json'))
T['cells'] = [c for c in T['cells'] if not c.get('skip') and c.get('cell') in cells and c['fbx'].startswith(('A1C_', 'A1B_'))]   # 12/20：只加這幾格的
tf = {c['fbx'] for c in T['cells']}
def replaced(c):   # A1B 大物件：新的有同名（或切塊 _0）才換掉，沒重做的（遠山）留舊版
    b_ = c['fbx'][:-4]
    if c['fbx'].startswith('A1C_'): return True
    return c['fbx'] in tf or b_ + '_0.fbx' in tf
old = [c for c in L['cells'] if c.get('cell') in cells and c['fbx'].startswith(('A1C_', 'A1B_')) and replaced(c)]
L['cells'] = [c for c in L['cells'] if c not in old] + T['cells']
n = 0
for c in T['cells']:
    for f in set((c.get('lods') or [c['fbx']]) + [c['fbx']] + [c[k] for k in ('albedo', 'normal') if c.get(k)]):
        d = os.path.join(U, f)
        if not os.path.exists(os.path.join(src, f)):
            print('MT missing in src', f, 'in unity' if os.path.exists(d) else 'NOT IN UNITY'); continue
        if os.path.exists(d) and not os.path.exists(os.path.join(bak, f)): shutil.copy(d, os.path.join(bak, f))
        shutil.copy(os.path.join(src, f), d); n += 1
json.dump(L, open(os.path.join(U, 'A1_layout.json'), 'w', encoding='utf-8'))
print('MT removed', len(old), 'added', len([c for c in T['cells'] if not c.get('skip')]), 'files', n)
