// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Copias: qué versión es esta app, cómo se pone una nueva sin tocar las notas, y cómo se bajan y se traen en un .zip.
//   Los archivos de la app y las notas viven aparte: una versión nueva cambia solo los archivos. Cada persona decide cuándo ponerla.
//   proyectos/nucleo.app       {version, act, cambiados[]}   la versión que abrió esta persona, y qué archivos cambió por su cuenta
//   proyectos/nucleo.novedad   {version, act}                Claude vio que hay una más nueva
//   proyectos/nucleo.formato   cómo están guardados los datos. Si cambia, PASOS los convierte y deja lo anterior en respaldos/
{
const VERSION = '1.4.1', FORMATO = 1, REPO = 'https://github.com/Peepklas/cloudflow';
const { h } = Md, { idDe, plano, limpiarNombre, nombreDe, palabra, separar } = Texto;

// ---------------------------------------------------------------- cuando cambia cómo se guardan los datos
/** {a: 2, hacer: async ({leer, poner}) => {…}}: convierte los datos al formato 2. Tiene que poder repetirse sin dañar nada, y nunca borra.
 *  leer(colección) da [{id, ruta, datos}]; poner(ruta, datos) guarda antes lo que había en respaldos/<a>/docs. */
const PASOS = [];
/** Lleva los datos hasta el formato de esta app. Si se corta a la mitad, la próxima vez parte de nuevo desde el mismo paso. */
async function convertir(db, tiene, pasos = PASOS, hasta = FORMATO) {
  for (const p of pasos.filter(p => p.a > tiene && p.a <= hasta).sort((x, y) => x.a - y.a)) {
    const leer = async col => (await db.collection(col).get()).docs.map(d => ({ id: d.id, ruta: `${col}/${d.id}`, datos: d.data() }));
    const poner = async (ruta, datos) => {
      const d = await db.doc(ruta).get(), r = db.doc(`respaldos/${p.a}/docs/${ruta.replaceAll('/', '~')}`);
      if (d.exists && !(await r.get()).exists) await r.set({ ruta, datos: d.data(), act: new Date().toISOString() });
      await db.doc(ruta).set(datos);
    };
    await p.hacer({ leer, poner }); await db.doc('proyectos/nucleo').update({ formato: p.a });
  }
}

const partes = v => (String(v || '0').match(/\d+/g) || [0]).slice(0, 3).map(Number);
/** ¿La versión a es más nueva que la b? */
function mayor(a, b) { const [x, y] = [partes(a), partes(b)]; for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); return false; }

