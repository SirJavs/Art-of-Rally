"""Lagos de Covadonga: relieve del IGN, lagos, protecciones y mallas del tramo. Guarda terr.npz, meshes.bin y stage.json."""
import numpy as np, json, shapely
from shapely.geometry import Polygon
from scipy.spatial import cKDTree, Delaunay
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import LinearNDInterpolator
R=np.load('road.npz'); P,s,z,h=[R[k] for k in('P','s','z','h')]; sA,sB,sC=[float(R[k]) for k in('sA','sB','sC')]; Q=np.load('datos.npz'); MAPA=json.load(open('mapa.json'))
BASE=100.; z=z-BASE; D=Q['D']-BASE; ox,oy=float(Q['ox']),float(Q['oy']); rng=np.random.default_rng(31); ANCHO=8.; hw=ANCHO/2; C2=hw-1.1
n=np.c_[-np.sin(h),np.cos(h)]; T=cKDTree(P); paso=s[1]-s[0]; suave=lambda k:(lambda k:k*k*(3-2*k))(np.clip(k,0,1))
x0,x1,y0,y1=-3400.,3760.,-3120.,2780.
def relieve(q):
    fx=np.clip((q[:,0]-ox)/5,0,D.shape[1]-1.001);fy=np.clip((q[:,1]-oy)/5,0,D.shape[0]-1.001);a=fx.astype(int);e=fy.astype(int);u=fx-a;w=fy-e
    return D[e,a]*(1-u)*(1-w)+D[e,a+1]*u*(1-w)+D[e+1,a]*(1-u)*w+D[e+1,a+1]*u*w
# --- lagos: el contorno del mapa y la altura del relieve
LAGOS=[]
for c,nom,an in MAPA['zonas']:
    if c!='water': continue
    for a in an:
        p=Polygon(a).buffer(0)
        if p.area<150 or T.query(np.array(a))[0].min()>700: continue
        m=np.stack(np.meshgrid(np.arange(p.bounds[0],p.bounds[2],4),np.arange(p.bounds[1],p.bounds[3],4)),-1).reshape(-1,2); m=m[shapely.contains_xy(p.buffer(-3),*m.T)]
        if len(m): LAGOS.append((nom or 'estanque',p,float(np.median(relieve(m))))); print('agua:',LAGOS[-1][0],round(p.area/1e4,2),'ha, a',round(LAGOS[-1][2]+BASE,1),'m, a',T.query(np.array(a))[0].min().round(),'m de la carretera')
def altura(q):
    """Explanada de la carretera, un talud corto y, a partir de ahí, el relieve real; los lagos se hunden bajo su lámina."""
    N=relieve(q)
    for _,p,nv in LAGOS:
        b=p.bounds; k=np.flatnonzero((q[:,0]>b[0]-30)&(q[:,0]<b[2]+30)&(q[:,1]>b[1]-30)&(q[:,1]<b[3]+30))
        if len(k)==0: continue
        g=shapely.points(q[k]); d=shapely.distance(p.exterior,g); den=shapely.contains_xy(p,*q[k].T); N[k]=np.where(den,nv-np.minimum(3.5,.25+.3*d),np.where(d<30,np.maximum(N[k],nv+.1+.05*d),N[k]))
    d,i=T.query(q,k=32); w=1/np.maximum(d-hw-.2,.08)**3; cerca=(w*z[i]).sum(1)/w.sum(1); d0=d[:,0]; k=suave((d0-hw-.6)/9)
    bajo=np.where(d<d0[:,None]+.5,z[i],1e9).min(1); o=np.where(d0<hw+1.1,bajo-.2,cerca-.2-.2*np.clip(d0-hw-1.1,0,1.2)); return o*(1-k)+N*k
# --- puntos del terreno: franjas pegadas a la carretera y malla cada vez más abierta
pts=[]
for o in(0,C2,hw+1.1,hw+2.4,hw+5,hw+9,hw+14):
    e=max(1,int(round((3 if o<8 else 5)/paso)))
    for sg in((1,-1) if o else(1,)): q=P[::e]+n[::e]*o*sg; pts.append(q[T.query(q)[0]>o-.25])
