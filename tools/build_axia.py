"""Sculpts the Perodua Axia body (first generation, 2017 front) and writes data/axia.json.

  python3 tools/build_axia.py            needs numpy, scipy, scikit-image and fast-simplification

Original work: an implicit surface shaped from the published size (3.64 x 1.62 x 1.51 m, 2.455 m wheelbase)
and proportions read off photographs. No third-party mesh is used. Forward is +z, up is +y, metres, wheels at
z = 1.30 and -1.155. The outlines of glass, lamps and trim are written out too, for js/axia.js to paint.
"""
import base64, json, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter, map_coordinates, spline_filter
from skimage.measure import marching_cubes
import fast_simplification
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'axia.json')
FA, RA, WR = 1.30, -1.155, .292
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
gs = lambda x, s: np.exp(-(x / s) ** 2)

# ---- side silhouette (z, y); corners marked with a radius are eased by the blur below
def chain(p, k=14):  # centripetal spline through points
    p = np.array(p, float); t = np.r_[0, np.cumsum(np.sqrt(np.hypot(*np.diff(p, axis=0).T)))]; return CubicSpline(t, p)(np.linspace(0, t[-1], len(p) * k))
nose = chain([(1.86, .175), (1.955, .235), (2.0, .34), (2.015, .47), (2.015, .57), (2.0, .66), (1.965, .735), (1.90, .79)])
bonnet = chain([(1.90, .79), (1.72, .853), (1.50, .905), (1.28, .943), (1.06, .972)])
screen = chain([(1.06, .972), (.86, 1.105), (.62, 1.255), (.40, 1.375), (.27, 1.432)])
roof = chain([(.27, 1.432), (.08, 1.474), (-.20, 1.503), (-.50, 1.510), (-.80, 1.499), (-1.08, 1.468), (-1.28, 1.430), (-1.415, 1.392)])
tail = chain([(-1.430, 1.368), (-1.392, 1.335), (-1.448, 1.20), (-1.512, 1.06), (-1.556, .97), (-1.588, .88), (-1.600, .78), (-1.592, .69), (-1.588, .645)])
bump = chain([(-1.622, .615), (-1.632, .55), (-1.632, .44), (-1.610, .33), (-1.555, .235), (-1.47, .19)])
SIL = np.vstack([nose, bonnet[1:], screen[1:], roof[1:], tail, bump])
R2 = .005; z2, y2 = np.arange(-1.9, 2.3, R2), np.arange(-.1, 1.8, R2)
def sdf_poly(P):   # exact distance to the outline, then a light blur to ease its corners
    from matplotlib.path import Path
    Z, Y = np.meshgrid(z2, y2, indexing='ij'); q = np.c_[Z.ravel(), Y.ravel()]; best = np.full(len(q), 9.)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = b - a; t = np.clip(((q - a) @ e) / max(e @ e, 1e-12), 0, 1); d = q - a - t[:, None] * e; best = np.minimum(best, (d * d).sum(1))
    d = np.sqrt(best) * np.where(Path(P).contains_points(q), -1, 1); return spline_filter(gaussian_filter(d.reshape(Z.shape), 1.3), 3)
SD = sdf_poly(SIL)
def S(z, y): return map_coordinates(SD, [(z - z2[0]) / R2, (y - y2[0]) / R2], order=3, prefilter=False, mode='nearest')