// ---------------------------------------------------------------- .zip
const CRC = Uint32Array.from({ length: 256 }, (_, i) => { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ c >>> 1 : c >>> 1; return c; });
const crc = b => { let c = 0xFFFFFFFF; for (const x of b) c = CRC[(c ^ x) & 255] ^ c >>> 8; return (c ^ 0xFFFFFFFF) >>> 0; };
function zip(archivos) {      // [[nombre, Uint8Array]] sin comprimir
  const en = new TextEncoder(), sale = [], indice = []; let pos = 0; const d = new Date(), f = (d.getFullYear() - 1980) << 9 | (d.getMonth() + 1) << 5 | d.getDate(), hr = d.getHours() << 11 | d.getMinutes() << 5;
  for (const [nombre, b] of archivos) {
    const n = en.encode(nombre), c = crc(b);
    const cab = (sig, extra) => { const v = new DataView(new ArrayBuffer(extra ? 46 : 30)); let o = 0; const w = (x, t) => { t === 4 ? v.setUint32(o, x, true) : v.setUint16(o, x, true); o += t; }; w(sig, 4); if (extra) w(20, 2); w(20, 2); w(0x800, 2); w(0, 2); w(hr, 2); w(f, 2); w(c, 4); w(b.length, 4); w(b.length, 4); w(n.length, 2); w(0, 2); if (extra) { w(0, 2); w(0, 2); w(0, 2); w(0, 4); w(pos, 4); } return new Uint8Array(v.buffer); };
    indice.push(cab(0x02014b50, true), n); const l = cab(0x04034b50); sale.push(l, n, b); pos += l.length + n.length + b.length;
  }
  const ti = indice.reduce((s, x) => s + x.length, 0), v = new DataView(new ArrayBuffer(22)); v.setUint32(0, 0x06054b50, true); v.setUint16(8, archivos.length, true); v.setUint16(10, archivos.length, true); v.setUint32(12, ti, true); v.setUint32(16, pos, true);
  return new Blob([...sale, ...indice, v], { type: 'application/zip' });
}
/** Abre un .zip, también los que vienen comprimidos. Devuelve [{nombre, leer()}] sin carpetas ni archivos ocultos. */
const MAX_ARCHIVO = 50 * 1024 * 1024;      // ningún archivo de una copia pasa de esto ya descomprimido
function abrirZip(b) {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength), de = new TextDecoder(), out = []; let i = b.length - 22;
  while (i >= 0 && v.getUint32(i, true) !== 0x06054b50) i--; if (i < 0) throw new Error('zip');
  const n = v.getUint16(i + 10, true); let p = v.getUint32(i + 16, true);
  for (let k = 0; k < n; k++) {
    if (p + 46 > b.length || v.getUint32(p, true) !== 0x02014b50) throw new Error('zip');
    const modo = v.getUint16(p + 10, true), suma = v.getUint32(p + 16, true), chico = v.getUint32(p + 20, true), grande = v.getUint32(p + 24, true), ln = v.getUint16(p + 28, true), le = v.getUint16(p + 30, true), lc = v.getUint16(p + 32, true), en = v.getUint32(p + 42, true), nombre = de.decode(b.subarray(p + 46, p + 46 + ln)).replaceAll('\\', '/');
    const f = v.getUint16(p + 14, true), hr = v.getUint16(p + 12, true), dia = new Date(1980 + (f >> 9), (f >> 5 & 15) - 1, f & 31, hr >> 11, hr >> 5 & 63); p += 46 + ln + le + lc; if (nombre.endsWith('/') || nombre.split('/').some(x => x.startsWith('.') || x === '__MACOSX' || x === '..')) continue;
    out.push({ nombre, largo: grande, act: f && !isNaN(dia) ? dia.toISOString() : '', async leer() {
      const ini = en + 30 + v.getUint16(en + 26, true) + v.getUint16(en + 28, true), d = b.subarray(ini, ini + chico); if (grande > MAX_ARCHIVO) throw new Error('zip'); if (modo === 0) return d; if (modo !== 8) throw new Error('zip');
      // se descomprime por partes y se corta apenas pasa del tamaño que el .zip declara: así uno hecho para llenar la memoria no lo logra
      const lee = new Blob([d]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader(), partes = []; let n = 0;
      for (;;) { const { done, value } = await lee.read(); if (done) break; n += value.length; if (n > grande) { lee.cancel().catch(() => {}); throw new Error('zip'); } partes.push(value); }
      const r = new Uint8Array(n); let o = 0; for (const x of partes) { r.set(x, o); o += x.length; } if (crc(r) !== suma) throw new Error('zip'); return r;
    } });
  }
  return out;
}

// ---------------------------------------------------------------- qué hay en una copia
// Cloudflow/cloudflow.json             {formato, version, proyectos: {id: ficha}, notas: {"id/ruta": {act, por}}, archivos: {"nombre en el zip": "id/ruta"}}
// Cloudflow/<cerebro>/<carpeta>/<nota>.md  cada carpeta se abre en Obsidian como una bóveda
// Una copia de cuando la app se llamaba Cerebro trae Cerebro/cerebro.json, y se lee igual.
const FIJAS = T.tabla({ notas: 'Notas', diario: 'Diario', archivo: 'Archivo' }), IMAGEN = /\.(png|jpe?g|gif|webp|svg)$/i, TOPE = 240 * 1024;
/** Las carpetas que crea Claude se llaman igual por dentro en todos los idiomas; al bajarlas van traducidas. */
const afuera = ruta => ruta.replace(/^(notas|diario|archivo)(?=\/)/, c => FIJAS[c]);
const adentro = ruta => ruta.replace(/^(notes|notas|diary|diario|diário|archive|archivo|arquivo)(?=\/)/i, c => ({ n: 'notas', d: 'diario', a: 'archivo' })[c[0].toLowerCase()]);

