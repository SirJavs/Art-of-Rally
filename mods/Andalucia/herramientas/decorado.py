"""Decorado: piezas de pocos polígonos, dónde va cada una, paleta de colores y textura del suelo. Guarda decorado.bin, decorado.json y los PNG."""
import numpy as np, json
from PIL import Image
from piezas import *
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
T=np.load('terr.npz'); R=np.load('road.npz'); P=R['P']; H,gx,gy,dn,rd=[T[k] for k in('H','gx','gy','dn','rd')]; st=gx[1]-gx[0]; rng=np.random.default_rng(5); road=cKDTree(P)
# --- piezas de este tramo
OL=[pieza(olivo(i),[3,.45,3.5],650,True) for i in range(3)]
PI=[pieza(pino(i),[3,.42,8],900,True) for i in range(2)]
CY=pieza(cip(),[3,.5,9],900,True)
RO=[pieza(roca(i),[2,[1.1,1.0,1.5][i],.35],450,False) for i in range(3)]
MA=[pieza(mata(i),None,260,False) for i in range(3)]
src=open(__file__.replace('decorado.py','paisaje.py')).read(); TIPOS=eval(src.split('TIPOS=')[1].split('  #')[0])+[(30,9,5.5),(18,8,4.5)]
CA=[pieza(casa(l,w,h,i),[1,l,h+4,w],1e4,True) for i,(l,w,h) in enumerate(TIPOS)]
IG=pieza(iglesia(),[1,26,14,12,6],1e4,True)
# --- colocación
def hgt(p):
    p=np.atleast_2d(p); fx=np.clip((p[:,0]-gx[0])/st,0,len(gx)-1.001);fy=np.clip((p[:,1]-gy[0])/st,0,len(gy)-1.001);a=fx.astype(int);e=fy.astype(int);u=fx-a;v=fy-e
    return H[e,a]*(1-u)*(1-v)+H[e,a+1]*u*(1-v)+H[e+1,a]*(1-u)*v+H[e+1,a+1]*u*v
I=[]   # pieza, x, alto, z, giro, escala, choca
def pon(q,ks,e0,e1,maxd,choca=23,hunde=.12):
    d=road.query(q)[0]; q=q[d<maxd]; d=d[d<maxd]
    for (x,y),a,g in zip(q,hgt(q),d): I.append((ks[rng.integers(len(ks))],x,a-hunde,y,rng.uniform(0,2*np.pi),rng.uniform(e0,e1),g<choca))
pon(T['ol'],OL,.85,1.2,330); pon(T['pin'],PI,.8,1.25,400); pon(T['cy'],[CY],.85,1.15,400); pon(T['roc'],RO,.45,1.25,260); pon(T['bus'],MA,.7,1.3,170,0)
for x,y,rot,l,w,h in T['houses']:
    k=min(range(len(TIPOS)),key=lambda i:sum(abs(a-b) for a,b in zip(TIPOS[i],(l,w,h)))); I.append((CA[k],x,hgt((x,y))[0],y,-rot+(np.pi if rng.random()<.5 else 0),1.,road.query((x,y))[0]<34))
c=T['church']; I.append((IG,c[0],hgt(c[:2])[0],c[1],-c[2],1.,road.query(c[:2])[0]<45))
A=np.array(I,float)
guardar(A)
# --- textura del suelo: tierra, monte y ribera, con sombra bajo los olivos y suelo claro en el pueblo
E=2; W=(len(gx)-1)*int(st)//E*1; Hh=(len(gy)-1)*int(st)//E; X,Y=np.meshgrid(gx[0]+(np.arange(W)+.5)*E,gy[0]+(np.arange(Hh)+.5)*E); q=np.c_[X.ravel(),Y.ravel()]; hh=hgt(q).reshape(X.shape); dr=road.query(q)[0].reshape(X.shape)
rv=cKDTree(T['riv']).query(q)[0].reshape(X.shape); hx=lambda s:np.array([int(s[j:j+2],16) for j in(1,3,5)],float); no=lambda s:(lambda a:(a-a.min())/np.ptp(a))(gaussian_filter(rng.standard_normal(X.shape),s))
mix=lambda a,b,t:a*(1-t[...,None])+b*t[...,None]
C=mix(np.broadcast_to(hx('#d9ab72'),X.shape+(3,)),hx('#c98f58'),np.clip((no(22)-.35)*2.2,0,1)*.8); C=mix(C,hx('#cdb884'),np.clip((hh-52)/38,0,1)*.9); C=mix(C,hx('#b9b06c'),np.clip((no(9)-.55)*4,0,1)*.45); C=mix(C,hx('#a3a562'),np.clip(1-(rv-16)/26,0,1)*.85)
ho=cKDTree(T['houses'][:int(T['nv']),:2]).query(q)[0].reshape(X.shape); C=mix(C,hx('#dccdab'),np.clip(1-(ho-8)/9,0,1)*.85)
so=np.zeros(X.shape); t=A[np.isin(A[:,0],OL+PI)]; np.add.at(so,(np.clip(((t[:,3]-gy[0])/E).astype(int),0,Hh-1),np.clip(((t[:,1]-gx[0])/E).astype(int),0,W-1)),1); so=np.clip(gaussian_filter(so,.9)*3.2,0,1); C=mix(C,hx('#a8794a'),so*.45)
C=mix(C,hx('#dcbd88'),np.clip(1-(dr-6.5)/4,0,1)*.6); C*=(.965+.07*no(1.2))[...,None]
Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).convert('RGBA').save('suelo.png',optimize=True)
n=np.bincount(A[:,0].astype(int),minlength=len(P_)); tr=np.array([len(m.v)//3 for m in P_]); print('piezas',len(P_),'objetos',len(A),'con choque',int(A[:,6].sum()),'triángulos por pieza',tr.tolist(),'total',int((n*tr).sum()),'suelo',(W,Hh))
bad=[(int(a[0]),round(float(road.query((a[1],a[3]))[0]),1)) for a in A if a[0] not in MA and road.query((a[1],a[3]))[0]<5.5]; print('objetos sobre la calzada',bad[:5],len(bad))
