"""Hazas Llanas: relieve, río, puente, quitamiedos y mallas del tramo. Guarda terr.npz, meshes.bin y stage.json.

El GPX solo trae las alturas de la carretera: la ladera de alrededor es una estimación a partir de ellas."""
import numpy as np, json
from scipy.spatial import cKDTree, Delaunay
from scipy.ndimage import gaussian_filter, gaussian_filter1d
R=np.load('road.npz'); P,s,z,h=[R[k] for k in('P','s','z','h')]; sA,sB,sP=[float(R[k]) for k in('sA','sB','sP')]
BASE=940.; z=z-BASE; rng=np.random.default_rng(17); ANCHO=10.; hw=ANCHO/2; EXT=170.   # EXT: ladera visible más allá de la carretera
n=np.c_[-np.sin(h),np.cos(h)]; T=cKDTree(P); paso=s[1]-s[0]
suave=lambda k:(lambda k:k*k*(3-2*k))(np.clip(k,0,1))
# --- río Genil: pasa bajo la carretera en el puente y sigue por el fondo del valle, al norte
ip=int(np.searchsorted(s,sP-14)); C=P[ip]; t0=np.array([np.cos(h[ip]),np.sin(h[ip])]); nr=n[ip]
if nr[0]<0: nr=-nr   # aguas arriba, hacia el este
x0,x1,y0,y1=P[:,0].min()-EXT,P[:,0].max()+EXT,P[:,1].min()-EXT,P[:,1].max()+EXT
from scipy.interpolate import splprep,splev
W=[C+nr*q for q in(-45,0,45)]; oeste=[]
for x in np.arange(C[0]-150,x0-60,-110):   # al oeste, siempre al norte de la carretera
    m=np.abs(P[:,0]-x)<70; oeste.append([x,max(P[m&(s>sP),1].max() if (m&(s>sP)).any() else 0,C[1]-60)+62+14*np.sin(x/90)])
