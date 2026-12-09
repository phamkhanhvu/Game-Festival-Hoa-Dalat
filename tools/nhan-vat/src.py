"""Lấy lưới gốc của bộ Quaternius Ultimate Animated Character Pack (CC0) về dạng mảng numpy trong không gian gắn xương."""
import os, numpy as np
from glbr import *
# Thư mục chứa các tệp GLB gốc (xem README.md): đặt qua biến môi trường NV_UAC, NV_CNT
UAC = os.environ.get('NV_UAC', '/home/claude/assets_src/ghostname-3d-assets/models/')
CNT = os.environ.get('NV_CNT', '/home/claude/assets_src/cnt-campus-assets/model/characters/')
BONES = ['Bone','Foot.L','Body','Hips','Abdomen','Torso','Neck','Head','Shoulder.L','UpperArm.L','LowerArm.L','Fist.L','Shoulder.R','UpperArm.R','LowerArm.R','Fist.R','UpperLeg.L','LowerLeg.L','UpperLeg.R','LowerLeg.R','Foot.R']
BI = {n:i for i, n in enumerate(BONES)}
_ref = {}
def ref():
    if not _ref:
        g = Glb(UAC + 'Casual_Male.glb'); sk = g.j['skins'][0]
        names = [g.j['nodes'][k]['name'] for k in sk['joints']]; par = g.parents()
        ibm = g.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        _ref.update(g=g, names=names, ibm=ibm, remap=np.array([BI.get(n, 255) for n in names]),
                    parent=[BI[g.j['nodes'][par[k]]['name']] if g.j['nodes'][par[k]]['name'] in BI else -1 for k in sk['joints'] if g.j['nodes'][k]['name'] in BI])
    return _ref
def prims(path):
    """Trả về {tên vật liệu: dict(pos, nrm, j, w, idx)}; toạ độ đã đưa về không gian gắn xương gốc."""
    R = ref(); g = Glb(path); out = {}
    sk = g.j['skins'][0]; names = [g.j['nodes'][k]['name'] for k in sk['joints']]; assert names == R['names']
    ibm = g.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    Q = np.linalg.inv(R['ibm'][7]) @ ibm[7]          # ma trận giải lượng tử (đơn vị với tệp gốc)
    for m in g.j['meshes']:
        for pr in m['primitives']:
            a = pr['attributes']; pos = g.acc(a['POSITION']); nrm = g.acc(a['NORMAL']); jj = g.acc(a['JOINTS_0']).astype(int); w = g.acc(a['WEIGHTS_0']).astype(float)
            pos = pos @ Q[:3, :3].T + Q[:3, 3]; nrm = nrm @ np.linalg.inv(Q[:3, :3]); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
            w = w / w.sum(1)[:, None]; jj = R['remap'][jj]; assert (jj[w > 1e-6] != 255).all(), 'đỉnh gắn vào PoleTarget'
            jj[w <= 1e-6] = 0; w[w <= 1e-6] = 0
            idx = g.acc(pr['indices']).reshape(-1, 3).astype(int)
            out[g.j['materials'][pr['material']]['name']] = dict(pos=pos, nrm=nrm, j=jj, w=w, idx=idx)
    return out
def bind():
    """Tư thế gắn: ma trận thế giới của 21 xương (đơn vị gốc) và xương cha."""
    R = ref(); keep = [i for i, n in enumerate(R['names']) if n in BI]
    B = np.linalg.inv(R['ibm'][keep]); return B, R['parent']
