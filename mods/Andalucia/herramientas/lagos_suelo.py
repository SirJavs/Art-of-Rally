"""Lagos de Covadonga: clasifica la foto aérea en bosque, roca, brezal y pasto, aprendiendo de las zonas del mapa. Guarda suelo.npz."""
import json,numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from sklearn.ensemble import RandomForestClassifier
Q=np.load('datos.npz'); M=json.load(open('mapa.json')); x0,x1,y0,y1=-3400.,3760.,-3120.,2780.; E=2.2; W=int((x1-x0)/E); H=int((y1-y0)/E); X=x0+(np.arange(W)+.5)*(x1-x0)/W; Y=y0+(np.arange(H)+.5)*(y1-y0)/H
F=Q['foto']; fh,fw=F.shape[:2]; im=Image.fromarray(F); L_=[(X[0]-E/2-Q['fx0'])/(Q['fx1']-Q['fx0'])*fw,(Y[0]-E/2-Q['fy0'])/(Q['fy1']-Q['fy0'])*fh,(X[-1]+E/2-Q['fx0'])/(Q['fx1']-Q['fx0'])*fw,(Y[-1]+E/2-Q['fy0'])/(Q['fy1']-Q['fy0'])*fh]
C=np.asarray(im.resize((W,H),Image.LANCZOS,box=L_)).astype(np.float32); D=Q['D']; gx,gy=np.meshgrid((X-Q['ox'])/5,(Y-Q['oy'])/5); Z=map_coordinates(gf(D,.7),[gy,gx],order=1).astype(np.float32); dzx,dzy=np.gradient(Z,E)[::-1]
def mascara(cl):
    m=Image.new('L',(W,H)); d=ImageDraw.Draw(m)
    for c,_,an in M['zonas']:
        if c in cl:
            for a in an:
                if len(a)>2: d.polygon([((p[0]-x0)/E,(p[1]-y0)/E) for p in a],fill=1)
    return np.asarray(m).astype(bool)
CL=['bosque','roca','brezal','pasto']; G=[mascara(k) for k in(('wood',),('bare_rock','scree'),('heath','scrub'),('grassland','meadow'))]; agua=mascara(('water',))
Lu=C.mean(2); r=C[...,0]/(Lu+1); b=C[...,2]/(Lu+1); sd=lambda k:np.sqrt(np.clip(gf(Lu**2,k)-gf(Lu,k)**2,0,None)); feats=np.stack([gf(Lu,1),gf(Lu,4),Lu/(gf(Lu,25)+5),gf(r,1),gf(b,1),gf(r,5),gf(b,5),sd(2),sd(6),Z,np.hypot(dzx,dzy),dzx,dzy],-1)
solo=sum(g.astype(int) for g in G)==1; rng=np.random.default_rng(1); ix=[];iy=[]
for k,g in enumerate(G): q=np.flatnonzero(g&solo&~agua); print(CL[k],f'{len(q)/W/H*100:.0f} % del mapa'); q=rng.choice(q,min(len(q),22000),False); ix.append(q); iy.append(np.full(len(q),k))
ix=np.concatenate(ix); iy=np.concatenate(iy); A=feats.reshape(-1,feats.shape[-1]); o=rng.permutation(len(ix)); c=int(len(o)*.8); rf=RandomForestClassifier(60,max_depth=13,min_samples_leaf=8,n_jobs=2,random_state=0).fit(A[ix[o[:c]]],iy[o[:c]]); print('acierto frente al mapa',round(float(rf.score(A[ix[o[c:]]],iy[o[c:]])),3))
p=np.vstack([rf.predict_proba(q).astype(np.float32) for q in np.array_split(A,24)]).reshape(H,W,4)
# el mapa manda en el bosque; la foto pone los claros, las peñas y los árboles sueltos
osm=np.stack([gf(g.astype(np.float32),2) for g in G],-1); p=p*(.35+osm); p/=p.sum(-1,keepdims=True)
osc=np.clip((gf(Lu,7)-gf(Lu,.8))/(gf(Lu,7)+5)*3.2,0,1)   # manchas oscuras pequeñas: copas sueltas
np.savez_compressed('suelo.npz',p=(p*255).astype(np.uint8),copa=(osc*255).astype(np.uint8),agua=agua,pen=np.hypot(dzx,dzy).astype(np.float16),Z=Z.astype(np.float32),E=E)
v=np.array([[40,80,50],[215,215,210],[150,130,95],[130,190,90]],float); Image.fromarray(np.clip(p@v*(~agua)[...,None],0,255).astype(np.uint8)[::-1]).resize((W//3,H//3)).save('clases.png')
