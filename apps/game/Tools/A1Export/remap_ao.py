# 重寫 AO alpha（不用重烘）：alpha = FLOOR + (1-FLOOR) * clip(ao/.3)^.7；直接寫進 Unity 資料夾
import sys, os, numpy as np
from PIL import Image
FLOOR = float(sys.argv[1]) if len(sys.argv) > 1 else .45
G = 'D:/chengtian/1-進行中/unity63-main/apps/game/Assets/YunJing/Models/A1/'
jobs = []
S = 'D:/chengtian/4-素材與快取/a1-scene/unity_a1_cellao/'
for f in os.listdir(S):
    if f.endswith('_ao.npy'): jobs.append((S + f, S + f[:-7] + '.png', f[:-7] + '.png'))
C = 'D:/chengtian/4-素材與快取/a1-scene/unity_a1_crown/'
for k in range(4): jobs.append((C + f'trunk_ao_{k}.npy', C + f'A1B_CrownWood_{k}_Albedo.png', f'A1B_CrownWood_{k}_Albedo.png'))
for npy, png, out in jobs:
    im = np.array(Image.open(png).convert('RGBA')); H, W = im.shape[:2]
    ao = np.load(npy).astype(np.float32).reshape(H, W)[::-1]
    im[..., 3] = (np.clip(FLOOR + (1 - FLOOR) * np.clip(ao / .3, 0, 1) ** .7, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(im).save(G + out)
print('remapped', len(jobs), 'floor', FLOOR)