# ---- half width of the body side at each height, amidships, and how the plan closes at the ends
W = PchipInterpolator([.10, .20, .30, .42, .55, .66, .78, .88, .945, .985, 1.10, 1.22, 1.33, 1.42, 1.52], [.690, .742, .772, .792, .804, .808, .803, .790, .772, .748, .706, .661, .613, .566, .50])
PF = PchipInterpolator([.55, 1.0, 1.30, 1.50, 1.66, 1.80, 1.92, 2.02], [1.0, .995, .985, .962, .925, .872, .805, .72])
PR = PchipInterpolator([-1.70, -1.60, -1.50, -1.36, -1.15, -.85, -.4], [.850, .895, .932, .965, .985, .996, 1.0])
def crease(d, up, dn): return np.where(d > 0, gs(d, up), gs(d, dn))
def side(z, y):
    w = W(np.clip(y, .1, 1.52)) * np.where(z > 0, PF(np.clip(z, .55, 2.02)), PR(np.clip(z, -1.70, -.4)))
    body = sm(1.0, .9, y) * sm(.18, .3, y)
    # shoulder crease: from the front arch, through the door handles, up into the tail lamp
    yc = .800 + .040 * sm(1.0, -1.3, z); w += .0125 * crease(y - yc, .022, .075) * sm(1.55, 1.15, z) * sm(-1.62, -1.45, z)
    w -= .010 * gs(y - (yc - .16), .085) * sm(1.0, .7, z) * sm(-.95, -.6, z)
    # sill sweep, rising towards the rear wheel
    ys = .335 + .125 * sm(.55, -.80, z) ** 1.6; w += .011 * crease(y - ys, .055, .018) * sm(.93, .80, z) * sm(-.80, -.70, z)
    # flared arches
    for c in (FA, RA): r = np.hypot(z - c, y - WR); w += .017 * sm(.50, .385, r) * body
    return w
smax = lambda a, b, k: np.maximum(a, b) + np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
smin = lambda a, b, k: -smax(-a, -b, k)

def poly2(P, x, y, blur):   # soft inside mask of a polygon given in (|x|, y)
    from matplotlib.path import Path
    gx, gy = np.arange(-.1, 1.0, .004), np.arange(.1, 1.6, .004); X, Y = np.meshgrid(gx, gy, indexing='ij'); m = gaussian_filter(Path(P).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape).astype(float), blur / .004)
    return map_coordinates(m, [(x - gx[0]) / .004, (y - gy[0]) / .004], order=1, mode='nearest')

GRILLE = [(-.1, .628), (-.1, .722), (.40, .722), (.555, .745), (.600, .700), (.565, .640), (.50, .622)]
INTAKE = [(-.1, .275), (-.1, .435), (.505, .435), (.52, .42), (.455, .275)]
FOG = [(.800, .600), (.775, .610), (.640, .420), (.660, .372), (.745, .392), (.800, .475)]
REFL = [(.47, .405), (.46, .500), (.70, .520), (.79, .520), (.79, .43), (.55, .395)]

def f(x, y, z):
    a = np.abs(x)
    # bowed screens, nose and tail: shift the silhouette with x
    kf = sm(.15, .55, z); kr = sm(-1.15, -1.42, z); hi = sm(.93, 1.05, y)
    bow = kf * (a ** 2 * (.24 * hi + .30 * (1 - hi)) + (1 - hi) * 2.0 * np.maximum(a - .50, 0) ** 2.2) ; bowr = kr * (a ** 2 * .13 + 1.9 * np.maximum(a - .52, 0) ** 2.3)
    zz = z + bow - bowr
    # roof and bonnet crown, with two raised ribs running up the bonnet
    crown = .055 * a ** 2 * sm(1.25, 1.40, y) + sm(1.0, 1.2, z) * sm(.70, .80, y) * (.10 * a ** 2 - .010 * gs(a - (.62 - .15 * sm(1.1, 1.9, z)), .055))
    w = side(z, y); d = smax(S(zz, y + crown), (a - w) * .985, .055 + .035 * sm(1.25, 1.42, y))
    # recesses
    fr = sm(1.60, 1.70, z); rr = sm(-1.42, -1.50, z)
    d = d + fr * (.030 * poly2(GRILLE, a, y, .006) + .034 * poly2(INTAKE, a, y, .006) + .024 * poly2(FOG, a, y, .008) * sm(1.50, 1.62, z)) + rr * .014 * poly2(REFL, a, y, .006)
    d = d - fr * .008 * gs(y - .470, .016) * sm(.62, .5, a)                         # lip above the lower intake
    d = d + sm(-1.45, -1.52, z) * .010 * gs(y - .634, .010) * sm(.70, .60, a)         # gap under the tailgate
    # wheel openings, only through the outer skin
    for c in (FA, RA): d = smax(d, np.where(a > .50, .346 - np.hypot(z - c, y - WR), -1.), .006)
    # door mirrors
    q = np.sqrt(((a - .893) / .088) ** 2 + ((y - 1.028) / .060) ** 2 + (((z - .715) + .10 * (a - .893)) / .058) ** 2); m = (q - 1) * .058
    arm = np.sqrt(((a - .79) / .10) ** 2 + ((y - .975) / .020) ** 2 + ((z - .735) / .036) ** 2); m = smin(m, (arm - 1) * .020, .03)
    m = np.maximum(m, .672 - z)                                                       # flat back for the glass
    d = smin(d, m, .008)
    # door handles
    for hz in (-.085, -.845):
        hw = side(np.full_like(z, hz), np.full_like(y, .868)); h = np.sqrt(((a - hw - .013) / .014) ** 2 + ((y - .868) / .0145) ** 2 + ((z - hz) / .088) ** 4) ; d = smin(d, (h - 1) * .013, .004)
    return d

