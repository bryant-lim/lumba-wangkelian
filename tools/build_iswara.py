"""Turns the downloaded Iswara model into data/iswara.json.

  python3 tools/build_iswara.py model.glb        needs numpy, pillow and fast-simplification

Source: "1992 Proton Saga Iswara" by zairiqzairiqpixarcarsbfdi on Sketchfab, licensed CC BY 4.0. Changes made here: engine bay,
suspension, exhaust sheet and plates removed, steering wheel simplified, pictures reduced, lamps split left and right, scaled to the real car
(1.68 m wide, 4.26 m long) with the wheels where the game's chassis has them (z = 1.30 and -1.155, radius .292).
"""
import base64, io, json, os, struct, sys
import numpy as np
from PIL import Image
import fast_simplification
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'iswara.json')
b = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]
CT = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; c = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); dt = np.dtype(CT[a['componentType']]); st = v.get('byteStride') or dt.itemsize * c
    return np.lib.stride_tricks.as_strided(np.frombuffer(B, 'u1')[o:], (a['count'], dt.itemsize * c), (st, 1)).copy().view(dt).reshape(-1, c)
def mat(d):
    if 'matrix' in d: return np.array(d['matrix'], float).reshape(4, 4).T
    x, y, z, w = d.get('rotation', [0, 0, 0, 1]); M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(d.get('scale', [1, 1, 1])); M[:3, 3] = d.get('translation', [0, 0, 0]); return M
parts = []
def walk(i, M):
    d = j['nodes'][i]; M = M @ mat(d)
    if 'mesh' in d:
        for p in j['meshes'][d['mesh']]['primitives']:
            A = p['attributes']; P = acc(A['POSITION']) @ M[:3, :3].T + M[:3, 3]; N = acc(A['NORMAL']) @ np.linalg.inv(M[:3, :3]); uv = acc(A['TEXCOORD_0']) if 'TEXCOORD_0' in A else np.zeros((len(P), 2)); parts.append([d['name'], j['materials'][p['material']]['name'], P, N, acc(p['indices']).reshape(-1, 3).astype(int), uv])
    for c in d.get('children', []): walk(c, M)
for r in j['scenes'][0]['nodes']: walk(r, np.eye(4))
wh = lambda nm: np.vstack([p[2] for p in parts if p[0].startswith(nm) and 'wheel_2' in p[1]]); c = lambda P: (P.min(0) + P.max(0)) / 2
F, R = c(wh('wheel_1_')), c(wh('wheel_wheel')); rad = np.ptp(wh('wheel_1_')[:, 1]) / 2; sx = 2.380 / (F[2] - R[2]); sz = 2.455 / (F[2] - R[2]); LIFT = .018
print('wheel centres', F.round(3), R.round(3), 'radius', rad.round(3), 'scale', round(sx, 4), round(sz, 4))
to = lambda P: np.stack([P[:, 0] * sx, (P[:, 1] - F[1] + rad) * sx + LIFT, 1.30 + (P[:, 2] - F[2]) * sz], 1)
DROP = ('enjin', '_logoenjin', 'suspension', 'plate', 'ekzos_ekzos_1', 'reflectorR_chassis', 'wheel_wheel', 'wheel_2', 'wheel_3', 'interior_001_interior_002')
G, plates = {}, []
def add(key, P, N, T, uv):
    k = np.unique(T); m = np.zeros(len(P), int); m[k] = np.arange(len(k)); g = G.setdefault(key, [[], [], [], [], 0]); g[0].append(P[k]); g[1].append(N[k]); g[2].append(m[T] + g[4]); g[3].append(uv[k]); g[4] += len(k)
for nm, mt, P, N, T, uv in parts:
    if nm.startswith('plate') and mt == 'ekzos_1': plates.append([round(float(v), 4) for v in c(to(P))[1:]])
    if nm.startswith('wheel_1_'):     # front left wheel, about its own centre, tyre radius made .292
        Q = (P - F) * (.292 / rad); N = N / np.linalg.norm(N, axis=1)[:, None]; add('wheel:' + mt, Q, N, T, uv); continue
    if nm.startswith(DROP): continue
    if len(T) > 7000:                 # steering wheel and the raised PROTON letters: far more triangles than can be seen
        q, k = fast_simplification.simplify(P.astype('f4'), T.astype('i4'), target_count=1400, agg=5); f = np.cross(q[k[:, 1]] - q[k[:, 0]], q[k[:, 2]] - q[k[:, 0]]); f /= np.maximum(np.linalg.norm(f, axis=1), 1e-12)[:, None]; P, N, T, uv = q[k].reshape(-1, 3).astype(float), np.repeat(f, 3, 0), np.arange(len(k) * 3).reshape(-1, 3), np.zeros((len(k) * 3, 2))
    P = to(P); N = N / [sx, sx, sz]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    if mt in ('lampF_1', 'lampR_2', 'reflectorSide_1', 'lampF_0'):
        L = P[T][:, :, 0].mean(1) > 0; add(mt + '|l', P, N, T[L], uv); add(mt + '|r', P, N, T[~L], uv)
    else: add(mt, P, N, T, uv)
mats = {m['name']: m for m in j['materials']}; b64 = lambda a: base64.b64encode(a.tobytes()).decode(); out, used, sc = [], {}, 2.4 / 32767
for key, (P, N, T, uv, nv) in G.items():
    P, N, T, uv = map(np.vstack, (P, N, T, uv)); name = key.split('|')[0].split(':')[-1]; pb = mats[name].get('pbrMetallicRoughness', {}); t = pb.get('baseColorTexture'); d = dict(k=key, n=len(P), t=len(T), pos=b64(np.round(P / sc).astype('<i2')), nrm=b64(np.round(N * 127).astype('i1')), idx=b64(T.astype('<u2' if len(P) < 65536 else '<u4')), col=[round(v, 3) for v in pb.get('baseColorFactor', [1, 1, 1])[:3]])
    if t: im = j['textures'][t['index']]['source']; used[im] = 1; d.update(tex=im, uv=b64(uv.astype('<f4')))
    out.append(d)
tex = {}
for i in used:
    v = j['bufferViews'][j['images'][i]['bufferView']]; o = v.get('byteOffset', 0); im = Image.open(io.BytesIO(B[o:o + v['byteLength']])).convert('RGB'); m = 256 if max(im.size) > 128 else 128
    im.thumbnail((m, m), Image.LANCZOS); s = io.BytesIO(); im.save(s, 'JPEG', quality=86); tex[i] = 'data:image/jpeg;base64,' + base64.b64encode(s.getvalue()).decode()
A = np.vstack([p for k, g in G.items() if ':' not in k for p in g[0]]); plates.sort(key=lambda p: -p[1]); print('size', np.ptp(A, 0).round(3), 'z', A[:, 2].min().round(3), A[:, 2].max().round(3), 'top', A[:, 1].max().round(3), 'plates', plates); print({d['k']: d['t'] for d in out}, 'tris', sum(d['t'] for d in out))
json.dump(dict(credit=dict(title='1992 Proton Saga Iswara', by='zairiqzairiqpixarcarsbfdi', url='https://sketchfab.com/3d-models/1992-proton-saga-iswara-2dde0733acf9465dbc772c12c0d77e09', licence='CC BY 4.0'), scale=sc, plates=plates, parts=out, tex=tex), open(OUT, 'w'), separators=(',', ':')); print(os.path.getsize(OUT) // 1024, 'KB')
