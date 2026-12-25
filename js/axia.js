// Outer body of the Perodua Axia (first generation, 2017 front). The shape is original work, sculpted in tools/build_axia.py
// from the published size and photographs. This file paints it: what is glass, lamp, chrome or trim is decided per pixel from
// outlines in metres, drawn on a side view, front and rear views, and two views turned 45 degrees for the lamps that wrap a corner.
import * as THREE from 'three';
import { canvas, tex } from './util.js';
import { G } from './atmos.js';
import { shellGeometry as unpack } from './shell.js';
export const PLATES = [[.520, 2.026, -.02], [.505, -1.642, .02]]; // y, z, tilt
let DATA;
export function axiaGeometry(d) { const g = unpack(d); g.axia = true; if (d.lamps) DATA = d; return g; }
const K = 476.28, W = 2048, H = 1536, Y = y => (1.6 - y) * K, R2 = Math.SQRT1_2;
// where each view sits on the sheet: s side (z, y), f front and b rear (|x|, y), c front corner and d rear corner (u, y)
const V = { s: { r: [0, 0, W, 766], p: ([z, y]) => [(2.15 - z) * K, Y(y)] }, f: { r: [0, 768, 460, 768], p: ([x, y]) => [4 + x * K, 768 + Y(y)] }, b: { r: [464, 768, 460, 768], p: ([x, y]) => [468 + x * K, 768 + Y(y)] }, c: { r: [928, 768, 556, 768], p: ([u, y]) => [932 + (u + 1.25) * K, 768 + Y(y)] }, d: { r: [1488, 768, 556, 768], p: ([u, y]) => [1492 + (u + 1.25) * K, 768 + Y(y)] } };
const w1 = [[.800, .985], [.62, 1.118], [.42, 1.245], [.25, 1.335], [.06, 1.388], [-.165, 1.408], [-.185, 1.008]], w2 = [[-.262, 1.014], [-.250, 1.410], [-.52, 1.408], [-.76, 1.386], [-.95, 1.338], [-1.075, 1.225], [-1.125, 1.110], [-1.105, 1.066], [-1.00, 1.042]];
const sF = [[-.05, 1.012], [.40, 1.014], [.632, 1.030], [.640, 1.050], [.596, 1.215], [.540, 1.352], [.505, 1.388], [.30, 1.402], [-.05, 1.406]], sB = [[-.05, 1.035], [.40, 1.035], [.545, 1.062], [.600, 1.120], [.592, 1.200], [.548, 1.300], [.500, 1.335], [-.05, 1.345]];
const grille = [[-.05, .632], [-.05, .716], [.40, .716], [.55, .738], [.592, .70], [.56, .646], [.50, .630]], intake = [[-.05, .282], [-.05, .428], [.500, .428], [.512, .418], [.450, .282]];
const slats = [.655, .678, .700].map(y => ['f', [[.075, y], [.53, y + .006]], .0035, 1]), slat2 = [.318, .354, .390].map(y => ['f', [[-.05, y], [.47, y]], .004, 1]);
// each entry: [view, polygon or [x, y, rx, ry], stroke width in metres, open line]
const sheets = L => [
  { r: [['s', w1], ['s', w2], ['f', sF], ['b', sB]],
    g: [['s', w1, .030], ['s', w2, .030], ['s', [[-.15, .995], [-.15, 1.415], [-.28, 1.415], [-.28, 1.0]]], ['s', [[.86, .965], [.80, 1.00], [.585, 1.145], [.575, .985]]], // sail at the mirror
      ['s', [[.905, .99], [.895, .80], [.905, .60], [.900, .40], [.86, .222], [-.68, .222], [-.735, .40], [-.80, .56], [-.93, .70], [-1.10, .80], [-1.185, .98], [-1.165, 1.13], [-1.10, 1.26]], .0055, 1], ['s', [[-.222, 1.0], [-.215, .70], [-.200, .222]], .0055, 1], ['s', [[-1.36, .705], [-1.42, .64], [-1.60, .628]], .005, 1], ['s', [[1.58, .655], [1.62, .60], [1.60, .53]], .0045, 1],
      ['s', [[-1.28, .77], [-1.37, .77], [-1.37, .86], [-1.28, .86]], .004],
      ['s', [[2.1, .10], [2.1, .215], [-1.8, .215], [-1.8, .10]]],
      ['f', sF, .036], ['f', [[-.05, .965], [.64, .985], [.645, 1.03], [-.05, 1.02]]], ['f', grille], ['f', intake], ['f', [[-.05, .10], [-.05, .232], [.9, .232], [.9, .10]]], ['f', [[-.05, .752], [.38, .754], [.50, .775]], .005, 1],
      ['b', sB, .030], ['b', [[-.05, .628], [.55, .628], [.62, .645]], .007, 1], ['b', [[.605, 1.05], [.575, .98], [.540, .86], [.530, .70], [.540, .640]], .005, 1], ['b', [[-.05, .10], [-.05, .262], [.42, .262], [.50, .285], [.9, .285], [.9, .10]]], ['b', [[-.05, .706], [.10, .706], [.10, .742], [-.05, .742]]],
      ['c', L.head, .010], ['c', L.fog], ['d', L.tail, .008], ['d', L.refl]],
    b: [['f', [[-.05, .729], [.40, .729], [.545, .750]], .013, 1], ...slats, ...slat2, ['f', [0, .683, .056, .041], .009], ['f', [[-.02, .667], [.005, .685], [.024, .700]], .010, 1], ['b', [0, .905, .050, .037], .008], ['b', [[-.02, .890], [.005, .907], [.022, .921]], .009, 1], ['c', L.fogl.length ? [...L.fogl[0], .036, .036] : [0, 0, 0, 0], .006]] },
  { r: [['d', L.tail], ['d', [[-.70, .452], [-.56, .462], [-.56, .478], [-.70, .468]]]], g: [['c', L.head], ['c', [...L.fogl[0], .030, .030]]], b: [['c', L.amber]] },
  { r: L.glow.map(p => ['c', [...p, .034, .034]]), g: [['c', L.drl, .009, 1], ['c', [...L.fogl[0], .014, .014]]], b: [['d', L.tail, .020]] },
  { r: [['d', L.stop], ['b', [[-.05, 1.350], [.10, 1.350], [.10, 1.362], [-.05, 1.362]]]], g: [['d', L.rev]], b: [['d', L.ind], ['c', L.amber]] }
];
let masks; const maskTex = () => masks ||= sheets(DATA.lamps).map(M => {
  const c = canvas(W, H, x => { x.fillStyle = '#000'; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'lighter'; x.lineJoin = x.lineCap = 'round';
    for (const [ch, col] of [['r', '#f00'], ['g', '#0f0'], ['b', '#00f']]) for (const [v, P, w, open] of M[ch]) { const q = V[v]; x.save(); x.beginPath(); x.rect(...q.r); x.clip(); x.beginPath(); if (typeof P[0] === 'number') x.ellipse(...q.p(P), P[2] * K, P[3] * K, 0, 0, 7); else { P.forEach((k, i) => x[i ? 'lineTo' : 'moveTo'](...q.p(k))); if (!open) x.closePath(); } if (w) { x.strokeStyle = col; x.lineWidth = w * K; x.stroke(); } else { x.fillStyle = col; x.fill(); } x.restore(); } });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; t.anisotropy = 8; return t; });
