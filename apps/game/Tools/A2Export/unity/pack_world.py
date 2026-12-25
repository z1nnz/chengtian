# 把各群組的座標表合成一份 world.bin（依種類、依格子排好）＋ world.json
import json, struct, numpy as np, os
O='D:/chengtian/4-素材與快取/a2-plan/unity/out/'; rg=np.random.default_rng(1); FLAT={'Grass_%02d'%i for i in (0,1,2,3,4,5,14,15,16,17,18,23,24)}; K=[]; M=[]; T=[]; n0=0; t0=0
for g in ('ground','lawn','flora','trees','props','walls'):
    j=json.load(open(O+g+'.json',encoding='utf-8')); X=np.fromfile(O+g+'.inst','<f4').reshape(-1,12)
    for k in j['kinds']:
        if k['name'] in FLAT: continue
        x=X[k['start']:k['start']+k['count']]; ts=12. if k['name'].startswith(('Grass','Rice')) else 16. if k['name'].startswith('Lawn') else 24. if g!='trees' else 60.; c=np.floor(x[:,[3,11]]/ts).astype(int); key=(c[:,0]+5000)*20000+c[:,1]+5000; o=np.lexsort((rg.random(len(x)),key)); x=x[o]; key=key[o]; st=np.flatnonzero(np.r_[True,key[1:]!=key[:-1]]); cn=np.diff(np.r_[st,len(x)])
        if g=='flora' and len(k['thr'])>2: k['thr']=[t*.45 for t in k['thr'][:-1]]+k['thr'][-1:]       # 花草晚一點才換簡化版（花瓣才不會變尖刺）
        k.update(start=n0,tileStart=t0,tileCount=len(st),pack=g,thin=1 if k['name'].startswith('Grass') else 0); k.setdefault('maxrel',0); K.append(k); M.append(x); T.append(np.stack([st+n0,cn],1)); n0+=len(x); t0+=len(st)
M=np.concatenate(M); T=np.concatenate(T).astype('<i4')
open(O+'world.bytes','wb').write(b'A2W1'+struct.pack('<ii',len(M),len(T))+M.astype('<f4').tobytes()+T.tobytes()); json.dump(dict(kinds=K),open(O+'world.json','w',encoding='utf-8'),ensure_ascii=False); print(len(K),'kinds',len(M),'instances',len(T),'tiles',os.path.getsize(O+'world.bytes')/1e6,'MB'); print(sorted({k['mat'] for k in K}))
