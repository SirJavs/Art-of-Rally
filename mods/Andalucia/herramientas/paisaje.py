"""Terreno, arroyo y posiciones del decorado. Guarda terr.npz y scene.json."""
import numpy as np, json
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from trazado import P,s,z,sec,b,hd,stats
rng=np.random.default_rng(11)
W=4.0  # media calzada (8 m)
x0,x1,y0,y1=-520,1740,-300,1160; st=5.0
gx=np.arange(x0,x1+1,st);gy=np.arange(y0,y1+1,st); X,Y=np.meshgrid(gx,gy)
T=cKDTree(P); Q=np.c_[X.ravel(),Y.ravel()]
c=slice(None,None,12); Tc=cKDTree(P[c]); d,i=Tc.query(Q,k=60); w=1/(d+12)**3; base=(w*z[c][i]).sum(1)/w.sum(1)
H=gaussian_filter(base.reshape(X.shape),6)
noi=sum(a*gaussian_filter(rng.standard_normal(X.shape),g)*g for a,g in((16,16),(5,6))); 
dn,ii=T.query(Q); dn=dn.reshape(X.shape); zr=z[ii].reshape(X.shape)
far=np.clip((dn-16)/110,0,1)**1.3
H=H+noi*far*1.6
# arroyo: cruza la carretera en b[5]
ip=np.searchsorted(s,b[5]+45); C=P[ip]; hc=hd[ip]; nrm=np.array([-np.sin(hc),np.cos(hc)])
from scipy.interpolate import splprep,splev
tg=np.array([np.cos(hc),np.sin(hc)]); ctl=np.array([C+nrm*330+tg*40,C+nrm*230-tg*15,C+nrm*130+tg*25,C+nrm*45,C,C-nrm*40,C-nrm*75+tg*40,[720,764],[880,778],[1040,768],[1220,790],[1400,770],[1580,785],[1760,775]])
tck,_=splprep(ctl.T,s=0,k=3); riv=np.array(splev(np.linspace(0,1,700),tck)).T; riv=riv[(riv[:,1]<y1)&(riv[:,0]<x1)]
k=np.clip((dn-8.5)/24,0,1); k=k*k*(3-2*k); H=(zr-.17)*(1-k)+H*k-0.15
rd,_=cKDTree(riv).query(Q); rd=rd.reshape(X.shape); wz=z[ip]-4.2
cut=np.clip(1-(rd-19)/60,0,1); cut=cut*cut*(3-2*cut); cut=cut*np.where(rd<30,1,np.clip((dn-6)/24,0,1)); H=H*(1-cut)+np.minimum(H,wz-1.2)*cut; H=np.where((rd<19),np.minimum(H,wz-1.2),H)
def hgt(p):
    p=np.atleast_2d(p); fx=np.clip((p[:,0]-x0)/st,0,len(gx)-1.001);fy=np.clip((p[:,1]-y0)/st,0,len(gy)-1.001);a=fx.astype(int);e=fy.astype(int);u=fx-a;v=fy-e
    return H[e,a]*(1-u)*(1-v)+H[e,a+1]*u*(1-v)+H[e+1,a]*(1-u)*v+H[e+1,a+1]*u*v
def rdist(p): return T.query(np.atleast_2d(p))
Rv=cKDTree(riv)
# --- casas
TIPOS=[(8.5,8.5,4),(9.5,9,4.5),(10.5,9.5,7),(11.5,10,7.5),(8.5,10,7),(10,8.5,4.2)]  # frente, fondo, altura
houses=[]
def house(cx,cy,rot,w,l,h): houses.append([cx,cy,rot,w,l,h])
v0,v1=np.searchsorted(s,b[2]+25),np.searchsorted(s,b[3]-10); hp=[]
def ok(c,r,m): 
    if rdist(c)[0][0]<m: return False
    return all(np.hypot(c[0]-q[0],c[1]-q[1])>r+q[2] for q in hp)
for side in(1,-1):
    for k in range(v0,v1,2):
        n=np.array([-np.sin(hd[k]),np.cos(hd[k])])*side; l,w,h=TIPOS[rng.integers(len(TIPOS))]
        c_=P[k]+n*(W+2.2+w/2); r=max(w,l)/2*.98
        if ok(c_,r,W+1.6+w/2): house(*c_,hd[k],l,w,h); hp.append((*c_,r))
