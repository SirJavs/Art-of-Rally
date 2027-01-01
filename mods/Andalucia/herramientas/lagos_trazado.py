"""Lagos de Covadonga: carretera real del mapa con las alturas del IGN; solo abre las curvas que no caben. Guarda road.npz."""
import json,numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
RADIO=9.; SEP=15.; FIN=135.   # radio mínimo, distancia mínima entre ramas y carretera que queda tras la meta (m)
Q=np.load('datos.npz'); D,ox,oy=Q['D'],float(Q['ox']),float(Q['oy']); M=json.load(open('mapa.json')); R=np.array(M['ruta'])
def relieve(q):
    fx,fy=(q[:,0]-ox)/5,(q[:,1]-oy)/5; a,e=fx.astype(int),fy.astype(int); u,w=fx-a,fy-e; return D[e,a]*(1-u)*(1-w)+D[e,a+1]*u*(1-w)+D[e+1,a]*(1-u)*w+D[e+1,a+1]*u*w
def paso(x,d=2.): s=np.r_[0,np.hypot(*np.diff(x,axis=0).T).cumsum()]; g=np.arange(0,s[-1],d); return np.c_[tuple(np.interp(g,s,c) for c in x.T)]
R=np.vstack([R,[[3113,-2264],[3119,-2286],[3125,-2306]]])   # cruza el aparcamiento de la Ercina, dejando el bar a un lado
O=paso(R); O=np.c_[gaussian_filter1d(O[:,0],3.2,mode='nearest'),gaussian_filter1d(O[:,1],3.2,mode='nearest')]; x=O.copy(); pares=np.zeros((0,2),int)
for it in range(4000):
    x+=.006*(O-x)
    for k in(2,3,4,6,8):
        L=4*k; m=2*RADIO*np.sin(min(L/(2*RADIO),np.pi/2)); d=x[2*k:]-x[:-2*k]; l=np.maximum(np.hypot(*d.T),1e-6); q=d/l[:,None]*(np.clip(m-l,0,None)*.12)[:,None]; x[2*k:]+=q; x[:-2*k]-=q
    if it%25==0: pares=cKDTree(x).query_pairs(SEP,output_type='ndarray'); pares=pares[(pares[:,1]-pares[:,0])*2>np.pi*RADIO+8]
    if len(pares): d=x[pares[:,1]]-x[pares[:,0]]; l=np.maximum(np.hypot(*d.T),1e-6); q=d/l[:,None]*(np.clip(SEP-l,0,None)*.05)[:,None]; np.add.at(x,pares[:,1],q); np.add.at(x,pares[:,0],-q)
    d=np.diff(x,axis=0); l=np.maximum(np.hypot(*d.T),1e-6); e=np.where(l>2.7,l-2.7,np.where(l<1.6,l-1.6,0))*.4; q=d/l[:,None]*e[:,None]; x[:-1]+=q; x[1:]-=q
    lap=np.zeros_like(x); lap[1:-1]=x[2:]+x[:-2]-2*x[1:-1]; bi=np.zeros_like(x); bi[2:-2]=lap[3:-1]+lap[1:-3]-2*lap[2:-2]; x-=.06*bi
def plataforma(x):
    """Altura de la calzada: en laderas de mucha pendiente, un metro de error en el mapa cambia la altura varios metros.
    Busca a menos de 5 m del trazado la franja más llana de lado a lado y con menos saltos a lo largo."""
    t=np.gradient(x,axis=0); t/=np.hypot(*t.T)[:,None]; n=np.c_[-t[:,1],t[:,0]]; o=np.arange(-5,5.1,1.); H=np.stack([relieve(x+n*k) for k in np.arange(-7,7.1,1.)],1)
    lo=np.abs(H[:,4:]-H[:,:-4])/4*3+.12*np.abs(o); H=H[:,2:-2]; C=lo[0]; B=[]
    for i in range(1,len(x)): c=C[:,None]+4*np.abs(H[i][None]-H[i-1][:,None])+.5*np.abs(o[:,None]-o[None]); b=c.argmin(0); B.append(b); C=c[b,np.arange(len(o))]+lo[i]
    j=[int(C.argmin())]
    for b in B[::-1]: j.append(int(b[j[-1]]))
    j=np.array(j[::-1]); return H[np.arange(len(x)),j],o[j]
