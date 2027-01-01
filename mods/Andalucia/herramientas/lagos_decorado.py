"""Lagos de Covadonga: bosque, peñas y brezo donde están en la foto, edificios del mapa, y textura del suelo. Guarda decorado.bin, decorado.json y los PNG."""
import numpy as np, json, shapely
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, LineString
from shapely.affinity import translate
from scipy.ndimage import gaussian_filter as gf
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator
from piezas import *
colores(haya1='#5f8449',haya2='#6f9450',haya3='#54763f',haya4='#7d9f57',caliza1='#cfccc3',caliza2='#bdb9ae',caliza3='#dedbd2',rosa1='#d3a899',rosa2='#bf9586',brezo1='#87804f',brezo2='#7a8a4c',vaca='#9a5a34',muro1='#eee6d6',muro2='#dccdb2',muro3='#c9a183')
T=np.load('terr.npz'); R=np.load('road.npz'); S=np.load('suelo.npz'); MAPA=json.load(open('mapa.json')); P,s,h=R['P'],R['s'],R['h']; BASE=float(T['BASE']); z=R['z']-BASE; prot=T['prot']; hw=float(T['hw']); x0,x1,y0,y1=T['caja']; sA,sB,sC=[float(R[k]) for k in('sA','sB','sC')]
road=cKDTree(P); rng=np.random.default_rng(41); n=np.c_[-np.sin(h),np.cos(h)]; _g=LinearNDInterpolator(T['V'],T['H']); suelo=lambda q:_g(np.clip(np.atleast_2d(np.asarray(q,float)),[x0+.01,y0+.01],[x1-.01,y1-.01]))
pc=S['p'].astype(np.float32)/255; Hh,W=pc.shape[:2]; EX,EY=(x1-x0)/W,(y1-y0)/Hh; copa=S['copa']/255.; pen=S['pen'].astype(np.float32)
# --- zonas sin plantas: aparcamientos, otras carreteras y caminos, agua y edificios
def lienzo(): m=Image.new('L',(W,Hh)); return m,ImageDraw.Draw(m)
px=lambda a:[((p[0]-x0)/EX,(p[1]-y0)/EY) for p in a]
m,d=lienzo(); [d.polygon(px(a),fill=255) for a in MAPA['aparcamientos'] if len(a)>2]
b=Polygon(next(e['p'] for e in MAPA['edificios'] if 'Bas' in e['nombre'])); a=np.array(b.minimum_rotated_rectangle.exterior.coords); u=max(a[1]-a[0],a[2]-a[1],key=lambda v:np.hypot(*v)); u=u/np.hypot(*u)*np.sign(u[0]); v=np.array([-u[1],u[0]]); c=np.array([b.centroid.x,b.centroid.y])
d.polygon(px([c+u*i+v*j for i,j in((-72,-19),(-72,19),(-22,19),(-22,-19))]),fill=255)   # la explanada, que en la foto queda en sombra
PARK=np.asarray(m)/255.; m,d=lienzo(); m2,d2=lienzo()
for v in MAPA['vias']:
    a={'service':4.5,'secondary':6.5,'tertiary':5.5,'residential':4.5,'unclassified':4.5,'track':3,'pedestrian':5}.get(v['tipo'],1.8); duro=v['tipo'] in('service','secondary','tertiary','residential','unclassified') and v['firme'] not in('gravel','ground','unpaved','dirt'); (d if duro else d2).line(px(v['p']),fill=255,width=max(1,round(a/EX)))
