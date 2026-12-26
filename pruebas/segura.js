#!/usr/bin/env node
// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// La app guarda las notas de la gente. Aquí se comprueba que nada las mande a otra parte y que no se meta código de afuera.
//   node pruebas/segura.js
// No reemplaza leer cada cambio: solo atrapa lo evidente. Para usar un sitio nuevo hay que agregarlo aquí a propósito, y explicar por qué.
const fs = require('fs'), path = require('path'), RAIZ = path.join(__dirname, '..');
// Después del nombre del sitio tiene que venir «/», «?», «#» o el final: así no pasa «fonts.googleapis.com.otro.sitio» ni «…com@otro.sitio».
const FIN = '(?=[/?#]|$)', SITIOS = [new RegExp('^https://fonts\\.(googleapis|gstatic)\\.com' + FIN), /^https:\/\/claude\.ai\/(new\?q=|artifact\/)/, new RegExp('^https://github\\.com/Peepklas/cloudflow' + FIN), /^http:\/\/www\.w3\.org\/2000\/svg$/];
const NO = [
  [/\b(innerHTML|outerHTML|insertAdjacentHTML|srcdoc)\b/, 'mete texto como si fuera código de la página'], [/\beval\s*\(|\bnew Function\b|\bimport\s*\(|javascript:/, 'corre código armado al vuelo'],
  [/\b(XMLHttpRequest|WebSocket|EventSource|sendBeacon|RTCPeerConnection)\b/, 'habla con otro sitio'], [/document\.(write|cookie)\b/, 'usa document.write o cookies'],
];
const NO_PY = [[/\b(subprocess|socket|ctypes|pickle)\b/, 'usa un módulo que no necesita'], [/\bos\.(system|popen|exec\w*)\b|(?<![.\w])(?:eval|exec)\(/, 'corre otros programas']];
let mal = 0; const di = (f, n, que) => { mal++; console.log(`  MAL   ${f}:${n} ${que}`); };
const archivos = d => fs.readdirSync(path.join(RAIZ, d), { withFileTypes: true }).flatMap(e => e.isDirectory() ? archivos(d + '/' + e.name) : [d + '/' + e.name]);
let van = 0;
for (const f of [...archivos('app'), 'motor/cerebro.py']) {
  if (/cerebros\.js$|\.txt$|\.json$/.test(f) && !/cerebro\.txt$/.test(f)) continue; van++;
  const py = /cerebro\.(py|txt)$/.test(f);
  fs.readFileSync(path.join(RAIZ, f), 'utf8').split('\n').forEach((l, i) => {
    const sin = /^\s*(\/\/|\*|\/\*|#)/.test(l) ? '' : l;
    for (const [re, que] of py ? NO_PY : NO) if (re.test(sin)) di(f, i + 1, que);
    if (py) { for (const [u] of l.matchAll(/https?:\/\/[^\s'"`<>)]+/g)) if (!/^https:\/\/(raw\.githubusercontent\.com\/\{REPO\}|github\.com\/\{REPO\})/.test(u)) di(f, i + 1, `nombra otro sitio: ${u}`); }
    else for (const [u] of l.matchAll(/(?:https?:)?\/\/[a-z0-9-]+(?:\.[a-z0-9-]+)+[^\s'"`<>)]*/gi)) if (!SITIOS.some(s => s.test(u))) di(f, i + 1, `nombra otro sitio: ${u}`);
  });
}
console.log(`${van} archivos. FALLAS: ${mal || 'ninguna'}`); process.exit(mal ? 1 : 0);
