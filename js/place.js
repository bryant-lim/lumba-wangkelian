// Everything that makes this Wang Kelian: distances along the real road, the stages, the View Point gate, guardrails and the border.
// Distances are metres from the junction in Kaki Bukit. The ridge is in the middle, so a race can climb it from either side.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { clamp, lerp, smooth, rng, tex } from './util.js';

export const VP = 5304, CREST = 5718, END = 12240; // View Point entrance, highest point of the road, last finish line
export const ZONES = [ // stage gates and places
  { s: 30, n: 'Kaki Bukit' }, { s: 2950, n: 'Kaki Banjaran Nakawan' }, { s: 4100, n: 'KM 4' }, { s: VP, n: 'View Point Wang Kelian' },
  { s: 7000, n: 'KM 7' }, { s: 8200, n: 'Lembah Wang Kelian' }, { s: 10200, n: 'KM 10' }, { s: END, n: 'Sempadan Thailand' }
];
export const PLAZA = [[5322, 34, 9, 0], [7000, 20, 0, 5], [4060, 18, 5, 0], [12345, 60, 6, 6]]; // s, half length, extra width left, right
export const mountain = s => smooth(2950, 3080, s) * smooth(8060, 7930, s); // 1 on the winding section, 0 on the valley floors
export const limit = s => s < 700 || (s > 8250 && s < 9250) || s > 11700 ? 60 : mountain(s) > .5 ? 40 : 80;
export const LAMPS = [[70, 640], [5275, 5380], [8260, 9180], [10180, 10560], [11760, 12300]];
export const noPole = s => s > 5215 && s < 5365;
// m: which list a stage belongs to. b below a means it is driven towards Kaki Bukit.
export const STAGES = {
  full: { m: 'trial', n: 'Full pass', a: 60, b: END, d: 'Kaki Bukit, over the ridge, to the Thai border' }, climb: { m: 'trial', n: 'View Point climb', a: 2950, b: VP, d: 'From the foot of the range to the View Point' }, back: { m: 'trial', n: 'Wang Kelian climb', a: 8200, b: VP, d: 'The other side: up from the valley' },
  dfull: { m: 'down', n: 'View Point plunge', a: VP, b: 2950, d: 'The gate to the foot of the range, all hairpins' }, dwk: { m: 'down', n: 'Valley descent', a: VP, b: 8200, d: 'Over the crest and down to Wang Kelian' }, dend: { m: 'down', n: 'Border run', a: VP, b: END, d: 'The gate to the Thai border' }
};
export const STARTS = [['Kaki Bukit', 40, 1], ['Foot of the range', 2950, 1], ['View Point, towards the border', VP - 4, 1], ['View Point, towards Kaki Bukit', VP + 7, -1], ['Wang Kelian', 8700, 1], ['Thai border, towards Kaki Bukit', 12330, -1]];
export const WARN = [[720, 'r80'], [2900, 'wsteep'], [2960, 'r40'], [3760, 'wbend'], [4400, 'wbend'], [5150, 'wsteep'], [5900, 'wsteep'], [6700, 'wbend'], [7150, 'wbend'], [8080, 'wbend'], [8255, 'r60'], [9260, 'r80'], [11690, 'r60']];
// Farmland or forest: the valley floor is at about 55 m on the Kaki Bukit side and 120 m on the Wang Kelian side.
export const floorAt = z => lerp(lerp(134, 118, smooth(-3000, -1900, z)), 62 + 20 * smooth(3000, 2300, z), smooth(-600, 900, z));
export const FLOOR_GLSL = 'mix(mix(134.,118.,smoothstep(-3000.,-1900.,vW.z)),62.+20.*(1.-smoothstep(2300.,3000.,vW.z)),smoothstep(-600.,900.,vW.z))';

