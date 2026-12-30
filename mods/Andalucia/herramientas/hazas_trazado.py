"""Hazas Llanas: pasa el GPX a metros, abre las horquillas hasta un radio que se pueda conducir y suaviza las alturas. Guarda road.npz."""
import re,os,numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
RADIO=10.; SEP=20.; PREVIO=270.   # radio mínimo, distancia mínima entre ramas y carretera inventada antes del puente (m)
t=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'hazas-llanas.gpx'),encoding='utf8').read()
G=np.array([[float(x) for x in m] for m in re.findall(r'lat="([\d.-]+)" lon="([\d.-]+)"><ele>([\d.]+)',t)])
la,lo=37.1436,-3.4313; X=(G[:,1]-lo)*111320*np.cos(np.radians(la)); Y=(G[:,0]-la)*110990; Z=G[:,2]
# antes del GPX: llegada desde el norte, bajando hacia el puente
u=np.linspace(PREVIO,0,60)[:-1]; X=np.r_[X[0]+14+u*.25+22*np.sin(u/60),X]; Y=np.r_[Y[0]+u*.95,Y]; Z=np.r_[Z[0]+np.clip(u-45,0,None)*.10,Z]
def paso(X,Y,Z,d=2.):
    s=np.r_[0,np.hypot(np.diff(X),np.diff(Y)).cumsum()]; g=np.arange(0,s[-1],d); return [np.interp(g,s,q) for q in(X,Y,Z)]
X,Y,Z=paso(X,Y,Z); O=np.c_[X,Y]; O=np.c_[gaussian_filter1d(O[:,0],2,mode='nearest'),gaussian_filter1d(O[:,1],2,mode='nearest')]; x=O.copy(); N=len(x); pares=np.zeros((0,2),int)
for it in range(5000):
    x+=.004*(O-x)
    for k in(2,3,4,6,8):
        L=4*k; m=2*RADIO*np.sin(min(L/(2*RADIO),np.pi/2)); a,b=x[:-2*k],x[2*k:]; d=b-a; l=np.maximum(np.hypot(*d.T),1e-6); f=np.clip(m-l,0,None)*.12; q=d/l[:,None]*f[:,None]; x[2*k:]+=q; x[:-2*k]-=q
        if k<4: x[k:-k]+=0
    if it%25==0:
        pares=cKDTree(x).query_pairs(SEP,output_type='ndarray'); pares=pares[(pares[:,1]-pares[:,0])*2>np.pi*RADIO+8]
    if len(pares):
        d=x[pares[:,1]]-x[pares[:,0]]; l=np.maximum(np.hypot(*d.T),1e-6); q=d/l[:,None]*(np.clip(SEP-l,0,None)*.05)[:,None]; np.add.at(x,pares[:,1],q); np.add.at(x,pares[:,0],-q)
    d=np.diff(x,axis=0); l=np.maximum(np.hypot(*d.T),1e-6); e=np.where(l>2.7,l-2.7,np.where(l<1.6,l-1.6,0))*.4; q=d/l[:,None]*e[:,None]; x[:-1]+=q; x[1:]-=q
    lap=np.zeros_like(x); lap[1:-1]=x[2:]+x[:-2]-2*x[1:-1]; bi=np.zeros_like(x); bi[2:-2]=lap[3:-1]+lap[1:-3]-2*lap[2:-2]; x-=.06*bi
zs=gaussian_filter1d(Z,13,mode='nearest'); X,Y,z=paso(x[:,0],x[:,1],zs); P=np.c_[gaussian_filter1d(X,2.5,mode='nearest'),gaussian_filter1d(Y,2.5,mode='nearest')]; z=gaussian_filter1d(z,6,mode='nearest')
s=np.r_[0,np.hypot(*np.diff(P,axis=0).T).cumsum()]; h=np.unwrap(np.arctan2(*np.gradient(P,axis=0).T[::-1])); c=np.gradient(h,s); gr=np.gradient(z,s)*100
sP=s[np.hypot(*(P-O[int(PREVIO/2)]).T).argmin()]; sB=s[z.argmax()]; sA=sP-62
T=cKDTree(P); pr=T.query_pairs(40,output_type='ndarray'); pr=pr[(pr[:,1]-pr[:,0])*2>60]; dd=np.hypot(*(P[pr[:,0]]-P[pr[:,1]]).T)
np.savez('road.npz',P=P,s=s,z=z,h=h,sA=sA,sB=sB,sP=sP)
if __name__=='__main__':
    dv=cKDTree(O).query(P)[0]; print(f"total {s[-1]:.0f} m, cronometrado {sB-sA-12:.0f} m, puente en {sP:.0f}, radio mínimo {1/np.abs(c).max():.1f} m, ramas a {dd.min():.1f} m, pendiente máx {gr.max():.1f} % mín {gr.min():.1f} %, media de la subida {(z.max()-np.interp(sP,s,z))/(sB-sP)*100:.1f} %, desnivel {z.max()-np.interp(sP,s,z):.0f} m; separación del mapa: media {dv.mean():.1f} m, máxima {dv.max():.1f} m")
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    f,a=plt.subplots(1,2,figsize=(18,8.5)); 
    for q,(l0,l1) in zip(a,((900,1900),(6900,8300))): m=(s>l0)&(s<l1); q.plot(*O.T,'r-',lw=1); q.plot(*P.T,'b-',lw=3,alpha=.6); q.set_xlim(P[m,0].min()-20,P[m,0].max()+20); q.set_ylim(P[m,1].min()-20,P[m,1].max()+20); q.set_aspect('equal')
    f.savefig('t.png',dpi=60)
