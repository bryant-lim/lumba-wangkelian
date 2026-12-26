#!/usr/bin/env python3
"""Bring the newest Lumba Jerai into this game.

    python3 tools/sync.py            fetch the latest lumba-jerai, apply the Wang Kelian patches, stamp file versions
    python3 tools/sync.py --check    only say whether lumba-jerai has commits this game does not have yet
    python3 tools/sync.py --from DIR use a local checkout instead of fetching

Shared files (index.html, style.css, most of js/) are generated here: do not edit them by hand, edit the patches below.
Written for this game and never touched by the sync: js/place.js, js/axia.js, data/road.json, data/terrain.json, data/axia.json,
js/iswara.js, data/iswara.json, manifest.webmanifest, icons/.
Every patch must match the exact number of times given. If upstream moves something, this stops and changes nothing.
"""
import hashlib, json, pathlib, re, subprocess, sys, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
UP, URL = ROOT / 'tools/.upstream', 'https://github.com/bryant-lim/lumba-jerai'
LOCK = ROOT / 'upstream.json'
OWN = {'js/place.js', 'js/axia.js', 'js/iswara.js'}
WEATHER = 'https://api.open-meteo.com/v1/forecast?latitude=6.666&longitude=100.201&elevation=290&hourly=temperature_2m,relative_humidity_2m,precipitation,weather_code,cloud_cover,visibility,wind_speed_10m&forecast_days=7&timezone=Asia%2FKuala_Lumpur'
git = lambda *a, cwd=None: subprocess.run(['git', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

# (old, new) or (old, new, count). CUT(start, end, new) replaces from start up to, not including, end.
class CUT:
    def __init__(s, a, b, new=''): s.a, s.b, s.new = a, b, new
# value noise for close-up tarmac: unlike the noise texture it never repeats, so there is no visible grid
GRAIN = 'float hg(vec2 p){ p=fract(p*vec2(.1031,.1030)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x*7.13); } float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hg(i),hg(i+vec2(1.,0.)),f.x),mix(hg(i+vec2(0.,1.)),hg(i+vec2(1.,1.)),f.x),f.y); }'
P = {
'index.html': [
    ('icons/bezza-180.png', 'icons/icon-180.png'), ('icons/bezza-192.png', 'icons/icon-192.png'),   # this game keeps its own Saga icon
    ('Lumba Jerai', 'Lumba Wang Kelian', 4),
    CUT('<meta name="claude:search"', '<meta name="viewport"', '<meta name="description" content="A 3D driving and touge racing game on the real road from Kaki Bukit over the Wang Kelian View Point to the Thai border in Perlis, Malaysia, driven in a Proton Saga Iswara. Time trials, downhill races, free roam, drift mode, Self Drive, live weather, English and Bahasa Melayu.">\n'),
    ('12 km of real road, from Guar Chempedak at 21 m to the summit at 1,177 m.', '12 km of real mountain road in Perlis, from Kaki Bukit over the View Point to the Thai border.'),
],
'style.css': [('#menu header{padding:14px 24px 6px}', '#menu header{padding:14px 24px 6px}#menu h1{font-size:26px}'), ('#menu h1{font-size:25px}', '#menu h1{font-size:21px}'), ('#menu h1{font-size:23px}', '#menu h1{font-size:17px}#menu #fs{font-size:14px;padding:0 4px;white-space:nowrap}')],   # the longer title fits on two lines on a phone held sideways
'js/atmos.js': [
    ('lat = 5.79, lon = 100.43', 'lat = 6.67, lon = 100.20'),
    ('k: .011, base: 560, top: 1350', 'k: .009, base: 170, top: 430'), ('k: .02, base: 330, top: 620', 'k: .02, base: 110, top: 245'),
    ('k: .0045, base: 800, top: 1500', 'k: .0045, base: 420, top: 1100'), ('k: .006, base: 680, top: 1500', 'k: .006, base: 360, top: 1100'), ('k: .007, base: 600, top: 1500', 'k: .007, base: 330, top: 1100'),
    ("w.base = 780; w.top = 1400; w.n = w.n + ', summit in cloud';", "w.base = 280; w.top = 560; w.n = w.n + ', summit in cloud';"),
    ('cam.y > 1090', 'cam.y > 285'),
],
'js/world.js': [
    ('real SRTM-derived terrain, the real Jalan Gunung Jerai alignment,', 'real SRTM-derived terrain, the real Kaki Bukit to Wang Kelian road,'),
    CUT('export const DOWN_END', 'export const LIFT', "import { ZONES, PLAZA, LAMPS, WARN, END, VP, mountain, noPole, floorAt, FLOOR_GLSL, prepare, pad, laneGap, buildPlace, finishes } from './place.js';\nexport { ZONES };\n\n"),
    ('v = 1 - smooth(950, 1150, s)', 'v = 1 - mountain(s)'), ('let l = 4.15 + v * 1.7,', 'let l = 4.15 + v * .45,'), ("wl - (vil > .5 ? 2.4 : .7)", "wl - (vil > .5 ? .95 : .7)"), ("wr - (vil > .5 ? 2.4 : .7)", "wr - (vil > .5 ? .95 : .7)"),
    ('clamp(lit*(1.-vil*.6)*.9+scat*.9,0.,1.)', 'clamp(lit*(1.-vil*.8)*.62+scat*.8,0.,1.)'), ('smoothstep(.75,.0,ed+ (n2.g-.5)*.9+(n1.r-.5)*.9)', 'smoothstep(.28,-.40,ed+ (n2.g-.5)*.7+(n1.r-.5)*.7)'), ('vil = 1 - smooth(980, 1080, s)', 'vil = 1 - mountain(s)'),
    ('this.makeIndex(); this.t = {};', 'this.makeIndex(); this.t = {}; prepare(road, this);'),
    ('const m = smooth(12, 60, h); if (m > 0)', 'const f0 = floorAt(z), m = smooth(f0 - 14, f0 + 34, h); if (m > 0)'),
    ('if (out) { out.e = e;', 'h = pad(x, z, h, e); if (out) { out.v = Math.min(e, laneGap()); out.e = e;'), ('H[j * W2 + i] = h; E[j * W2 + i] = o.e;', 'H[j * W2 + i] = h; E[j * W2 + i] = o.v;'), ('smoothstep(3.4,.4,vE)*.55', 'smoothstep(4.2,.6,vE)*.85'),
    ('float low=1.-smoothstep(14.,34.,vW.y+c.r*8.);', 'float flr=${FLOOR_GLSL}; float low=1.-smoothstep(flr-10.,flr+10.,vW.y+c.r*8.);'),
    ('col=mix(col,rock,cliff*.7*smoothstep(.45,.6,b.g));', 'col=mix(col,rock*vec3(1.5,1.46,1.38),cliff*.85*smoothstep(.36,.54,b.g));'),  # limestone
    ('if (can && h > 24)', 'if (can && h > floorAt(z) - 4)'),
    ('col=mix(col,vec3(.66,.43,.06),edg*.8*(1.-vil));', 'col=mix(col,vec3(.80,.80,.78),edg*mix(.85,.3,vil));'),   # white edge lines, nearly worn away on the flat
    ('vec3 col=mix(vec3(.030,.030,.032),vec3(.66,.43,.045),st);', 'vec3 col=mix(vec3(.21,.20,.185),vec3(.31,.30,.28),st);'),  # plain concrete edge
    ('diffuseColor.rgb=col*vR.z;`);', 'col=mix(col,mix(vec3(.075,.125,.028),vec3(.17,.20,.06),n.g)*mix(1.,.62,uWet),vR.w*.92); diffuseColor.rgb=col*vR.z;`);'), ('kR.push(v, s + q2 * 1.2, 1, 0)', 'kR.push(v, s + q2 * 1.2, 1, vil)'),  # grass verge on the flat
    ('vec3 paddy=mix(vec3(.13,.21,.045),vec3(.27,.26,.09),smoothstep(.35,.7,fh));', 'vec3 paddy=mix(vec3(.15,.30,.035),vec3(.25,.33,.06),smoothstep(.35,.8,fh));'), ('col=mix(col,mix(paddy,grass,near)', 'col=mix(col,mix(paddy,grass,smoothstep(9.,3.,vE))'),  # padi up to the verge
    ("c.fillStyle = '#0a5c36'; c.fillRect(48, 0, 160, 74);", "c.fillStyle = '#1560a8'; c.fillRect(48, 0, 160, 74);"),
    ('par = vil > .5 ? .16 : lerp(.24, .66, smooth(1.2, -1.2, low))', 'par = vil > .5 ? .08 : .15'),
    ('s - last > 9 && s > 1100', 's - last > 9 && mountain(s) > .5'), ("ctr('252'", "ctr('226'"), ("'16%'", "'15%'"),
    CUT("  [[1130, 'rhorn']", "  const M = new THREE.Matrix4(), Q", "  WARN.forEach(([s, k]) => sign(k, s, -(road.at(s, o).wl + .7), 1, .8, 2.2));\n"),
    ('for (let s = 60; s < road.len - 40; s += 46) {', 'for (let s = 60; s < road.len - 40; s += 46) { if (noPole(s)) { pv = null; continue; }'),
    ('if (road.drop[sd][i] > 1.5', 'if (mountain(s) > .5 && !noPole(s) && road.drop[sd][i] > 1.5'),
    ('up2 = q1.s > 8000', 'up2 = false'),
    CUT('  // Forestry museum:', '  const wm = U({ map: wallT', ''),
    ("arch(60, [['JALAN GUNUNG JERAI', 62], ['Selamat datang  ·  Laluan 252  ·  12 km ke puncak', 30]], '#0a5c36'); arch(12000, [['PUNCAK GUNUNG JERAI', 62], ['1,177 m di jalan  ·  Tahniah!', 34]], '#1d3f91');",
     "arch(60, [['KAKI BUKIT', 52], ['Laluan 226  ·  View Point 5 km  ·  Wang Kelian 9 km', 27]], '#1560a8'); arch(END, [['SEMPADAN MALAYSIA–THAILAND', 46], ['Wang Kelian, Perlis  ·  Tahniah!', 28]], '#1d3f91');"),
    CUT('  // downhill finish: a chequered line', '  const ln = (s) =>', '  const fins = finishes(road, grp, U), wave = buildPlace({ road, ter, grp, clear, q, boardTex });\n'),
    ('ln(60); ln(12000);', 'ln(60);'),
    ('of [[80, 1080], [9480, 9760], [11900, 12050]])', 'of LAMPS)'),
    ('return { group: grp, clear, fin, update(t, night, x, z) {', 'return { group: grp, clear, fins, update(t, night, x, z) { wave(t);'),
    # --- calmer look: neutral tarmac without the repeating grid, softer cracks and paint, less yellow-green on the ground
    ('varying vec4 vR; varying vec3 vW; float gRough; vec3 gN;', 'varying vec4 vR; varying vec3 vW; float gRough; vec3 gN; ' + GRAIN),
    ('n2=texture2D(uNoise,vW.xz*.9), n3=texture2D(uNoise,vW.xz*4.3),', 'n2=texture2D(uNoise,mat2(.88,-.47,.47,.88)*vW.xz*.83+n1.gr*.9), n3=texture2D(uNoise,mat2(.62,-.78,.78,.62)*vW.xz*2.7+n1.rg*2.3+n2.gb*.8),'),
    ('n3.b*(1.-smoothstep(12.,60.,dc))+.5*smoothstep(12.,60.,dc)', 'mix(.5,n3.b,.16*(1.-smoothstep(5.,25.,dc)))'),
    ('col*=1.-crack*.6;', 'col*=1.-crack*.26; float gn=1.-smoothstep(3.,16.,dc); vec2 gv=vec2(0.); if(gn>0.){ gv=vec2(vn(vW.xz*41.),vn(vW.zx*23.+9.))-.5; col*=1.+gn*(gv.x*.27+gv.y*.2); } col=mix(vec3(dot(col,vec3(.3,.59,.11))),col,.3)*vec3(1.04,1.,.93);'),
    ('col=mix(col,vec3(.80,.80,.78),dbl*wear*.92);', 'col=mix(col,vec3(.66,.65,.61)*mix(.82,1.,n2.g),dbl*wear*.92);'),
    ('gN=vec3(n3.r-.5+(n2.r-.5)*.5,0.,n3.g-.5+(n2.g-.5)*.5)*.32*', 'gN=vec3(gv.x,0.,gv.y)*gn*.11*'),
    ('  }; atmos.useEnv(asphalt);', '  }; atmos.useEnv(asphalt); asphalt.onBeforeRender = () => { asphalt.envMapIntensity = .14 + .36 * G.uWet.value; };   // dry tarmac hardly mirrors the sky; wet tarmac still does'),
    ('        gRough=mix(1.,.62,uWet*.8); ', '        col=mix(vec3(dot(col,vec3(.3,.59,.11))),col,.82)*vec3(1.03,.95,.88);\n        gRough=mix(1.,.62,uWet*.8); '),
],
'js/flora.js': [
    ("import { G } from './atmos.js';", "import { G } from './atmos.js';\nimport { floorAt } from './place.js';"),
    ('y < 26 + noise(x * .02, z * .02) * 12', 'y < floorAt(z) - 4 + noise(x * .02, z * .02) * 12'), ('const low = y < 30;', 'const low = y < floorAt(z);'),
    # --- calmer look: leaves less neon, with more light and dark inside each crown
    ("\\n#endif\\n#include <map_fragment>')", "\\n#endif\\n#include <map_fragment>\\n{ float l_=dot(diffuseColor.rgb,vec3(.3,.59,.11)); diffuseColor.rgb=mix(vec3(l_),diffuseColor.rgb,.88)*vec3(.98,.935,.81)*mix(.66,1.25,smoothstep(.02,.16,l_)); }').replace('#include <color_fragment>', '#include <color_fragment>\\n{ float l_=dot(diffuseColor.rgb,vec3(.3,.59,.11)); diffuseColor.rgb=mix(vec3(l_),diffuseColor.rgb,.83)*vec3(.935,.975,.91); }')", 2),
    ('vec3(1.25,1.3,.62)*tl*uSunI*.5', 'vec3(1.15,1.04,.42)*tl*uSunI*.36'), ('vec3(1.25,1.3,.62)*tl*uSunI*.4', 'vec3(1.15,1.04,.42)*tl*uSunI*.28'),
],
'js/full.js': [('Open Lumba Jerai', 'Open Lumba Wang Kelian')],
'js/radio.js': [('so there the game offers a link instead.', 'so there the game only says so.')],
'js/car.js': [
    ("import { Shell } from './shell.js';", "import { Shell } from './shell.js';\nimport { AxiaShell, PLATES as AX_P } from './axia.js';\nimport { IswaraShell, PLATES as IS_P } from './iswara.js';"),
    ("'JERAI 1'", "'SAGA 1'", 2),
    ('W.push({ hub, spin, x, z }); } return W;', 'W.push({ hub, spin, x, z }); } this.shell?.dress?.(W); return W;'),
    # the Iswara has its own cabin and a lower roof: from outside, show that one and only the driver of the modelled cabin
    ('this.skin.visible = !on; this.drv?.seat(!on); }', 'this.skin.visible = !on; this.drv?.seat(!on); if (this.shell instanceof IswaraShell) for (const c of this.body.children) if (c !== this.shell.group && c !== this.skin && !c.isLight && c.type !== "Object3D") { if (c === this.drv?.group) { c.scale.setScalar(on ? .93 : 1); c.position.y = on ? .0 : 0; } else c.visible = !on; } }'),
    ('lerp(-.17, -1.62, u)', 'lerp(-.17, -1.33, u)'), ('box(1.3, .03, .28, 0, 1.03, -1.46, .01)', 'box(1.16, .03, .2, 0, 1.03, -1.35, .01)'),  # the hatchback's tail is shorter
    ('const s = this.shell = new Shell(geo,', 'const PL = geo.iswara ? IS_P : geo.axia ? AX_P : null, s = this.shell = new (geo.iswara ? IswaraShell : geo.axia ? AxiaShell : Shell)(geo,'),
    ('e.position.set(0, i ? .873 : .522, i ? -1.992 : 2.079); if (i) e.rotation.set(-.28, Math.PI, 0', 'if (PL) e.position.set(0, PL[i][0], PL[i][1]); else e.position.set(0, i ? .873 : .522, i ? -1.992 : 2.079); if (i) e.rotation.set(PL ? PL[1][2] : -.28, Math.PI, 0'),
    ('e.position.y = .022;', 'e.position.y = .022; if (this.shell instanceof AxiaShell) { e.scale.z = .885; e.position.z = .19; } else if (this.shell instanceof IswaraShell) { e.scale.z = .96; e.position.z = -.035; }'),
],
'js/physics.js': [
    ('a 1.3 L torque curve through a 4-speed\n// automatic', 'a 1.3 L torque curve through a 5-speed\n// box that shifts for you'),
    ('mass: 1010,', 'mass: 1035,'), ('cgH: .53, front: .61, Iz: 1420, CdA: .63', 'cgH: .52, front: .61, Iz: 1480, CdA: .68'), ('peakNm: 121, peakKW: 70', 'peakNm: 108, peakKW: 56'),
    CUT('const TQ = ', 'const GEARS', 'const TQ = [[0, 0], [700, 62], [1000, 82], [2000, 101], [3000, 108], [4000, 105], [5000, 98], [6000, 89], [6400, 78], [6800, 32], [7200, 0]];  // peaks match the listed 108 Nm / 56 kW of the 1.3\n'),
    CUT('const GEARS = ', 'const torque', 'const GEARS = [3.363, 1.947, 1.285, .939, .777], REV = 3.083, FINAL = 4.02, RED = 6500;   // typical ratios for this gearbox family; not confirmed for the Iswara\n'),
    ('this.gear < 4 &&', 'this.gear < GEARS.length &&'), ('drift ? 3.1 :', 'drift ? 3.4 :'),
    ('[[2.0, .76], [2.0, -.76], [-2.0, .76], [-2.0, -.76]]', '[[2.02, .79], [2.02, -.79], [-2.09, .79], [-2.09, -.79]]'),
],
'js/fsd.js': [
    ('44 / u', '36 / u'), ("shell: k === 'sedan' ? shell : null", 'shell: shell[k]'), ("['KDJ ', 'KEE ', 'PNL ', 'VKB ', 'KFA ']", "['RAA ', 'RAC ', 'KDJ ', 'RAB ', 'PNL ']"),
    ("if (k === 'hatch' && i % 2) b.group.scale.set(1.08, 1.12, 1.0); ", ''),
    ("sedan: new Bezza({ shell }), hatch: new Bezza({ kind: 'hatch' }) }, grey = new Bezza({ shell });", "sedan: new Bezza({ shell: shell.ego }), hatch: new Bezza({ shell: shell.hatch }) }, grey = new Bezza({ shell: shell.sedan });"),
    ('for (const b of [lite.sedan, grey])', 'for (const b of [lite.sedan, lite.hatch, grey])'), ('hatch: flat(lite.hatch, this.oth)', 'hatch: lite.hatch.group.clone()'),
],
'js/i18n.js': [
    ('Open Lumba Jerai from its new icon.', 'Open Lumba Wang Kelian from its new icon.'), ('Buka Lumba Jerai', 'Buka Lumba Wang Kelian'), ('Dipapar pada nombor plat', 'Untuk nombor plat'),
    ('// English is the source text', "import { MS as HERE } from './place.js';\n// English is the source text"), ('export const has =', 'Object.assign(MS, HERE);\nexport const has ='),
],
'js/roast.js': [
    ("The Bezza thanks", "The Iswara thanks"), ("'Bezza ucap", "'Iswara ucap"), ('Sideways to the summit.', 'Sideways over the pass.'), ('Mengiring sampai ke puncak.', 'Mengiring merentas banjaran.'), ('Sideways to the bottom.', 'Sideways to the valley.'), ('Mengiring sampai ke kaki gunung.', 'Mengiring sampai ke lembah.'),
],
'js/ui.js': [
    ("import { CREDIT } from './shell.js';", "import { CREDIT } from './shell.js';\nimport { CREDIT as CAR } from './iswara.js';"),
    ('not affiliated with Perodua, Tesla', 'not affiliated with Proton, Perodua, Tesla'),
    ("import { DOWN_END } from './world.js';", "import { STAGES, STARTS } from './place.js';"),
    CUT('export const STAGES = ', 'export const stageDir', 'export { STAGES, STARTS };\n'), CUT('export const STARTS = ', "const KEY = 'jerai.v1'", ''), ("const KEY = 'jerai.v1'", "const KEY = 'wangkelian.v1'"),
    ("mode: 'trial', stage: 'full'", "mode: 'down', stage: 'full'"),
    ("(stageDir(s) < 0) === (S.mode === 'down')", '(s.m === S.mode)'), ('(stageDir(STAGES[k]) < 0) === d ? k', 'STAGES[k].m === S.mode ? k'),
    ('The Bezza as sold: front-wheel drive, 70 kW, 4-speed automatic.', 'The Iswara as sold: front-wheel drive, 1.3 litre, 56 kW. The five gears shift for you.'), ('Live at Jerai', 'Live at Wang Kelian'),
    ('<p class="note">Car body based on <a', '<p class="note"><span>Your car is based on</span> <a href="${CAR.url}" target="_blank" rel="noopener">${CAR.title}</a> <span>by</span> ${CAR.by}, <a href="${CAR.licence}" target="_blank" rel="noopener">CC BY 4.0</a>, modified.</p><p class="note"><span>Axia in traffic: original model.</span> <span>Bezza in traffic based on</span> <a'),
    ('OpenStreetMap contributors, via Overture Maps.', 'OpenStreetMap contributors.'), ("x.fillText('Lumba Jerai'", "x.fillText('Lumba Wang Kelian'"),
    # --- radio: one press turns it on or off. No box, no link; loudness is the phone's or computer's own volume
    ("if (b.dataset.a === 'radio') this.radioBox(); else this.app.action(b.dataset.a);", "this.app.action(b.dataset.a);"),
    CUT("  // shows the station, or explains", "  relang() {", "  // radio messages: tuning and on are said once per switch-on, not again when the stream catches up\n  radio(s) { if (s === 'off') this.rn = 0; else if (s === 'blocked') this.toast(window.claude?.use ? 'This page is not allowed to play the radio.' : 'The radio did not start. Press again to retry.', 3500); else if (this.rn !== 'on' && this.rn !== s) { this.rn = s; this.toast(s === 'on' ? 'Radio on: Radio Klasik' : 'Tuning in…', s === 'on' ? 2200 : 15000); } }\n"),
    ("import { STATION } from './radio.js';\n", ''),
],
'js/main.js': [
    ('import { Radio, STATION }', 'import { Radio }'), ('this.radio.vol = S.rvol;', 'this.radio.vol = .7;'),
    ("import { shellGeometry } from './shell.js';", "import { shellGeometry } from './shell.js';\nimport { axiaGeometry } from './axia.js';\nimport { loadIswara } from './iswara.js';\nimport { limit, mountain } from './place.js';"),
    ("[rd, td, bz] = await Promise.all([get('data/road.json'), get('data/terrain.json'), get('data/bezza.json')]), geo = Object.fromEntries(bz.map(d => [d.lod, shellGeometry(d)]));", "[rd, td, ax, bz, isw] = await Promise.all([get('data/road.json'), get('data/terrain.json'), get('data/axia.json'), get('data/bezza-lo.json'), get('data/iswara.json')]), geo = await loadIswara(isw), axs = Object.fromEntries(ax.map(d => [d.lod, axiaGeometry(d)])), others = { sedan: shellGeometry(bz[0]), hatch: axs.lo, ego: geo.lo };"),
    ('Building the kampung and resort…', 'Building the villages and the View Point…'), ('Assembling the Bezza…', 'Assembling the Iswara…'),
    ('new Traffic(this.road, sc, q.traffic, q.cars, geo.lo)', 'new Traffic(this.road, sc, q.traffic, q.cars, others)'), ('new Viz(this.road, sc, car, geo.lo)', 'new Viz(this.road, sc, car, others)'),
    ('latitude=5.787&longitude=100.434&elevation=900', 'latitude=6.666&longitude=100.201&elevation=290'),
    ('T: 20.5 + 4.5 *', 'T: 24 + 6 *'), ('r.T : 21.5 + 3.5 *', 'r.T : 26 + 3.5 *'), ('(900 - alt) * .0062', '(290 - alt) * .0062'),
    ("'{h} in Kedah. {w}, {a}°C at the foot and {b}°C at the summit.'", "'{h} in Perlis. {w}, {a}°C in Kaki Bukit and {b}°C at the View Point.'"), ('this.temp(21)', 'this.temp(54)'), ('this.temp(1177)', 'this.temp(291)'),
    ('Jalan Gunung Jerai, Kedah.', 'Jalan Kaki Bukit – Wang Kelian, Perlis.'), ("'JERAI 1'", "'SAGA 1'"),
    ('S.start === 5', '(STARTS[S.start] || STARTS[0])[2] < 0'), ('STARTS[S.start][1]', '(STARTS[S.start] || STARTS[0])[1]'),
    ("this.props.fin.visible = S.mode === 'down' && this.ui.stg === 'dfull';", "for (const b in this.props.fins) this.props.fins[b].visible = S.mode !== 'free' && STAGES[this.ui.stg].b === +b;"),
    ('`jerai.ghost.', '`wangkelian.ghost.'), ('down: this.sd < 0,', "down: this.st.m === 'down',"),
    ('{n} raced down Gunung Jerai ({s}', '{n} raced down from Wang Kelian View Point ({s}'), ('{n} climbed Gunung Jerai ({s}', '{n} raced the Wang Kelian pass ({s}'), ('`lumba-jerai-', '`lumba-wangkelian-'),
    ('Live at Jerai', 'Live at Wang Kelian'), ('(this.el[1] - v.s) / 1000).toFixed(1)', 'Math.abs(this.el[1] - v.s) / 1000).toFixed(1)'),
    ("this.st.b === 12000 ? 'Puncak Jerai' : tl('Finish line')", "tl('Finish line')"),
    ('smooth(900, 1500, v.s) * smooth(1250, 700, v.y) * .8 + .2', 'mountain(v.s) * .8 + .2'), ('lim = v.s < 1100 ? 60 : v.s > 9450 && v.s < 9800 ? 30 : 40', 'lim = limit(v.s)'),
],
}


def patch(name, s, errs):
    for p in P.get(name, []):
        if isinstance(p, CUT):
            i = s.find(p.a); j = s.find(p.b, i + 1)
            if i < 0 or j < 0 or s.count(p.a) != 1: errs.append(f'{name}: cannot find the block {p.a!r} … {p.b!r}'); continue
            s = s[:i] + p.new + s[j:]
        else:
            old, new, n = (*p, 1)[:3]
            if s.count(old) != n: errs.append(f'{name}: expected {n} × {old[:90]!r}, found {s.count(old)}'); continue
            s = s.replace(old, new)
    return s

def main():
    arg = sys.argv[1:]; src = pathlib.Path(arg[arg.index('--from') + 1]).resolve() if '--from' in arg else UP
    if src == UP:
        if not (UP / '.git').exists(): git('clone', '-q', URL, str(UP))
        else: git('fetch', '-q', 'origin', cwd=UP); git('reset', '-q', '--hard', 'origin/HEAD', cwd=UP)
    head = git('rev-parse', 'HEAD', cwd=src); have = json.loads(LOCK.read_text())['commit'] if LOCK.exists() else None
    if '--check' in arg:
        if have == head: print('Up to date with lumba-jerai', head[:7]); return
        print(f'lumba-jerai has moved: {(have or "none")[:7]} -> {head[:7]}'); print(git('log', '--oneline', f'{have}..{head}' if have else '-5', cwd=src)); sys.exit(1)
    errs, out = [], {}
    for f in ['index.html', 'style.css', '.nojekyll', *sorted(p.relative_to(src).as_posix() for p in (src / 'js').glob('*.js'))]:
        if f in OWN: errs.append(f'{f}: upstream now has a file with the same name'); continue
        if (src / f).exists(): out[f] = patch(f, (src / f).read_text(), errs)
    for f in P:
        if f not in out: errs.append(f'{f}: gone from upstream')
    left = [f'{f}: {m}' for f, s in out.items() if f != 'js/i18n.js' for m in re.findall(r'.{0,40}(?:Jerai|JERAI|jerai|Kedah|DOWN_END).{0,40}', s)]
    for l in left: errs.append('text about Gunung Jerai is left: ' + l)
    if errs: sys.exit('Nothing was written. Fix these patches in tools/sync.py:\n  ' + '\n  '.join(errs))
    bez = [{k: v for k, v in d.items()} for d in json.loads((src / 'data/bezza.json').read_text()) if d['lod'] == 'lo']; (ROOT / 'data/bezza-lo.json').write_text(json.dumps(bez, separators=(',', ':')))
    # file versions: one hash over everything, so browsers never mix old and new files
    names = sorted({f for f in out if f.startswith('js/')} | OWN); h = hashlib.sha256()
    for f in names + ['style.css']: h.update((out.get(f) or (ROOT / f).read_text()).encode())
    v = h.hexdigest()[:8]; html = re.sub(r'\?v=[0-9a-f]{8}', f'?v={v}', out['index.html']); m = re.search(r'<script type="importmap">(.*?)</script>', html); im = json.loads(m[1])
    im['imports'] = {k: u for k, u in im['imports'].items() if not k.startswith('./js/')} | {f'./{f}': f'./{f}?v={v}' for f in names}; out['index.html'] = html[:m.start(1)] + json.dumps(im, separators=(',', ':')) + html[m.end(1):]
    for f, s in out.items(): (ROOT / f).parent.mkdir(exist_ok=True); (ROOT / f).write_text(s)
    LOCK.write_text(json.dumps({'repo': URL, 'commit': head, 'subject': git('log', '-1', '--format=%s', cwd=src)}, indent=1) + '\n')
    try:
        H = json.load(urllib.request.urlopen(WEATHER, timeout=20))['hourly']; keys = [('t', 'time'), ('T', 'temperature_2m'), ('rh', 'relative_humidity_2m'), ('p', 'precipitation'), ('wc', 'weather_code'), ('cc', 'cloud_cover'), ('vis', 'visibility'), ('ws', 'wind_speed_10m')]
        (ROOT / 'data/weather.json').write_text(json.dumps([{a: H[b][i] for a, b in keys} for i in range(len(H['time']))], separators=(',', ':'))); print('saved a 7-day forecast')
    except Exception as e:
        w = ROOT / 'data/weather.json'; print('no new forecast:', e); w.exists() or w.write_text('[]')
    print(f'{len(out)} files from lumba-jerai {head[:7]}, version {v}')
main()
