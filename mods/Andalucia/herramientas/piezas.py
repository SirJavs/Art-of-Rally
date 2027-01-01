"""Paleta de colores y piezas del decorado, comunes a todos los tramos."""
import numpy as np, json
from PIL import Image
# --- paleta: 8x8 colores
COL=dict(oliva1='#8d9a63',oliva2='#99a56f',oliva3='#7f8d5a',oliva4='#a2aa78',tronco='#7a6248',tronco2='#7d5a3c',pino1='#5f7d4a',pino2='#6b8850',cipres='#4d6b43',cipres2='#567549',roca1='#cbbfa8',roca2='#b9ab92',roca3='#d8cdb8',mata1='#b3a65f',mata2='#9aa05c',mata3='#c7b46c',cal='#fbf7ee',cal2='#f4ead8',zocalo='#d9c6a4',teja1='#c4693f',teja2='#b55a36',teja3='#cf7a4c',azul='#3f6f8f',madera='#6b4a2f',verde='#4f7a4a',hueco='#5c5346',campana='#8a7440',albero='#e2b96a',
  # montaña (se añaden al final para no mover los colores anteriores)
  encina1='#5d6f45',encina2='#6c7d50',encina3='#4f603c',chopo1='#b9a65a',chopo2='#a8984f',abeto1='#4b6a4c',abeto2='#58785a',abeto3='#3f5b42',nieve='#f3f6fa',gris1='#a9a7a3',gris2='#93918e',gris3='#bdbab4',piorno1='#8f8f58',piorno2='#7d8250',piedra='#b3aa9b',piedra2='#a1988a',pizarra='#5b6068',pizarra2='#6a7078',rojo='#c8372d',amarillo='#e6b93a',acero='#c3c7ca')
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
def pino(i): r=np.random.default_rng(20+i); m=M(); m.cono(0,0,-.8,7,.42,.26,5,'tronco2'); m.bola((0,7.8,0),(3.6,1.8,3.6),['pino1','pino2'][i],r); m.bola((1.3,7.1,.9),(2.3,1.2,2.3),['pino2','pino1'][i],r); return m
def cip(): m=M(); m.cono(0,0,-.6,1.2,.25,.25,5,'tronco'); m.cono(0,0,.8,5.5,1.15,.95,6,'cipres'); m.cono(0,0,5.5,10.5,.95,0,6,'cipres2'); return m
def roca(i): r=np.random.default_rng(40+i); m=M(); m.bola((0,.35,0),[(1.5,1.0,1.2),(1.1,.75,1.5),(1.8,1.3,1.6)][i],'roca%d'%(i+1),r,.2); return m
def mata(i): r=np.random.default_rng(60+i); m=M(); m.bola((0,.35,0),(.95,.7,.95),'mata%d'%(i+1),r,.2); m.bola((.7,.2,.4),(.6,.45,.6),'mata%d'%((i+1)%3+1),r,.2); return m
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
def guardar(A):
    """Escribe decorado.bin (piezas y colocación) y decorado.json (choques, distancias y recorte)."""
    with open('decorado.bin','wb') as f:
        f.write(np.array([len(P_),len(A)],'<i4').tobytes())
        for m in P_:
            v,n,u=[np.array(q,'<f4') for q in(m.v,m.n,m.u)]; f.write(np.array([len(v),len(v)],'<i4').tobytes()+v.tobytes()+n.tobytes()+u.tobytes()+np.arange(len(v),dtype='<i4').tobytes())
        f.write(A.astype('<f4').tobytes())
    json.dump(dict(piezas=INFO),open('decorado.json','w'))
# --- montaña
def encina(i):
    r=np.random.default_rng(80+i); m=M(); a,b=[('encina1','encina2'),('encina3','encina1'),('encina2','encina3')][i]
    m.cono(0,0,-.8,1.9,.5,.34,5,'tronco'); m.bola((0,3.5,0),(2.5,2.1,2.5),a,r); m.bola((1.3,2.8,.5*(1-i)),(1.6,1.3,1.6),b,r); m.bola((-1.0,2.9,.9*(i-1)),(1.7,1.3,1.6),b,r); return m
def pinar(i):
    """Pino de repoblación, alto y en pisos."""
    r=np.random.default_rng(90+i); m=M(); a,b,c=[('abeto1','abeto2','abeto1'),('abeto3','abeto1','abeto2'),('abeto2','abeto1','abeto3')][i]; e=[1,1.12,.9][i]
    m.cono(0,0,-1.,3.5*e,.34,.24,5,'tronco2'); m.bola((.15,3.9*e,0),(2.5,1.5,2.5),a,r,.16); m.bola((-.1,6.1*e,.1),(1.9,1.5,1.9),b,r,.16); m.bola((0,8.2*e,0),(1.2,1.7,1.2),c,r,.12); return m
