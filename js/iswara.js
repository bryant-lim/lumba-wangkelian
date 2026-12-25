// The player's car: "1992 Proton Saga Iswara" by zairiqzairiqpixarcarsbfdi (Sketchfab, CC BY 4.0), modified in tools/build_iswara.py.
// Same interface as the Bezza's Shell, so the rest of the game does not care which body it is driving.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { G } from './atmos.js';
let D, tex; const bytes = s => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer; };
export let CREDIT = { title: '1992 Proton Saga Iswara', by: 'zairiqzairiqpixarcarsbfdi', url: 'https://sketchfab.com/3d-models/1992-proton-saga-iswara-2dde0733acf9465dbc772c12c0d77e09', licence: 'https://creativecommons.org/licenses/by/4.0/' };
export const PLATES = [[.432, 2.093, 0], [.467, -2.099, 0]]; // y, z, tilt
export async function loadIswara(d) { // returns the two levels of detail that Bezza() takes as `shell`
  const img = s => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = s; });
  tex = {}; await Promise.all(Object.entries(d.tex).map(async ([k, s]) => { const t = tex[k] = new THREE.Texture(await img(s)); t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.needsUpdate = true; }));
  D = {}; for (const p of d.parts) { const g = new THREE.BufferGeometry(), q = new Int16Array(bytes(p.pos)), n = new Int8Array(bytes(p.nrm)), P = new Float32Array(q.length), N = new Float32Array(n.length); for (let i = 0; i < q.length; i++) { P[i] = q[i] * d.scale; N[i] = n[i] / 127; }
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); if (p.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(bytes(p.uv)), 2)); g.setIndex(new THREE.BufferAttribute(p.n < 65536 ? new Uint16Array(bytes(p.idx)) : new Uint32Array(bytes(p.idx)), 1)); g.computeBoundingSphere(); D[p.k] = { g, tex: p.tex, col: p.col }; }
  return { hi: { iswara: 'hi' }, lo: { iswara: 'lo' } };
}
const S = o => new THREE.MeshStandardMaterial({ roughness: .7, metalness: 0, side: THREE.DoubleSide, ...o }), C = c => new THREE.Color(...c), GLASS = /^glass|door_rf_ok_7/, CABIN = /^(interior|interieur|seat)/;
const LOOK = { chassis_2: [0x0c0d0e, .75], door_rf_ok_4: [0x0c0d0e, .6], chassis_6: [0xb9bcbd, .5], chassis_0: [0x2a2c2e, .6], door_lr_ok_4: [0x2a2c2e, .6], door_lr_ok_5: [0xb9bcbd, .5], chassis_1: [0xdfe2e4, .35], ekzos_2: [0x8d9194, .3, .9], boot_ok_2: [0xd9dcde, .25, .8], boot_ok_4: [0xd9dcde, .25, .8], boot_ok_3: [0x2a2c2e, .5], door_rf_ok_6: [0xaab6bd, .06, 1], interior_0: [0x2b2d30, .8], seat_0: [0x3a3d42, .95], interior_1: [0x55585c, .6] };
const cab = m => { m.onBeforeCompile = s => { s.uniforms.uCab = G.uCab; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uCab;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*uCab*.7;'); }; m.customProgramCacheKey = () => 'iswcab'; return m; };
const plain = {}, mat = k => plain[k] ||= (() => { const d = D[k], n = k.replace(/^wheel:/, ''), l = LOOK[n], m = d.tex != null ? S({ map: tex[d.tex], roughness: k[0] === 'w' ? .55 : .8 }) : l ? S({ color: l[0], roughness: l[1], metalness: l[2] || 0 }) : S({ color: C(d.col) }); return CABIN.test(n) ? cab(m) : m; })();
let low; const lowGeo = () => low ||= (() => { // two flat meshes for the ghost and the lane view: paint, and everything else in one colour each
  const o = [], glow = { lampF: 0xd8dde0, lampR_1: 0x7a0c10, lampR_0: 0xc9cccd, lampR_2: 0x9a4a10, reflectorR: 0x7a0c10, reflectorS: 0x9a4a10 }; for (const k in D) { if (k === 'primary' || k[0] === 'w' || CABIN.test(k)) continue; const g = D[k].g.clone(); g.deleteAttribute('uv'); const h = Object.keys(glow).find(x => k.startsWith(x)), c = GLASS.test(k) ? new THREE.Color(0x0d1113) : h ? new THREE.Color(glow[h]) : LOOK[k] ? new THREE.Color(LOOK[k][0]) : C(D[k].col), a = new Float32Array(g.attributes.position.count * 3); for (let i = 0; i < a.length; i += 3) a.set([c.r, c.g, c.b], i); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); o.push(g); }
  return mergeGeometries(o); })();
export class IswaraShell {
  constructor(geo, { solid } = {}) {
    const g = this.group = new THREE.Group(), add = (q, m, s = true) => { const e = new THREE.Mesh(q, m); e.castShadow = s; e.receiveShadow = true; g.add(e); return e; };
    this.paint = new THREE.MeshPhysicalMaterial({ color: 0xeef0ee, metalness: .1, roughness: .36, clearcoat: 1, clearcoatRoughness: .05, envMapIntensity: .95, side: THREE.DoubleSide }); this.mesh = add(D.primary.g, this.paint);
    this.glass = new THREE.MeshPhysicalMaterial({ color: 0x0c1416, roughness: .03, transparent: true, opacity: .46, envMapIntensity: 1.5, depthWrite: false }); this.L = {};
    if (solid) { add(lowGeo(), S({ vertexColors: true, roughness: .5 })); return; }
    for (const k in D) { if (k === 'primary' || k[0] === 'w') continue; if (GLASS.test(k)) { const e = add(D[k].g, this.glass, false); e.renderOrder = 4; continue; }
      const lamp = /^(lamp|reflector)/.test(k); let m = mat(k); if (lamp) { const t = D[k].tex, red = /lampR_1|reflectorR/.test(k); m = this.L[k] = S({ color: 0xffffff, map: t != null ? tex[t] : null, roughness: .16, emissive: red ? 0xff1a14 : /lampR_2|reflectorS/.test(k) ? 0xff7a10 : 0xfff2dc, emissiveMap: t != null ? tex[t] : null, emissiveIntensity: 0 }); }
      add(D[k].g, m, !CABIN.test(k)); }
  }
  // the model's own alloys, on the game's hubs
  dress(W) { for (const w of W) { w.spin.clear(); const o = new THREE.Group(); if (w.x < 0) o.rotation.y = Math.PI; for (const k in D) if (k.startsWith('wheel:')) { const e = new THREE.Mesh(D[k].g, mat(k)); e.castShadow = true; o.add(e); } w.spin.add(o); for (const c of w.hub.children) if (c !== w.spin) c.visible = false; } }
  lights({ low, brake, rev, left, right, b }) { const L = this.L, s = (k, v) => { if (L[k]) L[k].emissiveIntensity = v; }; for (const e of ['l', 'r']) { const on = (e === 'l' ? left : right) && b; s('lampF_0|' + e, low ? 7 : .12); s('lampF_1|' + e, on ? 5 : low ? 1.1 : .05); s('lampR_2|' + e, on ? 5 : low ? .5 : .04); s('reflectorSide_1|' + e, on ? 4 : low ? .3 : .04); } s('lampR_1', brake ? 6 : low ? 1.1 : .08); s('lampR_0', rev ? 3 : .03); s('reflectorR_1', low ? .15 : .03); }
}
