"""Trazado: puntos de control por secciones (x, y, radio de la curva) y perfil de alturas. Guarda road.npz."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
SEC=[("Olivar",[(-255,-25),(-120,-35,80),(0,0,80),(150,30,60),(260,-65,45),(420,-45,60),(505,65,35),(640,20,60),(745,-75,40),(910,-50,70),(1040,65,45),(1170,15,50),(1300,85,45),(1290,205,35)]),
 ("Horquillas",[(1105,232,18),(1100,280,18),(1275,290,18),(1280,338,18),(1110,346,17),(1105,392,17),(1285,402,18),(1290,452,18)]),
 ("Pueblo blanco",[(1165,470,30),(1092,470,14),(1085,540,14),(1015,545,14),(1010,480,14),(932,484,14),(928,560,14)]),
 ("Cresta",[(840,575,40),(735,515,50),(620,575,60),(480,525,70),(360,600,50),(225,565,60),(120,640,45),(30,610,35)]),
 ("Bajada al arroyo",[(-50,705,28),(30,790,26),(130,725,26),(195,840,24),(310,765,26),(365,870,28)]),
 ("Cortijo",[(480,850,60),(600,915,45),(715,840,45),(830,920,45),(955,865,50),(1065,935,45),(1220,900,80),(1345,905,80),(1470,865)])]
V=[(np.array(v[:2],float),v[2] if len(v)>2 else 0,i) for i,(_,l) in enumerate(SEC) for v in l]
pts=[V[0][0]];tag=[0]
def line(a,b,t):
    n=max(1,int(np.linalg.norm(b-a)/1.0))
    for k in range(1,n+1): pts.append(a+(b-a)*k/n);tag.append(t)
cur=V[0][0]
for k in range(1,len(V)-1):
    p,r,t=V[k]; u=V[k-1][0]-p; w=V[k+1][0]-p; lu,lw=np.linalg.norm(u),np.linalg.norm(w); u/=lu;w/=lw
    th=np.arccos(np.clip(u@w,-1,1)); d=min(r/np.tan(th/2),lu*.49,lw*.49); r=d*np.tan(th/2)
    a=p+u*d;e=p+w*d; line(cur,a,t); bis=(u+w)/np.linalg.norm(u+w); c=p+bis*r/np.sin(th/2)
    a0=np.arctan2(*(a-c)[::-1]);a1=np.arctan2(*(e-c)[::-1]); da=(a1-a0+np.pi)%(2*np.pi)-np.pi
    n=max(2,int(abs(da)*r));
    for q in range(1,n+1): pts.append(c+r*np.array([np.cos(a0+da*q/n),np.sin(a0+da*q/n)]));tag.append(t)
    cur=e
line(cur,V[-1][0],V[-1][2])
P=np.array(pts);tag=np.array(tag); s=np.r_[0,np.linalg.norm(np.diff(P,axis=0),axis=1).cumsum()]
g=np.arange(0,s[-1],2.0); P=np.c_[np.interp(g,s,P[:,0]),np.interp(g,s,P[:,1])]; sec=np.round(np.interp(g,s,tag)).astype(int)
P=np.c_[gaussian_filter1d(P[:,0],3,mode='nearest'),gaussian_filter1d(P[:,1],3,mode='nearest')]
s=np.r_[0,np.linalg.norm(np.diff(P,axis=0),axis=1).cumsum()]
sA=s[np.linalg.norm(P-[0,0],axis=1).argmin()]; sB=s[np.linalg.norm(P-[1220,900],axis=1).argmin()]
b=np.array([s[sec==i][0] for i in range(6)]+[sB])
b[0]=sA; L0=b[0]; L=b[1]-L0
E=[(0,17),(L0*.5,19),(L0,20),(L0+L*.12,20),(L0+L*.22,25),(L0+L*.32,20),(L0+L*.44,28),(L0+L*.55,22),(L0+L*.67,31),(L0+L*.78,25),(L0+L*.9,31),(b[1],36),(b[2],98),(b[3],106),
 (b[3]+110,111),(b[3]+230,119),(b[3]+340,110),(b[3]+470,122),(b[3]+590,113),(b[3]+720,121),(b[4]-30,113),(b[5]-30,30),(b[5]+25,24),(b[5]+90,24),(b[5]+210,33),(b[5]+400,29),(b[5]+560,37),(sB,37),(sB+130,35),(s[-1],36)]
z=gaussian_filter1d(np.interp(s,*zip(*E)),13,mode='nearest')
hd=np.unwrap(np.arctan2(*np.gradient(P,axis=0).T[::-1])); c=np.gradient(hd,s)
T=cKDTree(P); worst=(1e9,)
for i in range(0,len(P),2):
    for j in T.query_ball_point(P[i],60):
        if abs(s[i]-s[j])>110: worst=min(worst,(round(float(np.linalg.norm(P[i]-P[j])),1),round(float(s[i])),round(float(s[j]))))
gr=np.abs(np.gradient(z,s))*100
g10=np.arange(0,s[-1],10); h10=np.interp(g10,s,hd)
stats=dict(km=s[-1]/1000,des=np.ptp(z),med=np.median(gr),p95=np.percentile(gr,95),mx=gr.max(),rmin=1/np.abs(c).max(),giro=np.degrees(np.abs(np.diff(h10)).sum()),curva=100*np.mean(np.abs(h10[3:]-h10[:-3])>np.radians(15)),crono=(sB-sA)/1000,box=(np.ptp(P[:,0]),np.ptp(P[:,1])),sep=worst)
np.savez('road.npz',P=P,s=s,z=z,sec=sec,b=b,h=hd,sA=sA,sB=sB)
if __name__=='__main__':
    print({k: tuple(round(float(x), 1) for x in v) if isinstance(v, tuple) else round(float(v), 2) for k, v in stats.items()})
    for i, (n, _) in enumerate(SEC): print(n, f"{b[i]:.0f}-{b[i+1]:.0f} ({b[i+1]-b[i]:.0f} m)")
