#!/usr/bin/env node
// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// La app (JavaScript) y el motor que usa Claude (Python) leen y escriben las mismas notas. Aquí se comprueba que piensen igual:
// las mismas palabras, los mismos nombres, las mismas búsquedas y los mismos colores que se pueden leer.   node pruebas/iguales.js
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const RAIZ = path.join(__dirname, '..'), nodo = () => ({ dataset: {}, style: { setProperty() {} }, append() {}, setAttribute() {}, querySelectorAll: () => [] });
Object.assign(global, { window: global, matchMedia: () => ({ matches: false, addEventListener() {} }), localStorage: { getItem: () => null, setItem() {} }, location: { hash: '' }, document: { documentElement: nodo(), head: nodo(), createElement: nodo, getElementById: () => null, querySelectorAll: () => [] } });
Object.defineProperty(global, 'navigator', { value: { languages: ['es'], language: 'es' }, configurable: true });
const corre = f => (0, eval)(fs.readFileSync(path.join(RAIZ, 'app', f), 'utf8'));
corre('idioma.js'); for (const l of ['en', 'pt']) corre(`idiomas/${l}.js`); corre('gusto.js'); global.Texto = require(path.join(RAIZ, 'app', 'texto.js'));
const py = (cuerpo, dato) => JSON.parse(execFileSync('python3', ['-c', `import sys,json;sys.path.insert(0,${JSON.stringify(path.join(RAIZ, 'motor'))})\nimport cerebro as c\nd=json.load(sys.stdin)\n${cuerpo}`], { input: JSON.stringify(dato ?? null), env: { ...process.env, CEREBRO_SIN_RED: '1' } }));
let mal = 0, van = 0; const ok = (cumple, dice) => { van++; if (!cumple) { mal++; console.log('  MAL   ' + dice); } }, igual = (a, b, dice) => ok(JSON.stringify(a) === JSON.stringify(b), `${dice}\n          app   ${JSON.stringify(a)}\n          motor ${JSON.stringify(b)}`), orden = o => [...o].sort();

(async () => {
  // las palabras que quedan escritas en las notas
  const t = py('print(json.dumps({"p":c.PALABRAS,"t":c.TITULOS,"a":c.ANTES,"c":c.POR_CONFIRMAR,"m":c.MESES,"i":c.IDIOMAS}))');
  igual(Object.keys(Texto.PALABRAS), Object.keys(t.p), 'idiomas'); for (const l in t.p) for (const k in { ...t.p[l], ...Texto.PALABRAS[l] }) igual(Texto.PALABRAS[l][k], t.p[l][k], `palabra «${k}» en ${l}`);
  igual(Texto.POR_CONFIRMAR, t.c, 'por confirmar'); igual(Object.keys(Idioma.NOMBRES), Object.keys(t.i), 'idiomas de la app');
  for (const l in t.m) igual([].concat(Texto.MESES[l]).join(' ').toLowerCase().split(/\s+/), t.m[l].split(' '), `meses en ${l}`);
  // buscar: las mismas raíces para las mismas palabras
  const FRASES = { es: ['¿Cuánto cuestan los despachos de las plantas?', 'precios, envíos y devoluciones del 3 de enero', 'guardándolas en cajas altas', 'mapa_2 v1.4 #idea'], en: ['How much does shipping the plants cost?', 'boxes, prices and refunds on January 3', 'running the studies again', 'It was carried by the neighbors'], pt: ['Quanto custam os envios das plantas?', 'preços, devoluções e caixas de 3 de janeiro', 'as samambaias chegaram estragadas', 'não vendemos flores'] };
  for (const l in FRASES) { Texto.hablar(l); igual(FRASES[l].map(f => orden(new Set(Texto.raices(f)))), py('c.lengua=lambda: d[0]\nprint(json.dumps([sorted(set(c.raices(x))) for x in d[1]]))', [l, FRASES[l]]), `raíces en ${l}`); } Texto.hablar('es');
  // cómo se le pide a Claude que hable, en los tres idiomas
  const casos = []; for (const idioma of ['', 'es', 'en', 'pt', 'mapudungun']) for (const trato of ['', 'tu', 'usted', 'vos']) for (const tono of ['', 'directo', 'cercano', 'paciente', 'formal']) for (const largo of ['', 'corto', 'largo']) casos.push({ nombre: 'Ana', idioma, trato, tono, largo });
  for (const l of ['es', 'en', 'pt']) {
    await Idioma.poner(l, false); const m = py('o=[]\nfor p in d[1]:\n    c.ficha=lambda _,p=p:{"persona":p,"lengua":d[0]}\n    o.append(c.estilo())\nprint(json.dumps(o))', [l, casos]);
    casos.forEach((p, i) => igual(Gusto.estilo(p), m[i], `estilo en ${l} ${JSON.stringify(p)}`)); for (const p of casos) ok(!/[{}|]|undefined/.test(Gusto.ejemplo(p)), `ejemplo en ${l}: ${Gusto.ejemplo(p)}`);
  }
  await Idioma.poner('es', false);
  // nombres de personas y opciones
  const nombres = ['Ana', ' José  Luis (papá) ', 'a|b,c;d:e', '"X" <b>', 'x'.repeat(60), 'Zoë_#1', "O'Higgins", 'María\\José/', '']; igual(nombres.map(Gusto.nombreLimpio), py('print(json.dumps([c.nombre_limpio(x) for x in d]))', nombres), 'nombres limpios');
  const op = py('print(json.dumps({"color":c.COLORES,**{k:list(v[1]) for k,v in c.OPCIONES.items() if v[1] and not isinstance(v[1],str)}}))'), DE = { color: 'COLORES', modo: 'MODOS', fondo: 'FONDOS', letra: 'LETRAS', trato: 'TRATOS', tono: 'TONOS', largo: 'LARGOS' };
  for (const k in DE) igual(orden(Object.keys(Gusto[DE[k]])), orden(op[k]), `opciones de ${k}`);
  // colores que se leen, también los que inventa cada persona
  for (const [k, [a, b]] of Object.entries(Gusto.COLORES)) { ok(Gusto.contraste(a, '#ffffff') >= 5.5, `${k} con letra blanca`); ok(Gusto.contraste(a, b) >= 4.6, `${k} con su acento`); ok(Gusto.contraste(b, '#17131f') >= 9, `texto sobre el acento de ${k}`); }
  for (let r = 0; r < 256; r += 15) for (let g = 0; g < 256; g += 15) for (let b = 0; b < 256; b += 15) { const x = '#' + [r, g, b].map(v => v.toString(16).padStart(2, '0')).join(''), [p, q] = Gusto.par(x); ok(Gusto.contraste(p, '#ffffff') >= 6.5 && Gusto.contraste(p, q) >= 4.5 && Gusto.contraste(q, '#17131f') >= 9, `el color ${x} queda ilegible`); }
  for (const x of Object.values(Gusto.TEMAS)) ok(x.modo in Gusto.MODOS && x.fondo in Gusto.FONDOS && x.letra in Gusto.LETRAS && x.color in Gusto.COLORES, 'tema ' + x.nombre);
  console.log(`${van} comparaciones. FALLAS: ${mal || 'ninguna'}`); process.exit(mal ? 1 : 0);
})();