este=[[C[0]+150+110*i,C[1]+30*np.sin(i*.9)+18*i] for i in range(int((x1+60-C[0]-150)//110)+2)]
ctl=np.array(oeste[::-1]+W+este); tck,_=splprep(ctl.T,s=0,k=3); riv=np.array(splev(np.linspace(0,1,1200),tck)).T; riv=riv[(riv[:,0]>x0)&(riv[:,0]<x1)&(riv[:,1]<y1)&(riv[:,1]>y0)]
wz=z[ip]-6.0; Rv=cKDTree(riv)
# --- ladera: plano ajustado a la carretera más lo que la carretera se aparta de él, cada vez más suave al alejarse
B=np.c_[P,np.ones(len(P))]; co=np.linalg.lstsq(B,z,rcond=None)[0]; c=slice(None,None,15); K=lambda a,b,l:np.exp(-((a[:,None,:]-b[None])**2).sum(-1)/2/l**2)
pc=P[c]; rs=z[c]-B[c]@co; L=260.; al=np.linalg.solve(K(pc,pc,L)+.02*np.eye(len(pc)),rs)
gs=10.; gx=np.arange(x0-40,x1+41,gs); gy=np.arange(y0-40,y1+41,gs); X,Y=np.meshgrid(gx,gy); G=np.c_[X.ravel(),Y.ravel()]
nat=np.concatenate([np.c_[q,np.ones(len(q))]@co+K(q,pc,L)@al for q in np.array_split(G,40)]).reshape(X.shape)
f=lambda g:(lambda a:a/a.std())(gaussian_filter(rng.standard_normal(X.shape),g)); cr=1-np.abs(f(9))   # crestas y barrancos
dg=T.query(G)[0].reshape(X.shape); nat=nat+np.clip((dg-20)/130,0,1)*(cr*13+f(22)*12+f(3.5)*2.2)
rd=Rv.query(G)[0].reshape(X.shape); norte=np.interp(X[0],*(lambda o:(riv[o,0],riv[o,1]))(np.argsort(riv[:,0])))[None]; al_norte=Y>norte
nat=np.where(al_norte,wz+4+np.minimum(rd,400)*.13+(cr*6+f(20)*5)*suave(rd/80),nat); v=suave((rd-8)/85); nat=nat*v+(wz+2.5)*(1-v); nat=gaussian_filter(nat,1.0)
def bil(H,q):
    fx=np.clip((q[:,0]-gx[0])/gs,0,len(gx)-1.001);fy=np.clip((q[:,1]-gy[0])/gs,0,len(gy)-1.001);a=fx.astype(int);e=fy.astype(int);u=fx-a;w=fy-e
    return H[e,a]*(1-u)*(1-w)+H[e,a+1]*u*(1-w)+H[e+1,a]*(1-u)*w+H[e+1,a+1]*u*w
def altura(q):
    """Suelo en cada punto: explanada junto a la carretera, talud y ladera; el río lo corta todo."""
    N=bil(nat,q); d,i=T.query(q,k=40); w=1/np.maximum(d-5.2,.08)**3; cerca=(w*z[i]).sum(1)/w.sum(1); d0=d[:,0]; k=suave((d0-5.5)/15)
    bajo=np.where(d<d0[:,None]+.5,z[i],1e9).min(1); o=np.where(d0<6.1,bajo-.2,cerca-.2-.25*np.clip(d0-6.1,0,1.2)); H=o*(1-k)+N*k
    r=Rv.query(q)[0]; lecho=wz-1.4; m=suave((r-5)/9); return np.where(r<14,np.minimum(H,lecho*(1-m)+H*m),H)
# --- puntos del terreno: franjas pegadas a la carretera y malla cada vez más abierta
pts=[]
for o in(0,3.4,6.1,7.4,10,14,19):
    e=max(1,int(round((3 if o<8 else 5)/paso)))
    for sg in((1,-1) if o else(1,)):
        q=P[::e]+n[::e]*o*sg; pts.append(q[T.query(q)[0]>o-.25])
A0=np.vstack(pts)
def malla(st,a,b):
    q=np.stack(np.meshgrid(np.arange(x0,x1+.1,st),np.arange(y0,y1+.1,st)),-1).reshape(-1,2); q=q+rng.uniform(-.22,.22,q.shape)*st*((q[:,:1]>x0+1)&(q[:,:1]<x1-st)&(q[:,1:]>y0+1)&(q[:,1:]<y1-st)); d=T.query(q)[0]; return q[(d>a)&(d<=b)]
rq=np.vstack([riv[::3]+np.c_[-np.gradient(riv[::3,1]),np.gradient(riv[::3,0])]/np.hypot(*np.gradient(riv[::3],axis=0).T)[:,None]*o for o in(-14,-9.5,-5,0,5,9.5,14)]); rq=rq[(rq[:,0]>x0)&(rq[:,0]<x1)&(rq[:,1]>y0)&(rq[:,1]<y1)&(T.query(rq)[0]>7)]
V=np.vstack([A0,malla(4.6,20,60),malla(8,60,120),malla(13,120,1e9),rq,[[x0,y0],[x0,y1],[x1,y0],[x1,y1]]]); V=V[np.unique((V/.9).round().astype(int),axis=0,return_index=True)[1]]
D=Delaunay(V); H=altura(V); tri=D.simplices; a,b,c_=V[tri[:,0]],V[tri[:,1]],V[tri[:,2]]; ar=(b[:,0]-a[:,0])*(c_[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c_[:,0]-a[:,0]); tri=np.where((ar>0)[:,None],tri[:,[0,2,1]],tri)
from scipy.interpolate import LinearNDInterpolator
_g=LinearNDInterpolator(D,H); ground=lambda q:_g(np.clip(np.atleast_2d(q),[x0+.01,y0+.01],[x1-.01,y1-.01]))
def normals(v,t):
    a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]; f=np.cross(b-a,c-a); N=np.zeros_like(v)
    for k in range(3): np.add.at(N,t[:,k],f)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9), f
def grid(nu,nv):
    i,j=np.meshgrid(np.arange(nu-1),np.arange(nv-1),indexing='ij'); a=(i*nv+j).ravel(); return np.stack([np.c_[a,a+nv,a+1],np.c_[a+1,a+nv,a+nv+1]],1).reshape(-1,3)
off=np.array([hw,3.6,0,-3.6,-hw]); q=P[:,None]+n[:,None]*off[None,:,None]; y=np.repeat(z[:,None],5,1); y[:,[0,4]]-=.12
road=np.stack([q[...,0],y,q[...,1]],-1).reshape(-1,3); rt=grid(len(P),5); ruv=np.stack([np.tile((hw-off)/ANCHO,(len(P),1)),np.repeat(s[:,None]*.27,5,1)],-1).reshape(-1,2)
ter=np.c_[V[:,0],H,V[:,1]]; tuv=(V-[x0,y0])/[x1-x0,y1-y0]
# --- piezas corridas: perfil cerrado a lo largo de la carretera, con caras planas
def corrido(idx,lado,perfil):
    """perfil: (distancia al eje, altura sobre la calzada) en orden, cerrado; tapa los extremos."""
    p=np.array([[[*(P[k]+n[k]*lado*o),z[k]+dy] for o,dy in perfil] for k in idx])[...,[0,2,1]]; m=len(perfil); v=[];cen=p.mean(1)
    def cara(a,b,c,o):
        if np.cross(b-a,c-a)@((a+b+c)/3-o)<0: b,c=c,b
        v.extend([a,b,c])
    for i in range(len(idx)-1):
        o=(cen[i]+cen[i+1])/2
        for j in range(m): k=(j+1)%m; cara(p[i,j],p[i+1,j],p[i+1,k],o); cara(p[i,j],p[i+1,k],p[i,k],o)
    for i,o in((0,cen[1]),(-1,cen[-2])):
        for j in range(1,m-1): cara(p[i,0],p[i,j],p[i,j+1],o)
    return np.array(v)
dentro=lambda a,b:np.arange(np.searchsorted(s,a),np.searchsorted(s,b)+1)
hueco=np.array([z-ground(P+n*o) for o in(-5,0,5)]).max(0); br=np.where((hueco>.7)&(np.abs(s-s[ip])<60))[0]; br=np.arange(br.min()-3,br.max()+4)
puente=[corrido(br,1,[(5.7,-1.3),(5.7,-.16),(-5.7,-.16),(-5.7,-1.3)])]+[corrido(br,l,[(5.05,-1.3),(5.05,.85),(5.6,.85),(5.6,-1.3)]) for l in(1,-1)]
for f_ in(.0,1.): k=br[3] if f_==0 else br[-4]; e=np.arange(k-2,k+3); puente.append(corrido(e,1,[(5.7,-9),(5.7,-1.2),(-5.7,-1.2),(-5.7,-9)]))
# --- protección en el lado del barranco: muro de piedra en las curvas cerradas, quitamiedos en el resto
cu=np.abs(gaussian_filter1d(np.gradient(h,s),6)); muros=[];vallas=[];postes=[]; prot=np.zeros((len(P),2),int)
for li,l in enumerate((1,-1)):
    q=P+n*l*12; q2=P+n*l*17; caida=z-np.minimum(ground(q),ground(q2)); otra=np.array([min([abs(s[j]-s[i]) for j in T.query_ball_point(P[i]+n[i]*l*6.2,5.2)] or [999])<20 or not T.query_ball_point(P[i]+n[i]*l*6.2,5.2) for i in range(len(P))])
    m=(caida>3.6)&otra; m[br[0]-4:br[-1]+5]=False
    for g0 in(sA+12,sB): m&=np.abs(s-g0)>16
    m=gaussian_filter1d(m.astype(float),6)>.5; e=np.flatnonzero(np.diff(np.r_[0,m,0])); 
    for a,b in zip(e[::2],e[1::2]-1):
        if s[b]-s[a]<18: continue
        piedra=cu[a:b+1].max()>1/22
        if not piedra and s[b]-s[a]<40 and rng.random()<.35: continue
        prot[a:b+1,li]=2 if piedra else 1
        if piedra:   # tramos de muro de unos 9 m con huecos de 1,5 m, como los de las carreteras de montaña antiguas
            x=s[a]
            while x<s[b]-4:
                i=dentro(x,min(x+9,s[b])); x+=10.5
                if len(i)>2: muros.append(corrido(i,l,[(5.35,-.9),(5.4,.72),(5.95,.72),(6.0,-1.6)]))
        else:
            i=np.arange(a,b+1,2); vallas.append(corrido(i,l,[(5.35,.38),(5.3,.54),(5.35,.72),(5.5,.72),(5.5,.38)]))
            for k in range(a,b+1,2): postes.append(corrido(np.array([k,min(k+1,len(P)-1)]),l,[(5.5,-.9),(5.5,.68),(5.62,.68),(5.62,-.9)]) if (k-a)%4==0 else np.zeros((0,3)))
pr=lambda l:(np.vstack(l),np.arange(sum(map(len,l))).reshape(-1,3))
d=np.gradient(riv,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); rn=np.c_[-d[:,1],d[:,0]]; rq=riv; ww=np.stack([rq+rn*10.5,rq-rn*10.5],1); wat=np.stack([ww[...,0],np.full(ww.shape[:2],float(wz)),ww[...,1]],-1).reshape(-1,3)
M=dict(road=(road,rt,ruv),terrain=(ter,tri,tuv)); 
for k,l in(('puente',puente),('muros',muros),('vallas',vallas+postes)): v,t=pr(l); M[k]=(v,t,v[:,[0,2]]/4)
M['agua']=(wat,grid(len(rq),2),wat[:,[0,2]]/10)
with open('meshes.bin','wb') as fo:
    for k,(v,t,u) in M.items():
        N,f_=normals(v,t)
        if k=='agua' and N[:,1].mean()<0: t=t[:,::-1]; N,f_=normals(v,t)
        if k in('road','terrain'): print(f"{k}: {len(v)} vértices, {len(t)} triángulos, caras hacia abajo {(f_[:,1]<=0).sum()}")
        else: print(k,len(t),'triángulos')
        fo.write(np.array([len(v),t.size],'<i4').tobytes()+v.astype('<f4').tobytes()+N.astype('<f4').tobytes()+u.astype('<f4').tobytes()+t.astype('<i4').tobytes())
# --- puntos de paso, salidas, puertas y cámaras de presentación
at=lambda d:(np.interp(d,s,P[:,0]),np.interp(d,s,z),np.interp(d,s,P[:,1])); hd=lambda d:np.interp(d,s,h)
ds=np.linspace(0,s[-1],int(s[-1]/12.5)+1); wp=[at(d) for d in ds]; wp=[wp[0]]+wp   # el juego y el mod ignoran el primero
def tf(d,up,back=False):
    yaw=np.pi/2-hd(d)+(np.pi if back else 0); x,y,q=at(d); return [x,y+up,q,0,np.sin(yaw/2),0,np.cos(yaw/2)]
def cam(d,lado,alto,mira,baja=None):
    """Cámara a un lado de la carretera en el metro d, mirando a la carretera en el metro mira."""
    x,y,q=at(d); a=hd(d); p=np.array([x-lado*np.sin(a),q+lado*np.cos(a)]); y=max(y,float(ground(p)[0]))+alto; m=np.array(at(mira)); v=m-[p[0],y,p[1]]
    yaw=np.arctan2(v[0],v[2]); b=-np.arctan2(v[1],np.hypot(v[0],v[2])); cy,sy,cp,sp=np.cos(yaw/2),np.sin(yaw/2),np.cos(b/2),np.sin(b/2); return [p[0],y,p[1],cy*sp,sy*cp,-sy*sp,cy*cp]
nl=lambda d:1 if ground(at(d)[0::2]+n[np.searchsorted(s,d)]*30)[0]<np.interp(d,s,z) else -1   # lado del barranco
cams=[['InitialCinematicCamera']+cam(sP+60,26*nl(sP+60),20,sP-10),['DollyCamera1']+cam(1040,30*nl(1040),20,1160),['DollyCamera2']+cam(2330,30*nl(2330),16,2215),['DollyCamera3']+cam(4300,38*nl(4300),24,4420),['DollyCamera4']+cam(7560,40*nl(7560),30,7680),['DollyCamera5']+cam(sB-70,18,13,sB+5)]
cfg=dict(cams=cams,wp=np.round(wp,3).tolist(),start=tf(sA,.3),end=tf(sB+12,.3,True),gs=tf(sA+12,0),ge=tf(sB,0),km=round((sB-sA-12)/1000,3),lo=ter.min(0).tolist(),hi=(ter.max(0)+[0,60,0]).tolist(),firme=[4,4],extras=[[.60,.585,.56],[.66,.63,.58],[.72,.735,.75]])
cfg=json.loads(json.dumps(cfg,default=float)); json.dump(cfg,open('stage.json','w'))
np.savez('terr.npz',V=V,H=H,tri=D.simplices,riv=riv,wz=wz,BASE=BASE,prot=prot,br=br,caja=[x0,x1,y0,y1],km=cfg['km'])
# --- comprobaciones
bad=0;mx=-9;lo=0; fuera=np.ones(len(P),bool); fuera[br]=False
for o in np.linspace(-hw,hw,25):
    e=ground(P+n*o)-(z-np.where(abs(o)>3.6,(abs(o)-3.6)/(hw-3.6)*.12,0)); mx=max(mx,e[fuera].max()); bad+=int((e>0).sum()); lo=min(lo,e[fuera].min())
print(f"terreno por encima de la carretera: {bad} puntos (máx {mx:.2f} m); hueco máximo {-lo:.2f} m; puente de {s[br[0]]:.0f} a {s[br[-1]]:.0f} m, {hueco[br].max():.1f} m sobre el cauce")
qq=[(int(s[k]),round(float(o),1)) for o in np.linspace(-hw,hw,25) for k in np.flatnonzero(ground(P+n*o)-(z-np.where(abs(o)>3.6,(abs(o)-3.6)/(hw-3.6)*.12,0))>0)]; print('  en',sorted(set(qq))[:12])
w=np.array(wp[1:]); print('puntos de paso',len(w),'cada',np.linalg.norm(np.diff(w,axis=0),axis=1).mean().round(1),'m; alturas',ter[:,1].min().round(),ter[:,1].max().round(),'agua',round(float(wz),1),'caja',round(x1-x0),round(y1-y0))
g=ground(P+n*14)-z,ground(P-n*14)-z; print('talud a 14 m: p5/p50/p95',[np.percentile(q,(5,50,95)).round(1).tolist() for q in g]); print('muros',len(muros),'quitamiedos',len(vallas),'metros protegidos',int((prot>0).sum()*paso))
f=lambda q:np.array([2*(q[4]*q[6]),1-2*q[4]**2])
for k,dd,sg in(('start',sA,1),('end',sB+12,-1)): print(k,'orientación·carretera',round(float(f(cfg[k])@[np.cos(hd(dd)),np.sin(hd(dd))])*sg,3))
pt=np.vstack([M['muros'][0],M['vallas'][0]]); print('protección más cercana al eje de la carretera',T.query(pt[:,[0,2]])[0].min().round(2),'m; entre puertas',cfg['km'],'km')
rw=T.query(riv)[0]; print('río sobre la carretera fuera del puente:',int(((rw<13)&(np.hypot(*(riv-C).T)>30)).sum()))