const f6 = v => v.toFixed(6), FP = `#include <common>
varying vec3 vO, vOn; uniform sampler2D mA,mB,mC,mD; uniform float lv[8]; uniform vec3 uCab;
vec3 kA,kB,kC,kD;
void kAdd(vec2 u, vec2 a, vec2 b){ kA=max(kA,textureGrad(mA,u,a,b).rgb); kB=max(kB,textureGrad(mB,u,a,b).rgb); kC=max(kC,textureGrad(mC,u,a,b).rgb); kD=max(kD,textureGrad(mD,u,a,b).rgb); }
void kMask(){ vec3 o=vO, n=vOn, dx=dFdx(vO), dy=dFdy(vO); float X=abs(o.x), sx=o.x<0.?-1.:1.; const vec2 S=vec2(${f6(K / W)},${f6(K / H)}); float yy=1.-(1.6-o.y)*S.y; bool mir=X>.785&&o.y>.955&&o.z>.60; kA=kB=kC=kD=vec3(0.); if(mir) return;
  bool nose=(o.z>1.62||o.z<-1.50)&&X<.62, fr=o.z>0.;
  if(nose||abs(n.z)>abs(n.x)*.95){ bool ok=nose?true:fr?(o.y<.95?(o.z>1.45&&X<.62):o.y<1.43):(o.y<1.02?o.z<-1.35:o.z<-1.2); if(ok) kAdd(vec2((fr?4.:468.)/${W}.+X*S.x,yy-.5),vec2(sx*dx.x*S.x,dx.y*S.y),vec2(sx*dy.x*S.x,dy.y*S.y)); }
  else if(X>.4) kAdd(vec2((2.15-o.z)*S.x,yy),vec2(-dx.z*S.x,dx.y*S.y),vec2(-dy.z*S.x,dy.y*S.y));
  if(o.y<1.06&&(o.z>1.2||o.z<-1.12)&&X>.38&&dot(n,vec3(sx,0.,fr?1.:-1.))>.25&&!(fr&&o.y<.62&&o.z<1.655)&&!(fr&&n.y>.80)){ float q=fr?-1.:1., u=(X+q*o.z)*${f6(R2)}; kAdd(vec2((fr?932.:1492.)/${W}.+(u+1.25)*S.x,yy-.5),vec2((sx*dx.x+q*dx.z)*${f6(R2)}*S.x,dx.y*S.y),vec2((sx*dy.x+q*dy.z)*${f6(R2)}*S.x,dy.y*S.y)); } }`;
