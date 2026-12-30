"""Hazas Llanas: árboles, rocas, nieve, señales y casas por altitud, y textura del suelo. Guarda decorado.bin, decorado.json y los PNG."""
import numpy as np
from PIL import Image
from piezas import *
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator
T=np.load('terr.npz'); R=np.load('road.npz'); P,s,h=R['P'],R['s'],R['h']; z=R['z']-T['BASE']; prot=T['prot']; BASE=float(T['BASE']); x0,x1,y0,y1=T['caja']; sA,sB,sP=[float(R[k]) for k in('sA','sB','sP')]
road=cKDTree(P); riv=cKDTree(T['riv']); rng=np.random.default_rng(23); n=np.c_[-np.sin(h),np.cos(h)]; _g=LinearNDInterpolator(T['V'],T['H']); suelo=lambda q:_g(np.clip(np.atleast_2d(np.asarray(q,float)),[x0+.01,y0+.01],[x1-.01,y1-.01]))
EN=[pieza(encina(i),[3,.45,3.5],650,True) for i in range(3)]; PM=[pieza(pinar(i),[3,.4,8],800,True) for i in range(3)]; CH=[pieza(chopo(i),[3,.4,8],700,True) for i in range(2)]
PE=[pieza(penasco(i),[2,[1.0,1.0,2.3][i],.3],500,False) for i in range(3)]; MA=[pieza(mata(i),None,240,False) for i in range(3)]; PO=[pieza(piorno(i),None,260,False) for i in range(2)]; NE=[pieza(nevero(i),None,420,False) for i in range(2)]
BA=pieza(baliza(),None,300,False); PA=pieza(panel(),None,400,False); HI=pieza(hito(),None,250,False)
TI=[(8.5,8.5,4),(10.5,9.5,7),(10,8.5,4.2),(22,8.5,5)]; CA=[pieza(casa(l,w,a,i),[1,l,a+4,w],1e4,True) for i,(l,w,a) in enumerate(TI)]; RE=pieza(refugio(16,8,4),[1,16,8,8],1e4,True)
I=[]   # pieza, x, alto, z, giro, escala, choca
# --- ruido y pendiente en rejilla de 8 m
st=8.; gx=np.arange(x0,x1+st,st); gy=np.arange(y0,y1+st,st); X,Y=np.meshgrid(gx,gy); HG=suelo(np.c_[X.ravel(),Y.ravel()]).reshape(X.shape); PEN=np.hypot(*np.gradient(HG,st)); no=lambda g:(lambda a:(a-a.min())/np.ptp(a))(gaussian_filter(rng.standard_normal(X.shape),g)); NA,NB=no(5),no(3)
def en(F,q): return F[np.clip(((q[:,1]-y0)/st).round().astype(int),0,len(gy)-1),np.clip(((q[:,0]-x0)/st).round().astype(int),0,len(gx)-1)]
def rejilla(paso,j=.42): q=np.stack(np.meshgrid(np.arange(x0+6,x1-6,paso),np.arange(y0+6,y1-6,paso)),-1).reshape(-1,2); return q+rng.uniform(-j,j,q.shape)*paso
# --- casas: a la salida, junto al río, y un refugio en el alto (inventados)
casas=[]
def casa_en(d,lado,sep,k):
    i=int(np.searchsorted(s,d)); c=P[i]+n[i]*lado*sep
    if road.query(c)[0]<sep-1.5: print('casa descartada en',d); return
    I.append((k,c[0],float(suelo(c)[0]),c[1],-h[i]+(np.pi if lado<0 else 0),1.,1)); casas.append(c)
