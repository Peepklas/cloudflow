// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Formas del mapa: dónde va cada nota, qué se dibuja detrás y por dónde pasan las líneas.
//   planas:   n.x, n.y en unidades propias
//   cerebros: n.x (derecha), n.y (adelante), n.z (arriba) en milímetros, y la normal n.nx, n.ny, n.nz
{
const { PI, cos, sin, abs, min, max, sqrt, hypot, floor, round, ceil } = Math, TAU = PI * 2;
const M = 14;                                    // puntos que tiene cada línea entre dos notas
const CENTRO = [0, -18, 12];
const semilla = s => { let x = 2166136261; for (const c of s) x = Math.imul(x ^ c.charCodeAt(0), 16777619); return (x >>> 0) / 4294967296; };
const azar = s => { let x = floor(semilla(s) * 4294967295) || 1; return () => { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; return (x >>> 0) / 4294967296; }; };

const FORMAS = T.tabla({
  red: { nombre: 'Red', lineas: 'rectas' },
  cerebro: { nombre: 'Cerebro', lineas: 'curvas', cuerpo: 'pliegues' },
  capas: { nombre: 'Capas', lineas: 'curvas', cuerpo: 'capas' },
  cortes: { nombre: 'Cortes', lineas: 'curvas', cuerpo: 'cortes' },
  malla: { nombre: 'Malla', lineas: 'rectas', cuerpo: 'malla' },
  nube: { nombre: 'Nube', lineas: 'curvas', cuerpo: 'puntos' },
  neurona: { nombre: 'Neurona', lineas: 'curvas', rama: .3 },
  arbol: { nombre: 'Árbol', lineas: 'curvas', rama: .001 },
  circulo: { nombre: 'Círculo', lineas: 'fibras', color: true },
  arcos: { nombre: 'Arcos', lineas: 'curvas', color: true },
}, 'nombre');
const LINEAS = T.tabla({ rectas: 'Rectas', curvas: 'Curvas', fibras: 'Fibras', circuito: 'Circuito', punteadas: 'Puntos' });

function grupos(N) {
  const m = new Map();
  for (const n of N) { let g = m.get(n.grupo); if (!g) m.set(n.grupo, g = { nombre: n.grupo, notas: [], fg: n.fg ?? 99, ancla: n.ancla }); g.notas.push(n); n.g = g; }
  return [...m.values()].sort((a, b) => a.fg - b.fg).map((g, i) => (g.i = i, g));
}
const porLazos = (a, b) => b.vecinos.size - a.vecinos.size || (a.id < b.id ? -1 : 1);

// ---------------------------------------------------------------- red: cada carpeta es una isla; adentro las notas se repelen y los enlaces las juntan
const ANCHO = 1.25, AIRE = 24, FIRME = 1.5, ORLA = 9;      // las islas van algo más anchas que altas, porque los nombres se escriben de lado; el aire entre dos islas; cuánto tira cada isla de sus notas; cuánto sobresale su zona de color
const titulada = g => !!g.nombre && g.notas.length > 1, medioTitulo = g => g.nombre.length * 4.1 + 4;      // qué islas llevan título y la mitad de lo que mide, en puntos de pantalla
/** Un paso, en medidas sin estirar: las notas de una isla se repelen, sus enlaces las juntan y cada una vuelve hacia el centro de la suya. Las de otra isla solo se hacen a un lado si se tocan.
 *  Devuelve cuánto se movió la que más se movió: cuando es casi nada, la isla ya está en su sitio. */
function paso(N, lazos, al, cogido) {
  const n = N.length; let mas = 0;
  for (let i = 0; i < n; i++) {
    const a = N[i], g = a.g;
    for (let j = i + 1; j < n; j++) {
      const b = N[j], m = a.r + b.r + 13, otra = b.g !== g; let x = a.x - b.x, y = a.y - b.y, d2 = x * x + y * y;
      if (otra && d2 > m * m) continue;
      if (d2 < 1) { x = semilla(a.id) - .5; y = semilla(b.id) - .5; d2 = 1; }
      const f = (otra ? 0 : al * 950 / d2) + (d2 < m * m ? (m / sqrt(d2) - 1) * .35 : 0);
      a.vx += x * f; a.vy += y * f; b.vx -= x * f; b.vy -= y * f;
    }
    a.vx += (g.hx - a.x) * FIRME * al / g.e; a.vy += (g.hy - a.y) * FIRME * al * g.e;
  }
  for (const { a, b } of lazos) {
    if (a.g !== b.g) continue;
    const x = b.x - a.x, y = b.y - a.y, d = sqrt(x * x + y * y) || 1, f = (d - 52) / d * al * .275 / min(a.vecinos.size, b.vecinos.size);          // tira igual de las dos puntas: así la isla no se pone a girar sola
    a.vx += x * f; a.vy += y * f; b.vx -= x * f; b.vy -= y * f;
  }
  for (const a of N) { if (a === cogido) { a.vx = a.vy = 0; continue; } a.vx *= .6; a.vy *= .6; a.x += a.vx; a.y += a.vy; const v = abs(a.vx) + abs(a.vy); if (v > mas) mas = v; }
  return mas;
}
/** Lo mismo, con las notas ya puestas en el mapa: para cuando alguien arrastra una. Se le pasan las notas de una isla con sus enlaces, o todas. */
function empuje(N, lazos, lado, al, cogido) { for (const a of N) a.x /= ANCHO; paso(N, lazos, al, cogido); for (const a of N) a.x *= ANCHO; }
/** Las islas se acomodan como monedas sobre una mesa: buscan el centro y a las que más enlazan, sin pisarse. Parten en espiral, primero la que más enlaza.
 *  Cada isla es un círculo (g.hr) y, si lleva título, una cápsula echada encima que le guarda el sitio (g.cap: a qué altura va, la mitad de su largo y su radio). */
function empacar(gs, lazos, L) {
  const k = gs.length, W = new Map, peso = gs.map(() => 0); let tope = 1;
  for (const { a, b } of lazos) if (a.g !== b.g) { const i = min(a.g.i, b.g.i), j = max(a.g.i, b.g.i), c = i * k + j, v = (W.get(c) || 0) + 1; W.set(c, v); tope = max(tope, v); peso[i]++; peso[j]++; }
  const masa = g => g.hr * g.hr + 100, c0 = sqrt(gs.reduce((s, g) => s + (g.hr + AIRE / 2) ** 2, 0) / k) * 1.15;
  [...gs].sort((a, b) => peso[b.i] - peso[a.i] || b.hr - a.hr || a.i - b.i).forEach((g, i) => { const r = c0 * sqrt(i), t = i * 2.39996 - 2.2; g.hx = cos(t) * r * sqrt(L); g.hy = sin(t) * r / sqrt(L); });
  let peor, nx, ny; const junto = ORLA + 4, prueba = (x, y, m) => { let d = hypot(x, y); if (d >= m) return; if (d < .01) { x = 1; y = 0; d = 1; } if (m - d > peor) { peor = m - d; nx = x / d; ny = y / d; } };
  const choque = (veces, parejo) => {
    let queda = 0;
    for (let p = 0; p < veces; p++) for (let i = (queda = 0); i < k; i++) for (let j = i + 1; j < k; j++) {
      const a = gs[i], b = gs[j], hx = b.hx - a.hx, hy = b.hy - a.hy, lejos = a.ext + b.ext + AIRE; if (abs(hx) > lejos || abs(hy) > lejos) continue;
      const A = a.cap, B = b.cap; peor = 0;
      prueba(hx, hy, a.hr + b.hr + AIRE);
      if (B) prueba(max(hx - B[1], min(hx + B[1], 0)), hy + B[0], a.hr + B[2] + junto);                                     // el círculo de una contra el título de la otra
      if (A) prueba(hx - max(-A[1], min(A[1], hx)), hy - A[0], b.hr + A[2] + junto);
      if (A && B) { const dx = max(0, abs(hx) - A[1] - B[1]); prueba(hx < 0 ? -dx : dx, hy + B[0] - A[0], A[2] + B[2] + 4); }      // título contra título
      if (!peor) continue; if (peor > queda) queda = peor;
      const ta = parejo ? .5 : masa(b) / (masa(a) + masa(b)); a.hx -= nx * peor * ta; a.hy -= ny * peor * ta; b.hx += nx * peor * (1 - ta); b.hy += ny * peor * (1 - ta);
    }
    return queda;                      // cuánto se pisaban todavía en la última pasada
  };
  for (let i = 0, al = 1; i < 140; i++, al *= .97) {
    for (const g of gs) { g.hx -= g.hx * .07 * al / L; g.hy -= g.hy * .07 * al * L; }
    for (const [c, v] of W) {
      const a = gs[floor(c / k)], b = gs[c % k], x = b.hx - a.hx, y = b.hy - a.hy, d = hypot(x, y) || 1, s = d - a.hr - b.hr - AIRE; if (s <= 0) continue;
      const f = s / d * .09 * al * sqrt(v / tope), ta = masa(b) / (masa(a) + masa(b)); a.hx += x * f * ta; a.hy += y * f * ta; b.hx -= x * f * (1 - ta); b.hy -= y * f * (1 - ta);
    }
    choque(2);
  }
  for (let i = 1; i <= 900 && choque(1, true) > .05; i++) if (i % 40 === 0) for (const g of gs) { g.hx *= 1.02; g.hy *= 1.02; }      // si quedaron trabadas, se abren un poco y se intenta de nuevo: nunca terminan pisándose
}
/** Cada isla gira entera, sin deformarse, hasta que sus notas quedan lo más cerca posible de las que enlazan en otras islas. */
function girar(gs, lazos) {
  const cruces = lazos.filter(l => l.a.g !== l.b.g); if (!cruces.length) return;
  for (let v = 0; v < 3; v++) for (const g of gs) {
    let P = 0, Q = 0, P2 = 0, Q2 = 0, hay = false;
    for (const { a, b } of cruces) {
      const m = a.g === g ? a : b.g === g ? b : null; if (!m) continue; const o = m === a ? b : a, x = o.x + o.g.hx - g.hx, y = o.y + o.g.hy - g.hy; hay = true;
      P += m.x * x + m.y * y; Q += m.x * y - m.y * x; P2 += m.y * y - m.x * x; Q2 -= m.x * y + m.y * x;
    }
    if (!hay) continue;
    const espejo = hypot(P2, Q2) > hypot(P, Q) + 1e-6, t = espejo ? Math.atan2(Q2, P2) : Math.atan2(Q, P), c = cos(t), s = sin(t);
    for (const n of g.notas) { const x = espejo ? -n.x : n.x; n.x = x * c - n.y * s; n.y = x * s + n.y * c; }
  }
}
/** sitio: el ancho y el alto de pantalla que hay para el dibujo cuando lleva los títulos de las carpetas, y el tamaño de letra elegido. Sirve para guardarle a cada título el lugar que ocupa. */
function red(N, lazos, gs, lado, sitio) {
  const L = max(.5, min(2.2, lado / ANCHO)), sola = gs.length < 2; let escala = 0, conTitulos = true;
  for (const n of N) n.vx = n.vy = 0;
  for (const g of gs) g.e = sola ? sqrt(max(.6, min(1.8, L))) : 1;
  if (N.every(n => n.redx !== undefined && n.redg === n.grupo)) {          // nada nuevo: cada nota sigue donde estaba
    for (const n of N) { n.x = n.redx; n.y = n.redy; }
    for (const g of gs) { let x = 0, y = 0; for (const n of g.notas) { x += n.x; y += n.y; } g.hx = x / g.notas.length / ANCHO; g.hy = y / g.notas.length; g.hr = g.notas.reduce((m, n) => max(m, hypot(n.x / ANCHO - g.hx, n.y - g.hy) + n.r), 0); }
    const t = N[0]?.redt ?? 0; conTitulos = t >= 0; escala = max(0, t);
  } else {
    for (const g of gs) {                                                  // 1. cada isla se arma sola, alrededor de su centro, hasta quedarse quieta (las muy grandes, hasta donde alcance el tiempo)
      const n = g.notas.length, R0 = 22 * sqrt(n), suyos = lazos.filter(l => l.a.g === g && l.b.g === g), veces = n > 430 ? max(80, round(6e7 / (n * n))) : max(320, min(2400, round(6e6 / (n * n)))); g.hx = g.hy = 0;
      if (n > 430) [...g.notas].sort(porLazos).forEach((n, i) => { const r = 25 * sqrt(i + .5), t = i * 2.39996; n.x = cos(t) * r * g.e; n.y = sin(t) * r / g.e; });      // una isla enorme no alcanza a acomodarse sola: parte ya repartida, con las más enlazadas al medio
      else for (const n of g.notas) { const s = sqrt(semilla(n.id)) * R0, t = semilla(n.id + 'y') * TAU; n.x = cos(t) * s; n.y = sin(t) * s; }
      for (let i = 0, al = n > 430 ? .5 : 1; i < veces; i++, al = max(.5, al * .985)) if (paso(g.notas, suyos, al) < .02 && i > 60) break;
      g.hr = g.notas.reduce((m, n) => max(m, hypot(n.x, n.y) + n.r), 0);
    }
    if (!sola) {                                                           // 2. las islas se reparten sin pisarse, cada una con sitio para su título
      const caja = sitio || [lado, 1], z = sitio?.[2] || 1;
      const guarda = k => { for (const g of gs) {                          // el sitio del título depende de cuánto se achique el dibujo en pantalla y de la letra
        g.cap = null; g.ext = g.hr; if (!k || !titulada(g)) continue;
        const q = k / z, r = 12 / q, medio = max(0, medioTitulo(g) / q / ANCHO - r), y = -g.hr - ORLA - 12.5 / q; g.cap = [y, medio, r]; g.ext = max(g.hr, hypot(medio, y) + r);
      } };
      const cabe = () => {
        let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
        for (const g of gs) { const c = g.cap, a = c ? max(g.hr, c[1] + c[2]) : g.hr; x0 = min(x0, g.hx - a); x1 = max(x1, g.hx + a); y0 = min(y0, g.hy + (c ? c[0] - c[2] : -g.hr)); y1 = max(y1, g.hy + g.hr); }
        return min(sitio ? 3.2 : 1e9, caja[0] / ((x1 - x0) * ANCHO), caja[1] / (y1 - y0));
      };
      const reparte = (f, titulos) => {
        const Le = max(.3, min(3.5, L * f)); guarda(0); empacar(gs, lazos, Le); let k = cabe();
        for (let v = 0; titulos && v < 2; v++) { guarda(k); empacar(gs, lazos, Le); const k2 = cabe(), listo = abs(k2 - k) < k * .05; k = k2; if (listo) break; }
        return { k, donde: gs.map(g => [g.hx, g.hy, g.cap]) };
      };
      let mejor = reparte(1, false); conTitulos = false;
      if (sitio) { const con = reparte(1, true); if (con.k >= mejor.k * .62) { mejor = con; conTitulos = true; } }      // en un lienzo muy chico los títulos no caben: no se les guarda sitio y se escriben solo los que entran
      for (const f of [.7, 1.45]) { const otro = reparte(f, conTitulos); if (otro.k > mejor.k * 1.03) mejor = otro; }      // prueba un reparto más alto y otro más ancho, y se queda con el que se ve más grande en este lienzo
      gs.forEach((g, i) => { [g.hx, g.hy, g.cap] = mejor.donde[i]; }); escala = conTitulos ? mejor.k / z : 0;
      girar(gs, lazos);                                                    // 3. y cada una gira hacia las que enlaza
    }
    for (const n of N) { n.x = (n.x + n.g.hx) * ANCHO; n.y += n.g.hy; n.redx = n.x; n.redy = n.y; n.redg = n.grupo; n.redt = conTitulos ? escala : -1; }      // redt: la escala con que se guardó sitio a los títulos, o -1 si no se les guardó
  }
  const capas = [], mas = [];                                              // la zona de cada carpeta y dónde va su título
  for (const g of gs) {
    g.tx = g.hx * ANCHO; g.ty = sola ? g.notas.reduce((m, n) => min(m, n.y - n.r), 1e9) - 4 : g.hy - g.hr - ORLA; if (sola) continue;
    const p = new Path2D, a = (g.hr + ORLA) * ANCHO, b = g.hr + ORLA; p.ellipse(g.tx, g.hy, a, b, 0, 0, TAU); capas.push({ p, g, alfa: .085, lleno: true }); mas.push([g.tx - a, g.hy - b], [g.tx + a, g.hy + b]);
    if (escala && titulada(g)) mas.push([g.tx - medioTitulo(g) / escala, g.ty - 23 / escala], [g.tx + medioTitulo(g) / escala, g.ty]);
  }
  return { rotulo: 'libre', capas, mas, justos: !conTitulos };
}

// ---------------------------------------------------------------- cerebros
const bin = (s, T) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new T(u.buffer); };
function normal(q, i, N) { let x = q[i * 2] / 127, y = q[i * 2 + 1] / 127; const z = 1 - abs(x) - abs(y); if (z < 0) { const t = x; x = (1 - abs(y)) * (t < 0 ? -1 : 1); y = (1 - abs(t)) * (y < 0 ? -1 : 1); } const l = hypot(x, y, z) || 1; N[i * 3] = x / l; N[i * 3 + 1] = y / l; N[i * 3 + 2] = z / l; }
const normales = (q, n) => { const N = new Float32Array(n * 3); for (let i = 0; i < n; i++) normal(q, i, N); return N; };
const veinte = s => Float32Array.from(bin(s, Int16Array), v => v / 20);
const cuerpos = {};
function cuerpo(tipo) {
  if (cuerpos[tipo]) return cuerpos[tipo];
  const d = window.Cerebros?.[tipo]; if (!d) return null;
  if (tipo === 'malla') return cuerpos.malla = malla(d);
  if (tipo === 'puntos' || tipo === 'sitios') { const P = veinte(d.p), n = P.length / 3; return cuerpos[tipo] = { tipo, n, P, N: normales(bin(d.q, Int8Array), n), U: d.u && bin(d.u, Int8Array), parte: d.k ? bin(d.k, Uint8Array) : new Uint8Array(n) }; }
  const H = bin(d.h, Int16Array), O = bin(d.o, Int16Array), D = bin(d.d, Int8Array), nl = H.length / 3; let n = 0; for (let l = 0; l < nl; l++) n += H[l * 3 + 2];
  const P = new Float32Array(n * 3), ini = new Uint8Array(n), parte = new Uint8Array(n), tag = new Int16Array(n);
  for (let l = 0, i = 0, q = 0; l < nl; l++) {
    let x = O[l * 3] / 20, y = O[l * 3 + 1] / 20, z = O[l * 3 + 2] / 20;
    for (let c = 0; c < H[l * 3 + 2]; c++, i++) { if (c) { x += D[q++] / 10; y += D[q++] / 10; z += D[q++] / 10; } P[i * 3] = x; P[i * 3 + 1] = y; P[i * 3 + 2] = z; ini[i] = c ? 0 : 1; parte[i] = H[l * 3]; tag[i] = H[l * 3 + 1]; }
  }
  return cuerpos[tipo] = { tipo: 'lineas', n, P, N: normales(bin(d.q, Int8Array), n), ini, parte, tag };
}
function malla(d) {
  const P = veinte(d.v), F = bin(d.f, Int16Array), K = bin(d.k, Uint8Array), n = P.length / 3, nf = F.length / 3, C = new Float32Array(nf * 3), N = new Float32Array(nf * 3), parte = new Uint8Array(n), lados = new Map();
  for (let f = 0; f < nf; f++) {
    const [a, b, c] = [F[f * 3] * 3, F[f * 3 + 1] * 3, F[f * 3 + 2] * 3], u = [0, 1, 2].map(i => P[b + i] - P[a + i]), v = [0, 1, 2].map(i => P[c + i] - P[a + i]);
    const m = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = hypot(...m) || 1;
    for (let i = 0; i < 3; i++) { N[f * 3 + i] = m[i] / l; C[f * 3 + i] = (P[a + i] + P[b + i] + P[c + i]) / 3; }
    for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) { const p = F[f * 3 + i], q = F[f * 3 + j], k = min(p, q) * 4096 + max(p, q); if (lados.has(k)) lados.get(k)[3] = f; else lados.set(k, [min(p, q), max(p, q), f, f]); }
    for (let i = 0; i < 3; i++) parte[F[f * 3 + i]] = K[f];
  }
  return { tipo: 'malla', n, P, F, nf, C, N, parte, K, lados: [...lados.values()] };
}
const ANCLAS = [[-40, 38, 32], [-63, -10, -8], [-42, -46, 54], [34, 46, 36], [-30, -93, 10], [63, -10, -8], [43, -48, 52], [28, -94, 12], [-22, 6, 73], [25, 4, 72], [-46, 28, 0], [47, 28, 2], [-60, -42, 16], [60, -44, 16], [-14, 64, 10], [12, -34, 77]];
/** Las mismas anclas en otro orden: primero las ocho que se ven al abrir, y siempre una al lado de la anterior. Así quedan a la vista los primeros grupos, y juntos los que van juntos. */
const VECINAS = [10, 1, 12, 2, 8, 0, 14, 3, 11, 5, 13, 9, 15, 6, 7, 4];
function enCerebro(N, gs, tipo) {
  const S = cuerpo('sitios'), c = cuerpo(tipo); if (!S || !c) return null;
  const cuantos = min(S.n, max(64, round(N.length * 1.9))), libre = new Uint8Array(cuantos).fill(1);
  const pone = (n, i) => { libre[i] = 0; n.x = S.P[i * 3] + S.N[i * 3] * 1.5; n.y = S.P[i * 3 + 1] + S.N[i * 3 + 1] * 1.5; n.z = S.P[i * 3 + 2] + S.N[i * 3 + 2] * 1.5; n.nx = S.N[i * 3]; n.ny = S.N[i * 3 + 1]; n.nz = S.N[i * 3 + 2]; };
  if (gs.length === 1 || N.length <= 12) {       // pocas notas o una sola carpeta: repartidas, y primero por el lado que se ve al abrir
    const l = [...Array(cuantos).keys()].sort((a, b) => de(b) - de(a) || a - b); function de(i) { return S.N[i * 3] * -.855 + S.N[i * 3 + 1] * .479 + S.N[i * 3 + 2] * .2 > .42 ? 1 : 0; }
    gs.flatMap(g => [...g.notas].sort(porLazos)).forEach((n, i) => pone(n, l[i % cuantos]));
  }
  else {
    const colas = gs.map((g, i) => ({ a: ANCLAS[g.ancla >= 0 ? VECINAS[g.ancla % VECINAS.length] : i % ANCLAS.length], l: [...g.notas].sort(porLazos) }));
    for (let v = 0, quedan = N.length; quedan > 0; v++) for (const { a, l } of colas) {
      const n = l[v]; if (!n) continue; quedan--;
      let m = -1, md = 1e9; for (let i = 0; i < cuantos; i++) if (libre[i]) { const d = hypot(S.P[i * 3] - a[0], S.P[i * 3 + 1] - a[1], S.P[i * 3 + 2] - a[2]); if (d < md) { md = d; m = i; } }
      pone(n, m < 0 ? floor(semilla(n.id) * S.n) : m);
    }
  }
  for (const g of gs) { const s = [0, 0, 0, 0, 0, 0]; for (const n of g.notas) { s[0] += n.x; s[1] += n.y; s[2] += n.z; s[3] += n.nx; s[4] += n.ny; s[5] += n.nz; } const k = g.notas.length, l = hypot(s[3], s[4], s[5]) || 1; g.c = [s[0] / k, s[1] / k, s[2] / k]; g.n = [s[3] / l, s[4] / l, s[5] / l]; }
  return { cuerpo: c, rotulo: 'aviso', ...zonas(c, N) };
}
/** Cada punto del cerebro pertenece a la nota más cercana, y se enciende si cerca cambió algo hace poco. */
function zonas(c, N) {
  const P = c.tipo === 'malla' ? c.C : c.P, n = P.length / 3, zona = new Uint16Array(n), luz = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    let md = 1e9, m = 0, ml = 1e9;
    for (let j = 0; j < N.length; j++) { const a = N[j], x = P[i * 3] - a.x, y = P[i * 3 + 1] - a.y, z = P[i * 3 + 2] - a.z, d = x * x + y * y + z * z; if (d < md) { md = d; m = j; } if (a.luz && d < ml) ml = d; }
    zona[i] = N.length ? min(59, N[m].g.i) : 0; luz[i] = ml < 90 ? 2 : ml < 330 ? 1 : 0;       // hay sitio para 60 colores: del 60 en adelante comparten el último
  }
  return { zona, luz };
}