def chopo(i): r=np.random.default_rng(100+i); m=M(); m.cono(0,0,-.8,3,.32,.22,5,'gris3'); m.bola((0,6.6,0),(1.6,4.6,1.6),'chopo%d'%(i+1),r); m.bola((.4,4.6,.3),(1.5,2.4,1.5),'chopo%d'%(2-i),r); return m
def penasco(i): r=np.random.default_rng(110+i); m=M(); m.bola((0,.3,0),[(1.4,1.0,1.2),(1.1,.8,1.5),(2.9,2.2,2.3)][i],'gris%d'%(i+1),r,.22); m.bola([(.9,.1,.7),(-.8,.1,.8),(1.9,.4,1.5)][i],[(.7,.5,.7),(.7,.6,.6),(1.7,1.3,1.5)][i],'gris%d'%((i+1)%3+1),r,.22); return m
def piorno(i): r=np.random.default_rng(120+i); m=M(); m.bola((0,.3,0),(1.15,.6,1.15),'piorno%d'%(i+1),r,.18); m.bola((.9,.2,.5),(.7,.42,.7),'piorno%d'%(2-i),r,.18); return m
def nevero(i): r=np.random.default_rng(130+i); m=M(); m.bola((0,0,0),[(2.6,.5,1.5),(1.7,.42,1.3)][i],'nieve',r,.14); m.bola([(1.9,-.05,.4),(-1.1,0,.6)][i],[(1.4,.36,1.0),(1.1,.36,.8)][i],'nieve',r,.14); return m
def baliza():
    """Palo que marca el borde de la carretera cuando está nevada."""
    m=M()
    for k,(a,b) in enumerate(((-.5,.7),(.7,1.15),(1.15,1.6),(1.6,2.05),(2.05,2.4))): m.box(-.06,.06,a,b,-.06,.06,'amarillo' if k%2==0 else 'rojo')
    return m
def panel():
    """Panel de borde de curva, a franjas: vale para los dos sentidos."""
    m=M(); m.box(-.75,-.65,-.6,1.5,-.05,.05,'acero'); m.box(.65,.75,-.6,1.5,-.05,.05,'acero')
    for j in range(5): m.box(-1.1+j*.44,-1.1+(j+1)*.44,.75,1.6,-.07,.07,'rojo' if j%2==0 else 'cal',True)
    return m
def hito(): m=M(); m.box(-.28,.28,-.4,.62,-.13,.13,'cal'); m.box(-.28,.28,.62,.85,-.13,.13,'rojo'); return m
def refugio(l,w,h):
    m=M(); m.box(-l/2,l/2,-5,h,-w/2,w/2,'piedra'); m.tejado(l,w,h,'pizarra',w*.36,.5); m.box(l*.28,l*.28+.9,h,h+w*.36+.9,-.45,.45,'piedra2')
    for sd in(-1,1):
        f=lambda x,y,a,b,k,e=.07: m.box(x-a/2,x+a/2,y,y+b,*(sorted((sd*w/2,sd*(w/2+e)))),k)
        for x in np.arange(-l/2+1.8,l/2-1,3.1): f(x,1.2,1.0,1.1,'hueco'); f(x,2.3,1.3,.16,'piedra2',.12)
        f(-l/2+3.3,0,1.2,2.2,'madera',.1)
    return m
# --- montaña atlántica
def colores(**c):
    """Añade colores a la paleta (caben 64) y la vuelve a guardar."""
    COL.update(c); K.extend(k for k in c if k not in K); assert len(K)<=64
    for i,k in enumerate(K): r,q=divmod(i,8); pal[r*8:r*8+8,q*8:q*8+8,:3]=[int(COL[k][j:j+2],16) for j in(1,3,5)]
    Image.fromarray(pal).save('paleta.png')
def haya(i):
    r=np.random.default_rng(140+i); m=M(); a,b,c=[('haya1','haya2','haya3'),('haya2','haya4','haya1'),('haya3','haya1','haya4')][i]; e=[1,1.15,.85][i]
    m.cono(0,0,-1.2,4*e,.42,.28,5,'gris2'); m.bola((0,6.2*e,0),(3.3,2.9*e,3.3),a,r,.15); m.bola((1.5,4.9*e,.8*(1-i)),(2.2,1.7,2.2),b,r,.15); m.bola((-1.3,5.3*e,.9*(i-1)),(2.2,1.9,2.2),c,r,.15); m.bola((.2,8.6*e,.2),(2.0,1.6*e,2.0),b,r,.15); return m