zO,lat=plataforma(O); X=paso(np.c_[x,zO]); P=np.c_[gaussian_filter1d(X[:,0],2.,mode='nearest'),gaussian_filter1d(X[:,1],2.,mode='nearest')]; z=gaussian_filter1d(X[:,2],8,mode='nearest')
s=np.r_[0,np.hypot(*np.diff(P,axis=0).T).cumsum()]; h=np.unwrap(np.arctan2(*np.gradient(P,axis=0).T[::-1])); c=np.gradient(h,s); gr=np.gradient(z,s)*100
sC=s[np.hypot(*(P-np.array(M['co4'])).T).argmin()]; sA=sC-4; sB=s[-1]-FIN-55
T=cKDTree(P); pr=T.query_pairs(40,output_type='ndarray'); pr=pr[(pr[:,1]-pr[:,0])*2>50]; dd=np.hypot(*(P[pr[:,0]]-P[pr[:,1]]).T)
np.savez('road.npz',P=P,s=s,z=z,h=h,sA=sA,sB=sB,sC=sC)
if __name__=='__main__':
    dv=cKDTree(paso(O,.5)).query(P)[0]; a,b=np.searchsorted(s,[sA+12,sB]); zz=z[a:b]; print('la franja llana está a',np.abs(lat).mean().round(1),'m de media del trazado del mapa'); print(f"total {s[-1]:.0f} m; empieza la CO-4 en {sC:.0f}; cronometrado {sB-sA-12:.0f} m; radio mínimo {1/np.abs(c).max():.1f} m; ramas a {dd.min() if len(dd) else 99:.1f} m; pendiente máx {gr[a:b].max():.1f} % mín {gr[a:b].min():.1f} %; alturas {z[a]:.0f} → {z[b]:.0f} m, máxima {zz.max():.0f}; separación del mapa: media {dv.mean():.2f} m, máxima {dv.max():.1f} m; error de altura {np.abs(z-X[:,2]).max():.1f} m, medio {np.abs(z-X[:,2]).mean():.2f}")
    w=np.flatnonzero(np.diff(np.r_[0,(dv>1.5).astype(int),0])); print('curvas abiertas (metro de la CO-4, separación):',[(int(s[i]-sC),round(float(dv[i:j].max()),1)) for i,j in zip(w[::2],w[1::2])])
    k=np.flatnonzero(np.diff(np.r_[0,(np.abs(c)>1/14).astype(int),0])); print('curvas de menos de 14 m de radio:',len(k)//2)
    for k0 in range(0,int(sB-sC),1000): i,j=np.searchsorted(s,[sC+k0,min(sC+k0+1000,sB)]); print(f'  km {k0//1000}: {z[i]:.0f} m, {(z[j]-z[i])/(s[j]-s[i])*100:.1f} %',end='')
    print(); import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    F=Q['foto']; f,a=plt.subplots(2,2,figsize=(18,16)); ext=(float(Q['fx0']),float(Q['fx1']),float(Q['fy0']),float(Q['fy1']))
    for q,(l0,l1) in zip(a.ravel(),((0,1300),(5600,7600),(8000,10500),(11400,13600))): m=(s>l0)&(s<l1); q.imshow(F,origin='lower',extent=ext); q.plot(*O.T,'r-',lw=1); q.plot(*P.T,'y-',lw=1); q.set_xlim(P[m,0].min()-40,P[m,0].max()+40); q.set_ylim(P[m,1].min()-40,P[m,1].max()+40); q.set_aspect('equal')
    f.tight_layout(); f.savefig('t.png',dpi=55)