for d,l,e,k in((60,1,14,CA[0]),(82,1,15,CA[1]),(105,1,14,CA[2]),(48,-1,15,CA[1]),(78,-1,14,CA[0]),(108,-1,14,CA[1]),(140,-1,15,CA[2]),(480,-1 if n[int(np.searchsorted(s,480))][1]>0 else 1,24,CA[3]),(2560,-1,26,CA[3]),(3480,1,24,CA[0]),(5650,1,24,CA[2]),(sB+70,1,17,RE)): casa_en(d,l,e,k)
HC=cKDTree(np.array(casas))
def filtra(q,r,ri=15,ho=13,maxd=205): return q[(road.query(q)[0]>r)&(road.query(q)[0]<maxd)&(riv.query(q)[0]>ri)&(HC.query(q)[0]>ho)]
def pon(q,ks,e0,e1,choca=23,hunde=.15,incl=0):
    d=road.query(q)[0]
    for (x,y),a,g,p in zip(q,suelo(q),d,en(PEN,q)): I.append((ks[rng.integers(len(ks))],x,a-hunde-incl*p,y,rng.uniform(0,2*np.pi),rng.uniform(e0,e1),g<choca))
rampa=lambda a,x,y:np.clip((a-x)/(y-x),0,1)
q=filtra(rejilla(8),9,11); a=suelo(q)+BASE; r=riv.query(q)[0]; m=(r<38)&(rng.random(len(q))<.62); pon(q[m],CH,.8,1.25,hunde=.3)
q=filtra(rejilla(10.5),8.8); a=suelo(q)+BASE; r=riv.query(q)[0]; pr=.62*(1-rampa(a,1230,1420))*rampa(en(NA,q),.36,.56)+.05*(1-rampa(a,1400,1500)); m=(r>32)&(rng.random(len(q))<pr)&(en(PEN,q)<1.1); pon(q[m],EN,.7,1.2,hunde=.25)
q=filtra(rejilla(9),9.2); a=suelo(q)+BASE; pr=.8*rampa(a,1170,1330)*(1-rampa(a,1560,1650))*rampa(en(NB,q),.42,.58)+.10*rampa(a,1250,1350)*(1-rampa(a,1600,1690)); m=(rng.random(len(q))<pr)&(en(PEN,q)<1.1); pon(q[m],PM,.75,1.25,hunde=.25)
q=filtra(rejilla(12),7.6,14,11,160); a=suelo(q)+BASE; pr=.05+.16*rampa(a,1350,1600)+.5*rampa(en(PEN,q),.45,.95); m=rng.random(len(q))<pr; pon(q[m],PE,.5,1.25,hunde=.1)
q=filtra(rejilla(8.5),7.2,13,10,95); a=suelo(q)+BASE; m=rng.random(len(q))<.3*(1-rampa(a,1300,1500)); pon(q[m],MA,.7,1.35,0)
m=rng.random(len(q))<.42*rampa(a,1300,1480); pon(q[m],PO,.7,1.5,0,.12)
q=filtra(rejilla(11),7.6,13,10,130); a=suelo(q)+BASE; m=rng.random(len(q))<.34*rampa(a,1560,1660)*(en(PEN,q)<.7); pon(q[m],NE,.7,1.6,0,.0,.5)
# nieve apartada en las cunetas de la parte alta
for lado in(0,1):
    l=1-2*lado
    for k in range(0,len(P),3):
        a=z[k]+BASE
        if prot[k,lado]==0 and rng.random()<.62*rampa(a,1575,1660) and abs(s[k]-sB)>14: c=P[k]+n[k]*l*rng.uniform(6.6,7.6); d=road.query(c)[0]; (d>6.3) and I.append((NE[1],c[0],float(suelo(c)[0])-.02,c[1],-h[k]+rng.normal(0,.2),rng.uniform(.55,.95),0))
# balizas de nieve en la parte alta, hitos cada kilómetro y paneles en las curvas cerradas
for d in np.arange(100,s[-1]-20,36.):
    k=int(np.searchsorted(s,d))
    if z[k]+BASE<1440 or min(abs(d-sB),abs(d-sA-12))<8: continue
    for lado in(0,1):
        c=P[k]+n[k]*(1-2*lado)*5.75
        if prot[k,lado]==0 and road.query(c)[0]>5.4: I.append((BA,c[0],float(suelo(c)[0]),c[1],-h[k],1.,0))
