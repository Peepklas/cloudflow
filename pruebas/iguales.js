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
  // el modelo que basta: los mismos modelos, pesos y ejemplos en la app y en los chats
  corre('modelo.js'); const mo = py('print(json.dumps([c.MODELOS, c.MODOS_MODELO, c.PESOS, c.EN_LA_APP]))'), pesos = Object.entries(Modelo.PESOS);
  igual(Modelo.MODELOS, mo[0], 'modelos'); igual(Object.keys(Modelo.MODOS), mo[1], 'quién elige el modelo'); igual(pesos.map(([k, f]) => [k, f.clave, f.modelo, 'esfuerzo ' + mo[2][k]?.[2], Modelo.EJEMPLO[k]]), pesos.map(([k]) => [k, mo[2][k]?.[0], mo[2][k]?.[1], Modelo.ESFUERZO[k], mo[2][k]?.[3]]), 'pesos'); igual(Object.keys(mo[2]), Object.keys(Modelo.PESOS), 'nombres de los pesos');
  for (const [k, f] of pesos) { igual(mo[3]['modelo_' + k], f.clave, `clave de ${k}`); igual(Modelo.CASOS[k], Modelo.EJEMPLO[k], `ejemplos de ${k}`); }
  for (const [peso, ts] of Object.entries({
    liviano: ['Cambia una palabra del documento', 'corregir la ortografía de este texto', 'Renombra las notas', 'Change the price in the document', 'fix typos in this text', 'Mude o preço do documento', 'Traduce esta frase al inglés'],
    pesado: ['Crear un videojuego entero', 'Hagamos una página web para mi negocio', 'Quiero armar una app desde cero', 'Build a game from scratch', 'Crie um aplicativo de receitas', 'Diseña la base de datos', 'hay un error raro que no entiendo'],
    medio: ['Escribe el guion del próximo video', 'Investiga qué anuncios funcionan', 'Write next week\'s script', 'Pesquise os concorrentes', ''] })) for (const t of ts) igual(Modelo.porPalabras(t), peso, `peso de «${t}»`);
  for (const q of ['Compara las dos ideas', '¿Me conviene subir el precio?', 'Why did it fail?', 'Quais são os riscos?']) ok(Modelo.honda(q), `«${q}» pide pensar`);
  for (const q of ['¿En qué quedamos y qué sigue?', '¿Cuánto cuesta el despacho?', 'What is the price?', 'Onde fica a nota de envio?', '?']) ok(!Modelo.honda(q), `«${q}» es buscar un dato`);
  // las formas y las líneas del cerebro grande, que el motor también deja elegir
  corre('formas.js'); const fl = py('print(json.dumps([c.FORMAS, c.LINEAS, c.OPCIONES["grande"][1], c.OPCIONES["grande_lineas"][1]]))');
  igual(Object.entries(Formas.FORMAS).map(([k, f]) => [k, f.lineas]), Object.entries(fl[0]), 'formas y sus líneas'); igual(Object.keys(Formas.LINEAS), fl[1], 'tipos de línea'); igual(Object.keys(Formas.FORMAS), fl[2], 'formas que acepta gusto'); igual(Object.keys(Formas.LINEAS), fl[3], 'líneas que acepta gusto');
  // colores que se leen, también los que inventa cada persona
  for (const [k, [a, b]] of Object.entries(Gusto.COLORES)) { ok(Gusto.contraste(a, '#ffffff') >= 5.5, `${k} con letra blanca`); ok(Gusto.contraste(a, b) >= 4.6, `${k} con su acento`); ok(Gusto.contraste(b, '#17131f') >= 9, `texto sobre el acento de ${k}`); }
  for (let r = 0; r < 256; r += 15) for (let g = 0; g < 256; g += 15) for (let b = 0; b < 256; b += 15) { const x = '#' + [r, g, b].map(v => v.toString(16).padStart(2, '0')).join(''), [p, q] = Gusto.par(x); ok(Gusto.contraste(p, '#ffffff') >= 6.5 && Gusto.contraste(p, q) >= 4.5 && Gusto.contraste(q, '#17131f') >= 9, `el color ${x} queda ilegible`); }
  for (const x of Object.values(Gusto.TEMAS)) ok(x.modo in Gusto.MODOS && x.fondo in Gusto.FONDOS && x.letra in Gusto.LETRAS && x.color in Gusto.COLORES, 'tema ' + x.nombre);
  // el cerebro grande: el índice de cada cerebro y la búsqueda en todos, con los cerebros de muestra de cada idioma
  const firma = q => d => `(${q}, 2026-12-${String(10 + d % 18).padStart(2, '0')})`, armado = { A: firma('Ana'), C: firma('Claude'), P: firma('prueba'), dia: d => `2026-12-${String(10 + d % 18).padStart(2, '0')}` };
  for (const l of ['es', 'en', 'pt']) {
    corre(`muestras/${l}.js`); Texto.hablar(l); const m = Muestras[l](armado), cerebros = { ...Object.fromEntries(Object.entries(m.cerebros).map(([id, [ficha, notas]]) => [id, { ficha: { apodos: ['el ' + id.split('-')[0]], ...ficha }, notas: notas.map(([ruta, , , texto]) => [ruta, texto]) }])), nucleo: { ficha: { nombre: 'Núcleo', que_es: '', orden: 0, apodos: [] }, notas: m.nucleo.map(([ruta, , , texto]) => [ruta, texto]) } };
    cerebros[Object.keys(m.cerebros)[0]].notas.push(['notas/Con apodos', '---\naliases: [uno, dos tres]\nestado: vigente\n---\n# Con apodos\n\n## Sección A\n\n- Un dato sobre ballenas azules.\n- Otro dato sobre ballenas grises.\n\n| Mes | Ballenas |\n|---|---|\n| enero | 12 |\n\n## ' + Texto.PALABRAS[l].antes + '\n\n- Un dato viejo sobre delfines.\n'], ['diario/2026-12-20', '- Algo que pasó con tiburones.'], ['.oculta/x', 'no cuenta']);
    // un cerebro enorme, para el tope de 300, y nombres con emojis y letras anchas, que JavaScript y Python ordenan distinto si no se cuida
    const muchas = Array.from({ length: 320 }, (_, i) => [`notas/N${String(i).padStart(3, '0')}`, `# N${i}\n\n` + Array.from({ length: 1 + i * 7 % 5 }, (_, k) => `- Dato ${k} del tema ${i % 40} sobre faros y mareas.`).join('\n') + '\n']);
    cerebros.enorme = { ficha: { nombre: 'Enorme', que_es: 'Prueba de tamaño', orden: 9, apodos: [] }, notas: [['MEMORY', `# Enorme\n\n## ${Texto.PALABRAS[l].indice}\n\n` + [3, 77, 150, 311].map(i => `- [[N${String(i).padStart(3, '0')}]]: nota elegida ${i}`).join('\n') + '\n'], ...muchas] };
    cerebros.raros = { ficha: { nombre: 'Raros', que_es: 'Nombres difíciles', orden: 10, apodos: [] }, notas: [['MEMORY', '# Raros\n'], ...['😀 Emoji', '\uff21ncho', '中文', 'zeta', '🧠 Cerebro', '\ufb01n', 'Árbol', 'a/😀 dentro', 'a/\uff5a'].map(r => [r, `# ${r}\n\n- Un dato sobre ${r} y sus cosas.\n`])] };
    const mios = Object.fromEntries(Object.entries(cerebros).map(([id, x]) => [id, Texto.conceptos(x.notas.map(([ruta, texto]) => ({ ruta, texto })))]));
    ok(mios.enorme.n === 320 && JSON.parse(mios.enorme.conceptos).length === 300 && ['N003', 'N077', 'N150', 'N311'].every(n => JSON.parse(mios.enorme.conceptos).some(c => c[0] === 'notas/' + n)), `el cerebro enorme pasa 300 conceptos y dice que tiene 320, en ${l}`);
    ok(JSON.parse(mios.raros.conceptos).length === 9, `los nombres raros entran todos, en ${l}`);
    const suyos = py(`import tempfile, pathlib
c.lengua = lambda: d["l"]
c.RAIZ = pathlib.Path(tempfile.mkdtemp())
for pid, x in d["cerebros"].items():
    c.poner_ficha(pid, x["ficha"])
    for ruta, texto in x["notas"]:
        c.escribir(c.RAIZ / pid / (ruta + ".md"), texto)
c.lengua = lambda: d["l"]
o = {"indices": {pid: c.conceptos(pid) for pid in d["cerebros"]}, "donde": []}
for q in d["preguntas"]:
    o["donde"].append([[p.carpeta, round(pts, 6), [[x[0], round(s, 6), calza] for s, x, calza in cs]] for pts, p, cs in c.donde(q)])
print(json.dumps(o))`, { l, cerebros, preguntas: [] });
    for (const id in mios) { igual(JSON.parse(mios[id].conceptos), JSON.parse(suyos.indices[id].conceptos), `conceptos de ${id} en ${l}`); igual([mios[id].v, mios[id].n], [suyos.indices[id].v, suyos.indices[id].n], `índice de ${id} en ${l}`); ok(Texto.mismoIndice(mios[id], suyos.indices[id]), `mismoIndice de ${id} en ${l}`); }
    const primero = JSON.parse(mios[Object.keys(m.cerebros)[0]].conceptos), apodada = primero.find(c => c[0] === 'notas/Con apodos');
    ok(apodada && apodada[1] === '[uno, dos tres]' && apodada[3].length === 1 && apodada[5] === 3 && apodada[4].includes(Texto.raiz('ballenas')) && !apodada[4].includes(Texto.raiz('delfines')), `la nota con apodos en ${l}: ${JSON.stringify(apodada)}`);
    ok(!primero.some(c => /diario|oculta|MEMORY/.test(c[0])), `ni diario ni ocultas en el índice en ${l}`); ok(primero.some(c => c[2]), `el índice trae para qué sirve cada nota en ${l}`);
    // las preguntas salen de los mismos cerebros: nombres de notas, palabras clave y lo que es cada uno
    const todos = Object.entries(cerebros).map(([id, x]) => ({ id, nombre: id === 'nucleo' ? 'Núcleo' : x.ficha.nombre, apodos: id === 'nucleo' ? ['núcleo', 'nucleo', 'trucos', 'core', 'tricks', 'truques'] : x.ficha.apodos, que_es: x.ficha.que_es, conceptos: Texto.leerIndice(mios[id]) }));
    const preguntas = ['ballenas', 'zzzz nada', ...todos.flatMap(p => [p.que_es, p.nombre, ...p.conceptos.slice(0, 4).flatMap(c => [c[0].split('/').at(-1), c[4].slice(0, 2).join(' '), c[2]])]).filter(q => q && Texto.raices(q).length)];
    const de = py(`import tempfile, pathlib
c.lengua = lambda: d["l"]
c.RAIZ = pathlib.Path(tempfile.mkdtemp())
for pid, x in d["cerebros"].items():
    c.poner_ficha(pid, x["ficha"])
    for ruta, texto in x["notas"]:
        c.escribir(c.RAIZ / pid / (ruta + ".md"), texto)
print(json.dumps([[[p.carpeta, round(pts, 6), [[x[0], round(s, 6), calza] for s, x, calza in cs]] for pts, p, cs in c.donde(q)] for q in d["preguntas"]]))`, { l, cerebros, preguntas });
    preguntas.forEach((q, i) => igual(Texto.donde(todos, q).map(x => [x.id, +x.pts.toFixed(6), x.cs.map(y => [y.c[0], +y.pts.toFixed(6), y.calza])]), de[i], `dónde está «${q}» en ${l}`));
    ok(Texto.donde(todos, 'ballenas')[0]?.cs[0]?.c[0] === 'notas/Con apodos', `«ballenas» lleva a su nota en ${l}`); ok(!Texto.donde(todos, 'zzzz nada').length, `lo que no está no aparece en ${l}`);
  }
  Texto.hablar('es');
  console.log(`${van} comparaciones. FALLAS: ${mal || 'ninguna'}`); process.exit(mal ? 1 : 0);
})();