def slab(x): return f(np.full(_g[0].shape, x), *_g).astype(np.float32)
def mesh(h):
    # half the car, then mirrored, so both sides match exactly
    global _g; X, Y, Z = np.arange(0, 1.02, h), np.arange(.12, 1.56, h), np.arange(-1.72, 2.10, h); _g = np.meshgrid(Y, Z, indexing='ij')
    with ProcessPoolExecutor() as ex: V = np.stack(list(ex.map(slab, X, chunksize=4)))
    V = np.maximum(V, (.178 - Y)[None, :, None]); v, t, _, _ = marching_cubes(V, 0); return v * h + [X[0], Y[0], Z[0]], t
def F(p): return np.maximum(f(p[:, 0], p[:, 1], p[:, 2]), .178 - p[:, 1])
def grad(p, e=.004): return np.stack([F(p + e * np.eye(3)[i]) - F(p - e * np.eye(3)[i]) for i in range(3)], 1) / (2 * e)
def snap(p, n=4):
    for _ in range(n): g = grad(p, .002); p = p - np.clip(F(p), -.01, .01)[:, None] * g / np.maximum((g * g).sum(1), .25)[:, None]
    return p
def build(h, tris, name):
    v, t = mesh(h); v = snap(v); v[v[:, 0] < h * .3, 0] = 0; q, k = fast_simplification.simplify(v.astype(np.float32), t.astype(np.int32), target_count=tris, agg=3); q = snap(q.astype(float), 2)
    q[q[:, 0] < h * .3, 0] = 0                                                        # the open edge lies on the centre line; the other half is its mirror
    n = grad(q); n[q[:, 0] == 0, 0] = 0; n /= np.linalg.norm(n, axis=1)[:, None]
    fn = np.cross(q[k[:, 1]] - q[k[:, 0]], q[k[:, 2]] - q[k[:, 0]]); 
    if ((fn * n[k[:, 0]]).sum(1) > 0).mean() < .5: k = k[:, ::-1]
    M = np.array([-1, 1, 1]); P, NN, K = np.vstack([q, q * M]), np.vstack([n, n * M]), np.vstack([k, k[:, ::-1] + len(q)]); sc = 2.2 / 32767
    print(name, 'verts', len(P), 'tris', len(K), 'size', np.ptp(P, 0).round(3)); b = lambda a: base64.b64encode(a.tobytes()).decode()
    return dict(lod=name, car='axia', verts=len(P), tris=len(K), scale=sc, pos=b(np.round(P / sc).astype('<i2')), nrm=b(np.round(NN * 127).astype('i1')), idx=b(K.astype('<u2' if len(P) < 65536 else '<u4'))), P