// ---- the lane up to the View Point (OpenStreetMap way 384218051), from the lay-by to the top -----------------
const LANE = [[-62, -196], [-50, -186], [-42, -174], [-38.5, -162], [-36.5, -145], [-36, -127], [-34, -114], [-30, -100], [-20, -80], [-10, -59], [-3.5, -37], [-4, -8]], LW = 2.35;
let lane;
export function prepare(road, ter) {
  const o = road.at(VP - 12, {}), c = new THREE.CatmullRomCurve3([[o.x + o.tz * 8, o.z - o.tx * 8], ...LANE].map(p => new THREE.Vector3(p[0], 0, p[1])), false, 'centripetal'), n = 90, P = c.getSpacedPoints(n), y0 = road.height(VP - 12, -5);
  const raw = P.map(p => ter.dem(p.x, p.z)), H = raw.map((_, i) => { let s = 0, k = 0; for (let j = -9; j <= 9; j++) { s += raw[clamp(i + j, 0, n)]; k++; } return s / k; });
  P.forEach((p, i) => { p.y = lerp(y0, Math.max(H[i], y0 - 3) + 2.2 * smooth(.35, 1, i / n), smooth(0, .3, i / n)); }); lane = P;
}
// ground beside the lane is levelled to it, and grassed: gap tells the terrain how close the lane is
let gap = 99; export const laneGap = () => gap;
export function pad(x, z, h, e) {
  gap = 99; if (!lane || x < -110 || x > 50 || z < -245 || z > 40) return h; let b = 1e9, y = 0;
  for (let i = 0; i < lane.length - 1; i++) { const p = lane[i], q = lane[i + 1], dx = q.x - p.x, dz = q.z - p.z, t = clamp(((x - p.x) * dx + (z - p.z) * dz) / (dx * dx + dz * dz)), d = Math.hypot(x - p.x - dx * t, z - p.z - dz * t); if (d < b) { b = d; y = lerp(p.y, q.y, t); } }
  gap = Math.max(0, b - LW) * .45; return b > 26 ? h : lerp(h, y - .07, smooth(26, 6, b) * smooth(.6, 5, e));
}
const std = o => new THREE.MeshStandardMaterial({ roughness: .85, metalness: 0, ...o });

