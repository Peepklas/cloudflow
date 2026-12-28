// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Texto: partir notas, buscar en ellas y unir cambios. Sin dependencias ni pantalla.
// La búsqueda es la misma de motor/cerebro.py, para que la persona y Claude encuentren lo mismo.
{
const TOPE_TROZO = 700;
const plano = t => String(t).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
// ---- lo que queda escrito en las notas. Se escribe en el idioma de la app y se entiende en cualquiera de los tres.
// La misma tabla está en motor/cerebro.py, y pruebas/palabras.py revisa que digan lo mismo.
const PALABRAS = {
  es: { va: 'En qué va', sigue: 'Sigue', reglas: 'Reglas que siempre valen', indice: 'Índice', antes: 'Antes', hasta: 'Hasta {0}:', confirmar: 'por confirmar', respuesta: 'Respuesta', definir: 'Por definir.',
    creado: 'Cerebro recién creado ({0}).', solo: 'Este cerebro es solo de {0}.', falta: 'Falta una línea que diga qué es.', trabajar: 'Cómo trabajar con {0}', sobremi: 'Sobre mí', trucos: 'Trucos', nucleo: 'Núcleo',
    nucleoes: 'Lo que sirve para todos los proyectos', nucleolee: 'Claude lee «{0}» al empezar cualquiera de ellos y busca en «{1}» cuando algo se traba.', trucoses: 'lo que costó aprender', trucoslargo: 'Lo que costó aprender y sirve para cualquier proyecto.',
    respondio: '{0} respondió en **{1}**: {2}', hecho: 'Hecho: {0}', nueva: 'nueva', viejo: 'antes: {0}', proyecto: 'proyecto creado.', pregunta: 'Pregunta de {0}: {1}', traida: 'Traída de una copia el {0}' },
  en: { va: 'Where it stands', sigue: 'Next', reglas: 'Rules that always apply', indice: 'Index', antes: 'Earlier', hasta: 'Until {0}:', confirmar: 'to confirm', respuesta: 'Answer', definir: 'To be decided.',
    creado: 'Brain just created ({0}).', solo: 'This brain is only about {0}.', falta: 'It still needs a line that says what it is.', trabajar: 'How to work with {0}', sobremi: 'About me', trucos: 'Tricks', nucleo: 'Core',
    nucleoes: 'What is useful in every project', nucleolee: 'Claude reads “{0}” when starting any of them and looks in “{1}” when something gets stuck.', trucoses: 'what was hard to learn', trucoslargo: 'What was hard to learn and helps in any project.',
    respondio: '{0} answered in **{1}**: {2}', hecho: 'Done: {0}', nueva: 'new', viejo: 'before: {0}', proyecto: 'project created.', pregunta: 'Question from {0}: {1}', traida: 'Brought in from a copy on {0}' },
  pt: { va: 'Como está', sigue: 'Próximo', reglas: 'Regras que sempre valem', indice: 'Índice', antes: 'Antes', hasta: 'Até {0}:', confirmar: 'a confirmar', respuesta: 'Resposta', definir: 'A definir.',
    creado: 'Cérebro recém-criado ({0}).', solo: 'Este cérebro é só de {0}.', falta: 'Falta uma linha dizendo o que é.', trabajar: 'Como trabalhar com {0}', sobremi: 'Sobre mim', trucos: 'Truques', nucleo: 'Núcleo',
    nucleoes: 'O que serve para todos os projetos', nucleolee: 'Claude lê “{0}” ao começar qualquer um deles e procura em “{1}” quando algo trava.', trucoses: 'o que custou aprender', trucoslargo: 'O que custou aprender e serve para qualquer projeto.',
    respondio: '{0} respondeu em **{1}**: {2}', hecho: 'Feito: {0}', nueva: 'nova', viejo: 'antes: {0}', proyecto: 'projeto criado.', pregunta: 'Pergunta de {0}: {1}', traida: 'Trazida de uma cópia em {0}' },
};
// con qué parte cada título, sin tildes: así una nota escrita en un idioma sirve en los otros
const TITULOS = { va: ['en que va', 'where it stands', 'where things stand', 'como esta'], sigue: ['sigue', 'next', 'proximo', 'a seguir'], reglas: ['reglas', 'rules', 'regras'], indice: ['indice', 'index'], confirmar: ['por confirmar', 'to confirm', 'a confirmar'] };
const ANTES = ['antes', 'earlier'], SIN_DEFINIR = /por definir|to be decided|a definir/i, POR_CONFIRMAR = '(?:por confirmar|to confirm|a confirmar)', RESPUESTA = /\*\*(?:Respuesta|Answer|Resposta):\*\*/;
let lengua = 'es';
const palabra = (k, ...x) => PALABRAS[lengua][k].replace(/\{(\d)\}/g, (_, i) => x[i]);
const sinSignos = t => plano(t).replace(/^[ :.¿?]+|[ :.¿?]+$/g, '');
/** ¿Este título es el de esa sección, en cualquiera de los idiomas? */
const esTitulo = (t, k) => { const p = sinSignos(t); return k === 'antes' ? ANTES.includes(p) : TITULOS[k].some(x => p.startsWith(x)); };

// ---- buscar: cada idioma tiene sus meses, sus palabras vacías y sus terminaciones
const MESES = { es: 'ene feb mar abr may jun jul ago sep oct nov dic'.split(' '), en: 'jan feb mar apr may jun jul aug sep oct nov dec'.split(' '), pt: 'jan fev mar abr mai jun jul ago set out nov dez'.split(' ') };
const LARGOS = { es: 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre', en: 'january february march april may june july august september october november december', pt: 'janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro' };
const LISTAS = {
  es: `a al algo ante aqui asi aun cada como con cual cuales cuando cuanta cuanto cuantas cuantos de del
desde donde dos e el ella ellos en entre era es esa ese eso esta estan este esto fue ha hace hacemos hacen hacer hago hagas hagan
hay la las le les lo los me mi mis mucho muy nada ni no nos o para pero por porque que quien quienes se sea
segun ser si sin sobre son su sus tan te tiene tienen todo tu tus un una uno unos y ya yo usa usan usamos va van
sale salen queda quedan dice dime saber`,
  en: `a about all am an and any are as at be been being but by can could did do does doing done each every for from
get gets go goes going got had has have having he her here his how i if in into is it its just know let made make makes may me might must
my no nor not of off on only or our out over own say says shall she should so some than that the their them then there these they this those to too
under up us use used uses using very was we were what when where which while who whom whose why will with without would you your`,
  pt: `a ao aos aquela aquele aqui as assim ate cada com como da das de dela dele deles diz do dos dois e ela elas ele eles em entre era essa esse esta estao este
eu faz fazem fazemos fazer foi ha isso isto ja la lhe mais mas me meu meus mim minha minhas muito na nada nao nas nem no nos nossa nosso num numa o onde os ou
para pela pelas pelo pelos por porque qual quais quando quanta quantas quanto quantos que quem saber se sem ser seu seus so sobre sao sua suas tambem te tem temos
ter toda todas todo todos tu um uma umas uns usa usam usamos vai vao voce voces fica ficam`,
};
const TERMINACIONES = {
  es: `amientos amiento imientos imiento aciones acion uciones ucion adoras adores adora ador idades idad
amente mente ancias ancia encias encia ismos ismo istas ista ables able ibles ible osos osas oso osa
ariamos eriamos iriamos aremos eremos iremos aramos ieramos asemos abamos ariais arian erian irian aria eria iria
aron ieron aban ando iendo yendo aran eran iran ados adas idos idas ado ada ido ida aba ia ian
ar er ir an en as es os a e o i`,
  en: `izations ization ations ation ments ment nesses ness ingly edly ings ing iest ier ied ies ers er est ed es ly s e y`,
  pt: `amentos amento imentos imento acoes acao icoes icao ucoes ucao adoras adores adora ador idades idade
amente mente ancias ancia encias encia ismos ismo istas ista aveis avel iveis ivel osos osas oso osa
ariamos eriamos iriamos aremos eremos iremos assemos avamos ariam eriam iriam aria eria iria
aram eram iram ando endo indo avam ados adas idos idas ado ada ido ida ava iam ia
ar er ir am em ou eu iu as es os a e o i`,
};
const NUMEROS = /(?<![\d.,/-])(\d{1,2})[-/](\d{1,2})(?:[-/](?:\d{4}|\d{2}))?(?![\d-])/g;
const REGLAS = Object.fromEntries(Object.keys(LISTAS).map(l => {
  const mes = new Map(); MESES[l].forEach((m, i) => mes.set(m, i + 1)); LARGOS[l].split(' ').forEach((m, i) => mes.set(m, i + 1)); if (l === 'es') { mes.set('set', 9); mes.set('sept', 9); mes.set('setiembre', 9); } if (l === 'en') mes.set('sept', 9);
  const m = [...mes.keys()].sort((a, b) => b.length - a.length).join('|');
  return [l, { vacias: new Set(LISTAS[l].split(/\s+/)), sufijos: TERMINACIONES[l].split(/\s+/).sort((a, b) => b.length - a.length), fechas: [
    [/\b\d{4}-(\d{2})-(\d{2})\b/g, a => [+a[2], +a[1]]],
    ...(l === 'en' ? [[new RegExp(`\\b(${m})\\s+(\\d{1,2})(?:st|nd|rd|th)?\\b(?!:)`, 'g'), a => [+a[2], mes.get(a[1])]], [new RegExp(`\\b(\\d{1,2})(?:st|nd|rd|th)?\\s+(?:of\\s+)?(${m})\\b`, 'g'), a => [+a[1], mes.get(a[2])]], [NUMEROS, a => +a[1] > 12 ? [+a[1], +a[2]] : [+a[2], +a[1]]]]
      : [[new RegExp(`\\b(\\d{1,2})\\s*(?:de\\s+|-)?(${m})\\b`, 'g'), a => [+a[1], mes.get(a[2])]], [NUMEROS, a => [+a[1], +a[2]]]]),
  ] }];
}));
function sacarFechas(p) {
  const out = [];
  for (const [re, leer] of REGLAS[lengua].fechas) p = p.replace(re, (...a) => {
    const [d, mes] = leer(a);
    if (d >= 1 && d <= 31 && mes >= 1 && mes <= 12) { out.push('#' + String(mes).padStart(2, '0') + String(d).padStart(2, '0')); return ' '; }
    return a[0];
  });
  return [out, p];
}
const palabras = p => p.match(/[a-z0-9]+/g) || [];
const fichas = t => { const p = plano(t); return [...palabras(p), ...sacarFechas(p)[0]]; };

const PRONOMBRE = /^(.{2,}(?:ar|er|ir|ando|iendo))(?:se)?(?:me|se|la|le|lo|las|les|los|nos)$/;
const cacheRaiz = new Map();
/** Raíz simple: «subir», «subida» y «suben» dan lo mismo; en inglés, «ship», «shipping» y «shipped». */
function raiz(w) {
  if (w.length < 4 || !/^[a-z]+$/.test(w)) return w;
  let r = cacheRaiz.get(w);
  if (r !== undefined) return r;
  r = lengua === 'es' && PRONOMBRE.exec(w)?.[1] || w;
  for (const s of REGLAS[lengua].sufijos) if (r.endsWith(s) && r.length - s.length >= 3) { r = r.slice(0, -s.length); break; }
  if (lengua === 'en') r = r.replace(/([bdgmnprt])\1$/, '$1');
  cacheRaiz.set(w, r);
  return r;
}
const util = w => !REGLAS[lengua].vacias.has(w) && w !== '00' && (w.length > 1 || /\d/.test(w));
function raices(t) {
  const [f, resto] = sacarFechas(plano(t));
  return [...new Set([...f, ...palabras(resto).filter(util).map(raiz)])];
}
function parejas(t) {
  const out = new Set(); let ant = null;
  for (const w of palabras(plano(t))) {
    const r = util(w) ? raiz(w) : null;
    if (ant && r) out.add(ant + ' ' + r);
    ant = r;
  }
  return out;
}

// ---- notas
function separar(t) {
  const m = /^---\n([\s\S]*?)\n---\n?/.exec(t);
  if (!m) return { props: {}, cab: '', cuerpo: t };
  const props = {};
  for (const l of m[1].split('\n')) {
    const k = /^([\w-]+)\s*:(.*)$/.exec(l);
    if (k) props[k[1]] = k[2].trim().replace(/^["']|["']$/g, '');
  }
  return { props, cab: m[0], cuerpo: t.slice(m[0].length) };
}
function conPropiedad(t, clave, valor) {
  const { props, cab, cuerpo } = separar(t), linea = `${clave}: ${valor}`;
  if (!cab) return `---\n${linea}\n---\n${t.replace(/^\n+/, '')}`;
  if (clave in props) return cab.replace(new RegExp(`^${clave}\\s*:.*$`, 'm'), () => linea) + cuerpo;
  const i = cab.lastIndexOf('---');
  return cab.slice(0, i) + linea + '\n---\n' + cuerpo;
}
const nombreDe = ruta => ruta.slice(ruta.lastIndexOf('/') + 1);
const carpetaDe = ruta => ruta.includes('/') ? ruta.slice(0, ruta.lastIndexOf('/')) : '';
const esHistoria = ruta => /^(diario|archivo)\//.test(ruta);
const limpiarNombre = n => n.replace(/[\\/:*?"<>|#^\[\]¿¡]/g, ' ').replace(/\s+/g, ' ').replace(/^[ .]+|[ .]+$/g, '').slice(0, 90);
const idDe = n => plano(n).replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 80) || 'nota';

function trozar(nota) {
  const { props, cuerpo } = separar(nota.texto), estado = props.estado || 'vigente';
  const out = []; let sec = '', vieja = 0, buf = [], ini = 0, codigo = false, tabla = [];
  const lineas = cuerpo.split('\n');
  const soltar = () => {
    const t = buf.join('\n').trim(); const l = ini; buf = [];
    if (t && !/^[-*_\s]+$/.test(t)) out.push({ nota, titulo: nombreDe(nota.ruta), apodos: props.aliases || '', seccion: sec, texto: t, linea: l,
      antigua: !!vieja || plano(estado).startsWith('reemplaz'), estado });
  };
  const largo = () => buf.reduce((s, x) => s + x.length, 0);
  const meter = (l, i) => { if (!buf.length) ini = i; buf.push(l); };
  lineas.forEach((linea, i) => {
    const pelada = linea.trimStart();
    if (pelada.startsWith('```')) { codigo = !codigo; meter(linea, i); if (!codigo) soltar(); return; }
    if (codigo) { meter(linea, i); if (largo() > TOPE_TROZO) soltar(); return; }
    const m = /^(#{1,6})\s+(.*)$/.exec(linea);
    if (m) {
      soltar(); tabla = [];
      const nivel = m[1].length;
      if (vieja && nivel <= vieja) vieja = 0;
      if (esTitulo(m[2], 'antes')) vieja = nivel;
      sec = nivel > 1 ? m[2].trim() : '';
      return;
    }
    if (pelada.startsWith('|')) {
      if (!tabla.length) { soltar(); tabla = [linea]; }
      else if (tabla.length === 1 && /^[|:\-\s]+$/.test(linea)) tabla.push(linea);
      else { buf = [...tabla, linea]; ini = i; soltar(); }
      return;
    }
    tabla = [];
    if (!linea.trim()) { soltar(); return; }
    if (/^([-*+]|\d+[.)])\s/.test(linea) || largo() + linea.length > TOPE_TROZO) soltar();
    meter(linea, i);
  });
  soltar();
  return out;
}
const letras = t => (t.match(/[\p{L}\p{N}_]/gu) || []).length;
const soloEnlaces = t => letras(t.replace(/!?\[\[[^\]]*\]\]|https?:\/\/\S+/g, '')) < 0.35 * letras(t) || /^(Ver|Relacionado|Fuentes|See|Related|Sources|Veja|Relacionadas|Fontes)\b.{0,12}:/.test(t);

/** Ordena los trozos de las notas según la pregunta. Devuelve grupos {nota, seccion, trozos, valor}. */
function buscar(notas, pregunta, { historia = false, max = 12 } = {}) {
  const rs = raices(pregunta);
  if (!rs.length) return [];
  const trozos = [];
  for (const n of notas) {
    if (n.ruta === 'MEMORY' || n.ruta === 'examen' || (!historia && esHistoria(n.ruta))) continue;
    n._trozos ??= trozar(n);
    for (const t of n._trozos) if (historia || !t.antigua) trozos.push(t);
  }
  if (!trozos.length) return [];
  for (const t of trozos) {
    if (t.cuenta) continue;
    const c = new Map(), mas = (k, v) => c.set(k, (c.get(k) || 0) + v);
    for (const f of fichas(t.texto)) mas(raiz(f), 1);
    t.propias = new Set(c.keys());
    for (const [x, peso] of [[t.titulo, 3], [t.apodos, 3], [t.seccion, 2]]) for (const f of fichas(x)) mas(raiz(f), peso);
    t.cuenta = c; t.total = [...c.values()].reduce((a, b) => a + b, 0);
  }
  const N = trozos.length, medio = trozos.reduce((s, t) => s + t.total, 0) / N;
  const df = rs.map(r => trozos.reduce((s, t) => s + (t.cuenta.has(r) ? 1 : 0), 0));
  const idf = df.map(d => Math.log(1 + (N - d + 0.5) / (d + 0.5)));
  const total = idf.reduce((s, w, i) => s + (df[i] ? w : 0), 0) || 1, duplas = parejas(pregunta);
  const pares = [], puntos = trozos.map((t, i) => {
    const norma = 0.35 + 0.65 * t.total / medio; let pts = 0, hay = 0;
    rs.forEach((r, i) => { const x = t.cuenta.get(r); if (x) { pts += idf[i] * x * 2.2 / (x + 1.2 * norma); hay += idf[i]; } });
    pts *= 0.3 + 0.7 * hay / total;
    if (pts && duplas.size) {
      const fs = palabras(plano(t.titulo + ' . ' + t.texto)).map(raiz), juntas = new Set();
      for (let i = 1; i < fs.length; i++) { const d = fs[i - 1] + ' ' + fs[i]; if (duplas.has(d)) juntas.add(d); }
      pts *= 1 + 0.35 * juntas.size; pares[i] = juntas.size;
    }
    if (soloEnlaces(t.texto)) pts *= 0.3;
    if (t.antigua || esHistoria(t.nota.ruta)) pts *= 0.7; else if (t.estado !== 'vigente') pts *= 0.85;
    return pts;
  });
  if (!(Math.max(...puntos) > 0)) return [];
  const grupos = new Map();
  trozos.forEach((t, i) => { const k = t.nota.id + '\u0001' + t.seccion + '\u0001' + t.antigua; grupos.has(k) ? grupos.get(k).push(i) : grupos.set(k, [i]); });
  const valor = ids => { const v = ids.map(i => puntos[i]).sort((a, b) => b - a); return v[0] + 0.15 * v.slice(1, 4).reduce((a, b) => a + b, 0); };
  const orden = [...grupos.values()].map(ids => ({ ids, v: valor(ids) })).sort((a, b) => b.v - a.v);
  const peso = new Map(rs.map((r, i) => [r, idf[i]])), sal = [];
  for (const { ids, v } of orden) {
    if (sal.length >= max || v < 0.3 * orden[0].v) break;
    let elegidos = ids;
    if (ids.reduce((s, i) => s + trozos[i].texto.length + 1, 0) > 900) {
      const propio = i => rs.reduce((s, r) => s + (trozos[i].propias.has(r) ? peso.get(r) : 0), 0);
      const lista = ids.map(i => [i, propio(i)]).sort((a, b) => b[1] - a[1] || puntos[b[0]] - puntos[a[0]]);
      let suma = 0; elegidos = [];
      for (const [i, p] of lista.slice(0, 4)) {
        if (p < 0.4 * lista[0][1] || suma + trozos[i].texto.length > 1200) continue;
        elegidos.push(i); suma += trozos[i].texto.length + 1;
      }
      if (!elegidos.length) elegidos = [lista[0][0]];
      elegidos.sort((a, b) => a - b);
    }
    const t = trozos[ids[0]], mejor = ids.reduce((a, b) => (pares[b] || 0) - (pares[a] || 0) > 0 || (pares[b] || 0) === (pares[a] || 0) && puntos[b] > puntos[a] ? b : a);
    sal.push({ nota: t.nota, seccion: t.seccion, antigua: t.antigua, estado: t.estado, trozos: elegidos.map(i => trozos[i]), mejor: trozos[mejor], valor: v });
  }
  return sal;
}
/** El mismo formato que recibe Claude desde el motor. */
function comoTexto(grupos, tope = 2500) {
  const sal = [], vistos = new Set(); let usado = 0;
  for (const g of grupos) {
    let cab = g.nota.ruta + (g.seccion ? ' › ' + g.seccion : '') + (g.antigua ? ' · ANTES, ya no vale' : g.estado !== 'vigente' ? ' · ' + g.estado : '');
    const lineas = [];
    for (const t of g.trozos) {
      const k = palabras(plano(t.texto)).join(' '); if (vistos.has(k)) continue; vistos.add(k);
      lineas.push(t.texto.startsWith('|') && lineas.at(-1)?.startsWith('|') ? t.texto.split('\n').at(-1) : t.texto);
    }
    const b = `[${cab}]\n${lineas.join('\n')}`;
    if (!lineas.length || (usado && usado + b.length > tope)) continue;
    sal.push(b.slice(0, tope)); usado += b.length + 2;
  }
  return sal.join('\n\n');
}

// ---- comparar y unir por líneas
function parear(a, b) {            // subsecuencia común más larga: para cada línea de a, su par en b o -1
  let i0 = 0, a1 = a.length, b1 = b.length;
  const par = new Array(a.length).fill(-1);
  while (i0 < a1 && i0 < b1 && a[i0] === b[i0]) { par[i0] = i0; i0++; }
  while (a1 > i0 && b1 > i0 && a[a1 - 1] === b[b1 - 1]) { a1--; b1--; par[a1] = b1; }
  const n = a1 - i0, m = b1 - i0;
  if (!n || !m || n * m > 4e6) return par;
  const w = m + 1, L = new Uint16Array((n + 1) * w);
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
    L[i * w + j] = a[i0 + i] === b[i0 + j] ? L[(i + 1) * w + j + 1] + 1 : Math.max(L[(i + 1) * w + j], L[i * w + j + 1]);
  for (let i = 0, j = 0; i < n && j < m;) {
    if (a[i0 + i] === b[i0 + j]) { par[i0 + i] = i0 + j; i++; j++; }
    else if (L[(i + 1) * w + j] >= L[i * w + j + 1]) i++; else j++;
  }
  return par;
}
function diferencias(antes, ahora) {   // [{s:' '|'-'|'+', t}]
  const a = antes.split('\n'), b = ahora.split('\n'), par = parear(a, b), out = []; let j = 0;
  a.forEach((t, i) => {
    if (par[i] < 0) { out.push({ s: '-', t }); return; }
    while (j < par[i]) out.push({ s: '+', t: b[j++] });
    out.push({ s: ' ', t }); j++;
  });
  while (j < b.length) out.push({ s: '+', t: b[j++] });
  return out;
}
const iguales = (a, b) => a.length === b.length && a.every((l, i) => l === b[i]);
/** Si z es x con líneas de más antes o después, las pone junto a y, sin que caigan en «Antes». */
function soloAgrega(x, y, z) {
  if (!x.length) return [...y, ...z.filter(l => !y.includes(l))];
  if (z.length > x.length && iguales(z.slice(-x.length), x)) return [...z.slice(0, -x.length), ...y];
  if (z.length > x.length && iguales(z.slice(0, x.length), x)) {
    let k = y.findIndex(l => /^## /.test(l) && esTitulo(l.slice(3), 'antes')); if (k < 0) k = y.length; else while (k && !y[k - 1].trim()) k--;
    return [...y.slice(0, k), ...z.slice(x.length), ...y.slice(k)];
  }
  return null;
}
/** Une lo que escribieron dos a la vez. Donde chocan, quedan las dos versiones. */
function unir(base, mio, suyo) {
  if (mio === base || mio === suyo) return { texto: suyo, choques: 0 };
  if (suyo === base) return { texto: mio, choques: 0 };
  const o = base.split('\n'), a = mio.split('\n'), b = suyo.split('\n'), pa = parear(o, a), pb = parear(o, b);
  const out = []; let i = 0, ia = 0, ib = 0, choques = 0;
  const cerrar = (ho, ha, hb) => {
    const x = o.slice(i, ho), y = a.slice(ia, ha), z = b.slice(ib, hb);
    if (iguales(y, z) || iguales(z, x)) out.push(...y);
    else if (iguales(y, x)) out.push(...z);
    else { const r = soloAgrega(x, y, z) || soloAgrega(x, z, y); if (r) out.push(...r); else { choques++; out.push(...y, ...z.filter(l => !y.includes(l))); } }
  };
  for (let k = 0; k < o.length; k++) if (pa[k] >= 0 && pb[k] >= 0) {
    cerrar(k, pa[k], pb[k]); out.push(o[k]); i = k + 1; ia = pa[k] + 1; ib = pb[k] + 1;
  }
  cerrar(o.length, a.length, b.length);
  return { texto: out.join('\n'), choques };
}

// ---- el cerebro grande: qué conceptos tiene cada cerebro, y en cuál hay algo sobre un tema
// Lo mismo hace motor/cerebro.py (conceptos, donde), y pruebas/iguales.js revisa que salgan iguales.
const V_INDICE = 1, MAX_CLAVES = 12, MAX_SECCIONES = 8, MAX_CONCEPTOS = 300;
const corte = (t, n) => [...t].slice(0, n).join('');
/** Ordena como Python: letra por letra y no por pedazos de letra (cambia con algunos emojis y letras raras). */
const ASTRAL = /[\ud800-\udfff]/;
function porPuntos(a, b) {
  if (!ASTRAL.test(a) && !ASTRAL.test(b)) return a < b ? -1 : a > b ? 1 : 0;
  const x = [...a], y = [...b]; for (let i = 0; i < x.length && i < y.length; i++) if (x[i] !== y[i]) return x[i].codePointAt(0) - y[i].codePointAt(0);
  return x.length - y.length;
}
/** De la sección «Índice» del resumen: nombre de la nota, sin tildes → para qué sirve. */
function paraQue(memoria) {
  const out = new Map(); let en = false;
  for (const linea of separar(memoria).cuerpo.split('\n')) {
    let m = /^(#{1,6})\s+(.*)$/.exec(linea);
    if (m) { en = esTitulo(m[2], 'indice'); continue; }
    m = en && /\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]\s*[:—–-]?\s*(.*)$/.exec(linea);
    if (m) { const k = plano(m[1].trim().split('/').at(-1)); if (!out.has(k)) out.set(k, corte(m[2].trim(), 140)); }
  }
  return out;
}
/** Lo que el cerebro grande sabe de un cerebro: sus conceptos, uno por nota, sin los datos.
 *  Cada concepto es [ruta, apodos, para qué sirve, secciones, palabras clave, cuántos datos tiene]. */
function conceptos(notas) {
  const res = notas.find(n => n.ruta === 'MEMORY'), para = res ? paraQue(res.texto) : new Map(), lista = [];
  const vs = notas.filter(n => n.ruta !== 'MEMORY' && n.ruta !== 'examen' && !esHistoria(n.ruta) && !n.ruta.split('/').some(x => x.startsWith('.'))).sort((a, b) => porPuntos(a.ruta, b.ruta));
  for (const n of vs) {
    const trozos = (n._trozos ??= trozar(n)).filter(t => !t.antigua), titulo = nombreDe(n.ruta), apodos = corte((separar(n.texto).props.aliases || '').trim(), 120);
    const secciones = [...new Set(trozos.map(t => t.seccion).filter(Boolean))].slice(0, MAX_SECCIONES).map(s => corte(s, 60)), pq = para.get(plano(titulo)) || '', cuenta = new Map();
    for (const t of trozos) for (const x of fichas(t.texto)) if (x.length >= 4 && /^[a-z]+$/.test(x) && !REGLAS[lengua].vacias.has(x)) { const r = raiz(x); cuenta.set(r, (cuenta.get(r) || 0) + 1); }
    const ya = new Set([titulo, apodos, pq, ...secciones].flatMap(c => fichas(c).map(raiz)));
    const claves = [...cuenta].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0)).map(x => x[0]).filter(r => !ya.has(r)).slice(0, MAX_CLAVES);
    lista.push([n.ruta, apodos, pq, secciones, claves, trozos.length]);
  }
  // un cerebro enorme pasa los que más dicen: primero los que el resumen explica, después los que tienen más datos
  const pasan = lista.length > MAX_CONCEPTOS ? [...lista].sort((a, b) => !a[2] - !b[2] || b[5] - a[5] || porPuntos(a[0], b[0])).slice(0, MAX_CONCEPTOS).sort((a, b) => porPuntos(a[0], b[0])) : lista;
  return { v: V_INDICE, n: lista.length, conceptos: JSON.stringify(pasan) };
}
/** ¿Dicen lo mismo dos índices? Se compara lo que dicen, no cómo están escritos. */
function mismoIndice(a, b) {
  try { return !!a && !!b && a.v === b.v && a.n === b.n && JSON.stringify(JSON.parse(a.conceptos || '[]')) === JSON.stringify(JSON.parse(b.conceptos || '[]')); } catch { return false; }
}
/** Los conceptos de un índice guardado, ya como lista. Si está mal escrito o es de otra versión, nada. */
function leerIndice(d) {
  try { const l = JSON.parse(d?.conceptos || 'null'); return Array.isArray(l) ? l.filter(c => Array.isArray(c) && c.length >= 6) : null; } catch { return null; }
}
function pesosConcepto(c) {
  const w = new Map(), pon = (texto, peso) => { for (const f of fichas(texto)) { const r = raiz(f); if ((w.get(r) || 0) < peso) w.set(r, peso); } }, partes = String(c[0]).split('/');
  pon(partes.at(-1), 4); pon(String(c[1] || ''), 4); pon(String(c[2] || ''), 3);
  for (const s of c[3] || []) pon(String(s), 2);
  for (const k of c[4] || []) w.set(String(k), Math.max(w.get(String(k)) || 0, 1.5));
  for (const x of partes.slice(0, -1)) pon(x, 1);
  return w;
}
/** En qué cerebros y en qué conceptos hay algo sobre la pregunta, mirando solo los índices.
 *  cerebros: [{id, nombre, apodos, que_es, conceptos}]. Devuelve [{id, pts, cs: [{pts, c, calza}]}], el mejor primero. */
function donde(cerebros, pregunta) {
  const rs = raices(pregunta); if (!rs.length) return [];
  const de = cerebros.map(p => (p.conceptos || []).map(c => [c, pesosConcepto(c)])), total = de.reduce((s, v) => s + v.length, 0) || 1;
  const df = rs.map(r => de.reduce((s, v) => s + v.reduce((t, [, w]) => t + (w.has(r) ? 1 : 0), 0), 0)), idf = df.map(d => Math.log(1 + (total - d + 0.5) / (d + 0.5))), todo = idf.reduce((a, b) => a + b, 0) || 1, sal = [];
  cerebros.forEach((p, i) => {
    const wb = new Map();
    for (const [texto, peso] of [[p.nombre || '', 3], [(p.apodos || []).join(' '), 3], [p.que_es || '', 1.5]]) for (const x of fichas(texto)) { const r = raiz(x); wb.set(r, Math.max(wb.get(r) || 0, peso)); }
    const suyo = rs.reduce((s, r, k) => s + idf[k] * (wb.get(r) || 0), 0) * 0.5, cs = [];
    for (const [c, w] of de[i]) {
      const calza = rs.filter(r => w.has(r)); if (!calza.length) continue;
      let a = 0, b = 0; rs.forEach((r, k) => { if (w.has(r)) { a += idf[k] * w.get(r); b += idf[k]; } });
      cs.push({ pts: a * (0.4 + 0.6 * b / todo), c, calza });
    }
    cs.sort((x, y) => y.pts - x.pts || porPuntos(String(x.c[0]), String(y.c[0])));
    const pts = (cs.length ? cs[0].pts + 0.25 * cs.slice(1, 3).reduce((s, x) => s + x.pts, 0) : 0) + suyo;
    if (pts > 0) sal.push({ id: p.id, pts, cs: cs.filter(x => x.pts >= 0.3 * cs[0].pts).slice(0, 3) });
  });
  sal.sort((x, y) => y.pts - x.pts || (x.id < y.id ? -1 : 1));
  return sal.filter(x => x.pts >= 0.25 * sal[0].pts);
}

const Texto = { plano, fichas, raiz, raices, separar, conPropiedad, nombreDe, carpetaDe, esHistoria, limpiarNombre, idDe, trozar, buscar, comoTexto, diferencias, unir, MESES, PALABRAS, POR_CONFIRMAR, RESPUESTA, SIN_DEFINIR, palabra, esTitulo,
  V_INDICE, conceptos, mismoIndice, leerIndice, donde,
  get lengua() { return lengua; }, hablar(l) { if (l in PALABRAS && l !== lengua) { lengua = l; cacheRaiz.clear(); } } };
if (typeof module !== 'undefined') module.exports = Texto; else window.Texto = Texto;
}