/** Lee un .zip y dice qué cerebros trae. Sirve una copia de esta app o una bóveda de Obsidian. No escribe nada. */
async function leerCopia(bytes) {
  const todos = abrirZip(bytes), texto = async a => new TextDecoder().decode(await a.leer()).replace(/^\ufeff/, '').replace(/\r\n/g, '\n'), json = todos.find(a => /(^|\/)(cloudflow|cerebro)\.json$/.test(a.nombre)), out = new Map();
  let datos = null; if (json) try { datos = JSON.parse(await texto(json)); } catch { throw new Error('zip'); }
  if (datos && (datos.formato || 1) > FORMATO) throw Object.assign(new Error('formato'), { code: 'formato' });
  const raiz = json ? json.nombre.slice(0, json.nombre.lastIndexOf('/') + 1) : '', notas = todos.filter(a => /\.md$/i.test(a.nombre));
  // sin ese archivo: si todo cuelga de una carpeta «Cloudflow» (o «Cerebro», como se llamaba antes), cada subcarpeta es uno; si no, la carpeta de arriba es el cerebro
  const cabezas = new Set(todos.map(a => a.nombre.split('/')[0])), nuestra = !datos && cabezas.size === 1 && /^(Cloudflow|Cerebro)$/.test([...cabezas][0]) && notas.every(a => a.nombre.split('/').length > 2);
  const de = a => {
    if (datos) { const k = datos.archivos?.[a.nombre] || ''; if (k) return [k.slice(0, k.indexOf('/')), k.slice(k.indexOf('/') + 1)]; const p = a.nombre.slice(raiz.length).split('/'); return p.length < 2 ? null : [Object.keys(datos.proyectos).find(i => limpiarNombre(datos.proyectos[i].nombre) === p[0]) || idDe(p[0]), adentro(p.slice(1).join('/')).replace(/\.md$/i, '')]; }
    const p = a.nombre.split('/'), q = nuestra ? p.slice(1) : p.length > 1 ? p : ['', ...p]; return [idDe(q[0] || 'mi-boveda'), adentro(q.slice(1).join('/')).replace(/\.md$/i, ''), q[0] || T('Mi bóveda')];
  };
  const pon = (id, nombre) => { if (!out.has(id)) out.set(id, { id, ficha: datos?.proyectos?.[id] || { nombre }, notas: [], imagenes: [] }); return out.get(id); };
  for (const a of notas) { const x = de(a); if (!x || !x[0] || !x[1]) continue; const [id, ruta, nombre] = x, m = datos?.notas?.[`${id}/${ruta}`] || {}; pon(id === 'nucleo' ? 'nucleo' : id, nombre || id).notas.push({ ruta: /^memory$/i.test(ruta) ? 'MEMORY' : ruta, texto: await texto(a), act: m.act || a.act, por: m.por || '' }); }
  for (const a of todos) if (IMAGEN.test(a.nombre)) { const x = de(a); if (x && out.has(x[0])) out.get(x[0]).imagenes.push({ nombre: nombreDe(a.nombre), leer: a.leer }); }
  return { cerebros: [...out.values()].filter(c => c.notas.length), completa: !!datos };
}