// The gate, from the user's photograph: two rough timber posts, two brown planks with raised white letters, slatted fences.
function woodTex(base, dark, seed) { const r = rng(seed); return tex(256, 512, (c, w, h) => { c.fillStyle = base; c.fillRect(0, 0, w, h); for (let i = 0; i < 900; i++) { const x = r() * w, y = r() * h, l = 30 + r() * 190; c.strokeStyle = r() < .6 ? dark : 'rgba(190,160,120,.16)'; c.globalAlpha = .1 + r() * .4; c.lineWidth = .6 + r() * 3; c.beginPath(); c.moveTo(x, y); c.bezierCurveTo(x + r() * 8 - 4, y + l * .3, x + r() * 8 - 4, y + l * .6, x + r() * 6 - 3, y + l); c.stroke(); } c.globalAlpha = 1; }, { repeat: true }); }
function plankTex(parts, tiles) {
  return tex(2048, 192, (c, w, h) => {
    const r = rng(parts[0][0].length); c.fillStyle = '#5f3f3a'; c.fillRect(0, 0, w, h); for (let i = 0; i < 260; i++) { c.strokeStyle = r() < .5 ? 'rgba(30,14,12,.22)' : 'rgba(150,110,100,.16)'; c.lineWidth = .8 + r() * 2.4; const y = r() * h, x = r() * w; c.beginPath(); c.moveTo(x, y); c.lineTo(x + 100 + r() * 700, y + r() * 6 - 3); c.stroke(); }
    c.textBaseline = 'alphabetic'; c.textAlign = 'left'; let W = 0; const F = z => `700 ${z}px Figtree, "Trebuchet MS", sans-serif`; for (const [t, z] of parts) { c.font = F(z); W += c.measureText(t).width; } let x = (w - W) / 2; const y = h / 2 + 46;
    for (const [t, z] of parts) { c.font = F(z); c.fillStyle = 'rgba(15,6,5,.75)'; c.fillText(t, x + 5, y + 5); c.fillStyle = '#f3f2ee'; c.fillText(t, x, y); x += c.measureText(t).width; }
    for (const [k, X] of tiles) { c.fillStyle = '#eceeea'; c.fillRect(X - 66, h / 2 - 66, 132, 132); c.save(); c.translate(X, h / 2); emblem(c, k); c.restore(); }
  });
}
function emblem(c, k) { // simplified marks: a green wreath and shield, and the forestry palm
  if (k === 'crest') { c.strokeStyle = '#2f9a45'; c.lineWidth = 9; c.setLineDash([9, 6]); c.beginPath(); c.arc(0, 0, 47, -1.1, Math.PI + 1.1); c.stroke(); c.setLineDash([]); c.fillStyle = '#43ad4a'; c.beginPath(); c.moveTo(-27, -28); c.lineTo(0, -20); c.lineTo(27, -28); c.quadraticCurveTo(34, 8, 0, 30); c.quadraticCurveTo(-34, 8, -27, -28); c.fill(); }
  else { c.lineCap = 'round'; for (let i = 0; i < 3; i++) { c.strokeStyle = ['#7fbf6a', '#3f9a55', '#1f6e44'][i]; c.lineWidth = 8; c.beginPath(); c.moveTo(-8 + i * 13, -36 + i * 2); c.quadraticCurveTo(16 + i * 12, -34, 12 + i * 12, 6 - i * 2); c.stroke(); } c.strokeStyle = '#b5302c'; c.lineWidth = 8; c.beginPath(); c.moveTo(-14, -22); c.lineTo(-20, 38); c.stroke(); c.strokeStyle = '#3f9a55'; c.lineWidth = 8; c.beginPath(); c.moveTo(-10, -34); c.quadraticCurveTo(-34, -36, -38, -18); c.stroke(); }
}
function flagTex(k) {
  return tex(256, 128, (c, w, h) => {
    if (k === 'perlis') { c.fillStyle = '#ffd100'; c.fillRect(0, 0, w, h / 2); c.fillStyle = '#12309a'; c.fillRect(0, h / 2, w, h / 2); return; } // state flag: yellow over blue
    for (let i = 0; i < 14; i++) { c.fillStyle = i % 2 ? '#fff' : '#cc0001'; c.fillRect(0, i * h / 14, w, h / 14 + 1); } c.fillStyle = '#010066'; c.fillRect(0, 0, w / 2, h * 8 / 14); c.fillStyle = '#fc0'; c.beginPath(); c.arc(52, 37, 25, 0, 7); c.fill(); c.fillStyle = '#010066'; c.beginPath(); c.arc(61, 37, 22, 0, 7); c.fill();
    c.fillStyle = '#fc0'; c.beginPath(); for (let i = 0; i < 28; i++) { const a = i * Math.PI / 14, R = i % 2 ? 9 : 20; c.lineTo(82 + Math.sin(a) * R, 37 - Math.cos(a) * R); } c.fill();
  });
}
function viewPoint(road, ter, grp, clear, q) {
  const g = new THREE.Group(), at = 12, A = lane[at], B = lane[at + 2], yaw = Math.atan2(B.x - A.x, B.z - A.z), sh = q.shadow > 0; g.position.set(A.x, A.y, A.z); g.rotation.y = yaw + Math.PI; grp.add(g); // +z faces whoever is about to drive in
  const post = std({ map: woodTex('#4a3a2e', 'rgba(14,9,6,.9)', 3), roughness: .95 }), slat = std({ map: woodTex('#5a3c22', 'rgba(8,5,3,.95)', 8), color: 0xffffff }), black = std({ color: 0x17130f }), white = std({ color: 0xe9e8e2 });
  const add = (geo, m, x, y, z, rx = 0, ry = 0, rz = 0, to = g) => { const e = new THREE.Mesh(geo, m); e.position.set(x, y, z); e.rotation.set(rx, ry, rz); e.castShadow = e.receiveShadow = sh; to.add(e); return e; };
  const trunk = (seed, H) => { const r = rng(seed), k = new THREE.CylinderGeometry(.235, .30, H, 14, 12), p = k.attributes.position; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)), f = 1 + .07 * Math.sin(a * 3 + p.getY(i) * 1.3 + seed) + .05 * Math.sin(a * 7 + p.getY(i) * 3.1) + (r() - .5) * .02; p.setX(i, p.getX(i) * f); p.setZ(i, p.getZ(i) * f); } k.computeVertexNormals(); return k; };
  const GW = 3.35; add(trunk(2, 5.4), post, -GW, 2.3, 0, 0, 0, -.045); add(trunk(5, 5.1), post, GW, 2.2, 0, 0, .6, .02);
  // planks: the lettering is on both faces, so the name can be read whichever way you drive past
  const plank = (parts, tiles, y, w, h, tilt) => { const t = plankTex(parts, tiles), f = std({ map: t, roughness: .75 }), s = std({ color: 0x4d322e }), e = add(new THREE.BoxGeometry(w, h, .11), [s, s, s, s, f, f], .05, y, .30, 0, 0, tilt); return e; };
  plank([['V', 142], ['IEW   ', 108], ['P', 142], ['OINT', 108]], [['crest', 330], ['palm', 1720]], 4.72, 8.5, .80, -.05); plank([['WANG KELIAN PERLIS', 124]], [], 3.84, 8.8, .80, -.05);
  // left: black slats with the round forestry sign
  for (let i = 0; i < 8; i++) add(new THREE.BoxGeometry(.24, 1.65 + (i % 3) * .06, .05), slat, -GW - .62 - i * .31, .75, .05, 0, 0, (i % 2 - .5) * .02); for (const y of [.35, 1.25]) add(new THREE.BoxGeometry(2.7, .09, .05), std({ color: 0x8a6a48 }), -GW - 1.6, y, 0);
  const oval = tex(256, 320, (c, w, h) => { c.fillStyle = '#2f8a57'; c.beginPath(); c.ellipse(w / 2, h / 2, 126, 158, 0, 0, 7); c.fill(); c.fillStyle = '#eef3ee'; c.beginPath(); c.ellipse(w / 2, h / 2, 117, 149, 0, 0, 7); c.fill(); c.save(); c.translate(w / 2, 136); c.scale(1.75, 1.75); emblem(c, 'palm'); c.restore(); c.fillStyle = '#1c4b34'; c.font = '700 29px Figtree, sans-serif'; c.textAlign = 'center'; c.fillText('PERHUTANAN', w / 2, 262); });
  add(new THREE.CircleGeometry(.5, 40).scale(1, 1.25, 1), new THREE.MeshStandardMaterial({ map: oval, roughness: .5, side: THREE.DoubleSide }), -GW - 1.25, 1.18, .12); add(new THREE.CylinderGeometry(.06, .06, 1.2, 10), black, -GW - 1.25, .3, .07);
  // right: the gate leaf, standing open, with its OPEN sign
  const leaf = new THREE.Group(); leaf.position.set(GW + .35, 0, .1); leaf.rotation.y = -.10; g.add(leaf); for (let i = 0; i < 13; i++) for (const y of [.42, 1.22]) add(new THREE.BoxGeometry(.2, .72, .045), slat, .2 + i * .33, y, 0, 0, 0, 0, leaf); for (const y of [.03, .82, 1.62]) add(new THREE.BoxGeometry(4.4, .07, .08), black, 2.15, y, 0, 0, 0, 0, leaf); for (const x of [0, 4.32]) add(new THREE.BoxGeometry(.08, 1.65, .09), black, x, .82, 0, 0, 0, 0, leaf);
  const op = tex(256, 128, (c, w, h) => { c.fillStyle = '#1f7fc4'; c.fillRect(0, 0, w, h); c.strokeStyle = '#fff'; c.lineWidth = 6; c.strokeRect(9, 9, w - 18, h - 18); c.fillStyle = '#fff'; c.font = '800 74px Figtree, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('OPEN', w / 2, h / 2 + 5); }); add(new THREE.PlaneGeometry(.46, .24), std({ map: op }), .3, 1.5, .07, 0, 0, .04, leaf);
  // stone bench, and a kapcai parked on the verge
  add(new THREE.BoxGeometry(1.1, .1, .5), white, -GW - .1, .52, -3.6); for (const x of [-.35, .35]) add(new THREE.CylinderGeometry(.09, .15, .5, 10), white, -GW - .1 + x, .24, -3.6);
  { const b = new THREE.Group(); b.position.set(GW - .1, .02, -4.6); b.rotation.set(0, 2.75, 0); b.rotateZ(.13); g.add(b); const tyre = new THREE.TorusGeometry(.245, .045, 10, 26).rotateY(Math.PI / 2), rim = new THREE.TorusGeometry(.19, .012, 6, 22).rotateY(Math.PI / 2), red = std({ color: 0xa3151b, roughness: .3 }), al = std({ color: 0xa9adb0, metalness: .8, roughness: .35 }), P = (m, geo, ...a) => add(geo, m, ...a, b);
    for (const z of [.61, -.61]) { P(black, tyre, 0, .29, z, 0, 0, 0); P(al, rim, 0, .29, z, 0, 0, 0); P(al, new THREE.CylinderGeometry(.04, .04, .09, 10).rotateZ(Math.PI / 2), 0, .29, z, 0, 0, 0); } P(al, new THREE.BoxGeometry(.2, .24, .34), 0, .36, 0, 0, 0, 0); P(red, new THREE.CapsuleGeometry(.085, .52, 6, 12), 0, .58, .12, 1.05, 0, 0); P(red, new THREE.CapsuleGeometry(.09, .42, 6, 12), 0, .66, -.42, 1.45, 0, 0); P(red, new THREE.SphereGeometry(.12, 14, 10).scale(.8, 1.25, .8), 0, .9, .5, 0, 0, 0); P(black, new THREE.CapsuleGeometry(.10, .5, 6, 12).scale(1, 1, .6), 0, .77, -.26, 1.5, 0, 0); for (const x of [-.07, .07]) P(al, new THREE.CylinderGeometry(.018, .018, .62, 8), x, .55, .55, -.36, 0, 0); P(black, new THREE.CylinderGeometry(.014, .014, .62, 8), 0, .98, .42, 0, 0, Math.PI / 2); P(al, new THREE.CylinderGeometry(.035, .045, .5, 10), -.13, .3, -.45, 1.45, 0, 0); P(black, new THREE.BoxGeometry(.32, .26, .32), 0, .98, -.68, 0, 0, 0); P(std({ color: 0xfff2d0, roughness: .1 }), new THREE.CircleGeometry(.07, 16), 0, .9, .6, 0, 0, 0); }
  // lane surface with white edge lines, as in the photo
  { const P = [], N = [], U = [], I = [], rows = [-LW, -LW + .16, LW - .16, LW], n = lane.length; lane.forEach((p, i) => { const a = lane[Math.max(0, i - 1)], b = lane[Math.min(n - 1, i + 1)], l = Math.hypot(b.x - a.x, b.z - a.z), tx = (b.x - a.x) / l, tz = (b.z - a.z) / l; rows.forEach(d => { P.push(p.x - tz * d, p.y + .03, p.z + tx * d); N.push(0, 1, 0); U.push((d + LW) / (2 * LW), i * .3); }); });
    for (let i = 0; i < n - 1; i++) for (let j = 0; j < 3; j++) { const v = i * 4 + j; I.push(v, v + 1, v + 4, v + 1, v + 5, v + 4); } const e = new THREE.BufferGeometry(); e.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); e.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); e.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); e.setIndex(I); const r = rng(4);
    const m = new THREE.Mesh(e, std({ side: THREE.DoubleSide, roughness: .93, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, map: tex(256, 512, (c, w, h) => { c.fillStyle = '#5d5e61'; c.fillRect(0, 0, w, h); for (let i = 0; i < 16000; i++) { const g = 60 + r() * 75; c.fillStyle = `rgba(${g},${g},${g + 3},.5)`; c.fillRect(r() * w, r() * h, 2, 2); } c.fillStyle = '#d8d8d2'; for (const x of [2, w - 9]) c.fillRect(x, 0, 7, h); }, { repeat: true }) })); m.receiveShadow = true; m.frustumCulled = false; grp.add(m); }
  for (let i = 0; i < lane.length; i += 3) clear.push([lane[i].x, lane[i].z, i < 24 ? 6 : 10]); clear.push([A.x, A.z, 9]);
  // flags along the lane: Malaysia and Perlis
  const wav = [], poleG = new THREE.CylinderGeometry(.022, .03, 3.6, 8).translate(0, 1.8, 0), steel = std({ color: 0xd5d8da, metalness: .5, roughness: .4 }); [16, 22, 28, 34, 40, 46, 52, 60, 68, 76].forEach((i, k) => { const p = lane[i], b = lane[i + 1], l = Math.hypot(b.x - p.x, b.z - p.z), tx = (b.x - p.x) / l, tz = (b.z - p.z) / l, x = p.x + tz * 3.3, z = p.z - tx * 3.3; add(poleG, steel, x, p.y - .1, z, 0, 0, 0, grp); const f = new THREE.PlaneGeometry(1.35, .68, 12, 1).translate(.68, 0, 0), e = add(f, new THREE.MeshStandardMaterial({ map: flagTex(k % 2 ? 'my' : 'perlis'), side: THREE.DoubleSide, roughness: .8 }), x, p.y + 3.1, z, 0, .7, 0, grp); wav.push([f, k]); });
  // yucca, golden croton and red cordyline in the beds
  const blade = (L, w) => { const b = new THREE.PlaneGeometry(w, L, 1, 4).translate(0, L / 2, 0), p = b.attributes.position; for (let i = 0; i < p.count; i++) { const t = p.getY(i) / L; p.setX(i, p.getX(i) * (1 - t * .92) * (.5 + t * 1.2 > 1 ? 1 : .5 + t * 1.2)); p.setZ(i, t * t * L * .22); } b.computeVertexNormals(); return b; }, tuft = (n, L, w, up, seed) => { const r = rng(seed), o = []; for (let i = 0; i < n; i++) o.push(blade(L * (.7 + r() * .4), w).rotateX(lerp(up, 1.45, r())).rotateY(i * 2.4)); return mergeGeometries(o); };
  const kinds = [[tuft(46, 1.0, .07, .1, 3).translate(0, 1.1, 0), 0x4d7434], [tuft(30, .62, .10, .1, 6), 0xd9b92c], [tuft(30, .6, .09, .1, 9), 0x7a2236], [tuft(34, .5, .11, .2, 12), 0x5f8d35]], r = rng(21), list = kinds.map(() => []);
  const L2W = (x, z) => { const c = Math.cos(g.rotation.y), s = Math.sin(g.rotation.y); return [A.x + x * c + z * s, A.z - x * s + z * c]; }; for (const [x, z] of [[-GW - .9, -1.1], [-GW - 1.9, -1.4], [-GW - 2.7, -.9], [GW + 1.2, -1.5]]) list[0].push([...L2W(x, z), 1 + r() * .4]); for (let i = 0; i < 9; i++) list[3].push([...L2W(GW + 1.2 + i * .42, 1 + r() * .4), .9 + r() * .4]);
  for (let i = 15; i < 84; i++) { const p = lane[i], b = lane[i + 1], l = Math.hypot(b.x - p.x, b.z - p.z), tx = (b.x - p.x) / l, tz = (b.z - p.z) / l, d = 3 + r() * .9; list[1 + (r() * 3 | 0)].push([p.x + tz * d, p.z - tx * d, .8 + r() * .7]); if (i % 3 === 0) list[1 + (r() * 3 | 0)].push([p.x - tz * (d + .6), p.z + tx * (d + .6), .8 + r() * .6]); }
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Yv = new THREE.Vector3(0, 1, 0); kinds.forEach(([geo, col], k) => { const m = new THREE.InstancedMesh(geo, std({ color: 0xffffff, side: THREE.DoubleSide, roughness: .7 }), list[k].length), C = new THREE.Color(); list[k].forEach(([x, z, s], i) => { m.setMatrixAt(i, M.compose(new THREE.Vector3(x, ter.H(x, z) - .03, z), Q.setFromAxisAngle(Yv, r() * 6.3), new THREE.Vector3(s, s, s))); m.setColorAt(i, C.set(col).multiplyScalar(.75 + r() * .5)); }); m.castShadow = sh; m.computeBoundingSphere(); grp.add(m); });
  const st = list[0].map(([x, z]) => { const y = ter.H(x, z); add(new THREE.CylinderGeometry(.06, .09, 1.2, 8), std({ color: 0x6b5a45 }), x, y + .55, z, 0, 0, 0, grp); });
  return t => { for (const [f, k] of wav) { const p = f.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i); p.setZ(i, Math.sin(x * 4.2 - t * 5.5 + k) * .085 * x); } p.needsUpdate = true; } };
}

