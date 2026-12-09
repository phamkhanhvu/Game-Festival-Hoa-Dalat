"""Đọc GLB bằng numpy: accessor, mesh, skin, node, animation."""
import json, struct, numpy as np
CT = {5120:np.int8, 5121:np.uint8, 5122:np.int16, 5123:np.uint16, 5125:np.uint32, 5126:np.float32}
NC = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4, 'MAT4':16}
class Glb:
    def __init__(s, path):
        b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
        s.j = json.loads(b[20:20+n]); s.bin = b[20+n+8:]; s.path = path
    def acc(s, i):
        a = s.j['accessors'][i]; bv = s.j['bufferViews'][a['bufferView']]
        dt = np.dtype(CT[a['componentType']]); nc = NC[a['type']]; off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        st = bv.get('byteStride') or dt.itemsize * nc
        if st == dt.itemsize * nc: arr = np.frombuffer(s.bin, dt, a['count'] * nc, off).reshape(a['count'], nc)
        else: arr = np.stack([np.frombuffer(s.bin, dt, nc, off + k * st) for k in range(a['count'])])
        arr = arr.astype(np.float64) if dt == np.float32 else arr.copy()
        if a.get('normalized'):
            arr = arr.astype(np.float64) / {np.int8:127, np.uint8:255, np.int16:32767, np.uint16:65535}[CT[a['componentType']]]
        return arr
    def node_local(s, i):
        n = s.j['nodes'][i]
        if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
        return trs(n.get('translation', [0, 0, 0]), n.get('rotation', [0, 0, 0, 1]), n.get('scale', [1, 1, 1]))
    def parents(s):
        p = {}
        for i, n in enumerate(s.j['nodes']):
            for c in n.get('children', []): p[c] = i
        return p
    def node_world(s, i, par=None):
        par = par or s.parents(); m = s.node_local(i)
        while i in par: i = par[i]; m = s.node_local(i) @ m
        return m
def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def trs(t, r, sc):
    m = np.eye(4); m[:3, :3] = qmat(r) * np.array(sc)[None, :]; m[:3, 3] = t; return m
def mat2q(R):
    t = np.trace(R)
    if t > 0: s = np.sqrt(t + 1) * 2; q = [(R[2,1]-R[1,2])/s, (R[0,2]-R[2,0])/s, (R[1,0]-R[0,1])/s, 0.25*s]
    elif R[0,0] > R[1,1] and R[0,0] > R[2,2]: s = np.sqrt(1+R[0,0]-R[1,1]-R[2,2])*2; q = [0.25*s, (R[0,1]+R[1,0])/s, (R[0,2]+R[2,0])/s, (R[2,1]-R[1,2])/s]
    elif R[1,1] > R[2,2]: s = np.sqrt(1+R[1,1]-R[0,0]-R[2,2])*2; q = [(R[0,1]+R[1,0])/s, 0.25*s, (R[1,2]+R[2,1])/s, (R[0,2]-R[2,0])/s]
    else: s = np.sqrt(1+R[2,2]-R[0,0]-R[1,1])*2; q = [(R[0,2]+R[2,0])/s, (R[1,2]+R[2,1])/s, 0.25*s, (R[1,0]-R[0,1])/s]
    q = np.array(q); return q / np.linalg.norm(q)
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz])
