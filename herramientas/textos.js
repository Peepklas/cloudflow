#!/usr/bin/env node
// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Revisa las traducciones: que cada texto de la app esté en todos los idiomas, sin sobras y con los mismos {0}.
//   node herramientas/textos.js            dice qué falta y qué sobra. Termina con error si hay algo
//   node herramientas/textos.js --nuevo fr escribe app/idiomas/fr.js con los textos en español, listos para traducir
//   node herramientas/textos.js --lista    muestra los textos de origen
const fs = require('fs'), path = require('path'), acorn = require('acorn'), walk = require('acorn-walk');
const APP = path.join(__dirname, '..', 'app');
const textos = new Map(), apunta = (t, donde) => { if (typeof t === 'string' && t) { if (!textos.has(t)) textos.set(t, donde); } };

/** Los textos literales de un argumento: 'a', `a`, o cond ? 'a' : 'b'. */
function literales(x) {
  if (!x) return []; if (x.type === 'Literal') return typeof x.value === 'string' ? [x.value] : [];
  if (x.type === 'TemplateLiteral' && !x.expressions.length) return [x.quasis[0].value.cooked];
  return x.type === 'ConditionalExpression' ? [...literales(x.consequent), ...literales(x.alternate)] : [];
}
for (const f of fs.readdirSync(APP).filter(f => f.endsWith('.js') && f !== 'cerebros.js')) {
  const src = fs.readFileSync(path.join(APP, f), 'utf8'), ast = acorn.parse(src, { ecmaVersion: 'latest', locations: true });
  walk.simple(ast, { CallExpression(x) {
    const c = x.callee, donde = `${f}:${x.loc.start.line}`;
    if (c.type === 'Identifier' && c.name === 'T') literales(x.arguments[0]).forEach(t => apunta(t, donde));
    if (c.type !== 'MemberExpression' || c.object.name !== 'T') return;
    if (c.property.name === 'n') [1, 2].forEach(i => literales(x.arguments[i]).forEach(t => apunta(t, donde)));
    if (c.property.name === 'tabla') {
      const o = x.arguments[0], campo = x.arguments[1]?.value;
      for (const p of o.properties || o.elements) { const v = p.type === 'Property' ? p.value : p; if (campo) literales(v.properties.find(q => (q.key.name || q.key.value) === campo)?.value).forEach(t => apunta(t, donde)); else literales(v).forEach(t => apunta(t, donde)); }
    }
  } });
}
for (const m of fs.readFileSync(path.join(APP, 'index.html'), 'utf8').matchAll(/data-t(?:-[a-z-]+)?="([^"]+)"/g)) apunta(m[1], 'index.html');

const cita = t => JSON.stringify(t).replace(/\u2028|\u2029/g, '');
if (process.argv[2] === '--lista') { for (const t of textos.keys()) console.log(cita(t)); process.exit(); }
if (process.argv[2] === '--nuevo') {
  const l = process.argv[3]; if (!/^[a-z]{2}$/.test(l || '')) { console.error('Falta el código del idioma, con dos letras: --nuevo fr'); process.exit(2); }
  fs.writeFileSync(path.join(APP, 'idiomas', l + '.js'), `// A la izquierda, el texto en español. A la derecha va la traducción. {0} y {1} se cambian por un nombre o un número.\nIdioma.agregar('${l}', {\n${[...textos.keys()].map(t => `  ${cita(t)}:\n    ${cita(t)},`).join('\n')}\n});\n`);
  console.log(`Listo: app/idiomas/${l}.js, con ${textos.size} textos.`); process.exit();
}
let mal = 0;
for (const f of fs.readdirSync(path.join(APP, 'idiomas'))) {
  let t = null; new Function('Idioma', fs.readFileSync(path.join(APP, 'idiomas', f), 'utf8'))({ agregar: (l, x) => { t = x; } });
  const di = (que, l) => { if (l.length) { mal += l.length; console.log(`${f}: ${que}`); l.forEach(x => console.log('  ' + x)); } }, marcas = s => (s.match(/\{\d\}/g) || []).sort().join();
  di('faltan', [...textos].filter(([k]) => !(k in t)).map(([k, d]) => `${cita(k)}   (${d})`)); di('sobran', Object.keys(t).filter(k => !textos.has(k)).map(cita));
  di('no calzan los {0}', Object.keys(t).filter(k => textos.has(k) && marcas(k) !== marcas(t[k])).map(cita)); di('vacíos', Object.keys(t).filter(k => !String(t[k]).trim()).map(cita));
}
console.log(mal ? `${mal} cosas por arreglar.` : `${textos.size} textos, completos en todos los idiomas.`); process.exit(mal ? 1 : 0);