def bosquete(i):
    """Varias copas juntas, para el bosque que se ve de lejos."""
    r=np.random.default_rng(150+i); m=M(); q=['haya1','haya2','haya3','haya4']
    for k,(x,y) in enumerate(((0,0),(5.2,1.5),(-4.6,2.6),(.8,-5.4),(-3.8,-4.0))[:5-i]): e=r.uniform(.85,1.2); m.bola((x,5.6*e,y),(3.5*e,4.4*e,3.5*e),q[(k+i)%4],r,.18)
    return m
def caliza(i):
    r=np.random.default_rng(160+i); m=M(); t=[(1.5,1.2,1.1),(1.1,.8,1.6),(3.4,2.6,2.2),(5.2,4.2,3.0)][i]; m.bola((0,.25*t[1],0),t,'caliza%d'%(i%3+1),r,.28); m.bola((t[0]*.8,0,t[2]*.5),(t[0]*.7,t[1]*.6,t[2]*.8),'caliza%d'%((i+1)%3+1),r,.28)
    if i>1: m.bola((-t[0]*.7,.1,-t[2]*.4),(t[0]*.6,t[1]*.8,t[2]*.6),'caliza%d'%((i+2)%3+1),r,.28)
    return m
def brezo(i): r=np.random.default_rng(170+i); m=M(); m.bola((0,.3,0),(1.2,.65,1.2),'brezo%d'%(i+1),r,.2); m.bola((.9,.2,.6),(.8,.5,.8),'brezo%d'%(2-i),r,.2); return m
def vaca():
    m=M(); m.box(-1.0,.75,.75,1.5,-.36,.36,'vaca',True); m.box(.75,1.35,1.15,1.7,-.2,.2,'vaca',True); m.box(1.25,1.42,1.18,1.42,-.17,.17,'cal2')
    for x in(-.85,.55):
        for y in(-.3,.14): m.box(x,x+.17,-.1,.78,y,y+.16,'vaca')
    for y in(-.34,.22): m.box(.85,.95,1.68,1.95,y,y+.12,'cal2')
    return m
def junta(m,o,ang=0.,t=(0,0,0)):
    """Añade la pieza o a m, girada ang (de +x hacia +z) y desplazada t."""
    c,s=np.cos(ang),np.sin(ang); R=np.array([[c,0,-s],[0,1,0],[s,0,c]]); m.v+=[R@v+np.array(t,float) for v in o.v]; m.n+=[R@v for v in o.n]; m.u+=o.u
def basilica():
    """Basílica neorrománica de caliza rosa, con dos torres en la fachada (hacia -x)."""
    m=M(); a,b='rosa1','rosa2'; m.box(-24,26,-9,.4,-14,14,b); m.box(-17,20,0,15.5,-5.5,5.5,a)
    n=M(); n.tejado(37,11,15.5,'teja3',4.2,.4); junta(m,n,0,(1.5,0,0))
    for sd in(-1,1):
        m.box(-17,11,0,8.2,*sorted((sd*5.5,sd*10)),a); m.quad((-17,8.2,sd*10.4),(11,8.2,sd*10.4),(11,11.2,sd*5.5),(-17,11.2,sd*5.5),'teja3',(-3,5,0))
        for x in np.arange(-15,10,4.2): m.box(x,x+1.1,3,6.4,*sorted((sd*10,sd*10.08)),'hueco'); m.box(x,x+1,12,14.3,*sorted((sd*5.5,sd*5.58)),'hueco'); m.box(x+2.3,x+3,0,8,*sorted((sd*10,sd*10.6)),b)
    m.box(6,15,0,15,-13,13,a); n=M(); n.tejado(26,9,15,'teja3',3.8,.4); junta(m,n,np.pi/2,(10.5,0,0))
    for sd in(-1,1): m.box(9.6,11.4,6,11,*sorted((sd*13,sd*13.08)),'hueco')
    m.cono(20,0,0,12,5.5,5.5,10,a); m.cono(20,0,12,16,5.9,0,10,'teja3')
    for sd in(-1,1): m.cono(16,sd*8.5,0,8,3.2,3.2,8,a); m.cono(16,sd*8.5,8,10.8,3.5,0,8,'teja3')
    for sd in(-1,1):
        z=sd*7; m.box(-23.5,-17,0,25,z-3.25,z+3.25,a)
        for y in(9,17,24.6): m.box(-23.8,-16.7,y,y+.6,z-3.55,z+3.55,b)
        for y in(11.5,19.3): m.box(-23.58,-16.92,y,y+3.6,z-1,z+1,'hueco'); m.box(-21.2,-19.3,y,y+3.6,z-3.33,z+3.33,'hueco')
        m.box(-22.6,-17.9,25,27.5,z-2.35,z+2.35,b); o=(-20.25,28,z); q=[(-23.4,27.5,z-3.1),(-17.1,27.5,z-3.1),(-17.1,27.5,z+3.1),(-23.4,27.5,z+3.1)]
        for k in range(4): m.tri(q[k],q[(k+1)%4],(-20.25,40,z),a,o)
        m.box(-20.33,-20.17,40,42,z-.08,z+.08,'gris2')
    m.box(-22,-17,0,16.5,-3.8,3.8,a); m.tri((-22.1,16.5,-4),(-22.1,16.5,4),(-22.1,20,0),a,(-15,17,0)); m.quad((-22.1,16.5,-4),(-17,16.5,-4),(-17,20,0),(-22.1,20,0),'teja3',(-19,15,0)); m.quad((-22.1,16.5,4),(-17,16.5,4),(-17,20,0),(-22.1,20,0),'teja3',(-19,15,0))
    for y in(-2.4,0,2.4): m.box(-22.1,-22,.4,4.6,y-.85,y+.85,'hueco')
    m.cono(0,0,0,0,0,0,3,a) if False else None; m.box(-22.1,-22,8.5,12,-1.7,1.7,'hueco'); return m