// ---------------------------------------------------------------- traer una copia
/** Un cerebro recién creado, que nadie ha tocado: lo que traiga la copia vale más. */
const enBlanco = t => /Cerebro recién creado|Proyecto recién creado|Brain just created|Cérebro recém-criado/.test(t) && Texto.SIN_DEFINIR.test(t);
/** Trae los cerebros de una copia. Nada se pierde: si una nota ya existe y es distinta, queda la más nueva y la otra pasa a sus versiones. */
async function traer(cerebros, { db, escribir, proyectos, yo, subir, clave, progreso = () => {} }) {
  const c = { cerebros: 0, nuevas: 0, iguales: 0, distintas: 0, imagenes: 0, grandes: [], claves: [] }, total = cerebros.reduce((s, x) => s + x.notas.length, 0); let van = 0;
  const cabe = t => new TextEncoder().encode(t).length <= TOPE, enPartes = async (l, fn) => { let i = 0; await Promise.all(Array.from({ length: 6 }, async () => { while (i < l.length) await fn(l[i++]); })); };
  for (const x of cerebros) {
    const col = `proyectos/${x.id}/`, docs = (await db.collection(col + 'notas').get()).docs, hay = new Map(docs.map(d => [plano(d.data().ruta || ''), { id: d.id, ...d.data() }])), ids = new Set(docs.map(d => d.id));
    const idDeNota = ruta => { const b = ruta === 'MEMORY' ? 'memory' : idDe((ruta.startsWith('diario/') ? 'diario-' : '') + nombreDe(ruta)); let id = b, k = 2; while (ids.has(id)) id = `${b}-${k++}`; ids.add(id); return id; };
    if (!x.notas.some(n => n.ruta === 'MEMORY') && !hay.has('memory') && x.id !== 'nucleo') x.notas.unshift({ ruta: 'MEMORY', act: '', por: '', texto: `---\nactualizado: ${x.hoy || new Date().toISOString().slice(0, 10)}\n---\n# ${x.ficha.nombre}\n\n${x.ficha.que_es || palabra('falta')}\n\n## ${palabra('va')}\n\n- ${palabra('traida', x.dia || '')}.\n\n## ${palabra('sigue')}\n\n- ${palabra('definir')}\n\n## ${palabra('reglas')}\n\n- ${palabra('solo', x.ficha.nombre)}\n\n## ${palabra('indice')}\n` });
    await enPartes(x.notas, async n => {
      progreso(++van, total); if (!cabe(n.texto)) { c.grandes.push(nombreDe(n.ruta)); return; } if (clave?.test(n.texto)) c.claves.push(nombreDe(n.ruta));
      const a = hay.get(plano(n.ruta)), d = { p: x.id, ruta: n.ruta, texto: n.texto, act: n.act || new Date().toISOString(), por: n.por || yo };
      if (!a) { c.nuevas++; return escribir(`${col}notas/${idDeNota(n.ruta)}`, 'set', d); }
      if (a.texto.trimEnd() === n.texto.trimEnd()) { c.iguales++; return; }
      const version = o => escribir(`${col}versiones/${a.id}~${Date.now().toString(36)}${Math.random().toString(36).slice(2, 5)}`, 'set', { nota: a.id, ruta: o.ruta, texto: o.texto, act: o.act || '', por: o.por || '' });
      if (enBlanco(a.texto) || (n.act || '') > (a.act || '')) { await version(a); await escribir(`${col}notas/${a.id}`, 'set', { ...d, ruta: a.ruta }); } else await version(d);
      c.distintas++;
    });
    if (!proyectos.has(x.id)) {
      const { nombre, que_es = '', color, forma, lineas, mueve, apodos = [], lugares = '', orden, persona, aspecto, lengua, dentro } = x.ficha, f = { nombre, que_es, color: color || 'violeta', apodos, lugares, orden: x.id === 'nucleo' ? 0 : orden || 1 + Math.max(0, ...[...proyectos.values()].map(q => q.orden || 0)), ...(forma && { forma, lineas }), ...(mueve !== undefined && { mueve }), ...(typeof dentro === 'string' && dentro && x.id !== 'nucleo' && { dentro }) };
      if (x.id === 'nucleo') Object.assign(f, { persona: { ...persona, conectado: false }, aspecto: aspecto || {}, ...(lengua && { lengua }), formato: FORMATO, app: { version: VERSION, act: new Date().toISOString() } }); delete f.persona?.comparte;
      await escribir('proyectos/' + x.id, 'set', f); proyectos.set(x.id, { id: x.id, ...f }); c.cerebros++;
    } else if (proyectos.get(x.id).borrado) await escribir('proyectos/' + x.id, 'update', { borrado: null });       // lo había borrado y lo está trayendo de vuelta
    if (subir && x.imagenes.length) {
      const ya = new Set((await db.collection(col + 'adjuntos').get()).docs.map(d => plano(d.data().nombre || '')));
      for (const im of x.imagenes) if (!ya.has(plano(im.nombre))) try { const e = im.nombre.split('.').at(-1).toLowerCase(), r = await subir(new Blob([await im.leer()], { type: 'image/' + ({ jpg: 'jpeg', svg: 'svg+xml' }[e] || e) })); await escribir(`${col}adjuntos/${idDe(im.nombre)}`, 'set', { nombre: im.nombre, asset: r.id }); c.imagenes++; } catch { /* esa imagen queda fuera; la nota la nombra igual */ }
    }
  }
  return c;
}