// ---------------------------------------------------------------- neurona: del cuerpo salen ramas a cada carpeta y las notas quedan en las puntas
function neurona(N, gs, lado) {
  const ancho = max(.75, min(1.45, sqrt(lado))), alto = 1 / max(1, ancho * .92), R = 88 + 25 * sqrt(N.length), eje = lado > .95 ? .36 : PI / 2, hueco = .74;
  const total = gs.reduce((s, g) => s + g.notas.length + 2.2, 0), T = [{ x: 0, y: 0, p: -1, g: null }], dirs = [];
  let a = eje + hueco / 2;
  for (const g of gs) {
    const abre = (TAU - hueco) * (g.notas.length + 2.2) / total, medio = a + abre / 2, az = azar(g.nombre + 'n'), puestas = []; a += abre; dirs.push([medio, g]);
    [...g.notas].sort(porLazos).forEach((n, i) => {
      let mejor = null, mv = -1; const r0 = i < 2 ? .36 : .46, r1 = i < 2 ? .62 : 1;
      for (let c = 0; c < 26; c++) {
        const r = R * sqrt(r0 * r0 + (r1 * r1 - r0 * r0) * az()), t = medio + (az() - .5) * max(.12, abre - .22), x = cos(t) * r, y = sin(t) * r;
        let d = min(60, r * abs(sin(min(PI / 2, abre / 2 - abs(t - medio)))) + 14); for (const q of puestas) d = min(d, hypot(q[0] - x, (q[1] - y) * 1.5)); if (d > mv) { mv = d; mejor = [x, y]; }
      }
      puestas.push(mejor); n.x = mejor[0] * ancho; n.y = mejor[1] * alto; n.ang = Math.atan2(n.y, n.x);
    });
    // la rama crece hacia las notas que le faltan
    const D = 7, base = T.length; T.push({ x: cos(medio) * 25 * ancho, y: sin(medio) * 25 * alto, p: 0, g }); let faltan = [...g.notas];
    for (let v = 0; faltan.length && v < 300; v++) {
      const tira = new Map();
      for (const n of faltan) { let m = base, md = 1e9; for (let i = base; i < T.length; i++) { const d = (T[i].x - n.x) ** 2 + (T[i].y - n.y) ** 2; if (d < md) { md = d; m = i; } } const d = sqrt(md) || 1, s = tira.get(m) || tira.set(m, [0, 0]).get(m); s[0] += (n.x - T[m].x) / d; s[1] += (n.y - T[m].y) / d; }
      for (const [i, s] of tira) { const l = hypot(...s), t = (l > .05 ? Math.atan2(s[1], s[0]) : az() * TAU) + (az() - .5) * .75; T.push({ x: T[i].x + cos(t) * D, y: T[i].y + sin(t) * D, p: i, g }); }
      faltan = faltan.filter(n => { for (let i = T.length - 1; i >= base; i--) if (hypot(T[i].x - n.x, T[i].y - n.y) < D * 1.35) { n.rama = T.length; T.push({ x: n.x, y: n.y, p: i, g, n }); return false; } return true; });
    }
    for (const n of faltan) { let m = base, md = 1e9; for (let i = base; i < T.length; i++) { const d = hypot(T[i].x - n.x, T[i].y - n.y); if (d < md) { md = d; m = i; } } n.rama = T.length; T.push({ x: n.x, y: n.y, p: m, g, n }); }
  }
  const hijos = T.map(() => []); T.forEach((t, i) => t.p >= 0 && hijos[t.p].push(i));
  for (let v = 0; v < 5; v++) for (let i = 1; i < T.length; i++) { const t = T[i], hs = hijos[i]; if (t.n || !hs.length) continue; let x = 0, y = 0; for (const j of hs) { x += T[j].x; y += T[j].y; } t.x = t.x * .4 + T[t.p].x * .3 + x / hs.length * .3; t.y = t.y * .4 + T[t.p].y * .3 + y / hs.length * .3; }
  for (const t of T) { t.w = 0; t.luz = false; }
  for (let i = T.length - 1; i > 0; i--) { const t = T[i]; if (!hijos[i].length && !t.n) continue; if (t.n) { t.w += 1; if (t.n.luz) t.luz = true; } T[t.p].w += t.w; if (t.luz) T[t.p].luz = true; }
  // ramas agrupadas por color y grosor
  const juntas = new Map();
  for (let i = 1; i < T.length; i++) {
    const t = T[i], p = T[t.p]; if (!t.w) continue; const g = min(11, 1 + 1.45 * t.w ** .62), k = `${t.g.i}|${round(g * 2)}|${+t.luz}`;
    let j = juntas.get(k); if (!j) juntas.set(k, j = { p: new Path2D, g: t.g, ancho: round(g * 2) / 2, luz: t.luz, alfa: .92 }); j.p.moveTo(p.x, p.y); j.p.lineTo(t.x, t.y);
  }
  // el axón: lleva lo que llega de las notas hasta Claude
  const L = R * 1.02, ex = cos(eje), ey = sin(eje), axon = []; for (let i = 0; i <= 40; i++) { const t = i / 40, d = 16 + t * (L - 16), o = sin(t * PI * 1.35) * 17 * (1 - t * .3); axon.push([(ex * d - ey * o) * ancho, (ey * d + ex * o) * (eje > 1 ? alto * 1.12 : alto)]); }
  const linea = pts => { const p = new Path2D; pts.forEach(([x, y], i) => i ? p.lineTo(x, y) : p.moveTo(x, y)); return p; }, fin = axon[40], antes = axon[37], ang = Math.atan2(fin[1] - antes[1], fin[0] - antes[0]);
  const capas = [...juntas.values()], vainas = new Path2D; for (let i = 0; i < 5; i++) { const u = 6 + i * 6; for (let j = u; j <= u + 4; j++) j === u ? vainas.moveTo(...axon[j]) : vainas.lineTo(...axon[j]); }
  capas.push({ p: linea(axon), ancho: 3.4, base: true, alfa: .9 }, { p: vainas, ancho: 11, base: true, alfa: .34 });
  const dedos = new Path2D, bolas = new Path2D; for (let i = -2; i <= 2; i++) { const t = ang + i * .42, l = 19 - abs(i) * 2.5, x = fin[0] + cos(t) * l, y = fin[1] + sin(t) * l; dedos.moveTo(...fin); dedos.quadraticCurveTo(fin[0] + cos(ang) * l * .55, fin[1] + sin(ang) * l * .55, x, y); bolas.moveTo(x + 3.3, y); bolas.arc(x, y, 3.3, 0, TAU); }
  capas.push({ p: dedos, ancho: 2.2, base: true, alfa: .9 }, { p: bolas, lleno: true, base: true, alfa: 1 });
  const soma = new Path2D; for (let i = 0; i <= 90; i++) { const t = i / 90 * TAU; let r = 18; for (const [d, w] of [...dirs.map(([d, g]) => [d, .7 + min(1, g.notas.length / 9)]), [eje, 1.1]]) { const e = abs(Math.atan2(sin(t - d), cos(t - d))); r += 10 * w * Math.exp(-((e / .27) ** 2)); } i ? soma.lineTo(cos(t) * r * ancho, sin(t) * r * alto) : soma.moveTo(cos(t) * r * ancho, sin(t) * r * alto); }
  const nucleo = new Path2D; nucleo.arc(0, 0, 7.5, 0, TAU);
  capas.push({ p: soma, lleno: true, base: true, alfa: 1 }, { p: nucleo, lleno: true, hoyo: true, alfa: 1 });
  const rutas = N.map(n => { const r = []; for (let i = n.rama; i >= 0; i = T[i].p) r.push([T[i].x, T[i].y]); return { r: [...r, ...axon], n, cambio: r.length }; });
  const lejos = [fin[0] + cos(ang) * 30, fin[1] + sin(ang) * 30];
  return { rotulo: 'libre', capas, rutas, bultos: [[-30, -26, 30, 26]], textos: [{ x: lejos[0], y: lejos[1], t: 'Claude', fuerte: true, alin: eje > 1 ? 'center' : 'left' }], mas: [[lejos[0] + (eje > 1 ? 0 : 52), lejos[1] + 8]] };
}