def malla(st,a,b):
    q=np.stack(np.meshgrid(np.arange(x0,x1+.1,st),np.arange(y0,y1+.1,st)),-1).reshape(-1,2); q=q+rng.uniform(-.22,.22,q.shape)*st*((q[:,:1]>x0+1)&(q[:,:1]<x1-st)&(q[:,1:]>y0+1)&(q[:,1:]<y1-st)); d=T.query(q)[0]; return q[(d>a)&(d<=b)]
ori=[]
for _,p,nv in LAGOS:
    for o in(-7,-2.5,0,2.5,8):
        g=p.buffer(o); 
        for a in(g.geoms if hasattr(g,'geoms') else[g]): L=a.exterior; ori.append(np.array([L.interpolate(t).coords[0] for t in np.arange(0,L.length,6.)]))
ori=np.vstack(ori); ori=ori[T.query(ori)[0]>hw+3]
V=np.vstack(pts+[ori,malla(4.8,hw+15,60),malla(9,60,140),malla(16,140,320),malla(30,320,1e9),[[x0,y0],[x0,y1],[x1,y0],[x1,y1]]]); V=V[np.unique((V/.9).round().astype(int),axis=0,return_index=True)[1]]
Dl=Delaunay(V); H=altura(V); tri=Dl.simplices; a,b,c_=V[tri[:,0]],V[tri[:,1]],V[tri[:,2]]; ar=(b[:,0]-a[:,0])*(c_[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c_[:,0]-a[:,0]); tri=np.where((ar>0)[:,None],tri[:,[0,2,1]],tri)
_g=LinearNDInterpolator(Dl,H); ground=lambda q:_g(np.clip(np.atleast_2d(q),[x0+.01,y0+.01],[x1-.01,y1-.01]))
def normals(v,t):
    a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]; f=np.cross(b-a,c-a); N=np.zeros_like(v)
    for k in range(3): np.add.at(N,t[:,k],f)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9), f
def grid(nu,nv):
    i,j=np.meshgrid(np.arange(nu-1),np.arange(nv-1),indexing='ij'); a=(i*nv+j).ravel(); return np.stack([np.c_[a,a+nv,a+1],np.c_[a+1,a+nv,a+nv+1]],1).reshape(-1,3)
off=np.array([hw,C2,0,-C2,-hw]); q=P[:,None]+n[:,None]*off[None,:,None]; y=np.repeat(z[:,None],5,1); y[:,[0,4]]-=.12
road=np.stack([q[...,0],y,q[...,1]],-1).reshape(-1,3); rt=grid(len(P),5); ruv=np.stack([np.tile((hw-off)/ANCHO,(len(P),1)),np.repeat(s[:,None]*.34,5,1)],-1).reshape(-1,2)
ter=np.c_[V[:,0],H,V[:,1]]; tuv=(V-[x0,y0])/[x1-x0,y1-y0]
def corrido(idx,lado,perfil):
    """Pieza cerrada a lo largo de la carretera. perfil: (distancia al eje, altura sobre la calzada); tapa los extremos."""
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
# --- protección donde el relieve real cae de verdad: murete de piedra en curva, quitamiedos en recta
cu=np.abs(gaussian_filter1d(np.gradient(h,s),6)); muros=[];vallas=[]; prot=np.zeros((len(P),2),int); E=hw+.45
for li,l in enumerate((1,-1)):
    caida=z-np.minimum(ground(P+n*l*(hw+7)),ground(P+n*l*(hw+12))); q=P+n*l*(hw+1.2); libre=T.query(q)[0]>hw+.9
    m=(caida>5)&libre
    for g0 in(sA+12,sB): m&=np.abs(s-g0)>16
    m=gaussian_filter1d(m.astype(float),6)>.5; e=np.flatnonzero(np.diff(np.r_[0,m,0]))
    for a,b in zip(e[::2],e[1::2]-1):
        if s[b]-s[a]<22: continue
        piedra=cu[a:b+1].max()>1/32; prot[a:b+1,li]=2 if piedra else 1
        if piedra:
            x=s[a]
            while x<s[b]-4:
                i=np.arange(np.searchsorted(s,x),min(np.searchsorted(s,min(x+12,s[b]))+1,len(P))); x+=13.5
                if len(i)>2: muros.append(corrido(i,l,[(E,-.9),(E+.05,.62),(E+.55,.62),(E+.6,-1.6)]))
        else:
            i=np.arange(a,b+1,2); vallas.append(corrido(i,l,[(E,.38),(E-.05,.54),(E,.72),(E+.15,.72),(E+.15,.38)]))
            for k in range(a,b,4): vallas.append(corrido(np.array([k,k+1]),l,[(E+.15,-.9),(E+.15,.68),(E+.27,.68),(E+.27,-.9)]))