VIA=np.asarray(m)/255.; SENDA=np.asarray(m2)/255.; libre=(gf(np.maximum(np.maximum(PARK,VIA),SENDA*.6),1.2)<.12)&~S['agua']
ij=lambda q:(np.clip(((q[:,1]-y0)/EY).astype(int),0,Hh-1),np.clip(((q[:,0]-x0)/EX).astype(int),0,W-1)); en=lambda F,q:F[ij(q)]
I=[]
# --- edificios con su planta real, agrupados por barrios; los que pisan la cuneta se apartan
PL=[];grupos={}
for e in MAPA['edificios']:
    p=Polygon(e['p']).buffer(0)
    if p.is_empty or p.geom_type!='Polygon' or p.area<9: continue
    c=np.array([p.centroid.x,p.centroid.y]); dd,i=road.query(c)
    if dd>430 or not(x0+30<c[0]<x1-30 and y0+30<c[1]<y1-30): continue
    borde=lambda p:road.query(np.array([p.exterior.interpolate(t).coords[0] for t in np.arange(0,p.length,1.)]))[0].min(); b=borde(p)
    if b<hw+2: u=(c-P[i])/max(dd,.1)*(hw+2.3-b); p=translate(p,*u); print('edificio apartado',round(hw+2.3-b,1),'m en el metro',int(s[i]-sC),'→ borde a',round(borde(p),1))
    c=np.array([p.centroid.x,p.centroid.y]); PL.append(p); y=float(suelo(np.array(p.exterior.coords)).min()); grupos.setdefault('basilica' if 'Bas' in e['nombre'] else tuple((c//170).astype(int)),[]).append((p,e,y,c,borde(p)))
EDI=shapely.STRtree(PL)
for k,l in grupos.items():
    c0=np.mean([q[3] for q in l],0); m=M(); cajas=[]; yb=float(suelo(c0)[0])
    if k=='basilica':
        p,e,y,c,b=l[0]; a=np.array(p.minimum_rotated_rectangle.exterior.coords); d1,d2=a[1]-a[0],a[2]-a[1]; d=d1 if np.hypot(*d1)>np.hypot(*d2) else d2; d=d if d[0]>0 else -d; yb=float(np.median(suelo(np.array(p.exterior.coords)))); junta(m,basilica(),np.arctan2(d[1],d[0])); BAS=(c,yb)
    else:
        for p,e,y,c,b in l:
            A=p.area; alto=y+BASE>760; q=translate(p,-c0[0],-c0[1]); t=int(abs(c[0]*7+c[1]*3))
            if alto: f=(5.5,'piedra','teja2',2) if A>180 else (3.1,'piedra' if t%2 else 'piedra2','teja%d'%(1+t%2),1)
            else: f=(12.5,'muro%d'%(1+t%3),'teja3',4) if A>550 else (9.5,'muro%d'%(1+t%3),'teja%d'%(1+t%3),3) if A>180 else (6.2,'cal' if t%3 else 'muro2','teja%d'%(1+t%3),2) if A>45 else (2.9,'piedra2','teja2',1)
            if e['tipo']=='roof': f=(3.4,'madera','teja2',1)
            if e['tipo']=='ruins': f=(1.6,'piedra2','piedra',1)
            edificio(m,q,y-yb,f[0],f[1],f[2],f[3],A>20 and e['tipo'] not in('roof','ruins'))
            r=p.minimum_rotated_rectangle
            if b<34:
                if borde(r)<hw+.9: r=p.buffer(-1.2).minimum_rotated_rectangle
                if r.is_empty or borde(r)<hw+.7: print('sin choque: edificio en curva',c.round()); continue
                a=np.array(r.exterior.coords); d=a[1]-a[0]; cajas.append([r.centroid.x,y+f[0]/2-1,r.centroid.y,-float(np.arctan2(d[1],d[0])),float(np.hypot(*d)),f[0]+4,float(np.hypot(*(a[2]-a[1])))])
    i=pieza(m,None,1e4,True); INFO[i]['cajas']=cajas; I.append((i,c0[0],yb,c0[1],0.,1.,1 if cajas else 0))
nE=len(I); print('edificios',len(PL),'en',nE,'grupos, con choque',sum(len(q.get('cajas',[])) for q in INFO))
# --- plantas y rocas
HA=[pieza(haya(i),[3,.45,8],700,True) for i in range(3)]; BO=[pieza(bosquete(i),None,1400,True) for i in range(2)]; RO=[pieza(caliza(i),[2,[1.0,.9,2.2,3.4][i],.3],[420,420,900,1200][i],i>1) for i in range(4)]; BR=[pieza(brezo(i),None,230,False) for i in range(2)]; VA=pieza(vaca(),[2,.8,1.0],380,False); PA=pieza(panel(),None,400,False); HI=pieza(hito(),None,250,False)
def rejilla(paso,a,b,j=.42):
    q=np.stack(np.meshgrid(np.arange(x0+12,x1-12,paso),np.arange(y0+12,y1-12,paso)),-1).reshape(-1,2); q=q+rng.uniform(-j,j,q.shape)*paso; d=road.query(q)[0]; q=q[(d>a)&(d<=b)]; q=q[en(libre,q)]; k=np.zeros(len(q),bool); k[EDI.query(shapely.points(q),predicate='dwithin',distance=5.)[0]]=True; return q[~k]
def pon(q,ks,e0,e1,choca=20,hunde=.15,incl=0):
    d=road.query(q)[0]
    for (x,y),a,g,p in zip(q,suelo(q),d,en(pen,q)): I.append((ks[rng.integers(len(ks))],x,a-hunde-incl*p,y,rng.uniform(0,2*np.pi),rng.uniform(e0,e1),g<choca))
bos,roc,bre,pas=[pc[...,k] for k in range(4)]; fb=gf(bos,1.5)
q=rejilla(7.6,hw+3.1,70); pr=np.where(en(fb,q)>.42,.84,0)+np.where(en(copa,q)>.55,.34,0)*(en(roc,q)<.7); m=(rng.random(len(q))<pr)&(en(pen,q)<1.5); pon(q[m],HA,.72,1.2,hunde=.3)
q=rejilla(12.5,70,190); m=(en(fb,q)>.5)&(rng.random(len(q))<.9); pon(q[m],BO,.8,1.2,hunde=.4); q=rejilla(10,70,170); m=(en(fb,q)<.4)&(en(copa,q)>.6)&(rng.random(len(q))<.45); pon(q[m],HA,.6,1.05,hunde=.3)
q=rejilla(20,190,430); m=(en(fb,q)>.55)&(rng.random(len(q))<.92); pon(q[m],BO,1.35,1.8,hunde=1.)
q=rejilla(8.5,hw+2.9,60); pr=.42*np.clip((en(roc,q)-.3)/.4,0,1)+.25*np.clip((en(pen,q)-.8)/.5,0,1); m=rng.random(len(q))<pr; pon(q[m],RO[:2],.6,1.5,hunde=.15,incl=.8)
q=rejilla(17,hw+8,110); m=rng.random(len(q))<.5*np.clip((en(roc,q)-.4)/.4,0,1); pon(q[m],RO[2:3],.6,1.3,hunde=.4,incl=1.4); q=rejilla(30,110,420); m=rng.random(len(q))<.6*np.clip((en(roc,q)-.4)/.4,0,1); pon(q[m],RO[3:],.8,1.9,hunde=.8,incl=2.2)
q=rejilla(5.6,hw+2.5,58); m=rng.random(len(q))<.52*np.clip((en(bre,q)-.3)/.4,0,1)+.07*(en(fb,q)>.4)+.05*en(pas,q)+.10*en(roc,q); pon(q[m],BR,.55,1.35,0,.05,.7)
q=rejilla(15,hw+7,95); a=suelo(q)+BASE; gr=gf(rng.standard_normal((Hh//8+1,W//8+1)),3); gr/=gr.std(); i,j=ij(q); m=(en(pas,q)>.6)&(a>800)&(gr[i//8,j//8]>.55)&(en(pen,q)<.35)&(rng.random(len(q))<.5); pon(q[m],[VA],.95,1.15,30,0.); nv=int(m.sum())
# --- hitos y paneles
for km in range(1,13):
    k=int(np.searchsorted(s,sC+km*1000))
    if s[k]<sB-20:
        for lado in(0,1):
            c=P[k]+n[k]*(1-2*lado)*(hw+1.4)
            if prot[k,lado]==0: I.append((HI,c[0],float(suelo(c)[0]),c[1],-h[k]+np.pi/2,1.,0)); break
from scipy.signal import find_peaks
c_=np.gradient(h,s); pk,_=find_peaks(np.abs(c_),height=1/18,distance=22)
for k in pk:
    l=-np.sign(c_[k])
    for e in(-5,5):
        if not 0<=k+e<len(P): continue
        i=k+e; c=P[i]+n[i]*l*(hw+1.9)
        if road.query(c)[0]>hw+1.5 and en(libre,c[None])[0]: I.append((PA,c[0],float(suelo(c)[0])+.15,c[1],-h[i],1.,0))
A=np.array(I,float); guardar(A)
# --- textura: color de cada zona, con el detalle de claros y vetas de la propia foto
hx=lambda t:np.array([int(t[j:j+2],16) for j in(1,3,5)],np.float32); nn=lambda g:(lambda a:(a-a.min())/np.ptp(a))(gf(rng.standard_normal((Hh,W)).astype(np.float32),g)); mix=lambda a,b,t:a*(1-t[...,None])+b*t[...,None]
N1,N2=nn(20),nn(3); col=np.stack([hx('#67794a'),hx('#c6c3b8'),hx('#9a8f60'),hx('#8cab5a')]); q=np.stack([gf(pc[...,k],.9) for k in range(4)],-1); q=q**1.6; q/=q.sum(-1,keepdims=True); C=q@col
C=mix(C,hx('#7f9a52'),np.clip((N1-.45)/.2,0,1)*q[...,3]*.55); C=mix(C,hx('#aba79b'),np.clip((N2-.5)/.15,0,1)*q[...,1]*.5); C=mix(C,hx('#7f8450'),np.clip((N2-.5)/.15,0,1)*q[...,2]*.5); C=mix(C,hx('#b4afa3'),np.clip((gf(pen,.8)+N2*.2-1.05)/.4,0,1)*.7)
Q=np.load('datos.npz'); F=Q['foto']; fh,fw=F.shape[:2]; bx=[(x0-Q['fx0'])/(Q['fx1']-Q['fx0'])*fw,(y0-Q['fy0'])/(Q['fy1']-Q['fy0'])*fh,(x1-Q['fx0'])/(Q['fx1']-Q['fx0'])*fw,(y1-Q['fy0'])/(Q['fy1']-Q['fy0'])*fh]; Lu=np.asarray(Image.fromarray(F).resize((W,Hh),Image.LANCZOS,box=bx)).astype(np.float32).mean(2); C*=np.clip(1+.55*(gf(Lu,.7)-gf(Lu,9))/(gf(Lu,9)+25),.84,1.14)[...,None]
X2,Y2=np.meshgrid(x0+(np.arange(W)+.5)*EX,y0+(np.arange(Hh)+.5)*EY); dr=road.query(np.c_[X2.ravel(),Y2.ravel()],distance_upper_bound=12)[0].reshape(X2.shape)
C=mix(C,hx('#b9ab8a'),gf(SENDA,.6)*.75); C=mix(C,hx('#8e8c87'),np.clip(gf(np.maximum(VIA,PARK),.5)*1.3,0,1)*.95); ori=gf(S['agua'].astype(np.float32),2.2); C=mix(C,hx('#a79f86'),np.clip(1-np.abs(ori-.35)/.3,0,1)*.6); C=mix(C,hx('#4f6f6c'),np.clip((ori-.6)/.3,0,1)); C=mix(C,hx('#a8a48c'),np.clip(1-(dr-hw-.2)/2.,0,1)*.7)
Image.fromarray(np.clip(C,0,255).astype(np.uint8)[::-1]).convert('RGBA').save('suelo.png',optimize=True)
c=np.bincount(A[:,0].astype(int),minlength=len(P_)); tr=np.array([len(m.v)//3 for m in P_]); print('objetos',len(A),'| hayas',c[HA].sum(),'bosquetes',c[BO].sum(),'rocas',c[RO].tolist(),'brezo',c[BR].sum(),'vacas',nv,'paneles',c[PA],'hitos',c[HI],'| con choque',int(A[:,6].sum()),'| triángulos en total',int((c*tr).sum()),'edificios',int(tr[:nE].sum()),'| suelo',(W,Hh),'piezas',len(P_))
d=road.query(A[nE:,[1,3]])[0]; print('objeto más cercano al eje',d.min().round(2),'m; árboles y rocas',d[np.isin(A[nE:,0],HA+RO)].min().round(2),'m; basílica en',BAS[0].round().tolist(),round(BAS[1]+BASE))