for km in range(1,9):
    k=int(np.searchsorted(s,sA+12+km*1000)) if sA+12+km*1000<sB-20 else None
    if k:
        for lado in(0,1):
            c=P[k]+n[k]*(1-2*lado)*6.4
            if prot[k,lado]==0 and road.query(c)[0]>6: I.append((HI,c[0],float(suelo(c)[0]),c[1],-h[k]+np.pi/2,1.,0)); break
c_=np.gradient(h,s); from scipy.signal import find_peaks
pk,_=find_peaks(np.abs(c_),height=1/19,distance=22); np_=0
for k in pk:
    l=-np.sign(c_[k]); 
    for e in(-5,5):
        i=k+e; c=P[i]+n[i]*l*6.75
        if road.query(c)[0]>6.3: I.append((PA,c[0],float(suelo(c)[0])+.15,c[1],-h[i],1.,0)); np_+=1
A=np.array(I,float); guardar(A)
# --- textura del suelo: esquisto y monte abajo, pinar en medio, piedra y nieve arriba
E=2; W=int((x1-x0)/E); Hh=int((y1-y0)/E); X2,Y2=np.meshgrid(x0+(np.arange(W)+.5)*(x1-x0)/W,y0+(np.arange(Hh)+.5)*(y1-y0)/Hh); q=np.c_[X2.ravel(),Y2.ravel()]; hh=suelo(q).reshape(X2.shape)+BASE; dr=road.query(q)[0].reshape(X2.shape); rv=riv.query(q)[0].reshape(X2.shape); pe=gaussian_filter(np.hypot(*np.gradient(hh,E)),.8)
hx=lambda t:np.array([int(t[j:j+2],16) for j in(1,3,5)],float); nn=lambda g:(lambda a:(a-a.min())/np.ptp(a))(gaussian_filter(rng.standard_normal(X2.shape),g)); mix=lambda a,b,t:a*(1-t[...,None])+b*t[...,None]
N1,N2,N3=nn(24),nn(8),nn(2.5); C=mix(np.broadcast_to(hx('#b7a67c'),X2.shape+(3,)),hx('#9c9a63'),rampa(N1,.38,.62)*.8); C=mix(C,hx('#a39a78'),rampa(hh,1300,1500)); C=mix(C,hx('#8f9163'),rampa(N2,.5,.7)*.5*(1-rampa(hh,1480,1640))); C=mix(C,hx('#a89f90'),rampa(hh,1480,1640)*.85)
C=mix(C,hx('#94a05e'),np.clip(1-(rv-8)/30,0,1)*.8); C=mix(C,hx('#978d7e'),rampa(pe+N3*.25,.62,.95)*.85)
t=A[np.isin(A[:,0],EN+PM+CH)]; so=np.zeros(X2.shape); np.add.at(so,(np.clip(((t[:,3]-y0)/(y1-y0)*Hh).astype(int),0,Hh-1),np.clip(((t[:,1]-x0)/(x1-x0)*W).astype(int),0,W-1)),1); so=np.clip(gaussian_filter(so,1.1)*4,0,1); C=mix(C,hx('#7d7450'),so*.5)
nv=rampa(hh+(N2-.5)*190+(N3-.5)*90-pe*55,1615,1645)*rampa(hh,1540,1585); C=mix(C,hx('#f1f4f8'),nv*.96); C=mix(C,hx('#b3a992'),np.clip(1-(dr-5.4)/2.2,0,1)*.75*(1-.6*nv)); C*=(.96+.08*nn(1.1))[...,None]
Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).convert('RGBA').save('suelo.png',optimize=True)
c=np.bincount(A[:,0].astype(int),minlength=len(P_)); tr=np.array([len(m.v)//3 for m in P_]); print('objetos',len(A),'por pieza',c.tolist(),'con choque',int(A[:,6].sum()),'triángulos en total',int((c*tr).sum()),'paneles',np_,'suelo',(W,Hh))
d=road.query(A[:,[1,3]])[0]; print('objeto más cercano al eje',d.min().round(2),'m; árboles y rocas',d[np.isin(A[:,0],EN+PM+CH+PE)].min().round(2),'m')