pr=lambda l:(np.vstack(l),np.arange(sum(map(len,l))).reshape(-1,3))
av=[];at_=[];nn=0
for _,p,nv in LAGOS:   # la lámina entra un poco bajo la orilla
    g=p.buffer(2.2); L=g.exterior; q=np.array([L.interpolate(t).coords[0] for t in np.arange(0,L.length,5.)]); m=np.stack(np.meshgrid(np.arange(g.bounds[0],g.bounds[2],14),np.arange(g.bounds[1],g.bounds[3],14)),-1).reshape(-1,2); m=m[shapely.contains_xy(g.buffer(-5),*m.T)]; q=np.vstack([q,m]); t=Delaunay(q).simplices; t=t[shapely.contains_xy(g,*q[t].mean(1).T)]
    a,b,c_=q[t[:,0]],q[t[:,1]],q[t[:,2]]; ar=(b[:,0]-a[:,0])*(c_[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c_[:,0]-a[:,0]); t=np.where((ar>0)[:,None],t[:,[0,2,1]],t); av.append(np.c_[q[:,0],np.full(len(q),nv),q[:,1]]); at_.append(t+nn); nn+=len(q)
wat=np.vstack(av); M=dict(road=(road,rt,ruv),terrain=(ter,tri,tuv))
for k,l in(('muros',muros),('vallas',vallas)): v,t=pr(l); M[k]=(v,t,v[:,[0,2]]/4)
M['agua']=(wat,np.vstack(at_),wat[:,[0,2]]/10)
with open('meshes.bin','wb') as fo:
    for k,(v,t,u) in M.items():
        N,f_=normals(v,t); print(f"{k}: {len(v)} vértices, {len(t)} triángulos"+(f", caras hacia abajo {(f_[:,1]<=0).sum()}" if k in('road','terrain','agua') else ''))
        fo.write(np.array([len(v),t.size],'<i4').tobytes()+v.astype('<f4').tobytes()+N.astype('<f4').tobytes()+u.astype('<f4').tobytes()+t.astype('<i4').tobytes())
# --- puntos de paso, salidas, puertas y cámaras de presentación
at=lambda d:(np.interp(d,s,P[:,0]),np.interp(d,s,z),np.interp(d,s,P[:,1])); hd=lambda d:np.interp(d,s,h)
ds=np.linspace(0,s[-1],int(s[-1]/12.5)+1); wp=[at(d) for d in ds]; wp=[wp[0]]+wp   # el juego y el mod ignoran el primero
def tf(d,up,back=False):
    yaw=np.pi/2-hd(d)+(np.pi if back else 0); x,y,q=at(d); return [x,y+up,q,0,np.sin(yaw/2),0,np.cos(yaw/2)]
def mira(p,y,m):
    v=np.array(m)-[p[0],y,p[1]]; yaw=np.arctan2(v[0],v[2]); b=-np.arctan2(v[1],np.hypot(v[0],v[2])); cy,sy,cp,sp=np.cos(yaw/2),np.sin(yaw/2),np.cos(b/2),np.sin(b/2); return [float(p[0]),float(y),float(p[1]),cy*sp,sy*cp,-sy*sp,cy*cp]
def cam(d,lado,alto,m):
    """Cámara a un lado de la carretera en el metro d de la CO-4, mirando al metro m o a un punto (x, alto, z)."""
    x,y,q=at(sC+d); a=hd(sC+d); p=np.array([x-lado*np.sin(a),q+lado*np.cos(a)]); y=max(y,float(ground(p)[0]))+alto; return mira(p,y,at(sC+m) if np.isscalar(m) else m)
def ladera(d,o=30): i=int(np.searchsorted(s,sC+d)); return 1 if ground(P[i]+n[i]*o)[0]<ground(P[i]-n[i]*o)[0] else -1   # lado del barranco
enol=next(p for m,p,_ in LAGOS if 'Enol' in m).centroid; nE=next(v for m,_,v in LAGOS if 'Enol' in m); kE=int(T.query([enol.x,enol.y])[1]); dE=s[kE]-sC
fin=sB-sC; cams=[['InitialCinematicCamera']+cam(70,20,16,-25),['DollyCamera1']+cam(1250,26*ladera(1250),16,1390),['DollyCamera2']+cam(5180,34*ladera(5180),22,5330),['DollyCamera3']+cam(7250,36*ladera(7250),26,7390),['DollyCamera4']+cam(dE-182,4,42,dE-95),['DollyCamera5']+cam(fin-75,20,13,fin+5)]
cfg=dict(cams=cams,wp=np.round(wp,3).tolist(),start=tf(sA,.3),end=tf(sB+12,.3,True),gs=tf(sA+12,0),ge=tf(sB,0),km=round((sB-sA-12)/1000,3),lo=ter.min(0).tolist(),hi=(ter.max(0)+[0,60,0]).tolist(),firme=[4,4],extras=[[.64,.63,.60],[.72,.735,.75]])
cfg=json.loads(json.dumps(cfg,default=float)); json.dump(cfg,open('stage.json','w'))
np.savez('terr.npz',V=V,H=H,tri=Dl.simplices,BASE=BASE,prot=prot,caja=[x0,x1,y0,y1],km=cfg['km'],hw=hw)
# --- comprobaciones
bad=0;mx=-9;lo=0
for o in np.linspace(-hw,hw,25): e=ground(P+n*o)-(z-np.where(abs(o)>C2,(abs(o)-C2)/(hw-C2)*.12,0)); mx=max(mx,e.max()); bad+=int((e>0).sum()); lo=min(lo,e.min())
print(f"terreno por encima de la carretera: {bad} puntos (máx {mx:.2f} m); hueco máximo {-lo:.2f} m"); dr=T.query(V)[0]; er=H-relieve(V); fu=dr>hw+10
print(f"diferencia con el relieve del IGN: junto a la carretera (<10 m) media {np.abs(er[~fu]).mean():.2f} m; fuera (sin lagos) máx {np.sort(np.abs(er[fu]))[-400]:.2f} m")
w=np.array(wp[1:]); print('puntos de paso',len(w),'; alturas',ter[:,1].min().round(),ter[:,1].max().round(),'; caja',x1-x0,y1-y0,'; muros',len(muros),'; metros protegidos',int((prot>0).sum()*paso),'; km',cfg['km'],'; Enol en el metro',int(dE))
f=lambda q:np.array([2*(q[4]*q[6]),1-2*q[4]**2])
for k,dd,sg in(('start',sA,1),('end',sB+12,-1)): print(k,'orientación·carretera',round(float(f(cfg[k])@[np.cos(hd(dd)),np.sin(hd(dd))])*sg,3))
pt=np.vstack([M['muros'][0],M['vallas'][0]]); print('protección más cercana al eje',T.query(pt[:,[0,2]])[0].min().round(2),'m'); print('carretera bajo el agua:',sum(int(((shapely.contains_xy(p.buffer(5),*P.T))&(z<nv+.3)).sum()) for _,p,nv in LAGOS))