// Galvanised W-beam where the ground falls away
function guardrails(road, grp, q) {
  const P = [], I = [], posts = [], o = {}, prof = [[0, .38], [.075, .43], [.075, .50], [.02, .545], [.075, .59], [.075, .66], [0, .71]];
  for (const k of [0, 1]) { const sg = k ? 1 : -1; let run = -1; for (let i = 0; i < road.n; i++) { const s = i * road.step, on = mountain(s) > .5 && road.drop[k][i] < -1.6 && !(k === 0 && s > 5225 && s < 5362); if (!on) { run = -1; continue; } const p = road.at(s, o), w = (k ? p.wr : p.wl) + .16, v0 = P.length / 3; for (const [u, y] of prof) { const d = sg * (w + .10 - u); P.push(p.x - p.tz * d, road.height(s, sg * w) + y, p.z + p.tx * d); } if (run >= 0) for (let j = 0; j < 6; j++) { const a = v0 - 7 + j, b = v0 + j; I.push(a, a + 1, b, a + 1, b + 1, b); } run++; if (run % 1 === 0 && i % 2 === 0) { const d = sg * (w + .17); posts.push([p.x - p.tz * d, road.height(s, sg * w) - .5, p.z + p.tx * d, Math.atan2(p.tx, p.tz)]); } } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); const steel = std({ color: 0xb4b9bb, metalness: .15, roughness: .55, side: THREE.DoubleSide }), m = new THREE.Mesh(g, steel); m.castShadow = m.receiveShadow = q.shadow > 0; grp.add(m);
  const pm = new THREE.InstancedMesh(new THREE.BoxGeometry(.09, 1.2, .14).translate(0, .6, 0), steel, posts.length), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), S = new THREE.Vector3(1, 1, 1); posts.forEach((p, i) => pm.setMatrixAt(i, M.compose(new THREE.Vector3(p[0], p[1], p[2]), Q.setFromAxisAngle(Y, p[3]), S))); pm.computeBoundingSphere(); grp.add(pm);
}
// The checkpoint: a canopy over the road just past the last finish line
function border(road, grp, boardTex, q) {
  const s = 12356, p = road.at(s, {}), g = new THREE.Group(), w = Math.max(p.wl, p.wr) + 1.4, sh = q.shadow > 0, add = (geo, m, x, y, z) => { const e = new THREE.Mesh(geo, m); e.position.set(x, y, z); e.castShadow = e.receiveShadow = sh; g.add(e); }; g.position.set(p.x, road.height(s, 0), p.z); g.rotation.y = Math.atan2(p.tx, p.tz) + Math.PI; grp.add(g);
  const con = std({ color: 0xe6e2d6 }), blue = std({ color: 0x1c3f7c }), H = 5.6, L = 2 * w + 1; for (const x of [-w, w]) for (const z of [-4, 4]) add(new THREE.BoxGeometry(.5, H + .6, .5), con, x, H / 2 - .3, z); add(new THREE.BoxGeometry(L, .5, 11), con, 0, H + .25, 0); const t = std({ map: boardTex([['WANG KELIAN', 84], ['Imigresen  ·  Kastam  ·  Sempadan Malaysia–Thailand', 34]], '#1c3f7c', '#fff', 1024, Math.round(1024 * 1.5 / L)), roughness: .5 }); add(new THREE.BoxGeometry(L, 1.5, .2), [blue, blue, blue, blue, t, t], 0, H + .4, 5.6);
  for (const x of [-w + 1.1, w - 1.1]) { add(new THREE.BoxGeometry(1.3, 2.4, 2.6), con, x + Math.sign(x) * 2.2, 1.2, 0); }
}
// blue direction boards beside the road, like the ones on the way from Kangar. Distances are along this road.
function boards(road, grp, boardTex, clear) {
  const steel = std({ color: 0x9aa0a4, metalness: .5, roughness: .5 }), back = std({ color: 0x8d9296 }); for (const [s, dir, l] of [[420, 1, [['View Point  5 km', 74], ['Wang Kelian  8 km', 74]]], [5130, 1, [['View Point  200 m', 84]]], [5520, -1, [['View Point  200 m', 84]]], [7960, -1, [['View Point  3 km', 74], ['Kaki Bukit  8 km', 74]]], [9320, -1, [['Wang Kelian', 84]]], [11600, 1, [['Sempadan', 74], ['Thailand  700 m', 74]]]]) {
    const p = road.at(s, {}), d = dir > 0 ? -(p.wl + 1.75) : p.wr + 1.75, h = l.length > 1 ? 1.25 : .8, y = road.height(s, Math.sign(d) * 4), g = new THREE.Group(), f = std({ map: boardTex(l, '#1560a8', '#fff', 1024, Math.round(1024 * h / 2.9)), roughness: .5 }), b = new THREE.Mesh(new THREE.BoxGeometry(2.9, h, .06), [back, back, back, back, f, back]); b.position.y = 2.3 + h / 2; b.castShadow = true; g.add(b); for (const x of [-1, 1]) { const e = new THREE.Mesh(new THREE.CylinderGeometry(.045, .045, 4, 8), steel); e.position.set(x, 1.4, -.07); g.add(e); } g.position.set(p.x - p.tz * d, y, p.z + p.tx * d); g.rotation.y = Math.atan2(p.tx, p.tz) + (dir > 0 ? Math.PI : 0); grp.add(g); clear.push([g.position.x, g.position.z, 2.6]);
  }
}
export function buildPlace({ road, ter, grp, clear, q, boardTex }) { const wave = viewPoint(road, ter, grp, clear, q); boards(road, grp, boardTex, clear); guardrails(road, grp, q); border(road, grp, boardTex, q); return wave; }

