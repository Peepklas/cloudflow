#!/usr/bin/env node
// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// La forma «Red» pone cada carpeta en su isla. Aquí se arman cientos de mapas inventados, de todos los tamaños y en lienzos anchos, altos y chicos,
// y se comprueba que ninguna zona pise a otra ni al título de otra, que cada nota quede dentro de la suya, que el dibujo salga igual cada vez y que nada se mueva solo.
//   node pruebas/red.js
const fs = require('fs'), path = require('path'), RAIZ = path.join(__dirname, '..');
global.window = global; global.Path2D = class { ellipse() {} moveTo() {} lineTo() {} bezierCurveTo() {} quadraticCurveTo() {} arc() {} closePath() {} rect() {} };
const corre = f => (0, eval)(fs.readFileSync(path.join(RAIZ, 'app', f), 'utf8'));
corre('idioma.js'); corre('formas.js');
const { acomodar, empuje } = Formas, ANCHO = 1.25, ORLA = 9;          // las mismas medidas que usa formas.js
let s = 20261228; const azar = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
let mal = 0, van = 0, lento = 0; const di = (que, ...mas) => { mal++; console.log('  MAL   ' + que, ...mas.map(x => JSON.stringify(x))); };

/** Un mapa inventado: carpetas de tantas notas, con enlaces al azar dentro de cada una y entre ellas. */
function mapa(tams, enlaces) {
  const N = [], L = []; tams.forEach((n, k) => { const nombre = k === tams.length - 1 && azar() < .3 ? '' : 'Carpeta ' + 'x'.repeat(Math.floor(azar() * 14)) + k; for (let i = 0; i < n; i++) N.push({ id: `c${k}n${i}`, nombre: 'nota', grupo: nombre, fg: nombre ? k : 99, vecinos: new Set() }); });
  for (let i = 0; i < enlaces; i++) { const a = N[Math.floor(azar() * N.length)], b = N[Math.floor(azar() * N.length)]; if (a !== b && !a.vecinos.has(b)) { a.vecinos.add(b); b.vecinos.add(a); L.push({ a, b }); } }
  for (const n of N) n.r = 3.2 + Math.sqrt(n.vecinos.size) * 1.75; return [N, L];
}
function revisa(tams, enlaces, lado, sitio, que) {
  const semilla = s, [N, L] = mapa(tams, enlaces), t0 = performance.now(), plan = acomodar('red', 'rectas', N, L, { lado, sitio }), gs = plan.gs; lento = Math.max(lento, performance.now() - t0); van++;
  const caso = [que, tams, +lado.toFixed(2), sitio && sitio.map(Math.round)];
  if (N.some(n => !isFinite(n.x + n.y))) return di('hay notas sin lugar', caso);
  if (N.some(n => Math.hypot(n.x / ANCHO - n.g.hx, n.y - n.g.hy) > n.g.hr - n.r + .5)) di('una nota quedó fuera de su zona', caso);
  for (let i = 0; i < gs.length; i++) for (let j = 0; j < gs.length; j++) if (i !== j) {
    const a = gs[i], b = gs[j], hx = b.hx - a.hx, hy = b.hy - a.hy, B = b.cap;
    if (i < j && Math.hypot(hx, hy) < a.hr + b.hr + 2 * ORLA - .5) di('dos zonas se pisan', caso, [a.notas.length, b.notas.length]);
    if (B && !plan.justos && Math.hypot(Math.max(hx - B[1], Math.min(hx + B[1], 0)), hy + B[0]) < a.hr + ORLA + B[2] - 1) di('una zona pisa el título de otra', caso, [a.notas.length, b.notas.length]);
  }
  if ((plan.capas || []).length !== (gs.length > 1 ? gs.length : 0)) di('no hay una zona por carpeta', caso);
  // el mismo mapa da el mismo dibujo
  s = semilla; const [N2, L2] = mapa(tams, enlaces); acomodar('red', 'rectas', N2, L2, { lado, sitio }); if (N.some((n, i) => n.x !== N2[i].x || n.y !== N2[i].y)) di('el dibujo no sale igual cada vez', caso);
  // si nada cambió, cada nota sigue donde estaba
  const donde = N.map(n => [n.x, n.y]); acomodar('red', 'rectas', N, L, { lado, sitio }); if (N.some((n, i) => n.x !== donde[i][0] || n.y !== donde[i][1])) di('al volver a acomodar sin cambios, las notas se movieron', caso);
  // y nada se mueve solo: unos pasos de empuje, como cuando alguien arrastra, dejan todo en su sitio (las islas muy grandes no alcanzan a quedarse quietas: no se miden)
  if (Math.max(...tams) <= 40) { for (let i = 0, al = .5; i < 40; i++, al *= .95) empuje(N, L, lado, al, null); const salto = Math.max(...N.map((n, i) => Math.hypot(n.x - donde[i][0], n.y - donde[i][1]))); if (salto > 2.5) di('las notas se mueven solas', caso, +salto.toFixed(1)); }
}

revisa([1], 0, 1.6, [900, 600, 1], 'una nota'); revisa([2], 1, 1.6, [900, 600, 1], 'dos notas'); revisa([30], 45, 1.5, [900, 600, 1], 'sin carpetas'); revisa([1, 1, 1, 1], 0, 1.5, [900, 600, 1], 'cuatro carpetas de una nota');
revisa([3, 50, 22, 14, 9, 2, 6, 4, 2, 2, 3, 5, 7, 12, 11], 0, 2.2, [940, 400, 1], 'quince cerebros en la portada');
for (let v = 0; v < 260; v++) {
  const k = 2 + Math.floor(azar() * 19), tams = Array.from({ length: k }, () => 1 + Math.floor(azar() * azar() * 40)), total = tams.reduce((a, b) => a + b, 0), que = azar();
  const sitio = que < .25 ? [290, 300 + azar() * 300, 1] : que < .5 ? [600 + azar() * 500, 250 + azar() * 500, 1 + (azar() < .3 ? .3 : 0)] : que < .6 ? null : [900 + azar() * 300, 500 + azar() * 200, 1];
  revisa(tams, Math.floor(azar() * total * 1.5), sitio ? sitio[0] / sitio[1] : .6 + azar() * 1.4, sitio, 'al azar ' + v);
}
revisa([450, 30, 12], 700, 1.5, [1000, 650, 1], 'una carpeta enorme');
if (lento > 4000) di(`un mapa demoró ${Math.round(lento)} ms en acomodarse`);
console.log(`${van} mapas en forma de red (el más lento, ${Math.round(lento)} ms). FALLAS: ${mal || 'ninguna'}`);
process.exit(mal ? 1 : 0);
