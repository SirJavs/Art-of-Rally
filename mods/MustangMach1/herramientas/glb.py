import json,struct,sys
import numpy as np
def load(p):
    b=open(p,'rb').read();assert b[:4]==b'glTF'
    o=12;J=None;B=b''
    while o<len(b):
        n,t=struct.unpack('<II',b[o:o+8]);d=b[o+8:o+8+n]
        if t==0x4E4F534A:J=json.loads(d)
        elif t==0x004E4942:B=d
        o+=8+n
    return J,B
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(J,B,i):
    a=J['accessors'][i];v=J['bufferViews'][a['bufferView']];dt=np.dtype(CT[a['componentType']]);n=NC[a['type']]
    off=v.get('byteOffset',0)+a.get('byteOffset',0);st=v.get('byteStride',0) or dt.itemsize*n
    r=np.ndarray((a['count'],n),dt,B,off,(st,dt.itemsize)).copy()
    if a.get('normalized'): r=r/np.iinfo(dt).max
    return r
def mat(n):
    if 'matrix' in n:return np.array(n['matrix'],float).reshape(4,4).T
    M=np.eye(4)
    if 'rotation' in n:
        x,y,z,w=n['rotation'];M[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    if 'scale' in n:M[:3,:3]=M[:3,:3]*np.array(n['scale'])
    if 'translation' in n:M[:3,3]=n['translation']
    return M
def walk(J):
    out=[]
    def r(i,M,path):
        n=J['nodes'][i];M=M@mat(n);p=path+[n.get('name','')]
        if 'mesh' in n:out.append((p,M,n['mesh']))
        for c in n.get('children',[]):r(c,M,p)
    for i in J['scenes'][J.get('scene',0)]['nodes']:r(i,np.eye(4),[])
    return out
