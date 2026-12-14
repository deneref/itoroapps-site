/* The pictures of the light: svet/<tense>….avif, and .webp for Safari before 16. Run once: node tools/risuy.mjs [folder] (needs cwebp, avifenc, ffmpeg). The site only shows them.
   One drawing for every place: the circle of the app, R pixels in the radius. */
import {writeFileSync, mkdirSync, mkdtempSync} from "node:fs";
import {tmpdir} from "node:os";
import {execFileSync} from "node:child_process";
import {dirname} from "node:path";
import {fileURLToPath} from "node:url";
const OUT = process.argv[2] || dirname(fileURLToPath(import.meta.url)) + "/../docs/verbisto/conjugation/svet";
const TMP = mkdtempSync(tmpdir() + "/svet-");
const R = 160, E = 1.4, G = .6; // E: half of the picture, in radii; G: the grain (1.25 was coarser than in the app, and the edge was ragged)
const hex = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16));
const PAL = {pres: ["#FFD9F3", "#EE93EC", "#B845C4", "#FFCFE0"], pret: ["#FFE9B0", "#FFB84C", "#EE7F35", "#FFD2AE"], impf: ["#DCCFFF", "#A183FF", "#6A43EE", "#E3C9FF"],
  perf: ["#CFF7DC", "#4FD0A0", "#0B9A72", "#C4F0E4"], past: ["#FFD6DE", "#FF86A8", "#D22C6E", "#FFCBD3"], fut: ["#D2ECFF", "#6DB2FF", "#2B6BF0", "#BFE3FF"]};
const ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const LX = -Math.abs(Math.cos(-2.25)), LY = Math.sin(-2.25); // where the light comes from: the upper left
const pal = (t, n) => { const p = PAL[t].map(hex); if (n) p[0] = mix(p[0], p[1], .55); return p; };
const ramp = (p, q) => q < -.1 ? mix(p[2], p[1], ss(-1.05, -.1, q)) : mix(p[1], p[0], ss(-.1, .75, q));
const save = (name, x0, x1, y0, y1, r, aq, f) => {
  const W = Math.round((x1 - x0) * r), H = Math.round((y1 - y0) * r), d = Buffer.alloc(W * H * 4); let seed = 7;
  const rnd = () => { seed = (seed + 0x6D2B79F5) | 0; let z = Math.imul(seed ^ seed >>> 15, 1 | seed); z = z + Math.imul(z ^ z >>> 7, 61 | z) ^ z; return ((z ^ z >>> 14) >>> 0) / 4294967296; };
  for (let j = 0, q = 0; j < H; j++) for (let i = 0; i < W; i++, q += 4) {
    const [c, a] = f((i + .5) / r + x0, (j + .5) / r + y0, (rnd() + rnd() - 1) * G); if (a < .002) continue;
    for (let k = 0; k < 3; k++) d[q + k] = Math.max(0, Math.min(255, Math.round(c[k]))); d[q + 3] = Math.round(255 * Math.min(1, a));
  }
  const tmp = `${TMP}/${name}.pam`;
  writeFileSync(tmp, Buffer.concat([Buffer.from(`P7\nWIDTH ${W}\nHEIGHT ${H}\nDEPTH 4\nMAXVAL 255\nTUPLTYPE RGB_ALPHA\nENDHDR\n`), d]));
  execFileSync("cwebp", ["-quiet", "-q", "78", "-alpha_q", aq, "-m", "6", tmp, "-o", `${OUT}/${name}.webp`]);
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", tmp, `${TMP}/${name}.png`]);
  execFileSync("avifenc", ["-q", aq > 60 ? "75" : "60", "--qalpha", aq > 60 ? "80" : "65", "-s", "4", "-y", "444", `${TMP}/${name}.png`, `${OUT}/${name}.avif`], {stdio: "ignore"});
};
const krug = (name, t, night, b) => { const p = pal(t, night); save(name, -E, E, -E, E, R, 60, (x, y, n) => {
  const v = -(x * LX + y * LY), e = .022 + b + .34 * ss(-.1, 1.1, v);
  return [ramp(p, v + n * .16), (1 - ss(1 - e, 1 + e * (b ? .9 : .5), Math.hypot(x, y) + n * .006)) * (1 - ss(.22, 1.12, v + n * .12) * .95)]; }); };
const L = 121 / 48;
const sled = (name, night) => { const p = pal("perf", night); save(name, -E, L + E, -E, E, R, 60, (x, y, n) => {
  const cx = Math.max(0, Math.min(L, x)), u = (x + 1) / (L + 2), w = -((x - cx) * LX * .35 + y * LY * 1.1), e = .03 + .34 * ss(-.3, 1, w);
  return [ramp(p, w + n * .16 + .35 * u), (1 - ss(1 - e, 1 + e * .5, Math.hypot(x - cx, y) + n * .006)) * (1 - ss(.1, 1, w + n * .12) * .93) * (1 - .9 * ss(.1, .95, u + n * .06))]; }); };
// the glow: the same light as in the circle, it melts the same way, to the lower right, and has no lower edge of its own.
// On the page it has no upper edge either; on the dark band it reaches the edge, as on the app's card
const vozduh = (name, t, night, sh, polosa) => { const c = pal(t, night)[night ? 2 : 3]; save(name, -5.5, 4.5, -1.8, 1.8, 40, 100, (x, y) => {
  let a = 0; for (const [d, o] of sh) a = Math.max(a, Math.sqrt(o) * Math.exp(-Math.pow(Math.hypot((x - d) * .7, y + .25) / 1.75, 2)) * (1 - ss(.2, 1.9, -((x - d) * LX + y * LY))));
  return [c, a * (1 - ss(.1, 1.7, y)) * ss(-5.5, -4, x) * (1 - ss(2.8, 4.4, x)) * (polosa ? 1 : ss(-1.22, -.35, y)) * (night ? .26 : .85)]; }); };
const AIR = {pres: [[0, 1], [-.75, .46], [.75, .46], [-1.5, .26], [1.5, .26]], pret: [[0, 1]], impf: [[0, .79], [-25 / 48, .64], [-50 / 48, .49], [-75 / 48, .34]], perf: [[0, 1]], past: [[0, 1], [88 / 48, .32]], fut: [[0, 1]]};
const SOFT = {pres: [0, .02, .05], pret: [0], impf: [0, .03, .06, .09], past: [0, .14], fut: [0]};
mkdirSync(OUT, {recursive: true});
for (const night of [false, true]) {
  const z = night ? "-n" : "";
  for (const t in SOFT) SOFT[t].forEach((b, i) => krug(t + (i || "") + z, t, night, b));
  sled("perf" + z, night);
  if (night) vozduh("pret-p", "pret", true, AIR.pret, true); // the dark band is always the preterite
  for (const t in AIR) { vozduh(`${t}-a${z}`, t, night, AIR[t]); }
}