// Chequered line and flags, one set for every place a stage can end
export function finishes(road, grp, U) {
  const F = {}, cv = document.createElement('canvas'); cv.width = 128; cv.height = 32; const x = cv.getContext('2d'); for (let i = 0; i < 16; i++) for (let k = 0; k < 4; k++) { x.fillStyle = (i + k) % 2 ? '#f4f4f0' : '#15171a'; x.fillRect(i * 8, k * 8, 8, 8); } const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8;
  for (const S of new Set(Object.values(STAGES).map(s => s.b))) {
    const fin = F[S] = new THREE.Group(), p = road.at(S, {}), pos = [], uv = [], ix = [], n = 12, L = -Math.min(p.wl, 5) + .15, W = Math.min(p.wr, 5) - .15; fin.visible = false; grp.add(fin); for (let i = 0; i <= n; i++) for (const e of [-.8, .8]) { const d = lerp(L, W, i / n), q = road.at(S + e, {}); pos.push(q.x - q.tz * d, road.height(S + e, d) + .012, q.z + q.tx * d); uv.push(i / n, e > 0 ? 1 : 0); } for (let i = 0; i < n; i++) { const a = i * 2; ix.push(a, a + 2, a + 1, a + 1, a + 2, a + 3, a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); g.setIndex(ix); const m = new THREE.Mesh(g, U({ map: tx, roughness: .75, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 })); m.receiveShadow = true; fin.add(m);
    for (const k of [-1, 1]) { const d = k < 0 ? -p.wl - .75 : p.wr + .75, P = new THREE.Mesh(new THREE.CylinderGeometry(.045, .055, 4.6, 10), U({ color: 0xdadfe2, roughness: .4, metalness: .5 })), y = road.height(S, d); P.position.set(p.x - p.tz * d, y + 2.2, p.z + p.tx * d); P.castShadow = true; fin.add(P); const f = new THREE.PlaneGeometry(1.7, 1.05, 10, 1), a = f.attributes.position; for (let i = 0; i < a.count; i++) a.setZ(i, Math.sin((a.getX(i) + .85) * 3.6) * .09); f.computeVertexNormals(); const t2 = tx.clone(); t2.repeat.set(.5, 1.25); t2.wrapS = t2.wrapT = THREE.RepeatWrapping; const e = new THREE.Mesh(f, U({ map: t2, side: THREE.DoubleSide })); e.position.set(P.position.x + p.tz * -k * -.88, y + 3.9, P.position.z - p.tx * -k * -.88); e.rotation.y = Math.atan2(p.tx, p.tz); e.castShadow = true; fin.add(e); }
  } return F;
}

export const MS = { // Bahasa Melayu for the text that is only in this game
  'The radio did not start. Press again to retry.': 'Radio tidak dapat dihidupkan. Tekan sekali lagi.', 'This page is not allowed to play the radio.': 'Halaman ini tidak dibenarkan memainkan radio.',
  'Full pass': 'Laluan penuh', 'View Point climb': 'Pendakian View Point', 'Wang Kelian climb': 'Pendakian Wang Kelian', 'View Point plunge': 'Junam View Point', 'Valley descent': 'Turun ke lembah', 'Border run': 'Pecut ke sempadan',
  'Kaki Bukit, over the ridge, to the Thai border': 'Kaki Bukit, merentas banjaran, ke sempadan Thailand', 'From the foot of the range to the View Point': 'Dari kaki banjaran ke View Point', 'The other side: up from the valley': 'Sebelah sana: mendaki dari lembah', 'The gate to the foot of the range, all hairpins': 'Dari pintu gerbang ke kaki banjaran, penuh selekoh tajam', 'Over the crest and down to Wang Kelian': 'Merentas puncak lalu turun ke Wang Kelian', 'The gate to the Thai border': 'Dari pintu gerbang ke sempadan Thailand',
  'Foot of the range': 'Kaki banjaran', 'View Point, towards the border': 'View Point, arah sempadan', 'View Point, towards Kaki Bukit': 'View Point, arah Kaki Bukit', 'Thai border, towards Kaki Bukit': 'Sempadan Thailand, arah Kaki Bukit',
  'The Iswara as sold: front-wheel drive, 1.3 litre, 56 kW. The five gears shift for you.': 'Iswara seperti di bilik pameran: pacuan roda depan, 1.3 liter, 56 kW. Lima gear bertukar sendiri.', 'Live at Wang Kelian': 'Semasa di Wang Kelian', '{h} in Perlis. {w}, {a}°C in Kaki Bukit and {b}°C at the View Point.': '{h} di Perlis. {w}, {a}°C di Kaki Bukit dan {b}°C di View Point.',
  '12 km of real mountain road in Perlis, from Kaki Bukit over the View Point to the Thai border.': '12 km jalan gunung sebenar di Perlis, dari Kaki Bukit melalui View Point ke sempadan Thailand.', 'Assembling the Iswara…': 'Memasang Iswara…', 'Building the villages and the View Point…': 'Membina kampung dan View Point…',
  '{n} raced down from Wang Kelian View Point ({s}, {k} km) in {t}. {c} class, average {a} km/h, {w}.': '{n} memecut turun dari View Point Wang Kelian ({s}, {k} km) dalam {t}. Kelas {c}, purata {a} km/j, {w}.', '{n} raced the Wang Kelian pass ({s}, {k} km) in {t}. {c} class, average {a} km/h, {w}.': '{n} berlumba di laluan Wang Kelian ({s}, {k} km) dalam {t}. Kelas {c}, purata {a} km/j, {w}.',
  'Your car is based on': 'Kereta anda berdasarkan', 'Axia in traffic: original model.': 'Axia dalam trafik: model asli.', 'Bezza in traffic based on': 'Bezza dalam trafik berdasarkan', 'Mist on the ridge': 'Kabus di banjaran',
  'Road and buildings: OpenStreetMap contributors. Elevation: Mapzen terrain tiles (SRTM). Weather: Open-Meteo. Unofficial fan project, not affiliated with Proton, Perodua, Tesla or RTM.': 'Jalan dan bangunan: penyumbang OpenStreetMap. Ketinggian: jubin rupa bumi Mapzen (SRTM). Cuaca: Open-Meteo. Projek peminat tidak rasmi, tiada kaitan dengan Proton, Perodua, Tesla atau RTM.'
};
