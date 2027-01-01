"""Lagos de Covadonga: lee el relieve del IGN, el mapa de OpenStreetMap y la foto aérea, y los pasa a metros desde un mismo origen. Guarda datos.npz y mapa.json.

Coordenadas: ETRS89 / UTM 30N menos ORIGEN; la x crece hacia el este y la y hacia el norte."""
import json,numpy as np, xml.etree.ElementTree as ET
from PIL import Image
from pyproj import Transformer
Image.MAX_IMAGE_PIXELS=None; ORIGEN=np.array([336000.,4795200.])
f=open('relieve.asc'); cab={k.lower():float(v) for k,v in (next(f).split() for _ in range(5))}; D=np.array(f.read().split(),np.float32).reshape(int(cab['nrows']),int(cab['ncols']))[::-1]
ox,oy=cab['xllcorner']-ORIGEN[0]+2.5,cab['yllcorner']-ORIGEN[1]+2.5   # centro de la primera celda, al suroeste
foto=np.asarray(Image.open('foto.png').convert('RGB'))[::-1]; np.savez('datos.npz',D=D,ox=ox,oy=oy,foto=foto,fx0=331500-ORIGEN[0],fy0=4790600-ORIGEN[1],fx1=340700-ORIGEN[0],fy1=4798800-ORIGEN[1])
tr=Transformer.from_crs(4258,25830,always_xy=True); r=ET.parse('mapa.osm').getroot(); N={n.get('id'):(np.array(tr.transform(float(n.get('lon')),float(n.get('lat'))))-ORIGEN).round(2).tolist() for n in r.iter('node')}
tg=lambda e:{x.get('k'):x.get('v') for x in e.findall('tag')}; W={w.get('id'):([x.get('ref') for x in w.findall('nd')],tg(w)) for w in r.findall('way')}
xy=lambda i:[N[a] for a in W[i][0]]
# la AS-262 desde la entrada de Covadonga hasta la glorieta y la CO-4 entera hasta el aparcamiento de la Ercina
RUTA=['1537557764','368170788','40221943','94842366','686919932','5084506','94842389','356655780','196554041','451134906','196554042','332259130','381665481','332259131']
ids=[]
for w in RUTA:
    n=W[w][0]
    if ids and n[0]!=ids[-1]: assert n[-1]==ids[-1] or w=='94842366' or ids[-1] in n,(w,ids[-1]); n=n[::-1] if n[-1]==ids[-1] else n[n.index(ids[-1]):]
    ids+=n if not ids else n[1:]
ruta=[N[a] for a in ids]; co4=N[W['94842389'][0][0]]
def anillos(e):
    """Une los trozos del borde de una relación en anillos cerrados."""
    t=[list(W[m.get('ref')][0]) for m in e.findall('member') if m.get('type')=='way' and m.get('role')!='inner' and m.get('ref') in W]; o=[]
    while t:
        a=t.pop()
        while a[0]!=a[-1]:
            k=next((i for i,b in enumerate(t) if a[-1] in(b[0],b[-1])),None)
            if k is None: break
            b=t.pop(k); a+=b[1:] if b[0]==a[-1] else b[-2::-1]
        o.append([N[q] for q in a])
    return o
Z=[]   # zonas: tipo y anillos
clase=lambda g:g.get('natural') if g.get('natural') in('water','bare_rock','heath','grassland','scree','scrub','wood','wetland') else {'forest':'wood','meadow':'meadow','grass':'grassland'}.get(g.get('landuse'))
for i,(ns,g) in W.items():
    if clase(g) and ns[0]==ns[-1]: Z.append([clase(g),g.get('name',''),[xy(i)]])
for e in r.findall('relation'):
    g=tg(e)
    if clase(g): Z.append([clase(g),g.get('name',''),anillos(e)])
ed=[dict(tipo=g['building'],nombre=g.get('name',''),p=xy(i)) for i,(ns,g) in W.items() if 'building' in g and ns[0]==ns[-1]]
vias=[dict(tipo=g['highway'],firme=g.get('surface',''),p=xy(i)) for i,(ns,g) in W.items() if 'highway' in g and i not in RUTA]
park=[xy(i) for i,(ns,g) in W.items() if g.get('amenity')=='parking']; agua=[dict(tipo=g['waterway'],p=xy(i)) for i,(ns,g) in W.items() if g.get('waterway') in('stream','river')]; cor=[xy(i) for i,(ns,g) in W.items() if g.get('natural')=='cliff']
sitios=[dict(nombre=tg(n)['name'],tipo=tg(n).get('tourism') or tg(n).get('natural') or tg(n).get('historic') or tg(n).get('amenity') or '',p=N[n.get('id')]) for n in r.findall('node') if 'name' in tg(n)]
json.dump(dict(ruta=ruta,co4=co4,zonas=Z,edificios=ed,vias=vias,aparcamientos=park,agua=agua,cortados=cor,sitios=sitios),open('mapa.json','w'))
if __name__=='__main__':
    L=np.hypot(*np.diff(np.array(ruta),axis=0).T); print('ruta',len(ruta),'puntos',L.sum().round(),'m, salto máximo',L.max().round(1)); print('zonas',len(Z),'edificios',len(ed),'vías',len(vias),'aparcamientos',len(park))
    R=np.array(ruta); [print('  ',q['nombre'],q['tipo'],np.round(q['p']).tolist(),'a',np.hypot(*(R-q['p']).T).min().round(),'m') for q in sitios if np.hypot(*(R-q['p']).T).min()<350]
