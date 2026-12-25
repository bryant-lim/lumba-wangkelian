"""Builds data/road.json and data/terrain.json for Lumba Wang Kelian from open data.

  python3 tools/build_data.py            needs numpy, scipy, pillow and curl

Road and buildings: OpenStreetMap (way 759436989, Jalan Kaki Bukit - Wang Kelian, federal route 226).
Elevation: Mapzen terrarium tiles (SRTM). Axes: x east, z south, metres from the View Point.
"""
import base64, json, math, os, subprocess, sys, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.sparse import diags, identity
from scipy.sparse.linalg import spsolve

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'data')
CACHE = os.environ.get('WK_CACHE', os.path.join(HERE, '.cache')); os.makedirs(CACHE, exist_ok=True)
LAT0, LON0 = 6.6657371, 100.2013518            # Wang Kelian View Point
MX, MZ, WAY = 111320 * math.cos(math.radians(LAT0)), 110574., '759436989'

def fetch(url, name):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p): subprocess.run(['curl', '-sSf', '--retry', '4', '-m', '120', '-o', p, url], check=True)
    return p

def tiles(z, x0m, x1m, z0m, z1m):
    n = 2 ** z; X = lambda lon: (lon + 180) / 360 * n; Y = lambda lat: (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    a, b = int(X(LON0 + x0m / MX)), int(X(LON0 + x1m / MX)); c, d = int(Y(LAT0 - z0m / MZ)), int(Y(LAT0 - z1m / MZ))
    def one(k):
        i = np.asarray(Image.open(fetch(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{k[0]}/{k[1]}.png', f'{z}_{k[0]}_{k[1]}.png')).convert('RGB')).astype(float)
        return i[..., 0] * 256 + i[..., 1] + i[..., 2] / 256 - 32768
    ks = [(x, y) for y in range(c, d + 1) for x in range(a, b + 1)]
    with ThreadPoolExecutor(8) as ex: r = list(ex.map(one, ks))
    w = b - a + 1; M = np.vstack([np.hstack(r[i * w:(i + 1) * w]) for i in range(d - c + 1)])
    def at(x, zz):
        lat = LAT0 - np.asarray(zz) / MZ; lon = LON0 + np.asarray(x) / MX
        px = ((lon + 180) / 360 * n - a) * 256 - .5; py = ((1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n - c) * 256 - .5
        return map_coordinates(M, [py, px], order=1, mode='nearest')
    return at

enc = lambda a, s: base64.b64encode(np.clip(np.round(np.asarray(a) * s), -32768, 32767).astype('<i2').tobytes()).decode()

def grid(name, x0, z0, cell, nx, nz, z, blur):
    at = tiles(z, x0 - 400, x0 + nx * cell + 400, z0 - 400, z0 + nz * cell + 400)
    k = max(1, round(cell / 15)); gx, gz = np.meshgrid(x0 + np.arange(nx * k) * cell / k, z0 + np.arange(nz * k) * cell / k)
    h = gaussian_filter(at(gx, gz), blur * k)[::k, ::k]; h = np.maximum(h, 0)
    print(name, h.shape, round(h.min()), round(h.max()))
    return dict(name=name, x0=x0, z0=z0, cell=cell, nx=nx, nz=nz, scale=20, b64=enc(h, 20))

def main():
    osm = ET.parse(fetch('https://api.openstreetmap.org/api/0.6/map?bbox=100.17,6.60,100.24,6.72', 'osm.xml')).getroot()
    N = {n.get('id'): ((float(n.get('lon')) - LON0) * MX, -(float(n.get('lat')) - LAT0) * MZ) for n in osm.iter('node')}
    W = {w.get('id'): [N[r.get('ref')] for r in w.iter('nd')] for w in osm.iter('way')}
    P = np.array(W[WAY][::-1])                   # mapped border to Kaki Bukit; the game runs the other way
    # centripetal Catmull-Rom through the mapped points, then even 3 m steps
    pts = []; Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    for i in range(1, len(Q) - 2):
        p = Q[i - 1:i + 3]; t = np.r_[0, np.cumsum(np.sqrt(np.hypot(*np.diff(p, axis=0).T)))]; n = max(2, int(np.hypot(*(p[2] - p[1])) / .5)); u = np.linspace(t[1], t[2], n, endpoint=False)[:, None]
        L = lambda a, b, ta, tb: (tb - u) / (tb - ta) * a + (u - ta) / (tb - ta) * b
        A, B, C = L(p[0], p[1], t[0], t[1]), L(p[1], p[2], t[1], t[2]), L(p[2], p[3], t[2], t[3]); D, E = L(A, B, t[0], t[2]), L(B, C, t[1], t[3]); pts.append(L(D, E, t[1], t[2]))
    pts = np.vstack(pts + [P[-1:]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    n = int(round(d[-1] / 3)) + 1; step = d[-1] / (n - 1); s = np.arange(n) * step; x, z = np.interp(s, d, pts[:, 0]), np.interp(s, d, pts[:, 1])
    # GPS jitter would make kinks a car cannot follow: ease curvature until every bend is at least 13 m in radius
    def curv(x, z): a = np.unwrap(np.arctan2(np.gradient(z), np.gradient(x))); return np.gradient(a) / step
    for it in range(400):
        k = np.abs(curv(x, z)); bad = np.convolve(k > 1 / 13, np.ones(9), 'same') > 0
        if not bad.any(): break
        for A in (x, z): m = A.copy(); m[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4; A[bad] = m[bad]; 
    print('road', round(d[-1]), 'm, tightest radius', round(1 / np.abs(curv(x, z)).max(), 1), 'm after', it, 'passes')
    # Height: SRTM sees tree tops and misses the cutting, so fit the smoothest profile that stays near it, then cap the grade
    at = tiles(14, -6500, 6500, -7600, 7600); raw = np.median([at(x + a, z + b) for a in (-12, 0, 12) for b in (-12, 0, 12)], axis=0)
    D2 = diags([1, -2, 1], [0, 1, 2], shape=(n - 2, n)) / step ** 2; w = np.ones(n); y = raw
    for _ in range(12):
        y = spsolve((diags(w) + 4e6 * D2.T @ D2).tocsc(), w * raw); w = 1 / np.maximum(1, np.abs(raw - y) / 3)
    lim = .155
    for _ in range(4000):
        g = np.diff(y) / step; over = np.clip(np.abs(g) - lim, 0, None) * np.sign(g) * step
        if np.abs(over).max() < 1e-3: break
        y[:-1] += over * .5; y[1:] -= over * .5
    g = np.gradient(y) / step; print('height', round(y[0]), round(y.max(), 1), 'at', round(s[y.argmax()]), round(y[-1]), '| steepest', round(np.abs(g).max() * 100, 1), '% | rms to SRTM', round(float(np.sqrt(np.mean((y - raw) ** 2))), 1))
    vp = np.hypot(x, z).argmin(); print('View Point: s', round(s[vp]), 'offset', round(float(np.hypot(x[vp], z[vp]))), 'y', round(y[vp], 1), 'right' if (np.gradient(x)[vp] * -z[vp] - np.gradient(z)[vp] * -x[vp]) > 0 else 'left')
    # building footprints near the road -> centre, width, length, angle
    B = []; hist = {}
    for w_ in osm.iter('way'):
        if not any(t.get('k') == 'building' for t in w_.iter('tag')): continue
        q = np.array(W[w_.get('id')])[:-1]; e = np.diff(np.vstack([q, q[:1]]), axis=0); a = math.atan2(*e[np.hypot(*e.T).argmax()][::-1]); c, sn = math.cos(a), math.sin(a)
        r = q @ np.array([[c, -sn], [sn, c]]); lo, hi = r.min(0), r.max(0); m = (lo + hi) / 2; cx, cz = m[0] * c - m[1] * sn, m[0] * sn + m[1] * c; dd = np.hypot(x - cx, z - cz)
        if dd.min() > 260 or min(hi - lo) < 2.5: continue
        B.append([round(cx, 1), round(cz, 1), round(hi[0] - lo[0], 1), round(hi[1] - lo[1], 1), round(a, 3)]); k = int(s[dd.argmin()] // 250) * 250; hist[k] = hist.get(k, 0) + 1
    print('buildings', len(B), dict(sorted(hist.items())))
    json.dump([dict(step=step, lat0=LAT0, lon0=LON0, n=n, x=enc(x, 8), z=enc(z, 8), y=enc(y, 20), b=B)], open(f'{OUT}/road.json', 'w'), separators=(',', ':'))
    json.dump([grid('near', -6000, -7200, 30, 381, 481, 14, .35), grid('far', -36000, -40000, 250, 289, 321, 11, .5)], open(f'{OUT}/terrain.json', 'w'), separators=(',', ':'))

main()