def edificio(m,p,y,h,pared,techo,plantas,vanos=True,pend=.5):
    """Edificio con la planta real p (shapely, en metros desde el centro de la pieza): muros, huecos y tejado a aguas."""
    import shapely; from shapely.geometry.polygon import orient; from scipy.spatial import Delaunay
    p=orient(p.simplify(.25),1); c=np.array(p.exterior.coords)[:-1]
    for i in range(len(c)):
        a,b=c[i],c[(i+1)%len(c)]; L=np.hypot(*(b-a))
        if L<.3: continue
        t=(b-a)/L; f=np.array([t[1],-t[0]]); q=(a+b)/2-f; o=(q[0],y+h/2,q[1]); m.quad((a[0],y-6,a[1]),(b[0],y-6,b[1]),(b[0],y+h,b[1]),(a[0],y+h,a[1]),pared,o)
        if vanos and L>3.6:
            k=int((L-1)//3.3); k=max(k,1)
            for j in range(k):
                for g in range(plantas):
                    e=a+t*(L*(j+.5)/k)+f*.06; u=t*.5; yy=y+h/plantas*g+h/plantas*.34; al=h/plantas*.44; m.quad((*(e-u)[:1],yy,(e-u)[1]),((e+u)[0],yy,(e+u)[1]),((e+u)[0],yy+al,(e+u)[1]),((e-u)[0],yy+al,(e-u)[1]),'hueco',o)
    g=p.buffer(.5,join_style=2); r=p.minimum_rotated_rectangle
    if p.area/r.area>.88:
        e=np.array(r.exterior.coords); d1,d2=e[1]-e[0],e[2]-e[1]; l1,l2=np.hypot(*d1),np.hypot(*d2); d=d1 if l1>=l2 else d2; n=M(); n.tejado(max(l1,l2),min(l1,l2),0,techo,min(l1,l2)/2*pend,.5); junta(m,n,np.arctan2(d[1],d[0]),(r.centroid.x,y+h,r.centroid.y)); return
    mx=0
    while mx<9 and not p.buffer(-(mx+.5)).is_empty: mx+=.5
    an=[g.exterior]
    for s_ in(.5,.96): w=p.buffer(-mx*s_,join_style=2); an+=[k.exterior for k in(w.geoms if hasattr(w,'geoms') else[w]) if not k.is_empty]
    q=np.vstack([np.array([k.interpolate(t).coords[0] for t in np.linspace(0,k.length,max(4,int(k.length/2.6)),endpoint=False)]+list(k.coords)[:-1]) for k in an]); q=q[np.unique(q.round(1),axis=0,return_index=True)[1]]; al=shapely.distance(g.exterior,shapely.points(q))*pend; T=Delaunay(q).simplices; T=T[shapely.contains_xy(g,*q[T].mean(1).T)]
    for t in T: v=[(q[k][0],y+h+al[k],q[k][1]) for k in t]; m.tri(*v,techo,(*(np.mean(v,0)-[0,5,0]),))
