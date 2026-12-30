"""Mallas del tramo en coordenadas de Unity (x, altura, y), salidas, puertas y comprobaciones. Guarda meshes.bin y stage.json."""
import numpy as np, json
from scipy.spatial import cKDTree
R=np.load('road.npz'); T=np.load('terr.npz'); P,s,z,h,sA,sB=[R[k] for k in('P','s','z','h','sA','sB')]; H,gx,gy,riv,wz=[T[k] for k in('H','gx','gy','riv','wz')]
ANCHO=13.5; hw=ANCHO/2; st=gx[1]-gx[0]
n=np.c_[-np.sin(h),np.cos(h)]
def normals(v,t):
    a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]; f=np.cross(b-a,c-a); N=np.zeros_like(v)
    for k in range(3): np.add.at(N,t[:,k],f)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9), f
def grid(nu,nv):   # tiras: nu filas a lo largo, nv puntos a lo ancho (izq->der)
    i,j=np.meshgrid(np.arange(nu-1),np.arange(nv-1),indexing='ij'); a=(i*nv+j).ravel(); return np.stack([np.c_[a,a+nv,a+1],np.c_[a+1,a+nv,a+nv+1]],1).reshape(-1,3)
# carretera: 5 puntos a lo ancho, de izquierda a derecha
off=np.array([hw,4,0,-4,-hw]); C=P[:,None,:]+n[:,None,:]*off[None,:,None]; Y=np.repeat(z[:,None],5,1); Y[:,[0,4]]-=.12
road=np.stack([C[...,0],Y,C[...,1]],-1).reshape(-1,3); rt=grid(len(P),5); ruv=np.stack([np.tile((hw-off)/ANCHO,(len(P),1)),np.repeat(s[:,None]*.2,5,1)],-1).reshape(-1,2)
# terreno
X,Yg=np.meshgrid(gx,gy); ter=np.c_[X.ravel(),H.ravel(),Yg.ravel()]; ny,nx=H.shape
i,j=np.meshgrid(np.arange(ny-1),np.arange(nx-1),indexing='ij'); a=(i*nx+j).ravel(); tt=np.stack([np.c_[a,a+nx,a+nx+1],np.c_[a,a+nx+1,a+1]],1).reshape(-1,3); tuv=np.c_[(X.ravel()-gx[0])/(gx[-1]-gx[0]),(Yg.ravel()-gy[0])/(gy[-1]-gy[0])]
def ground(q):
    fx=(q[:,0]-gx[0])/st;fy=(q[:,1]-gy[0])/st;b=np.clip(fx.astype(int),0,nx-2);e=np.clip(fy.astype(int),0,ny-2);u=fx-b;v=fy-e
    A,B,Cc,D=H[e,b],H[e,b+1],H[e+1,b],H[e+1,b+1]; return np.where(v>=u,A+(D-Cc)*u+(Cc-A)*v,A+(B-A)*u+(D-B)*v)
# puente: cuerpo y petos donde el suelo cae bajo la carretera
gap=np.array([z-ground(P+n*o) for o in(-4.6,0,4.6)]).max(0); br=np.where(gap>.6)[0]; br=np.arange(br.min()-3,br.max()+4); assert len(br)*2<140,(len(br),s[br[[0,-1]]])
bv=[];bt=[]
for side in(1,-1):
    prof=[(4.6,-6),(4.6,.9),(5.2,.9),(5.2,-6)]; q=np.array([[[*(P[k]+n[k]*side*o),z[k]+dy] for o,dy in prof] for k in br]); q=q[...,[0,2,1]]
    b0=sum(map(len,bv)); t=grid(len(br),4); 
    if side==1: t=t[:,[0,2,1]]
    bv.append(q.reshape(-1,3)); bt.append(t+b0)
bv=np.vstack(bv);bt=np.vstack(bt)
# duplica caras del puente para que se vea por los dos lados
bt=np.vstack([bt,bt[:,[0,2,1]]+len(bv)]); bv=np.vstack([bv,bv])
# agua
d=np.gradient(riv,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); rn=np.c_[-d[:,1],d[:,0]]; W=np.stack([riv+rn*16,riv-rn*16],1); wat=np.stack([W[...,0],np.full(W.shape[:2],float(wz)),W[...,1]],-1).reshape(-1,3); wt=grid(len(riv),2); wuv=wat[:,[0,2]]/10
M=dict(road=(road,rt,ruv),terrain=(ter,tt,tuv),bridge=(bv,bt,bv[:,[0,2]]/4),water=(wat,wt,wuv)); out={}
for k,(v,t,u) in M.items():
    N,f=normals(v,t); 
    if k=='water':
        if N[:,1].mean()<0: t=t[:,::-1]; N,f=normals(v,t)
    if k in('road','terrain'): print(f"{k}: {len(v)} vértices, {len(t)} triángulos, caras hacia abajo {(f[:,1]<=0).sum()}")
    out[k]=(v.astype('<f4'),N.astype('<f4'),u.astype('<f4'),t.astype('<i4'))