mid=P[(v0+v1)//2]
for _ in range(900):
    c_=mid+rng.normal(0,1,2)*[85,38]; l,w,h=TIPOS[rng.integers(len(TIPOS))]
    if len(houses)<105 and ok(c_,6.6,15.5): house(*c_,rng.choice([0,np.pi/2])+rng.normal(0,.12),l,w,h); hp.append((*c_,6.6))
nv=len(houses)
k=(v0+v1)//2; 
for _ in range(500):
    tw=mid+rng.uniform(-60,60,2)
    if ok(tw,9,18): break
church=[*tw,0.1]; hp.append((*tw,11))
def cortijo(k,side,off):
    n=np.array([-np.sin(hd[k]),np.cos(hd[k])])*side; t_=np.array([np.cos(hd[k]),np.sin(hd[k])]); o=P[k]+n*off
    for a,e,r,w,l,h in((0,0,0,30,9,5.5),(-12,13,np.pi/2,18,8,4.5),(12,13,np.pi/2,18,8,4.5)): q=o+t_*a+n*e; house(*q,hd[k]+r,w,l,h); hp.append((*q,13))
    return o
cj=cortijo(np.searchsorted(s,s[-1]-370),1,24); cj2=cortijo(np.searchsorted(s,950),1,30); cortijo(np.searchsorted(s,3700),-1,30)
HP=cKDTree(np.array(hp)[:,:2])
# --- olivos en marco de 11 m, por parcelas
ol=[]
for px in range(x0,x1,150):
    for py in range(y0,y1,130):
        a=rng.uniform(0,np.pi); c0=np.array([px+75,py+65]); g=np.arange(-110,111,11.); A,B=np.meshgrid(g,g)
        q=np.c_[A.ravel()*np.cos(a)-B.ravel()*np.sin(a),A.ravel()*np.sin(a)+B.ravel()*np.cos(a)]+c0
        q=q[(abs(q[:,0]-c0[0])<71)&(abs(q[:,1]-c0[1])<61)&(q[:,0]>x0+8)&(q[:,0]<x1-8)&(q[:,1]>y0+8)&(q[:,1]<y1-8)]
        hh=hgt(q); 
        if hh.mean()<72 and rng.random()<.86: ol.append(q)
ol=np.vstack(ol); ol=ol+rng.normal(0,.6,ol.shape); 
def flt(q,road,ho,ri=17): return q[(rdist(q)[0]>road)&(HP.query(q)[0]>ho)&(Rv.query(q)[0]>ri)]
ol=flt(ol,9.5,17); ol=ol[hgt(ol)<80]
rnd=lambda n:np.c_[rng.uniform(x0+8,x1-8,n),rng.uniform(y0+8,y1-8,n)]
q=flt(rnd(9000),9,13); hq=hgt(q); pin=q[(hq>78)&(rng.random(len(q))<.16)]
q=flt(rnd(9000),7.5,12); hq=hgt(q); roc=q[(hq>58)&(rng.random(len(q))<.22)]
q=flt(rnd(16000),6.5,11,8); hq=hgt(q); bus=q[(hq>45)&(rng.random(len(q))<.3)]
cy=[];
for o in(cj,cj2):
    for a in np.linspace(0,2*np.pi,11)[:-1]: cy.append(o+np.array([34*np.cos(a),30*np.sin(a)]))
cy=np.array(cy); cy=cy[(rdist(cy)[0]>8)&(HP.query(cy)[0]>11)]
pack=lambda q:[[round(float(a),1),round(float(b_),1),round(float(c_),1)] for (a,b_),c_ in zip(q,hgt(q))]
json.dump(dict(gx=[x0,st,len(gx)],gy=[y0,st,len(gy)],H=np.round(H,2).ravel().tolist(),road=np.round(np.c_[P,z],2).tolist(),G=np.round(np.clip(1-(rd-14)/22,0,1),2).ravel().tolist(),W=W,houses=[[*map(float,h),float(hgt(h[:2])[0])] for h in houses],nv=nv,church=[float(church[0]),float(church[1]),float(hgt(church[:2])[0])],
 ol=pack(ol),pin=pack(pin),roc=pack(roc),bus=pack(bus),cy=pack(cy),riv=np.round(riv,1).tolist(),wz=float(wz),ip=int(ip),b=[int(np.searchsorted(s,v)) for v in b]),open('scene.json','w'))
np.savez('terr.npz',cy=cy,bus=bus,nv=nv,rd=rd,dn=dn,H=H,gx=gx,gy=gy,ol=ol,pin=pin,riv=riv,houses=np.array(houses),church=church,ip=ip,roc=roc,wz=wz)
print('casas',len(houses),'pueblo',nv,'olivos',len(ol),'pinos',len(pin),'rocas',len(roc),'matas',len(bus),'cipreses',len(cy),'altura',H.min(),H.max(),'pendiente terreno p99',np.percentile(np.hypot(*np.gradient(H,st)),99))


cr=np.abs(P[:,None,:]-riv[None,::4,:]); dd=np.hypot(cr[...,0],cr[...,1]).min(1); print('tramos de carretera sobre el agua:',np.round(s[dd<8][[0,-1]]), 'margen carretera-terreno fuera del puente', np.abs(hgt(P)-z)[dd>30].max().round(2))
