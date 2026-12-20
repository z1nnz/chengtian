# 把 unity_a1_cellao/*.png 複製進 Unity，A1_layout.json 對應的 albedo 改成 .png（先備份 layout）
import json, os, shutil
S = 'D:/chengtian/4-素材與快取/a1-scene/unity_a1_cellao/'; G = 'D:/chengtian/1-進行中/unity63-main/apps/game/Assets/YunJing/Models/A1/'
B = 'D:/chengtian/1-進行中/a1_pre_cellao/'; os.makedirs(B, exist_ok=True)
shutil.copy(G + 'A1_layout.json', B + 'A1_layout.json')
L = json.load(open(G + 'A1_layout.json', encoding='utf-8')); n = 0
have = {f for f in os.listdir(S) if f.endswith('.png')}
for r in L['cells']:
    a = r.get('albedo')
    if a and a.endswith('.jpg') and a[:-4] + '.png' in have:
        shutil.copy(S + a[:-4] + '.png', G + a[:-4] + '.png'); r['albedo'] = a[:-4] + '.png'; n += 1
json.dump(L, open(G + 'A1_layout.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('applied', n, 'of', len(have))