// ---------------------------------------------------------------- lo que se ve
const pantalla = app => {
const { st, proyectos, nucleo, persona, escribir, aviso, ventana, porQue, miNombre, mem, ir, chat, copiar, hoy, CLAVE } = app, ahora = () => new Date().toISOString();
const enlace = () => app.enlace() || '', pedido = () => T('Actualiza mi app Cloudflow{0} con la orden «actualizar» de motor/cerebro. No toques mis notas.', enlace() && `, ${enlace()},`);
const haciaGithub = que => `${REPO}/issues/new?template=${que}.${Idioma.actual}.yml&version=${VERSION}`, fuera = (href, t) => h('a', { href, target: '_blank', rel: 'noopener' }, t);

/** Al abrir: revisa que los datos y la app calcen, y deja anotada la versión. */
let hecha = false;
async function alAbrir() {
  if (hecha || st.muestra || !proyectos.has('nucleo')) return; hecha = true; const n = nucleo(), tiene = n.formato || 1;
  if (tiene > FORMATO) { st.soloMirar = true; aviso(T('Tus notas las guardó una versión más nueva de la app. Aquí se pueden leer, pero no cambiar.')); return; }
  if (tiene < FORMATO) {
    st.soloMirar = true; aviso(T('Poniendo tus datos al día…'));
    try { await convertir(app.db(), tiene); st.soloMirar = false; } catch { hecha = false; aviso(T('Tus datos quedaron como estaban: no pude ponerlos al día. Se intenta de nuevo al abrir la app.')); return; }
  }
  const era = n.app?.version; setTimeout(revisarArchivos, 6000); if (era === VERSION || era && mayor(era, VERSION)) return;
  const d = { app: { version: VERSION, act: ahora() }, ...(!n.formato && { formato: FORMATO }), ...(!n.lengua && { lengua: 'es' }), ...(n.novedad && !mayor(n.novedad.version, VERSION) && { novedad: null }) };
  await escribir('proyectos/nucleo', 'update', d).then(() => aviso(T('Tu app quedó en la versión {0}. Tus notas están igual.', VERSION), T('Qué trae'), novedades), () => { hecha = false; });
}
/** ¿Esta persona cambió archivos de su app? Se anota, para que una versión nueva no se los lleve sin avisar. */
async function revisarArchivos() {
  const marca = hoy() + ' ' + VERSION; if (!globalThis.crypto?.subtle || st.muestra || st.soloMirar || mem.lee('revisado') === marca) return;
  try {
    const m = await (await fetch('version.json')).json(), mal = []; if (m.version !== VERSION) return;
    for (const [a, huella] of Object.entries(m.archivos)) { if (a === 'index.html') continue; const r = await fetch(a), s = [...new Uint8Array(await crypto.subtle.digest('SHA-256', await r.arrayBuffer()))].map(x => x.toString(16).padStart(2, '0')).join(''); if (s !== huella) mal.push(a); }
    const n = nucleo().app || { version: VERSION }; if (JSON.stringify(mal) !== JSON.stringify(n.cambiados || [])) await escribir('proyectos/nucleo', 'update', { app: { ...n, cambiados: mal } }); mem.pon('revisado', marca);
  } catch { /* se mira otro día */ }
}
const hayNueva = () => { const v = nucleo().novedad?.version; return v && mayor(v, VERSION) ? v : null; };
async function novedades() {
  let l = []; try { l = (await (await fetch('version.json')).json()).historial || []; } catch { return aviso(T('No pude abrir la lista de cambios. Revisa tu conexión.')); }
  ventana(T('Qué trae'), l.slice(0, 6).map(v => [h('h3', `${v.version}`, h('small.nota-chica', ' ' + Md.fecha(v.fecha))), h('ul', (v[Idioma.actual] || v.es || []).map(x => h('li', x)))]));
}
function actualizar() {
  const v = hayNueva();
  const d = ventana(v ? T('Actualizar a la {0}', v) : T('Buscar una versión nueva'), [
    h('p', T('Cambian solo los archivos de la app. Tus notas, tus reglas y tus colores viven en tu base privada y se quedan como están.')),
    h('ol.pasos', h('li', T('Abre el chat con el botón y envía el mensaje, que ya viene escrito.')), h('li', T('Claude te cuenta qué trae la versión nueva. Si te gusta, dile que sí.')), h('li', T('Vuelve a abrir la app.')))],
    { botones: [app.bajadas() && h('button', { type: 'button', onclick: copia }, T('Descargar una copia antes')), h('a.si', { href: chat(pedido()), target: '_blank', rel: 'noopener', onclick: () => { copiar(pedido(), T('Si el chat se abre vacío, pega: el mensaje ya quedó copiado.')); d.close(); } }, T('Abrir el chat'))] });
}
/** La tira de la portada cuando hay una versión nueva. */
function tira() { const v = !st.muestra && hayNueva(); return v ? h('div.falta', h('p', h('b', T('Hay una versión nueva: {0}.', v)), ' ' + T('Tus notas no se tocan.')), h('button', { type: 'button', onclick: actualizar }, T('Actualizar'))) : null; }
/** «Tu app», al final de «Personalizar». */
function seccion() {
  const v = hayNueva();
  return h('section', { id: 'g-app' }, h('h2', T('Tu app')),
    !st.muestra && [h('p', v ? T('Tienes la versión {0} y ya salió la {1}.', VERSION, v) : T('Tienes la versión {0}.', VERSION), ' ', T('Actualizar no toca tus notas.')),
      h('div.botones', h('button', { type: 'button', onclick: actualizar }, v ? T('Actualizar') : T('Buscar una versión nueva')), h('button', { type: 'button', onclick: novedades }, T('Qué trae esta'))),
      h('div.fila-op', h('h3', T('Tus notas en un archivo')), h('p.nota-chica', T('Una copia .zip sirve de respaldo, para abrir tus notas en Obsidian o para pasarlas a otra app. También puedes traer una bóveda de Obsidian.')), h('div.botones', app.bajadas() && h('button', { type: 'button', onclick: copia }, T('Descargar una copia')), h('button', { type: 'button', onclick: () => pedir() }, T('Traer una copia'))))],
    h('div.fila-op', h('h3', T('Ayuda a mejorarla')), h('p.nota-chica', T('Cloudflow es de código abierto. En GitHub puedes pedir algo nuevo, votar por lo que pidieron otros o avisar de un error. Para escribir necesitas una cuenta de GitHub.')), h('div.botones', fuera(haciaGithub('idea'), T('Proponer una mejora')), fuera(haciaGithub('error'), T('Avisar de un error')), fuera(REPO, T('Ver el proyecto')))));
}

// ---- bajar
async function copia() {
  aviso(T('Armando la copia…')); const en = new TextEncoder(), a = [], usados = new Set(), j = { app: 'Cloudflow', version: VERSION, formato: nucleo().formato || FORMATO, hecha: ahora(), proyectos: {}, notas: {}, archivos: {} };
  const libre = n => { let x = n, k = 2; const p = n.lastIndexOf('.'); while (usados.has(x.toLowerCase())) x = p > n.lastIndexOf('/') ? `${n.slice(0, p)} ${k++}${n.slice(p)}` : `${n} ${k++}`; usados.add(x.toLowerCase()); return x; };
  try {
    for (const p of proyectos.values()) {
      if (p.pendiente || p.borrado) continue; const { id, motor, app: _, novedad, formato, abierto, ...ficha } = p; j.proyectos[id] = ficha;
      const dir = libre('Cloudflow/' + (id === 'nucleo' ? palabra('nucleo') : limpiarNombre(p.nombre) || id)) + '/';
      for (const x of (await app.db().collection(`proyectos/${id}/notas`).get()).docs) { const d = x.data(), n = libre(dir + afuera(d.ruta) + '.md'); a.push([n, en.encode(d.texto)]); j.notas[`${id}/${d.ruta}`] = { act: d.act || '', por: d.por || '' }; j.archivos[n] = `${id}/${d.ruta}`; }
      for (const x of (await app.db().collection(`proyectos/${id}/adjuntos`).get()).docs) { const d = x.data(); try { const r = await fetch('/_blob/' + encodeURIComponent(d.asset)); if (r.ok) a.push([libre(`${dir}${T('Adjuntos')}/${d.nombre}`), new Uint8Array(await r.arrayBuffer())]); } catch { /* la imagen queda fuera */ } }
    }
    a.push(['Cloudflow/cloudflow.json', en.encode(JSON.stringify(j, null, 1))]);
    await app.bajadas().save({ filename: `Cloudflow ${hoy()}.zip`, data: zip(a) }); aviso(T('Copia lista. Cada carpeta se abre en Obsidian como una bóveda.'));
  } catch (e) { if (e?.code !== 'declined') aviso(e?.code === 'host_unavailable' ? T('Esta app no puede guardar archivos. Ábrela en el computador.') : T('No se pudo bajar la copia. Prueba de nuevo.')); }
}

// ---- traer
function pedir(alTerminar) {
  const i = h('input', { type: 'file', accept: '.zip,application/zip', style: 'display:none', 'aria-label': T('Elegir el archivo') }); document.body.append(i); i.addEventListener('cancel', () => i.remove());
  i.addEventListener('change', async () => { const f = i.files[0]; i.remove(); if (f) mostrarCopia(f, alTerminar); }); i.click();
}
async function mostrarCopia(f, alTerminar) {
  const caja = h('div', h('p.nota-chica', T('Abriendo la copia…'))), d = ventana(T('Traer una copia'), caja); let c;
  try { c = await leerCopia(new Uint8Array(await f.arrayBuffer())); } catch (e) { return caja.replaceChildren(h('p', e?.code === 'formato' ? T('Esa copia es de una versión más nueva de la app. Actualiza esta primero.') : T('No pude abrir ese archivo. Tiene que ser un .zip de esta app o de una bóveda de Obsidian.'))); }
  if (!c.cerebros.length) return caja.replaceChildren(h('p', T('Ese archivo no trae notas.')));
  const si = new Set(c.cerebros), van = h('p.nota-chica', { 'aria-live': 'polite' }), boton = h('button.si', { type: 'button', onclick: async () => {
    boton.disabled = true; for (const x of caja.querySelectorAll('input')) x.disabled = true;
    try {
      const nuevo = !proyectos.has('nucleo'), r = await traer([...si].map(x => ({ ...x, hoy: hoy(), dia: Md.fecha(hoy()) })), { db: app.db(), escribir, proyectos, yo: miNombre(), subir: app.assets() && (b => app.assets().upload(b)), clave: CLAVE, progreso: (a, b) => { van.textContent = T('Trayendo {0} de {1}…', a, b); } });
      caja.replaceChildren(h('div', h('p', h('b', T('Listo.')), ' ' + [r.cerebros && T.n(r.cerebros, '1 cerebro nuevo', '{0} cerebros nuevos'), T.n(r.nuevas, '1 nota nueva', '{0} notas nuevas'), r.iguales && T.n(r.iguales, '1 ya estaba igual', '{0} ya estaban iguales')].filter(Boolean).join(', ') + '.'),
        r.distintas > 0 && h('p', T.n(r.distintas, '1 era distinta a la que tenías: quedó la más nueva, y la otra está en sus versiones.', '{0} eran distintas a las que tenías: quedó la más nueva de cada una, y la otra está en sus versiones.')),
        r.grandes.length > 0 && h('p', T('Quedaron fuera, por muy largas: {0}.', r.grandes.join(', '))), r.claves.length > 0 && h('p', T('Ojo: parece que hay una clave o contraseña en {0}. Conviene borrarla de ahí.', r.claves.join(', '))), h('div.botones', h('button.si', { type: 'button', onclick: () => d.close() }, T('Entendido')))));
      alTerminar?.(nuevo && proyectos.has('nucleo'));
    } catch (e) { van.textContent = T('Se cortó a la mitad. No se perdió nada: vuelve a traerla y sigue donde quedó.') + ' ' + porQue(e); boton.disabled = false; }
  } }, T('Traer'));
  caja.replaceChildren(h('ul.trae', c.cerebros.map(x => h('li', h('label', h('input', { type: 'checkbox', checked: true, onchange: e => { e.target.checked ? si.add(x) : si.delete(x); boton.disabled = !si.size; } }), h('span', h('b', x.id === 'nucleo' ? T('Núcleo') : x.ficha.nombre), h('small', [T.n(x.notas.length, '1 nota', '{0} notas'), proyectos.has(x.id) ? T('se junta con el que tienes') : T('nuevo')].join(' · '))))))),
    h('p.nota-chica', T('Si una nota ya existe y es distinta, queda la más nueva y la otra se guarda en sus versiones. No se borra nada.')), van, h('div.botones', h('button', { type: 'button', onclick: () => d.close() }, T('Cancelar')), boton));
}
return { alAbrir, revisarArchivos, novedades, actualizar, tira, seccion, copia, pedir, mostrarCopia, hayNueva };
};

window.Copias = { VERSION, FORMATO, REPO, PASOS, convertir, mayor, zip, abrirZip, leerCopia, traer, afuera, adentro, TOPE, pantalla };
}
