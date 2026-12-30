"""Decorado: piezas de pocos polígonos, dónde va cada una, paleta de colores y textura del suelo. Guarda decorado.bin, decorado.json y los PNG."""
import numpy as np, json
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
T=np.load('terr.npz'); R=np.load('road.npz'); P=R['P']; H,gx,gy,dn,rd=[T[k] for k in('H','gx','gy','dn','rd')]; st=gx[1]-gx[0]; rng=np.random.default_rng(5); road=cKDTree(P)
# --- paleta: 8x8 colores
COL=dict(oliva1='#8d9a63',oliva2='#99a56f',oliva3='#7f8d5a',oliva4='#a2aa78',tronco='#7a6248',tronco2='#7d5a3c',pino1='#5f7d4a',pino2='#6b8850',cipres='#4d6b43',cipres2='#567549',roca1='#cbbfa8',roca2='#b9ab92',roca3='#d8cdb8',mata1='#b3a65f',mata2='#9aa05c',mata3='#c7b46c',cal='#fbf7ee',cal2='#f4ead8',zocalo='#d9c6a4',teja1='#c4693f',teja2='#b55a36',teja3='#cf7a4c',azul='#3f6f8f',madera='#6b4a2f',verde='#4f7a4a',hueco='#5c5346',campana='#8a7440',albero='#e2b96a')
K=list(COL); pal=np.zeros((64,64,4),np.uint8); pal[...,3]=255
for i,k in enumerate(K): r,c=divmod(i,8); pal[r*8:r*8+8,c*8:c*8+8,:3]=[int(COL[k][j:j+2],16) for j in(1,3,5)]
Image.fromarray(pal).save('paleta.png')
uv=lambda k:((K.index(k)%8*8+4)/64,1-(K.index(k)//8*8+4)/64)   # V hacia arriba
# --- piezas: listas de triángulos con cara plana (x, alto, z), mirando hacia fuera
class M:
    def __init__(s): s.v=[];s.n=[];s.u=[]
    def tri(s,a,b,c,k,o=None):
        a,b,c=map(lambda q:np.array(q,float),(a,b,c)); n=np.cross(b-a,c-a)
        if o is not None and n@((a+b+c)/3-np.array(o,float))<0: b,c=c,b; n=-n
        n/=max(np.linalg.norm(n),1e-9); s.v+=[a,b,c]; s.n+=[n]*3; s.u+=[uv(k)]*3
    def quad(s,a,b,c,d,k,o): s.tri(a,b,c,k,o); s.tri(a,c,d,k,o)
    def box(s,x0,x1,y0,y1,z0,z1,k,abajo=False):
        o=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)
        s.quad((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),k,o);s.quad((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),k,o);s.quad((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0),k,o);s.quad((x1,y0,z0),(x1,y0,z1),(x1,y1,z1),(x1,y1,z0),k,o);s.quad((x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1),k,o)
        if abajo: s.quad((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1),k,o)
    def cono(s,x,z,y0,y1,r0,r1,m,k):
        a=np.arange(m+1)*2*np.pi/m; o=(x,(y0+y1)/2,z)
        for i in range(m):
            p=[(x+r*np.cos(t),y,z+r*np.sin(t)) for r,y,t in((r0,y0,a[i]),(r0,y0,a[i+1]),(r1,y1,a[i+1]),(r1,y1,a[i]))]
            s.tri(p[0],p[1],p[2],k,o)
            if r1>0: s.tri(p[0],p[2],p[3],k,o); s.tri(p[3],p[2],(x,y1,z),k,o)
    def bola(s,c,r,k,rg,des=.12):
        f=(1+5**.5)/2; V=np.array([(-1,f,0),(1,f,0),(-1,-f,0),(1,-f,0),(0,-1,f),(0,1,f),(0,-1,-f),(0,1,-f),(f,0,-1),(f,0,1),(-f,0,-1),(-f,0,1)])/np.sqrt(1+f*f); V=V*(1+rg.uniform(-des,des,(12,1)))*np.array(r)+np.array(c)
        for a,b,d in((0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)): s.tri(V[a],V[b],V[d],k,c)
    def tejado(s,l,w,y,k,h=None,al=.45):
        h=h or w*.27; L=l/2+al; D=w/2+al; o=(0,y,0)
        s.quad((-L,y,-D),(L,y,-D),(L,y+h,0),(-L,y+h,0),k,o);s.quad((-L,y,D),(L,y,D),(L,y+h,0),(-L,y+h,0),k,o); s.quad((-L,y-.02,-D),(L,y-.02,-D),(L,y-.02,D),(-L,y-.02,D),k,(0,y+1,0))
        for e in(-1,1): s.tri((e*L,y,-D),(e*L,y,D),(e*L,y+h,0),k,o)
P_=[];INFO=[]   # piezas
def pieza(m,choque,lejos,recorta): P_.append(m); INFO.append(dict(choque=choque,lejos=lejos,recorta=recorta)); return len(P_)-1
def olivo(i):
    r=np.random.default_rng(i); m=M(); a,b,c=[('oliva1','oliva2','oliva4'),('oliva2','oliva3','oliva1'),('oliva4','oliva1','oliva3')][i]
    m.cono(0,0,-.6,2.2,.55,.32,5,'tronco'); m.bola((0,3.4,0),(2.1,1.65,2.1),a,r); m.bola((1.25,3.0,.6*(1-i)),(1.5,1.15,1.5),b,r); m.bola((-1.0,3.1,-.8),(1.6,1.25,1.6),c,r); return m
OL=[pieza(olivo(i),[3,.45,3.5],650,True) for i in range(3)]
def pino(i): r=np.random.default_rng(20+i); m=M(); m.cono(0,0,-.8,7,.42,.26,5,'tronco2'); m.bola((0,7.8,0),(3.6,1.8,3.6),['pino1','pino2'][i],r); m.bola((1.3,7.1,.9),(2.3,1.2,2.3),['pino2','pino1'][i],r); return m
PI=[pieza(pino(i),[3,.42,8],900,True) for i in range(2)]
def cip(): m=M(); m.cono(0,0,-.6,1.2,.25,.25,5,'tronco'); m.cono(0,0,.8,5.5,1.15,.95,6,'cipres'); m.cono(0,0,5.5,10.5,.95,0,6,'cipres2'); return m
CY=pieza(cip(),[3,.5,9],900,True)
def roca(i): r=np.random.default_rng(40+i); m=M(); m.bola((0,.35,0),[(1.5,1.0,1.2),(1.1,.75,1.5),(1.8,1.3,1.6)][i],'roca%d'%(i+1),r,.2); return m
RO=[pieza(roca(i),[2,[1.1,1.0,1.5][i],.35],450,False) for i in range(3)]
def mata(i): r=np.random.default_rng(60+i); m=M(); m.bola((0,.35,0),(.95,.7,.95),'mata%d'%(i+1),r,.2); m.bola((.7,.2,.4),(.6,.45,.6),'mata%d'%((i+1)%3+1),r,.2); return m
MA=[pieza(mata(i),None,260,False) for i in range(3)]
def casa(l,w,h,i,grande=False):
    m=M(); c='cal2' if i%4==3 else 'cal'; m.box(-l/2,l/2,-4,h,-w/2,w/2,c); m.box(-l/2-.06,l/2+.06,-4,.75,-w/2-.06,w/2+.06,'zocalo' if i%2 else c); m.tejado(l,w,h,'teja%d'%(i%3+1))
    p=['azul','madera','verde'][i%3]; nx=max(3,int(l//3.2)); xs=np.linspace(-l/2+1.6,l/2-1.6,nx)
    for sd in(-1,1):
        f=lambda x,y,a,b,k,e=.07: m.box(x-a/2,x+a/2,y,y+b,*(sorted((sd*w/2,sd*(w/2+e)))),k)
        for j,x in enumerate(xs):
            if j==nx//2: f(x,0,1.25,2.35,p,.1); f(x,2.35,1.6,.18,'zocalo',.16)
            else: f(x,1.25,.95,1.15,'hueco')
            if h>6: f(x,h-2.3,.95,1.25,'hueco' if (i+j)%3 else p)
    if i%2==0: m.box(l*.22,l*.22+.8,h,h+w*.27+.9,w*.12,w*.12+.8,c); m.box(l*.22-.1,l*.22+.9,h+w*.27+.9,h+w*.27+1.1,w*.12-.1,w*.12+.9,'teja2')
    return m
src=open(__file__.replace('decorado.py','paisaje.py')).read(); TIPOS=eval(src.split('TIPOS=')[1].split('  #')[0])+[(30,9,5.5),(18,8,4.5)]
CA=[pieza(casa(l,w,h,i),[1,l,h+4,w],1e4,True) for i,(l,w,h) in enumerate(TIPOS)]
def iglesia():
    m=M(); 
    n=M(); n.box(-10,10,-4,9,-6,6,'cal'); n.tejado(20,12,9,'teja2',3.6)
    for e in range(4):
        for sd in(-1,1): n.box(-6.5+e*4.4-.5,-6.5+e*4.4+.5,4,6.6,*sorted((sd*6,sd*6.08)),'hueco')
    n.v=[v+np.array([9,0,0]) for v in n.v]
    m.v,m.n,m.u=n.v,n.n,n.u; m.box(-7,-1,-4,20.5,-3,3,'cal'); m.box(-7.5,-.5,20.5,21.2,-3.5,3.5,'albero')
    for a in(-6.4,-2.6):
        for b in(-2.4,1.4): m.box(a,a+1,21.2,24.6,b,b+1,'cal')
    m.bola((-4,22.9,0),(.8,1,.8),'campana',np.random.default_rng(1),.02); m.box(-7,-1,24.6,25.3,-3,3,'albero',True)
    o=(-4,25,0); 
    for q in(((-7.2,25.3,-3.2),(-.8,25.3,-3.2)),((-.8,25.3,-3.2),(-.8,25.3,3.2)),((-.8,25.3,3.2),(-7.2,25.3,3.2)),((-7.2,25.3,3.2),(-7.2,25.3,-3.2))): m.tri(*q,(-4,29.6,0),'teja1',o)
    m.box(-7.08,-7,0,3.6,-1.1,1.1,'madera'); return m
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
with open('decorado.bin','wb') as f:
    f.write(np.array([len(P_),len(A)],'<i4').tobytes())
    for m in P_:
        v,n,u=[np.array(q,'<f4') for q in(m.v,m.n,m.u)]; f.write(np.array([len(v),len(v)],'<i4').tobytes()+v.tobytes()+n.tobytes()+u.tobytes()+np.arange(len(v),dtype='<i4').tobytes())
    f.write(A.astype('<f4').tobytes())
json.dump(dict(piezas=INFO),open('decorado.json','w'))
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
