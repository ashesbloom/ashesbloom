import * as THREE from "three";
export { THREE };
export const PAL = { void: 0x04070b, phos: 0x35f08a, soft: 0x8ff7bf, mid: 0x1e9c5c, dim: 0x0f5c33, iris: 0xe86a24, cool: 0x2fa8e0 };
export function rng(s) { return () => { s |= 0; s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));

/* ---------- the cat, as a smooth signed distance field ---------- */
const V = (x, y, z) => [x, y, z];
const ell = (c, r) => (p) => { const x = (p[0] - c[0]) / r[0], y = (p[1] - c[1]) / r[1], z = (p[2] - c[2]) / r[2]; const k0 = Math.hypot(x, y, z), k1 = Math.hypot(x / r[0], y / r[1], z / r[2]); return k1 ? (k0 * (k0 - 1)) / k1 : -Math.min(...r); };
const cap = (a, b, ra, rb, fz = 1) => (p) => { const q = [p[0], p[1], (p[2] - a[2]) * fz + a[2]]; const ba = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], pa = [q[0] - a[0], q[1] - a[1], q[2] - a[2]]; const h = clamp((pa[0] * ba[0] + pa[1] * ba[1] + pa[2] * ba[2]) / (ba[0] ** 2 + ba[1] ** 2 + ba[2] ** 2)); return (Math.hypot(pa[0] - ba[0] * h, pa[1] - ba[1] * h, pa[2] - ba[2] * h) - (ra + (rb - ra) * h)) / Math.max(1, fz * .6); };
// part ids: 0 body, 1 head, 2 left ear, 3 right ear, 4 left arm, 5 right arm, 6 tail
const prims = [
  [0, ell(V(0, .1, -.45), V(.98, 1.2, .9))], [0, ell(V(0, .75, -.1), V(.72, .75, .62))],
  [0, ell(V(-.72, -.55, -.15), V(.5, .55, .75))], [0, ell(V(.72, -.55, -.15), V(.5, .55, .75))],
  [1, ell(V(0, 1.95, .12), V(1.02, .84, .82))], [1, ell(V(-.46, 1.68, .42), V(.46, .37, .4))], [1, ell(V(.46, 1.68, .42), V(.46, .37, .4))],
  [1, ell(V(-.14, 1.62, .86), V(.2, .16, .17))], [1, ell(V(.14, 1.62, .86), V(.2, .16, .17))], [1, ell(V(0, 1.44, .74), V(.2, .13, .17))],
  [2, cap(V(-.6, 2.42, .05), V(-.86, 3.2, .02), .37, .03, 1.9)], [3, cap(V(.6, 2.42, .05), V(.86, 3.2, .02), .37, .03, 1.9)],
  [4, cap(V(-.5, .6, .2), V(-.44, -.5, 1.05), .24, .19)], [4, ell(V(-.44, -.58, 1.22), V(.23, .16, .28))],
  [5, cap(V(.5, .6, .2), V(.44, -.5, 1.05), .24, .19)], [5, ell(V(.44, -.58, 1.22), V(.23, .16, .28))],
];
const tail = []; for (let i = 0; i <= 9; i++) { const u = i / 9; tail.push(V(.7 + 1.55 * Math.sin(u * 2.1), -.85 + 2.1 * u * u, -.85 + .75 * Math.sin(u * 2))); }
for (let i = 0; i < 9; i++) prims.push([6, cap(tail[i], tail[i + 1], .2 - i * .006, .2 - (i + 1) * .006)]);
const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; };
function field(p) { let d = 1e9; for (const [, f] of prims) d = smin(d, f(p), .13); return d; }
function partOf(p) { let d = 1e9, id = 0; for (const [i, f] of prims) { const e = f(p); if (e < d) { d = e; id = i; } } return id; }
export const EYES = [V(-.4, 1.98, .8), V(.4, 1.98, .8)];
const st = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export function cat(n, R) {
  const P = [];
  // whiskers
  for (const s of [-1, 1]) for (let k = 0; k < 3; k++) for (let i = 0; i < 260; i++) { const v = R(); P.push({ p: [s * (.5 + v * 1.05), 1.62 + (k - 1) * (.07 + v * .2) - .1 * v * v, .98 - v * .35], n: [0, 0, 1], part: 1, tone: 1.05 - v * .5, kind: 5 }); }
  const boxes = [[V(-1.3, -1.1, -1.4), V(1.3, 1.5, 1.6), .33], [V(-1.15, 1.05, -.8), V(1.15, 3.3, 1.15), .55], [V(.6, -1.15, -1.1), V(2.5, 1.5, .3), .12]];
  while (P.length < n) {
    const r = R(); const b = r < boxes[0][2] ? boxes[0] : r < boxes[0][2] + boxes[1][2] ? boxes[1] : boxes[2];
    let p = [0, 1, 2].map((i) => b[0][i] + R() * (b[1][i] - b[0][i])), g, d;
    if (Math.abs(field(p)) > .5) continue;
    for (let k = 0; k < 6; k++) { d = field(p); const e = .004; g = [0, 1, 2].map((i) => { const q = p.slice(); q[i] += e; return (field(q) - d) / e; }); const l = Math.hypot(...g) || 1; p = p.map((v, i) => v - (d * g[i]) / (l * l)); g = g.map((v) => v / l); }
    if (Math.abs(field(p)) > .02 || p[1] < -1.02) continue;
    const part = partOf(p); let tone = .74, kind = 0; const [x, y, z] = p;
    if (part === 1) {
      const eye = EYES.findIndex((c) => Math.hypot((x - c[0]) / .245, (y - c[1]) / .235) < 1 && z > .35);
      if (eye >= 0) { const c = EYES[eye], q = Math.hypot((x - c[0]) / .245, (y - c[1]) / .235); const pup = Math.hypot((x - c[0]) / .125, (y - c[1]) / .18); const hi = Math.hypot(x - c[0] + .07, y - c[1] - .09); kind = 1 + eye; tone = hi < .062 ? 1.6 : pup < 1 ? .02 : q > .9 ? .05 : 1; }
      else if (Math.hypot(x / .1, (y - 1.76) / .065) < 1 && z > .8) { kind = 3; tone = 1.05; }
      else if (z > .7 && Math.abs(y - 1.55 + .22 * (.2 - Math.abs(Math.abs(x) - .14)) * 1.6) < .02 && Math.abs(x) < .3) tone = .08;
      else { tone = .7 + .42 * st(.55, .2, Math.abs(x) + Math.max(0, y - 1.75) * 1.2) * st(.3, .7, z); if (y > 2.2) tone *= .42 + .58 * st(.035, .08, Math.abs(((Math.abs(x) + .11) % .22) - .11 + 0) ); if (Math.abs(x) > .62 && y < 2.05) tone *= .55 + .45 * st(.02, .06, Math.abs(((y + 5 + Math.abs(x) * .3) % .2) - .1)); }
    } else if (part === 2 || part === 3) { const s = part === 2 ? -1 : 1; const u = clamp((y - 2.42) / .78); const cx = s * (.6 + .26 * u); tone = g[2] > .2 && Math.abs(x - cx) < .19 * (1 - u) ? .3 : .8; }
    else if (part === 6) tone *= .5 + .5 * st(.05, .11, Math.abs(((y * 1.2 + x + 6) % .42) - .21));
    else if (part === 0) tone = Math.abs(x) < .45 && z > .1 ? 1.05 * (1 - .75 * st(.55, 1.05, y)) : .72 * (.55 + .45 * st(.03, .1, Math.abs(((y + 5) % .36) - .18)));
    else if (y < -.35) tone = 1.05;
    if (part >= 1 && part <= 3) p = [p[0] * 1.2, 1.25 + (p[1] - 1.25) * 1.18 - .16, .1 + (p[2] - .1) * 1.14];
    P.push({ p, n: g, part, tone, kind });
  }
  return P;
}
export function laptop(n, R, mark) {
  const P = []; const lean = .3; const lidAt = (u, v, off = 0) => { const y = -.98 + v * 1.42 * Math.cos(lean), z = 2.0 + v * 1.42 * Math.sin(lean) + off; return [u, y, z]; };
  const nl = [0, -Math.sin(lean), Math.cos(lean)];
  while (P.length < n) {
    const r = R();
    if (r < .72) { const u = (R() * 2 - 1) * 1.2, v = R(); const m = Math.hypot(u, (v - .52) * 1.42) < .5; const edge = Math.min(1.2 - Math.abs(u), v * 1.42, (1 - v) * 1.42) < .045; if (m && !edge && R() < .8) continue; P.push({ p: lidAt(u, v), n: nl, part: 7, tone: edge ? 1.0 : .2, kind: edge ? 5 : 0 }); }
    else if (r < .82) { const u = (R() * 2 - 1) * 1.2; P.push({ p: [u, -1.0, 1.0 + R() * 1.0], n: [0, 1, 0], part: 7, tone: .5, kind: 0 }); }
    else { const q = mark[(R() * mark.length) | 0]; const lens = R() < .22; const a = R() * 6.283, l = Math.sqrt(R()) * .13; P.push({ p: lidAt(lens ? Math.cos(a) * l : q[0] * .42, .52 + (lens ? Math.sin(a) * l : q[1] * .42) / 1.42, .02), n: nl, part: 7, tone: 1.2, kind: lens ? 4 : 5 }); }
  }
  return P;
}
/* the LocalLens mark given depth: a domed brain around a barrel lens */
export function brainLens(n, R, mark) {
  const P = [];
  while (P.length < n) {
    const r = R();
    if (r < .62) { const q = mark[(R() * mark.length) | 0]; const rr = Math.min(1, Math.hypot(q[0], q[1])); const s = R() < .72 ? 1 : -1; const z = s * .62 * Math.sqrt(Math.max(0, 1 - rr * rr * .92)); const j = () => (R() - .5) * .012; P.push({ p: [q[0] + j(), q[1] + j(), z + (R() - .5) * .07], n: [q[0] * .7, q[1] * .7, s], part: 8, tone: s > 0 ? 1 : .45, kind: 5 }); }
    else { const a = R() * 6.28318; const k = R(); let rad, z, tone = 1, kind = 5, nn = [0, 0, 1];
      if (k < .26) { rad = .33; z = .15 + R() * .6; nn = [Math.cos(a), Math.sin(a), .2]; tone = Math.abs(((z * 12) % 1) - .5) < .2 ? .3 : .85; }
      else if (k < .42) { rad = .29 + R() * .045; z = .75; tone = 1.25; }
      else if (k < .82) { rad = Math.sqrt(R()) * .27; const bl = ((a * 7) / 6.28318 + rad * 5.2) % 1; z = .66 - rad * .15; kind = 4; if (rad < .1) { kind = 6; tone = .02; } else tone = bl < .09 ? .1 : .55 + .55 * bl; }
      else { rad = Math.sqrt(R()) * .09; z = .69; kind = 6; const h = Math.hypot(Math.cos(a) * rad + .035, Math.sin(a) * rad - .035); tone = h < .03 ? 1.6 : .12; }
      P.push({ p: [Math.cos(a) * rad, Math.sin(a) * rad, z], n: nn, part: 9, tone, kind }); }
  }
  return P;
}
export const NOISE = `
vec3 h3(vec3 p){p=vec3(dot(p,vec3(127.1,311.7,74.7)),dot(p,vec3(269.5,183.3,246.1)),dot(p,vec3(113.5,271.9,124.6)));return fract(sin(p)*43758.5453)*2.-1.;}
vec3 sw(vec3 p,float t){return vec3(sin(p.y*1.7+t)+cos(p.z*2.3-t*.7),sin(p.z*1.9+t*1.1)+cos(p.x*2.1+t*.6),sin(p.x*1.6-t)+cos(p.y*2.4+t*.8))*.5;}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
`;
export const FRAG = `precision highp float;varying vec3 vC;varying float vS;void main(){vec2 q=gl_PointCoord*2.-1.;float r=length(q)*vS;float a=1.-smoothstep(vS-1.1,vS,r);if(a<.35)discard;gl_FragColor=vec4(vC,1.);}`;