// ---------------------------------------------------------------- árbol: proyecto, carpetas y notas, todo con nombre
function codo(estilo, x0, y0, x1, y1) {
  const p = new Path2D, x = x1 - x0, y = y1 - y0; p.moveTo(x0, y0);
  if (estilo === 'rectas') p.lineTo(x1, y1);
  else if (estilo === 'circuito') { const m = x0 + x * .5, c = min(abs(x) * .28, abs(y) / 2) * Math.sign(x); p.lineTo(m - c, y0); if (abs(y) > .5) { p.lineTo(m, y0 + abs(c) * Math.sign(y)); p.lineTo(m, y1 - abs(c) * Math.sign(y)); p.lineTo(m + c, y1); } p.lineTo(x1, y1); }
  else if (estilo === 'fibras') p.bezierCurveTo(x0 + x * .86, y0, x0 + x * .3, y1, x1, y1);
  else p.bezierCurveTo(x0 + x * .52, y0, x0 + x * .48, y1, x1, y1);
  return p;
}
function arbol(N, gs, lado, estilo, nombre, amplio, junto) {
  const F = lado < .9 ? 22 : 17.5, capas = [], textos = [], rutas = [], juntar = new Map(), punto = estilo === 'punteadas';
  const une = (g, luz, p, ancho) => { const k = `${g.i}|${+luz}|${ancho}`; let j = juntar.get(k); if (!j) { juntar.set(k, j = { p: new Path2D, g, ancho, luz, fijo: true, alfa: luz ? .95 : .6, punto }); } j.p.addPath(p); };
  const ordenada = g => [...g.notas].sort((a, b) => a.nombre.localeCompare(b.nombre, 'es', { numeric: true }));
  if (lado < .9) {
    let y = 6; textos.push({ x: 0, y: 0, t: nombre, fuerte: true, alin: 'left', raiz: true });
    for (const g of gs) {
      y += 36; const gx = 24, gy = y; une(g, g.notas.some(n => n.luz), codoBajo(estilo, 6, 12, gx - 6, gy), 2); g.px = gx; g.py = gy; textos.push({ x: gx + 9, y: gy, t: g.nombre || 'Sin carpeta', fuerte: true, alin: 'left', g });
      for (const n of ordenada(g)) { y += F; n.x = 52; n.y = y; n.lado = 1; une(g, n.luz, codoBajo(estilo, gx, gy + 5, 52, y), 1.4); rutas.push({ r: [[52, y], [gx, y - 6], [gx, gy], [6, gy - 6], [6, 12], [6, 2]], n, cambio: 4 }); }
      y += 4;
    }
    for (const c of juntar.values()) capas.push(c);
    return { rotulo: 'lado', capas, textos, rutas, largo: true, caja: [-14, -26, 250, y + 20], puntos: gs, paso: F };
  }
  // junto: el alto que hay, medido al tamaño más chico que se lee. Si las notas no caben en una columna, cada grupo reparte las suyas en varias, corridas para que una rama no pase por encima de otra nota
  let c = 1; const DX = 21, filas = g => Math.ceil(max(g.notas.length, 1) / c) + (c > 1 ? 1.7 : 1.1), suma = () => gs.reduce((s, g) => s + filas(g), 0); if (junto) while (c < 6 && suma() / 2 * F > junto) c++;
  const total = suma(); let s = 0; const der = [], izq = [];
  for (const g of gs) { (s < total / 2 - .5 ? der : izq).push(g); s += filas(g); }
  const alto = max(...[der, izq].map(l => l.reduce((s, g) => s + filas(g), 0))) * F, letra = 18 + 6.7 * min(38, N.reduce((m, n) => max(m, n.nombre.length), 0)), X2 = max(190, min(460, alto * lado / 2 - (amplio ? letra : 12) - (c - 1) * DX)), X1 = X2 * .55;   // ocupa el ancho que haya
  for (const [l, sg] of [[der, 1], [izq, -1]]) {
    let y = -l.reduce((s, g) => s + filas(g), 0) * F / 2;
    for (const g of l) {
      const n0 = y + F * .55; ordenada(g).forEach((n, i) => { const j = i % c, r = (i - j) / c; n.x = sg * (X2 + j * DX); n.y = n0 + (r + .5 + j / c) * F; n.lado = sg; }); const gy = n0 + (Math.ceil(g.notas.length / c) + (c - 1) / c) * F / 2; g.px = sg * X1; g.py = gy; y += filas(g) * F;
      une(g, g.notas.some(n => n.luz), codo(estilo, sg * 14, 0, sg * X1, gy), 2.6);
      for (const n of g.notas) { une(g, n.luz, codo(estilo, sg * (X1 + 5), gy, n.x, n.y), 1.5); rutas.push({ r: [...muestra(n.x, n.y, sg * X1, gy), ...muestra(sg * X1, gy, 0, 0)], n, cambio: 9 }); }
      textos.push({ x: sg * (X1 - 6), y: gy - (gy < -4 ? 14 : -14), t: g.nombre || 'Sin carpeta', fuerte: true, alin: sg > 0 ? 'right' : 'left', g });
    }
  }
  for (const c of juntar.values()) capas.push(c);
  textos.push({ x: 0, y: 0, t: nombre, fuerte: true, alin: 'center', raiz: true });
  return { rotulo: 'lado', mas: [[-4 * nombre.length - 20, 0], [4 * nombre.length + 20, 0]], capas, textos, rutas, puntos: gs, margen: letra, paso: F };
}
const muestra = (x0, y0, x1, y1) => Array.from({ length: 9 }, (_, i) => { const t = i / 8, u = 1 - t, m = (x0 + x1) / 2; return [u * u * u * x0 + 3 * u * u * t * m + 3 * u * t * t * m + t * t * t * x1, u * u * u * y0 + 3 * u * u * t * y0 + 3 * u * t * t * y1 + t * t * t * y1]; });
function codoBajo(estilo, x0, y0, x1, y1) { const p = new Path2D, c = min(12, abs(x1 - x0), abs(y1 - y0)); p.moveTo(x0, y0); if (estilo === 'rectas') p.lineTo(x1, y1); else if (estilo === 'circuito') { p.lineTo(x0, y1 - c); p.lineTo(x0 + c, y1); p.lineTo(x1, y1); } else { p.lineTo(x0, y1 - c); p.quadraticCurveTo(x0, y1, x0 + c, y1); p.lineTo(x1, y1); } return p; }