# ---- corner outlines: given as (x, y) seen from the front or (z, y) seen from the side, moved to a view turned 45 degrees
def on_skin(kind, u, y):
    s = np.linspace(-.2, 1.2, 5601)
    if kind == 's': X = s * 1.0; d = f(X, np.full_like(X, y), np.full_like(X, u)); i = np.where((d[:-1] < 0) & (d[1:] >= 0))[0]; return (X[i[X[i] < .86][-1]], u)
    front = kind == 'f'; Z = np.linspace(.9, 2.1, 6001) if front else np.linspace(-.9, -1.75, 6001); d = f(np.full_like(Z, u), np.full_like(Z, y), Z); i = np.where((d[:-1] < 0) & (d[1:] >= 0))[0]; return (u, Z[i[-1]])
def corner(P, front):
    o = []
    for k, u, y in P: x, z = on_skin(k, u, y); o.append([round(float((x - z) if front else (x + z)) * .70710678, 4), y])   # to the right, seen from the corner
    return o
if __name__ == '__main__':
    A = lambda k, u, y: [round(float(v), 4) for v in on_skin(k, u, y)]
    anchors = dict(plateF=A('f', 0, .520), plateR=A('b', 0, .505), badge=A('b', .43, .80), badge0=A('b', .33, .80), badge1=A('b', .53, .80), wipe=[A('b', x, y) + [y] for x, y in [(0, 1.055), (.12, 1.075), (.25, 1.092), (.36, 1.100)]], stop=A('b', 0, 1.335))
    lamps = dict(
        head=corner([('f', .455, .742), ('f', .575, .652), ('f', .655, .640), ('s', 1.60, .668), ('s', 1.50, .760), ('s', 1.395, .872), ('s', 1.44, .892), ('s', 1.56, .872), ('f', .600, .805)], 1),
        glow=corner([('f', .600, .700), ('f', .690, .720)], 1), amber=corner([('s', 1.445, .862), ('s', 1.52, .845), ('s', 1.60, .790), ('s', 1.55, .775), ('s', 1.47, .820)], 1), drl=corner([('f', .475, .735), ('f', .583, .664), ('f', .650, .652), ('s', 1.60, .682), ('s', 1.52, .755)], 1),
        fog=corner([('s', 1.70, .600), ('s', 1.76, .605), ('f', .640, .420), ('f', .662, .376), ('s', 1.79, .395), ('s', 1.71, .480)], 1), fogl=corner([('f', .705, .440)], 1),
        tail=corner([('b', .600, .985), ('b', .555, .860), ('b', .545, .735), ('b', .640, .712), ('s', -1.42, .722), ('s', -1.375, .80), ('s', -1.31, .925), ('s', -1.255, 1.005), ('s', -1.36, 1.012)], 0),
        stop=corner([('b', .610, .955), ('b', .590, .885), ('s', -1.44, .885), ('s', -1.36, .965)], 0), ind=corner([('b', .585, .865), ('b', .580, .815), ('s', -1.45, .815), ('s', -1.42, .865)], 0), rev=corner([('b', .578, .795), ('b', .578, .748), ('b', .640, .735), ('s', -1.46, .745), ('s', -1.46, .795)], 0),
        refl=corner([('b', .475, .410), ('b', .465, .495), ('b', .69, .515), ('s', -1.46, .515), ('s', -1.46, .435), ('b', .56, .400)], 0))
    hi, P = build(.0085, 34000, 'hi'); lo, _ = build(.014, 5200, 'lo'); hi['lamps'] = lamps; hi['anchors'] = anchors; print(anchors)
    json.dump([hi, lo], open(OUT, 'w'), separators=(',', ':')); print(os.path.getsize(OUT) // 1024, 'KB')