with open('meshes.bin','wb') as fo:
    for k in('road','terrain','bridge','water'):
        v,N,u,t=out[k]; fo.write(np.array([len(v),t.size],'<i4').tobytes()+v.tobytes()+N.tobytes()+u.tobytes()+t.tobytes())
# puntos de paso, salidas y puertas
at=lambda d:(np.interp(d,s,P[:,0]),np.interp(d,s,z),np.interp(d,s,P[:,1])); hd=lambda d:np.interp(d,s,h)
ds=np.linspace(0,s[-1],int(s[-1]/12.5)+1); wp=[at(d) for d in ds]; wp=[wp[0]]+wp   # el juego y el mod ignoran el primero
def tf(d,up,back=False):
    yaw=np.pi/2-hd(d)+(np.pi if back else 0); x,y,q=at(d); return [x,y+up,q,0,np.sin(yaw/2),0,np.cos(yaw/2)]
def cam(d,lado,alto,giro,baja):
    p=np.array([np.interp(d,s,P[:,0]),np.interp(d,s,P[:,1])]); a=hd(d); p=p+lado*np.array([-np.sin(a),np.cos(a)]); y=max(np.interp(d,s,z),ground(p[None])[0])+alto
    yaw=np.pi/2-(a+np.radians(giro)); q=np.radians(baja); cy_,sy,cp,sp=np.cos(yaw/2),np.sin(yaw/2),np.cos(q/2),np.sin(q/2); return [p[0],y,p[1],cy_*sp,sy*cp,-sy*sp,cy_*cp]
at_=lambda i,f:float(R['b'][i]+f*(R['b'][i+1]-R['b'][i]))
cams=[['InitialCinematicCamera']+cam(at_(2,.10),-34,24,30,9),['DollyCamera1']+cam(at_(0,.30),16,11,-10,5),['DollyCamera2']+cam(at_(1,.45),-30,22,100,8),['DollyCamera3']+cam(at_(1,.93),45,26,55,6),['DollyCamera4']+cam(at_(3,.45),18,12,-12,5),['DollyCamera5']+cam(at_(4,.86),-34,18,18,7)]
cfg=dict(cams=cams,wp=np.round(wp,3).tolist(),start=tf(sA,.3),end=tf(sB+12,.3,True),gs=tf(sA+12,0),ge=tf(sB,0),km=round((sB-sA-12)/1000,3),lo=ter.min(0).tolist(),hi=(ter.max(0)+[0,60,0]).tolist()); json.dump(cfg,open('stage.json','w'))
# --- comprobaciones
bad=0;mx=0
inside=np.ones(len(P),bool); inside[br]=False
for o in np.linspace(-hw,hw,28):
    q=P+n*o; ry=z-np.where(abs(o)>4,(abs(o)-4)/(hw-4)*.12,0); e=ground(q)-ry; mx=max(mx,e[inside].max()); bad+=(e[inside]>0).sum(); lo=e[inside].min() if o==-hw else min(lo,e[inside].min())
print(f"terreno por encima de la carretera: {bad} puntos (máx {mx:.2f} m); hueco máximo por debajo fuera del puente {-lo:.2f} m; puente de {s[br[0]]:.0f} a {s[br[-1]]:.0f} m")
w=np.array(wp[1:]); print('puntos de paso',len(w),'cada',np.linalg.norm(np.diff(w,axis=0),axis=1).mean().round(1),'m; borde del mapa más cercano a la carretera',round(min(P[:,0].min()-gx[0],gx[-1]-P[:,0].max(),P[:,1].min()-gy[0],gy[-1]-P[:,1].max())),'m')
# ¿el recolocador puede saltar a otra parte del tramo?
t=cKDTree(P); m=min(np.linalg.norm(P[a]-P[b]) for a in range(0,len(P),3) for b in t.query_ball_point(P[a],60) if abs(s[a]-s[b])>110); print('partes distintas de la carretera a no menos de',round(m),'m')
f=lambda q:np.array([2*(q[4]*q[6]),1-2*q[4]**2]); 
for k,dd,sg in(('start',sA,1),('end',sB+12,-1)): print(k,'orientación·carretera',round(float(f(cfg[k])@[np.cos(hd(dd)),np.sin(hd(dd))])*sg,3))
print('entre puertas',cfg['km'],'km')