// ---------------------------------------------------------------- círculo y arcos
function circulo(N, gs) {
  const paso = 13.6, hueco = gs.length > 1 ? 18 : 0, total = max(330, N.length * paso + gs.length * hueco), R = total / TAU, sobra = total - N.length * paso - gs.length * hueco, p = paso + sobra / max(1, N.length), capas = []; let s = 0;
  for (const g of gs) {
    const a0 = s / total * TAU - PI / 2; [...g.notas].sort((a, b) => a.nombre.localeCompare(b.nombre, 'es', { numeric: true })).forEach((n, i) => { n.ang = (s + (i + .5) * p) / total * TAU - PI / 2; n.x = cos(n.ang) * R; n.y = sin(n.ang) * R; });
    s += g.notas.length * p; const a1 = s / total * TAU - PI / 2, q = new Path2D; q.arc(0, 0, R + 9, a0 + .012, a1 - .012); capas.push({ p: q, g, ancho: 4.5, alfa: .9, tapa: 'butt' }); g.dir = (a0 + a1) / 2; g.abre = a1 - a0 + (hueco - 6) / total * TAU; s += hueco;
  }
  return { rotulo: 'radial', capas, R, paso, margen: 26 + 6.1 * min(22, N.reduce((m, n) => max(m, n.nombre.length), 0)) };
}
function arcos(N, gs, lado, amplio) {
  const alto = lado < .9, paso = alto ? 20 : 14.5, hueco = alto ? 14 : 17, capas = []; let s = 0;
  for (const g of gs) {
    const s0 = s; for (const n of [...g.notas].sort((a, b) => a.nombre.localeCompare(b.nombre, 'es', { numeric: true }))) { s += paso; if (alto) { n.x = 0; n.y = s; n.lado = 1; } else { n.x = s; n.y = 0; } }
    const q = new Path2D; if (alto) { q.moveTo(0, s0 + paso * .5); q.lineTo(0, s + paso * .5); } else { q.moveTo(s0 + paso * .5, 0); q.lineTo(s + paso * .5, 0); } capas.push({ p: q, g, ancho: 2.5, alfa: .5, tapa: 'butt' }); s += hueco;
  }
  let largo = 0; for (const n of N) for (const v of n.vecinos) largo = max(largo, hypot(n.x - v.x, n.y - v.y));
  const aplasta = min(.96, (alto ? 150 : max(90, s / lado - (amplio ? 150 : 30))) / max(1, largo / 2));
  return alto ? { rotulo: 'lado', capas, alto, aplasta, paso, largo: true, caja: [-largo / 2 * aplasta - 10, 0, 170, s] } : { rotulo: 'inclinado', capas, aplasta, paso, caja: amplio ? [-64, -largo / 2 * aplasta - 6, s, 112] : [0, -largo / 2 * aplasta - 6, s, 14] };
}