function patch(m, uni, frag, key) {
  m.onBeforeCompile = s => { const t = maskTex(); Object.assign(s.uniforms, { mA: { value: t[0] }, mB: { value: t[1] }, mC: { value: t[2] }, mD: { value: t[3] }, uCab: G.uCab, lv: uni }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO, vOn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO=position; vOn=normal;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', FP); for (const [a, b] of frag) s.fragmentShader = s.fragmentShader.replace(`#include <${a}>`, b); };
  m.customProgramCacheKey = () => 'axia' + key; return m;
}
let extra; const parts = () => extra ||= (() => { const A = DATA.anchors, dark = new THREE.MeshStandardMaterial({ color: 0x0b0c0e, roughness: .5 }), mir = new THREE.MeshStandardMaterial({ color: 0x9fb0ba, roughness: .06, metalness: 1 });
  const rod = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(A.wipe.map(([x, z, y]) => new THREE.Vector3(x, y, z - .016))), 16, .008, 6), aer = new THREE.CylinderGeometry(.002, .0035, .19, 6).translate(0, .095, 0).rotateX(-.55).translate(0, 1.505, -.62);
  const badge = new THREE.MeshStandardMaterial({ transparent: true, metalness: .9, roughness: .22, map: tex(512, 128, c => { c.clearRect(0, 0, 512, 128); c.fillStyle = '#e8ecef'; c.font = 'italic 800 112px Figtree, Arial'; c.textBaseline = 'middle'; c.textAlign = 'center'; c.fillText('AXIA', 256, 68, 500); }) });
  return { dark, mir, rod, aer, badge, glass: new THREE.CircleGeometry(1, 28).scale(.071, .046, 1).rotateY(Math.PI), bz: A.badge[1] - .002, by: Math.atan2(A.badge1[1] - A.badge0[1], .2) }; })();
export class AxiaShell {
  constructor(geo, o = {}) { // o.solid: dark opaque windows, for traffic and the lane view
    this.lv = { value: [.25, 1.4, .35, .06, .05, .05, .05, 0] }; const g = this.group = new THREE.Group(), solid = !!o.solid;
    this.paint = patch(new THREE.MeshPhysicalMaterial({ color: 0xeef0ee, metalness: .1, roughness: .36, clearcoat: 1, clearcoatRoughness: .04, envMapIntensity: .95, side: solid ? THREE.FrontSide : THREE.DoubleSide }), this.lv, [
      ['map_fragment', `kMask(); ${solid ? '' : 'if(kA.r>.5) discard;'}
        float arch=min(length(vec2(vO.z-1.30,vO.y-.292)),length(vec2(vO.z+1.155,vO.y-.292))); float blk=max(kA.g,max(1.-smoothstep(.349,.353,arch),smoothstep(-.45,-.7,vOn.y)*step(vO.y,.40))); float rl=smoothstep(.4,.6,kB.r), cl=smoothstep(.4,.6,kB.g), gl=${solid ? 'smoothstep(.4,.6,kA.r)' : '0.'}; float ch=kA.b;
        diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.011,.012,.013),blk); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.34,.006,.012),rl); vec2 fc_=abs(fract(vec2(vO.x*7.+vO.z*5.,vO.y*16.))-.5); diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.10,.105,.115),vec3(.46,.48,.50),smoothstep(.12,.42,fc_.x+fc_.y*.6)),cl); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.78,.30,.03),kB.b*.85); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.55),kD.g); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.85),kC.r); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.62,.64,.66),ch); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.012,.016,.018),gl);
        if(!gl_FrontFacing){ diffuseColor.rgb=vec3(.42,.41,.38); }`],
      ['roughnessmap_fragment', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.42,blk); roughnessFactor=mix(roughnessFactor,.14,max(ch,max(rl,max(cl,gl)))); if(!gl_FrontFacing) roughnessFactor=.95;'],
      ['metalnessmap_fragment', '#include <metalnessmap_fragment>\nmetalnessFactor*=1.-max(blk,max(rl,gl)); metalnessFactor=mix(metalnessFactor,.55,cl); metalnessFactor=mix(metalnessFactor,1.,ch); if(!gl_FrontFacing) metalnessFactor=0.;'],
      ['emissivemap_fragment', `#include <emissivemap_fragment>
        totalEmissiveRadiance+=vec3(1.,.93,.80)*kC.r*lv[0]+vec3(1.)*kC.g*lv[1]*.7+vec3(1.,.035,.03)*(kC.b*rl*lv[2]+kD.r*lv[3])+vec3(1.)*kD.g*lv[4]+vec3(1.,.36,.03)*kD.b*(vO.x>0.?lv[5]:lv[6]); if(!gl_FrontFacing) totalEmissiveRadiance=diffuseColor.rgb*uCab;`]
    ], solid ? 'S' : 'P'); const m = new THREE.Mesh(geo, this.paint); m.castShadow = true; m.receiveShadow = true; g.add(m); this.mesh = m;
    const E = parts(); for (const s of [1, -1]) { const e = new THREE.Mesh(E.glass, E.mir); e.position.set(s * .893, 1.028, .669); g.add(e); }
    if (!solid) { g.add(new THREE.Mesh(E.rod, E.dark), new THREE.Mesh(E.aer, E.dark)); const b = new THREE.Mesh(new THREE.PlaneGeometry(.20, .05), E.badge); b.position.set(.43, .80, E.bz - .004); b.rotation.y = Math.PI - E.by; g.add(b);
      const src = geo.index.array, p = geo.attributes.position.array, ix = []; for (let i = 0; i < src.length; i += 3) if (Math.max(p[src[i] * 3 + 1], p[src[i + 1] * 3 + 1], p[src[i + 2] * 3 + 1]) > .97) ix.push(src[i], src[i + 1], src[i + 2]); const q = new THREE.BufferGeometry(); q.setAttribute('position', geo.attributes.position); q.setAttribute('normal', geo.attributes.normal); q.setIndex(ix); q.boundingSphere = geo.boundingSphere;
      this.glass = patch(new THREE.MeshPhysicalMaterial({ color: 0x0c1416, roughness: .03, transparent: true, opacity: .42, envMapIntensity: 1.5, depthWrite: false }), this.lv, [['map_fragment', 'kMask(); if(kA.r<=.5) discard; if(vO.z>.15&&abs(vO.x)<.62) diffuseColor.a*=.55; diffuseColor.a=mix(diffuseColor.a,1.,kA.g);']], 'G'); const e = new THREE.Mesh(q, this.glass); e.renderOrder = 4; g.add(e); }
  }
  lights({ low, brake, rev, left, right, b }) { const v = this.lv.value; v[0] = low ? 9 : .2; v[1] = low ? 2.4 : 1.2; v[2] = low ? 2.8 : .10; v[3] = brake ? 7 : low ? .5 : .03; v[4] = rev ? 3 : .02; v[5] = left && b ? 2.6 : .02; v[6] = right && b ? 2.6 : .02; }
}