// ---------------------------------------------------------------- por dónde pasa cada línea
function quebrada(o, pts) { const t = pts.length - 1, cada = (M - 1) / t; for (let i = 0; i < M; i++) { const u = i / cada, s = min(t - 1, floor(u + 1e-6)), e = i === M - 1 ? 1 : u - s, a = pts[s], b = pts[s + 1]; for (let c = 0; c < 3; c++) o[i * 3 + c] = a[c] + (b[c] - a[c]) * e; } for (let j = 1; j < t; j++) { const i = round(j * cada); for (let c = 0; c < 3; c++) o[i * 3 + c] = pts[j][c]; } }
function curva(o, a, k, b) { for (let i = 0; i < M; i++) { const t = i / (M - 1), u = 1 - t; for (let c = 0; c < 3; c++) o[i * 3 + c] = u * u * a[c] + 2 * u * t * k[c] + t * t * b[c]; } }
function hebra(o, pts) {         // curva suave que pasa cerca de cada punto
  const q = [pts[0], pts[0], ...pts, pts[pts.length - 1], pts[pts.length - 1]], n = q.length - 3;
  for (let i = 0; i < M; i++) { const u = i / (M - 1) * n, s = min(n - 1, floor(u)), t = u - s, t2 = t * t, t3 = t2 * t, w = [(1 - 3 * t + 3 * t2 - t3) / 6, (4 - 6 * t2 + 3 * t3) / 6, (1 + 3 * t + 3 * t2 - 3 * t3) / 6, t3 / 6]; for (let c = 0; c < 3; c++) o[i * 3 + c] = w[0] * q[s][c] + w[1] * q[s + 1][c] + w[2] * q[s + 2][c] + w[3] * q[s + 3][c]; }
}
const mezcla = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
function trazar(l, estilo, forma, plan) {
  const { a, b } = l, o = l.p ||= new Float32Array(M * 3), A = [a.x, a.y, a.z || 0], B = [b.x, b.y, b.z || 0], F = FORMAS[forma];
  if (F.cuerpo) {
    if (estilo === 'rectas') return quebrada(o, [A, B]);
    if (estilo === 'circuito') { const x = (A[0] + B[0]) * .22, z = (A[2] + B[2]) / 2 * .8 + 3; return quebrada(o, [A, [x, A[1], A[2]], [x, A[1], z], [x, B[1], z], [x, B[1], B[2]], B]); }
    if (estilo === 'fibras') { const ga = mezcla(CENTRO, a.g.c, .55), gb = mezcla(CENTRO, b.g.c, .55); return hebra(o, a.g === b.g ? [A, mezcla(A, ga, .75), mezcla(B, ga, .75), B] : [A, mezcla(A, ga, .8), ga, mezcla(mezcla(ga, gb, .5), CENTRO, .35), gb, mezcla(B, gb, .8), B]); }
    return curva(o, A, mezcla(mezcla(A, B, .5), CENTRO, .62), B);
  }
  if (forma === 'arcos') {
    const v = plan.alto, p = v ? a.y : a.x, q = v ? b.y : b.x, m = (p + q) / 2, r = abs(p - q) / 2, h = r * plan.aplasta, pon = (u, w) => v ? [-w, u, 0] : [u, -w, 0], s = p < q ? 1 : -1;
    if (estilo === 'rectas') return quebrada(o, [A, pon(m, h * 1.05), B]);
    if (estilo === 'circuito') { const c = min(10, r * .6, h * .7) * s, e = abs(c); return quebrada(o, [A, pon(p, h - e), pon(p + c, h), pon(q - c, h), pon(q, h - e), B]); }
    for (let i = 0; i < M; i++) { const t = PI * i / (M - 1), x = cos(t), y = max(0, sin(t)), f = estilo === 'fibras' ? .52 : 1, e = pon(m - s * r * Math.sign(x) * abs(x) ** f, h * y ** f); o[i * 3] = e[0]; o[i * 3 + 1] = e[1]; o[i * 3 + 2] = 0; }
    return;
  }
  if (forma === 'circulo') {
    if (estilo === 'rectas') return quebrada(o, [A, B]);
    let d = b.ang - a.ang; d -= round(d / TAU) * TAU; const u = abs(d) / PI;
    if (estilo === 'circuito') { const r = plan.R * (.9 - .62 * u); for (let i = 0; i < M; i++) { const t = max(0, min(1, (i - 1) / (M - 3))), g = a.ang + d * t, q = i === 0 || i === M - 1 ? plan.R : r; o[i * 3] = cos(g) * q; o[i * 3 + 1] = sin(g) * q; o[i * 3 + 2] = 0; } return; }
    if (estilo === 'fibras') { const p = (g, r) => [cos(g.dir) * plan.R * r, sin(g.dir) * plan.R * r, 0]; return hebra(o, a.g === b.g ? [A, mezcla(A, [0, 0, 0], .2 + .2 * u), mezcla(B, [0, 0, 0], .2 + .2 * u), B] : [A, mezcla(A, p(a.g, .6), .72), p(a.g, .42), p(b.g, .42), mezcla(B, p(b.g, .6), .72), B]); }
    return curva(o, A, mezcla(mezcla(A, B, .5), [0, 0, 0], .45 + .5 * u), B);
  }
  const x = B[0] - A[0], y = B[1] - A[1], ax = abs(x), ay = abs(y);
  if (estilo === 'rectas' || estilo === 'punteadas' && !F.rama) return quebrada(o, [A, B]);
  if (estilo === 'circuito') { const s = Math.sign(x) || 1, t = Math.sign(y) || 1, d = min(ax, ay); return quebrada(o, ax > ay ? [A, [A[0] + s * (ax - d) / 2, A[1], 0], [A[0] + s * ((ax - d) / 2 + d), B[1], 0], B] : [A, [A[0], A[1] + t * (ay - d) / 2, 0], [B[0], A[1] + t * ((ay - d) / 2 + d), 0], B]); }
  if (estilo === 'fibras' && a.g.c && b.g.c) return hebra(o, a.g === b.g ? [A, mezcla(A, a.g.c, .7), mezcla(B, b.g.c, .7), B] : [A, mezcla(A, a.g.c, .75), mezcla(a.g.c, b.g.c, .28), mezcla(b.g.c, a.g.c, .28), mezcla(B, b.g.c, .75), B]);
  const d = a.id < b.id ? 1 : -1; return curva(o, A, [(A[0] + B[0]) / 2 - y * .2 * d, (A[1] + B[1]) / 2 + x * .2 * d, 0], B);
}

/** Acomoda las notas en una forma. Devuelve qué dibujar detrás, por dónde van los pulsos y cómo poner los nombres. */
function acomodar(forma, estilo, N, lazos, { lado = 1.5, nombre = '', amplio, junto = 0, sitio } = {}) {
  const gs = grupos(N), F = FORMAS[forma]; for (const n of N) { n.z = 0; n.lado = 0; }
  const plan = F.cuerpo ? enCerebro(N, gs, F.cuerpo) : forma === 'neurona' ? neurona(N, gs, lado) : forma === 'arbol' ? arbol(N, gs, lado, estilo, nombre, amplio, junto) : forma === 'circulo' ? circulo(N, gs) : forma === 'arcos' ? arcos(N, gs, lado, amplio) : red(N, lazos, gs, lado, sitio);
  if (!plan) return null; plan.gs = gs;
  if (!F.cuerpo) for (const g of gs) { let x = 0, y = 0; for (const n of g.notas) { x += n.x; y += n.y; } g.c = [x / g.notas.length, y / g.notas.length, 0]; }
  for (const l of lazos) trazar(l, estilo, forma, plan);
  return plan;
}
window.Formas = { FORMAS, LINEAS, M, CENTRO, acomodar, trazar, empuje, zonas, semilla };
}
