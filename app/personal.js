// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Personal: la bienvenida, «Personalizar» y la conexión con Claude. Lo que se elige está en gusto.js y se guarda con elegir(), de app.js.
{
const { h, icono } = Md, { separar, conPropiedad, idDe, plano, palabra } = Texto;
const { TEMAS, MODOS, FONDOS, LETRAS, TRATOS, TONOS, LARGOS, REGLAS, COLORES, par } = Gusto;
const VACIA = 'https://claude.ai/artifact/XhJDwkNusGJ28dX1mhbXo2';       // la versión sin datos, para que cualquiera haga la suya
const TOPE_REGLAS = 2000;                                    // el mismo del motor: Claude las lee en cada chat

// ---------------------------------------------------------------- cuál es esta app
/** El artifact en que corre esta página: su dirección parte con el identificador. */
const cual = /^([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\b/.exec(location.hostname)?.[1] || '';
function enlaceDe(uuid) {       // el mismo enlace corto que usa Claude
  const A = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'; let n = BigInt('0x' + uuid.replace(/-/g, '')), s = ''; while (n) { s = A[Number(n % 58n)] + s; n /= 58n; } return 'https://claude.ai/artifact/' + s;
}
const enlace = cual && enlaceDe(cual);

window.Personal = app => {
const { C, sinNombre, hablarEn, $, st, proyectos, vistas, nucleo, persona, aspecto, miColor, miNombre, miNota, mio, escribir, aviso, ventana, porQue, ir, hoy, delProyecto, temaDe, puntosDe, dialogoCerebro, crearCerebro, abrirProyecto, libre } = app;
let dibujo = null, refrescar = () => {}, vivo = '';         // vivo: lo elegido que ya se ve en la pantalla
const firma = () => JSON.stringify([persona(), aspecto(), miColor()]), elegir = c => { app.elegir(c); vivo = firma(); };
const ahora = () => new Date().toISOString(), poneModo = m => m === 'auto' || !m ? (matchMedia('(prefers-color-scheme:dark)').matches && document.documentElement.dataset.theme !== 'light' || document.documentElement.dataset.theme === 'dark' ? 'oscuro' : 'claro') : m;
const chat = t => 'https://claude.ai/new?q=' + encodeURIComponent(t);
const copiar = (t, dice) => navigator.clipboard?.writeText(t).then(() => aviso(dice), () => aviso(T('No se pudo copiar.')));

// ---------------------------------------------------------------- piezas
/** Los idiomas de la app, cada uno con su propio nombre. */
function lenguas(chicas) {
  const pon = l => { if (proyectos.has('nucleo')) elegir({ lengua: l }); hablarEn(l); };
  return chicas ? h('div.lenguas', { role: 'group', 'aria-label': T('Idioma') }, Object.entries(Idioma.NOMBRES).map(([k, t]) => h('button', { type: 'button', lang: k, 'aria-pressed': String(k === Idioma.actual), onclick: () => pon(k) }, t))) : opciones('lengua', Idioma.NOMBRES, Idioma.actual, pon, T('Idioma de la app'));
}
/** Una fila de opciones. Con «suelta», tocar la elegida la desmarca. */
function opciones(nombre, lista, valor, alElegir, dice, suelta, estilo) {
  let act = valor || '';
  return h('div.chips', { role: 'radiogroup', 'aria-label': dice }, Object.entries(lista).map(([k, t]) => h('label', h('input', { type: 'radio', name: nombre, value: k, checked: k === act, onclick: e => { if (suelta && act === k) { e.target.checked = false; act = ''; alElegir(''); } }, onchange: () => { act = k; alElegir(k); } }), h('span', { style: estilo?.(k) || null }, t))));
}
/** Los colores listos y uno propio. */
function colores(nombre, valor, alElegir) {
  const propio = Gusto.ES_HEX.test(valor || ''), pinta = (i, k) => { const [a, b] = par(k); i.style.setProperty('--c', a); i.style.setProperty('--d', b); return i; };
  const otro = h('input', { type: 'radio', name: nombre, value: propio ? valor : '', checked: propio, 'aria-label': T('Color propio'), tabindex: -1 }), muestra = h('i'); if (propio) pinta(muestra, valor);
  const elige = h('input', { type: 'color', value: propio ? valor : '#7a1fa2', 'aria-label': T('Elegir otro color'), oninput: () => { otro.value = elige.value; otro.checked = true; pinta(muestra, elige.value); alElegir(elige.value); } });
  return h('div.colores', { role: 'radiogroup', 'aria-label': T('Color') }, Object.keys(COLORES).map(k => h('label', { title: k }, h('input', { type: 'radio', name: nombre, value: k, checked: k === valor, 'aria-label': k, onchange: () => alElegir(k) }), pinta(h('i'), k))), h('label.otro', { title: T('Otro color') }, otro, muestra, icono('mas', 20), elige));
}
function temas() {
  Gusto.cargarLetras(...Object.keys(LETRAS)); const z = () => Gusto.tamano();
  const caja = h('div.temas', { role: 'group', 'aria-label': T('Temas') }, Object.entries(TEMAS).map(([k, t]) => {
    const [p, a] = par(t.color), b = h('button.tema', { type: 'button', 'data-tema': k, 'data-fondo': t.fondo, 'data-letra': t.letra, onclick: () => { elegir({ color: t.color, aspecto: { modo: t.modo, fondo: t.fondo, letra: t.letra } }); refrescar(); } }, h('i'), h('span', h('b', t.nombre), h('small', T('Ideas, planes y notas'))));
    b.style.setProperty('--p', p); b.style.setProperty('--a', a); return b;
  }));
  caja.poner = () => { const x = aspecto(); for (const b of caja.children) { const t = TEMAS[b.dataset.tema]; b.dataset.modo = poneModo(t.modo); b.style.setProperty('--z', z() * LETRAS[t.letra].z); b.setAttribute('aria-pressed', String((x.modo || 'auto') === t.modo && (x.fondo || 'blanco') === t.fondo && (x.letra || 'clara') === t.letra && miColor() === t.color)); } };
  caja.poner(); return caja;
}
function fondos(alElegir) {
  const caja = h('div.fondos', { role: 'radiogroup', 'aria-label': T('Fondo') }, Object.entries(FONDOS).map(([k, t]) => h('label', h('input', { type: 'radio', name: 'fondo', value: k, onchange: () => alElegir(k) }), h('i.tema', { 'data-fondo': k }, 'Aa'), h('span', t))));
  caja.poner = () => { const [p] = par(miColor()); for (const l of caja.children) { const i = l.querySelector('input'), m = l.querySelector('.tema'); m.dataset.modo = i.value === 'negro' ? 'oscuro' : poneModo(aspecto().modo); m.style.setProperty('--p', p); i.checked = (aspecto().fondo || 'blanco') === i.value; } };
  caja.poner(); return caja;
}
/** Así va a hablar Claude con lo elegido. */
function globo() { const t = h('p'), e = h('div.globo', { 'aria-live': 'polite' }, h('span', T('Así te respondería')), t); e.poner = () => { t.textContent = Gusto.ejemplo(persona()); }; e.poner(); return e; }
const fila = (titulo, ...x) => h('div.fila-op', h('h3', titulo), x);
const conTrato = alCambiar => [
  Gusto.habla(persona()) === 'es' && fila(T('Cómo te trata'), opciones('trato', TRATOS, persona().trato, v => { elegir({ persona: { trato: v } }); alCambiar(); }, T('Cómo te trata'), true)),       // tú, usted o vos: solo en español
  fila(T('Tono'), opciones('tono', TONOS, persona().tono, v => { elegir({ persona: { tono: v } }); alCambiar(); }, T('Tono'), true)),
  fila(T('Respuestas'), opciones('largo', LARGOS, persona().largo || 'medio', v => { elegir({ persona: { largo: v } }); alCambiar(); }, T('Largo de las respuestas')))];

// ---------------------------------------------------------------- tus reglas: las líneas de la nota que habla de la persona
const cuerpoDe = () => separar(st.yo?.texto || '').cuerpo.trimEnd().split('\n');
const reglas = () => cuerpoDe().map((t, i) => ({ i, texto: /^[-*+]\s+(.*\S)/.exec(t)?.[1] })).filter(x => x.texto);
async function cambiarNota(fn) {
  const id = idDe(miNota()), v = st.yo, s = separar(v?.texto || `---\nactualizado: ${hoy()}\n---\n# ${palabra('trabajar', miNombre())}\n`), ls = fn(s.cuerpo.trimEnd().split('\n'));
  const texto = conPropiedad(s.cab + ls.join('\n') + '\n', 'actualizado', hoy()); st.yo = { id, p: 'nucleo', ruta: miNota(), texto, act: ahora(), por: miNombre() }; alCambiarYo();
  try {
    if (v && (!mio(v.por) || Date.now() - Date.parse(v.act) > 15 * 6e4)) await escribir(`proyectos/nucleo/versiones/${id}~${Date.now().toString(36)}`, 'set', { nota: id, ruta: v.ruta, texto: v.texto, act: v.act || '', por: v.por || '' });
    const { id: _, ...d } = st.yo; await escribir('proyectos/nucleo/notas/' + id, 'set', d);
  } catch (e) { st.yo = v; alCambiarYo(); aviso(T('No se guardó.') + ' ' + porQue(e)); }
}
const poner = t => cambiarNota(ls => { while (ls.length && !ls.at(-1).trim()) ls.pop(); return [...ls, ...(/^[-*+] /.test(ls.at(-1) || '') ? [] : ['']), '- ' + t]; });
const cabe = t => { if (app.textoNucleo().length + t.length + 3 <= TOPE_REGLAS) return true; aviso(T('Son muchas reglas, y Claude las lee en cada chat. Junta o quita alguna primero.')); return false; };
const limpia = t => t.replace(/\s+/g, ' ').replace(/^[-*+]\s+/, '').trim();
const parecidas = (a, b) => { const x = new Set(plano(a).match(/[a-z0-9]{3,}/g)), y = new Set(plano(b).match(/[a-z0-9]{3,}/g)); let n = 0; for (const w of x) if (y.has(w)) n++; return n / Math.max(1, Math.min(x.size, y.size)) >= .6; };
function listaReglas() {
  const lista = h('ul.reglas'), ideas = h('div.ideas-regla'), campo = h('input', { id: 'regla', name: 'regla', autocomplete: 'off', placeholder: T('Escribe una regla'), 'aria-label': T('Una regla nueva') });
  const f = h('form.pon-regla', { onsubmit: e => { e.preventDefault(); const t = limpia(campo.value); if (!t) return campo.focus(); if (app.CLAVE.test(t)) return aviso(T('Eso parece una clave. Mejor no la dejes aquí.')); if (!cabe(t)) return; campo.value = ''; poner(t); } }, campo, h('button', { type: 'submit' }, T('Agregar')));
  const editar = (li, r) => {
    const a = h('textarea', { rows: 2, 'aria-label': T('Cambiar la regla') }); a.value = r.texto; let ya = false;
    const fin = si => { if (ya) return; ya = true; const t = limpia(a.value); if (!si || !t || t === r.texto) return pon(); cambiarNota(ls => ls.map((l, i) => i === r.i && limpia(l) === r.texto ? '- ' + t : l)); };
    a.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); fin(true); } if (e.key === 'Escape') { e.stopPropagation(); fin(false); } }); a.addEventListener('blur', () => fin(true)); li.replaceChildren(a); a.focus();
  };
  const pon = () => {
    if (lista.contains(document.activeElement) && document.activeElement.matches('textarea')) return; const rs = reglas();
    lista.replaceChildren(...rs.map(r => { const li = h('li', h('button.dice', { type: 'button', title: T('Tocar para cambiarla'), onclick: () => editar(li, r) }, Md.pelar(r.texto)), h('button.quita', { type: 'button', 'aria-label': T('Quitar:') + ' ' + Md.pelar(r.texto), onclick: () => { const antes = st.yo.texto; cambiarNota(ls => { let k = r.i + 1; while (k < ls.length && /^\s+\S/.test(ls[k])) k++; return ls.filter((_, i) => i < r.i || i >= k); }); aviso(T('Regla quitada.'), T('Deshacer'), () => { const c = separar(antes).cuerpo.trimEnd().split('\n'); cambiarNota(() => c); }); } }, icono('cerrar', 18))); return li; }));
    const faltan = REGLAS.filter(x => !rs.some(r => parecidas(r.texto, x))).slice(0, 5); ideas.hidden = !faltan.length;
    ideas.replaceChildren(...faltan.map(t => h('button', { type: 'button', onclick: () => cabe(t) && poner(t) }, icono('mas', 16), t)));
  };
  pon(); return { e: [lista, f, ideas], pon };
}
function alCambiarYo() { cajaReglas?.pon(); app.alCambiarYo?.(); }
let cajaReglas = null;

// ---------------------------------------------------------------- conectar con Claude
/** El texto de la skill de esta persona, con su nombre y su app. */
const skill = t => t.replaceAll('{{NOMBRE}}', sinNombre() ? T('quien te escribe') : miNombre()).replaceAll('{{NOTA}}', idDe(miNota())).replaceAll('{{APP}}', cual ? T('el artifact `{0}` ({1})', cual, enlace) : T('un artifact de su cuenta que se llama Cloudflow (búscalo con list_artifacts y usa su slug)'));
const pedido = () => T('Conecta mi app Cloudflow{0}. Lee el documento motor/skill de su base de datos y propónme ese texto como skill, tal cual, para guardarla.', enlace ? ', ' + enlace : ' ' + T('(es un artifact mío)'));
function conectar() {
  if (st.muestra) return quieroLaMia(); app.ponerSkill().catch(() => {});
  const d = ventana(T('Conecta a Claude'), [
    h('p', T('Le enseña a Claude a leer y guardar en tus cerebros. Se hace una sola vez por cuenta.')),
    h('ol.pasos', h('li', T('Abre el chat con el botón y envía el mensaje, que ya viene escrito.')), h('li', T('Claude te muestra una tarjeta con la skill «cloudflow». Guárdala.')), h('li', T('Vuelve aquí y toca «Trabajar con Claude» en cualquier cerebro.')))],
    { botones: [h('button', { type: 'button', onclick: () => { d.close(); elegir({ persona: { conectado: true } }); if (st.vista === 'cerebros') ir('cerebros'); } }, T('Ya la guardé')), h('a.si', { href: chat(pedido()), target: '_blank', rel: 'noopener', onclick: () => { copiar(pedido(), T('Si el chat se abre vacío, pega: el mensaje ya quedó copiado.')); } }, T('Abrir el chat'))] });
}

// ---------------------------------------------------------------- para otra persona
const ESTA_ES = enlace === VACIA;             // la versión para compartir: siempre muestra datos inventados, también a su dueño
function quieroLaMia() {
  if (st.muestra === 'duena') return app.dejarMuestra();
  ventana(T('Haz la tuya'), [h('p', T('Queda en tu cuenta de Claude, y tus notas las ves solo tú.')),
    h('ol.pasos', h('li', T('Entra a Claude con tu cuenta.')), h('li', T('En esta misma página toca «Duplicar» (puede decir «Duplicate»). Está arriba o en el menú «···». Después confirma. Si en la app del teléfono no sale, abre este enlace en el navegador.')), h('li', T('Abre tu copia. Parte vacía, te pregunta cómo te llamas y listo.'))),
    h('p.nota-chica', T('¿Ya tienes la tuya? Ábrela desde tus artifacts: esta es solo la de muestra.'))]);
}
function tirita() {
  const e = $('tirita'); e.hidden = !st.muestra; if (!st.muestra) return;
  if (st.muestra === 'plantilla') return e.replaceChildren(h('span', h('b', T('Así la ven los demás.')), ' ' + T('Para abrirla a otros, toca Compartir y elige «Cualquiera con el enlace».')), h('claude-share', { hidden: true }, h('button', { type: 'button' }, T('Compartir'))));
  e.replaceChildren(h('span', h('b', T('Es una muestra.')), ' ' + T('Toca lo que quieras: nada se guarda.')), h('button', { type: 'button', onclick: () => quieroLaMia() }, st.muestra === 'duena' ? T('Empezar la mía') : T('Quiero la mía')));
}

// ---------------------------------------------------------------- «Personalizar»
/** Todos los cerebros juntos en un solo dibujo: cada proyecto es una zona. */
function todos() {
  const n = [], l = [], ps = delProyecto().filter(p => vistas.has(p.id)); ps.forEach((p, k) => { const [a, b] = puntosDe(vistas.get(p.id)); if (!vistas.get(p.id).n) return; for (const x of a) n.push({ ...x, id: p.id + '/' + x.id, pid: p.id, nombre: p.nombre, grupo: p.nombre, fg: k }); for (const [x, y] of b) l.push([p.id + '/' + x, p.id + '/' + y]); });
  return n.length > 12 ? [n, l] : null;
}
function dibujar(lienzo, { forma = 'cerebro', lineas = Formas.FORMAS[forma].lineas, color = miColor, datos } = {}) {
  dibujo?.destruir(); const t = datos || todos(); dibujo = new Mapa(lienzo, { forma, lineas, mueve: !Gusto.quieto.matches, carta: !!datos || !t, tope: 8, abrir: n => n.pid && abrirProyecto(n.pid), tema: () => temaDe({ color: color() }) }); dibujo.datos(...(t || app.MUESTRA)); return dibujo;
}
const cifras = () => { const ps = delProyecto(), n = ps.reduce((s, p) => s + (vistas.get(p.id)?.n || 0), 0); return T('{0} y {1}', T.n(ps.length, '1 cerebro', '{0} cerebros'), T.n(n, '1 nota', '{0} notas')); };
function pintarPersonalizar(v, op = {}) {
  soltar(); const x = aspecto(), lienzo = h('canvas', { role: 'img', 'aria-label': T('Todos tus cerebros juntos') }), nombre = h('h2'), datos = h('p'), ts = temas(), fs = fondos(k => cambia(k === 'negro' ? { fondo: k, modo: 'oscuro' } : { fondo: k })), g = globo(), chico = matchMedia('(max-width:759px)').matches, tam = chico ? 'tamTel' : 'tamPc';
  const cambia = c => { elegir({ aspecto: c }); refrescar(); };
  const letra = opciones('letra', Object.fromEntries(Object.entries(LETRAS).map(([k, l]) => [k, l.nombre])), x.letra || 'clara', k => cambia({ letra: k }), T('Letra'), false, k => `font-family:${LETRAS[k].letra.replaceAll('"', "'")};font-size:${Math.round(16 * LETRAS[k].z)}px`);
  const modo = opciones('modo', MODOS, x.modo || 'auto', k => cambia(k !== 'oscuro' && aspecto().fondo === 'negro' ? { modo: k, fondo: 'blanco' } : { modo: k }), T('Luz')), color = colores('micolor', miColor(), k => { elegir({ color: k }); refrescar(); });
  const porte = h('input', { type: 'range', id: 'porte', min: .85, max: 1.5, step: .05, value: String(Gusto.tamano()), 'aria-label': T('Tamaño de la letra'), oninput: () => cambia({ [tam]: +porte.value }) });
  const mueve = h('button.mueve', { type: 'button', role: 'switch', 'aria-checked': String(x.mueve !== false), 'aria-label': T('Movimiento'), onclick: () => { const si = aspecto().mueve === false; cambia({ mueve: si }); mueve.setAttribute('aria-checked', String(si)); dibujar(lienzo, app.eleccionGrande()); } }, h('i'));
  const titulo = h('input', { id: 'titulo', autocomplete: 'off', maxlength: 40, placeholder: T('Tus cerebros'), value: x.titulo || '', oninput: () => cambia({ titulo: titulo.value.trim() }) });
  const yo = h('input', { id: 'minombre', autocomplete: 'off', maxlength: 40, value: persona().nombre || '', oninput: () => { const n = Gusto.nombreLimpio(yo.value); if (n) nombrar(n); } });
  const idioma = h('select', { id: 'idioma', onchange: () => { otro.hidden = idioma.value !== '+'; if (otro.hidden) hablar({ idioma: idioma.value }); else otro.focus(); } }, h('option', { value: '' }, T('El mismo de la app')), Object.entries(Idioma.NOMBRES).map(([k, t]) => h('option', { value: k }, t)), h('option', { value: '+' }, T('Otro…')));
  const otro = h('input', { 'aria-label': T('Qué idioma'), placeholder: T('Qué idioma'), maxlength: 30, hidden: true, oninput: () => hablar({ idioma: otro.value.trim().toLowerCase() }) }), suyo = persona().idioma || ''; idioma.value = suyo in Idioma.NOMBRES || !suyo ? suyo : '+'; if (idioma.value === '+') { otro.hidden = false; otro.value = suyo; }
  const hablar = c => { const era = Gusto.habla(persona()) === 'es'; elegir({ persona: c }); g.poner(); if (era !== (Gusto.habla(persona()) === 'es')) pintarPersonalizar(v, { y: v.scrollTop }); }; cajaReglas = listaReglas();
  const orden = h('ol.orden'), ordenar = () => { const l = delProyecto(); orden.replaceChildren(...l.map((p, i) => { const c = h('i'); c.style.background = par(p.color)[0]; const mueveA = d => { const n = [...l]; n.splice(i + d, 0, n.splice(i, 1)[0]); n.forEach((q, k) => { if (q.orden !== k + 1) { proyectos.set(q.id, { ...q, orden: k + 1 }); escribir('proyectos/' + q.id, 'update', { orden: k + 1 }).catch(e => aviso(T('No se guardó el orden.') + ' ' + porQue(e))); } }); ordenar(); orden.children[i + d]?.querySelector(d < 0 ? '.sube' : '.baja')?.focus(); }; return h('li', c, h('span', p.nombre), h('button.sube', { type: 'button', disabled: !i, 'aria-label': T('Subir {0}', p.nombre), onclick: () => mueveA(-1) }, icono('sube', 22)), h('button.baja', { type: 'button', disabled: i === l.length - 1, 'aria-label': T('Bajar {0}', p.nombre), onclick: () => mueveA(1) }, icono('baja', 22)), h('button.cambiar', { type: 'button', 'aria-label': T('Cambiar nombre, color o forma de {0}', p.nombre), onclick: () => dialogoCerebro(proyectos.get(p.id)) }, icono('lapiz', 20))); })); };
  ordenar(); const medida = h('div.a-medida');
  v.replaceChildren(h('div.gusto', h('section.tu', lienzo, h('div', nombre, datos)), h('div.ajustes',
    h('section', { id: 'g-ve' }, h('h2', T('Cómo se ve')), fila(T('Idioma de la app'), lenguas()), ts, fila(T('Luz'), modo), fila(T('Fondo'), fs), fila(T('Letra'), letra), fila(chico ? T('Tamaño en este teléfono') : T('Tamaño en este computador'), h('div.porte', h('span', { 'aria-hidden': 'true' }, 'A'), porte, h('span', { 'aria-hidden': 'true' }, 'A'))),
      !chico && fila(T('Zoom de la app'), zoom(), h('p.nota-chica', T('Agranda o achica todo, solo en este computador. También con Ctrl + y Ctrl −, o con Ctrl y la rueda del ratón.'))),
      fila(T('Tu color'), color, h('p.nota-chica', T('Pinta esta pantalla y «Tus cerebros». Cada cerebro tiene además el suyo.'))), fila(T('Al abrir la app'), opciones('inicio', { cerebros: T('Ver tus cerebros'), ultimo: T('Seguir en el último') }, x.inicio || 'cerebros', k => cambia({ inicio: k }), T('Al abrir la app'))),
      h('div.fila-op.dos', h('div', h('h3', h('label', { for: 'titulo' }, T('Título de la portada'))), titulo), h('div', h('h3', T('Movimiento')), mueve)), medida),
    h('section', { id: 'g-claude' }, h('h2', T('Cómo te habla Claude')), g, h('div.fila-op.dos', h('div', h('h3', h('label', { for: 'minombre' }, T('Te llama'))), yo), h('div', h('h3', h('label', { for: 'idioma' }, T('Te responde en'))), idioma, otro)), conTrato(() => g.poner()),
      fila(T('Tus reglas'), h('p.nota-chica', T('Valen en todos tus cerebros. También puedes decírselas en un chat y él las guarda aquí.')), cajaReglas.e), h('p.nota-chica.cuenta-claude', persona().conectado ? T('Claude ya usa estos cerebros.') : T('Claude todavía no usa estos cerebros.'), ' ', h('button.enlace', { type: 'button', onclick: conectar }, persona().conectado ? T('Conectar otra cuenta') : T('Conectar')))),
    h('section', { id: 'g-modelo' }, h('h2', T('El modelo que basta')), h('p', T('Claude pesa cada trabajo y usa el modelo justo: uno liviano para lo simple, uno grande para lo difícil. Así gastas menos y lo difícil sale bien.')), quienElige()),
    delProyecto().length > 1 && h('section', h('h2', T('El orden de tus cerebros')), orden),
    !ESTA_ES && !st.muestra && h('section', h('h2', T('Para otra persona')), h('p', T('Cada persona tiene su propia app, con sus notas y a su gusto. Mándale este enlace: abre una versión vacía, sin nada tuyo.')), persona().comparte === 'falta' && h('p.nota-chica', T('Antes, una sola vez: ábrela con «Verla», toca Compartir y elige «Cualquiera con el enlace».'), ' ', h('button.enlace', { type: 'button', onclick: e => { elegir({ persona: { comparte: '' } }); e.target.parentElement.remove(); } }, T('Ya está'))), h('div.botones', h('button', { type: 'button', onclick: () => copiar(VACIA, T('Enlace copiado.')) }, T('Copiar el enlace')), h('a', { href: VACIA, target: '_blank', rel: 'noopener' }, T('Verla')))),
    app.alInstalar(h('section', { id: 'g-pc' }, h('h2', T('En este computador')), h('p', T('Queda como un programa, con su ventana y su ícono.')), h('div.botones', h('button', { type: 'button' }, T('Instalar en este computador'))))),
    C.seccion(),
    h('p.nota-chica.creditos', T('Cloudflow es software libre, con licencia GPL.'), ' ', h('button.enlace', { type: 'button', onclick: () => licencia('licencia.txt', 'Cloudflow') }, T('Ver la licencia')), h('br'), T('Los cerebros en 3D se hicieron a partir de fsaverage5, de FreeSurfer.'), ' ', h('button.enlace', { type: 'button', onclick: () => licencia('licencia-freesurfer.txt', T('Los cerebros en 3D')) }, T('Ver la licencia'))))));
  refrescar = () => {
    if (!nombre.isConnected) return; nombre.textContent = aspecto().titulo || miNombre(); datos.textContent = cifras(); ts.poner(); fs.poner(); const a = aspecto();
    for (const [e, val] of [[letra, a.letra || 'clara'], [modo, a.modo || 'auto'], [color, miColor()]]) { const i = [...e.querySelectorAll('input[type=radio]')].find(q => q.value === val); if (i && !i.checked) i.checked = true; }
    const css = !!a.css; medida.replaceChildren(h('p', css ? T('Claude le hizo cambios a tu medida.') : T('¿Quieres algo que no está aquí? Claude puede cambiar cualquier cosa de cómo se ve, solo para ti.')), h('div.botones', css && h('button', { type: 'button', onclick: () => { const era = a.css; cambia({ css: '' }); aviso(T('Quitados.'), T('Deshacer'), () => cambia({ css: era })); } }, T('Quitarlos')), h('button', { type: 'button', onclick: original }, T('Volver al original')), h('a', { href: chat('/cloudflow ' + T('Quiero cambiar cómo se ve mi app:') + ' '), target: '_blank', rel: 'noopener' }, T('Pedírselo a Claude'))));
  };
  vivo = firma(); refrescar(); dibujar(lienzo, app.eleccionGrande()); v.scrollTop = op.y || 0;       // todos los cerebros juntos, con la forma que tiene el cerebro grande
}
/** El zoom de la app entera, igual que con las teclas. */
function zoom() {
  const b = (ic, t, d) => h('button', { type: 'button', 'aria-label': t, title: t, onclick: () => app.zoomApp(Gusto.zoom() + d, true) }, icono(ic, 20)), menos = b('menos', T('Achicar'), -.1), mas = b('mas', T('Agrandar'), .1), cien = h('button.cien', { type: 'button', title: T('Volver a 100 %'), onclick: () => app.zoomApp(1, true) });
  const pon = () => { if (e.puesto && !e.isConnected) return removeEventListener('zoom-app', pon); const z = Gusto.zoom(); cien.textContent = Math.round(z * 100) + ' %'; menos.disabled = z <= .6; mas.disabled = z >= 1.7; };
  const e = h('div.lupas.sueltas', { role: 'group', 'aria-label': T('Zoom de la app') }, menos, cien, mas); addEventListener('zoom-app', pon); pon(); setTimeout(() => { e.puesto = true; }); return e;
}
/** Si Claude elige el modelo solo, y cuál va para cada peso. */
function quienElige() {
  const DICE = { auto: T('En los chats, Claude le pasa las partes grandes y simples a un modelo más liviano, y te avisa si un trabajo pide uno mayor.'), avisa: T('Claude te dice qué modelo conviene, pero no reparte nada.'), no: T('Todo se hace con el modelo que tengas puesto en el chat.') };
  const dice = h('p.nota-chica', { 'aria-live': 'polite' }), tabla = h('div.pesos', Object.entries(Modelo.PESOS).map(([k, f]) => {
    const s = h('select', { id: 'modelo-' + k, onchange: () => elegir({ persona: { [f.clave]: s.value } }) }, Object.entries(Modelo.MODELOS).map(([m, t]) => h('option', { value: m }, t))); s.value = Modelo.cual(k, persona());
    return h('div', h('label', { for: s.id }, h('b', Modelo.NOMBRES[k]), h('span', Modelo.CASOS[k])), s);
  }));
  const poner = k => { dice.textContent = DICE[k]; tabla.hidden = k === 'no'; }, actual = Modelo.modo(persona()); poner(actual);
  return [opciones('modelo', Modelo.MODOS, actual, k => { elegir({ persona: { modelo: k } }); poner(k); }, T('Quién elige el modelo')), dice, tabla];
}
async function licencia(archivo, titulo) {
  try { const r = await fetch(archivo); if (!r.ok) throw 0; ventana(titulo, (await r.text()).split(/\n{2,}/).slice(1).map(t => h('p', t.replace(/\s*\n\s*/g, ' '))), { ancha: true }); } catch { aviso(T('No pude abrir la licencia. Revisa tu conexión.')); }
}
function original() {
  const ORIGINAL = { modo: 'auto', fondo: 'blanco', letra: 'clara', tamPc: 1, tamTel: 1, inicio: 'cerebros', mueve: true, titulo: '', css: '', grande: 'cerebro', grandeLineas: 'curvas' };
  const era = { color: miColor(), aspecto: { ...ORIGINAL, ...aspecto() } };
  elegir({ color: 'grafito', aspecto: ORIGINAL }); ir('personalizar', null, { y: $('vista').scrollTop }); aviso(T('Quedó como al principio.'), T('Deshacer'), () => { elegir(era); if (st.vista === 'personalizar') ir('personalizar', null, { y: $('vista').scrollTop }); });
}
let relojNombre;
/** Cambia el nombre, y también el título de su nota si todavía lo llevaba. */
function nombrar(n) {
  const era = miNombre(); if (n === era) return; elegir({ persona: { nombre: n } }); refrescar(); cajaReglas && document.querySelector('.globo')?.poner(); clearTimeout(relojNombre);
  relojNombre = setTimeout(() => { const l = cuerpoDe(), k = l.findIndex(t => /^# (?:Cómo trabajar con|How to work with|Como trabalhar com) /.test(t)), nueva = '# ' + palabra('trabajar', n); if (k >= 0 && l[k] !== nueva) cambiarNota(ls => ls.map((t, i) => i === k ? nueva : t)); }, 1500);
}
/** Algo cambió desde otro aparato o desde un chat mientras se mira esta pantalla. */
function alLlegar() { if (st.vista !== 'personalizar' || firma() === vivo) return; const a = document.activeElement; if (a && $('vista').contains(a) && a.matches('input:not([type=radio]):not([type=range]),textarea,select')) return refrescar(); pintarPersonalizar($('vista'), { y: $('vista').scrollTop }); }

// ---------------------------------------------------------------- la primera vez
let paso = 0; const nuevo = { yo: '', nombre: '', que: '', color: 'violeta', forma: 'cerebro' };
async function nacer(nombre) {          // lo primero que se guarda: quién es, su nota y el lugar de los trucos
  const act = ahora(), nota = (id, ruta, texto) => escribir('proyectos/nucleo/notas/' + id, 'set', { p: 'nucleo', ruta, texto, act, por: nombre }), cab = `---\nactualizado: ${hoy()}\n---\n`;
  const w = palabra, yo = w('sobremi'), tr = w('trucos'), titulo = w('trabajar', nombre);
  await nota('memory', 'MEMORY', `---\nactualizado: ${hoy()}\nmantenido: ${hoy()}\n---\n# ${w('nucleo')}\n\n${w('nucleoes')}. ${w('nucleolee', yo, tr)}\n\n## ${w('indice')}\n\n- [[${yo}]]: ${titulo[0].toLowerCase() + titulo.slice(1)}\n- [[${tr}]]: ${w('trucoses')}\n`);
  await nota(idDe(yo), yo, `${cab}# ${titulo}\n`); await nota(idDe(tr), tr, `${cab}# ${tr}\n\n${w('trucoslargo')}\n`);
  const f = { nombre: w('nucleo'), que_es: w('nucleoes'), color: 'grafito', orden: 0, apodos: [], lugares: '', lengua: Idioma.actual, formato: Copias.FORMATO, app: { version: Copias.VERSION, act }, persona: { nombre, nota: yo, zona: Intl.DateTimeFormat().resolvedOptions().timeZone || '' }, aspecto: {} };
  await escribir('proyectos/nucleo', 'set', f); proyectos.set('nucleo', { id: 'nucleo', ...f });
}
function pintarHola(v) {
  soltar(); const lienzo = h('canvas', { 'aria-hidden': 'true' }), cara = h('section.cara', lienzo), err = h('p', { role: 'alert' }), n = proyectos.has('nucleo') ? miNombre() : nuevo.yo;
  const tinte = k => { const [a, b] = par(k), r = document.documentElement.style; r.setProperty('--p', a); r.setProperty('--a', b); dibujo?.pintar(); };
  const seguir = async (texto, fn) => { err.textContent = ''; const b = cuerpo.querySelector('.si'); b && (b.disabled = true); try { const r = await fn?.(); if (typeof r === 'string') { err.textContent = r; return; } paso++; if (paso === 3 && delProyecto().length) paso++; if (paso > 4) return listo(); pintarHola(v); } catch (e) { err.textContent = T('No se guardó.') + ' ' + porQue(e); } finally { b && (b.disabled = false); } };
  const pie = (texto, otro) => h('div.botones', paso > 0 && paso < 4 && h('button.atras', { type: 'button', onclick: () => { paso--; pintarHola(v); } }, T('Atrás')), otro, h('button.si', { type: 'submit' }, texto));
  const PASOS = [
    () => { const c = h('input', { id: 'h-nombre', name: 'nombre', autocomplete: 'given-name', maxlength: 40, value: n, placeholder: T('Tu nombre'), oninput: () => { nuevo.yo = c.value; } }); return { fn: async () => { const x = Gusto.nombreLimpio(c.value); if (!x) { c.focus(); return T('Escribe tu nombre.'); } if (!proyectos.has('nucleo')) { await nacer(x); app.instalarMotor(); } else nombrar(x); }, e: [h('h1', h('label', { for: 'h-nombre' }, T('Hola. ¿Cómo te llamas?'))), h('p', T('Aquí cada proyecto tiene su propio cerebro. Claude lee el que elijas y guarda lo que van decidiendo, para que no tengas que repetirlo.')), c, err, pie(T('Empezar'), h('button', { type: 'button', onclick: () => app.verMuestra('duena') }, T('Ver una muestra'))), h('p.nota-chica', T('Es privada: queda en tu cuenta de Claude y solo la ves tú, hasta que decidas compartirla.')), h('p.nota-chica', T('¿Ya tenías una?'), ' ', h('button.enlace', { type: 'button', onclick: () => C.pedir(traida) }, T('Trae tu copia .zip')))] }; },
    () => { const ts = temas(); refrescar = () => { ts.poner(); dibujo?.pintar(); }; return { e: [h('h1', T('{0}, ¿cómo la quieres ver?', n)), h('p', T('Elige una. Después puedes cambiar cada detalle en «Personalizar».')), ts, err, pie(T('Seguir'))] }; },
    () => { const g = globo(), extra = new Set(); return { fn: async () => { for (const t of extra) await poner(t); }, e: [h('h1', T('¿Cómo quieres que te hable Claude?')), g, conTrato(() => g.poner()), fila(T('Reglas que siempre valen'), h('div.chips', REGLAS.filter(r => !reglas().some(q => q.texto === r)).map(r => h('label', h('input', { type: 'checkbox', onchange: e => { e.target.checked ? extra.add(r) : extra.delete(r); } }), h('span', r))))), err, pie(T('Seguir'))] }; },
    () => {
      const a = h('input', { id: 'h-pro', autocomplete: 'off', maxlength: 60, value: nuevo.nombre, placeholder: T('El nombre del proyecto'), oninput: () => { nuevo.nombre = a.value; } }), b = h('input', { id: 'h-que', autocomplete: 'off', maxlength: 200, value: nuevo.que, placeholder: T('Por ejemplo: vender plantas por internet'), oninput: () => { nuevo.que = b.value; } });
      return { color: nuevo.color, fn: async () => { const x = nuevo.nombre.trim(); if (!x) { a.focus(); return T('Ponle un nombre, o toca «Después».'); } const r = await crearCerebro({ ...nuevo, nombre: x, que: nuevo.que.trim() }); if (r.error) return r.error; nuevo.id = r.id; }, e: [h('h1', T('¿En qué estás trabajando?')), h('p', T('Con eso armamos tu primer cerebro.')), h('h3', h('label', { for: 'h-pro' }, T('Proyecto'))), a, h('h3', h('label', { for: 'h-que' }, T('De qué se trata, en una línea'))), b, h('h3', T('Color')), colores('h-color', nuevo.color, k => { nuevo.color = k; tinte(k); }), h('h3', T('Forma')), opciones('h-forma', Object.fromEntries(Object.entries(Formas.FORMAS).map(([k, f]) => [k, f.nombre])), nuevo.forma, k => { nuevo.forma = k; dibujo?.poner({ forma: k, lineas: Formas.FORMAS[k].lineas }); }, T('Forma')), err, pie(T('Crear'), h('button', { type: 'button', onclick: () => { paso++; pintarHola(v); } }, T('Después'))), h('p.nota-chica', T('¿Tus notas están en Obsidian?'), ' ', h('button.enlace', { type: 'button', onclick: () => C.pedir(traida) }, T('Trae la bóveda en un .zip')))] };
    },
    () => ({ color: nuevo.id ? nuevo.color : null, e: [h('h1', T('Último paso: conecta a Claude')), h('ol.pasos', h('li', T('Abre el chat y envía el mensaje, que ya viene escrito.')), h('li', T('Claude te muestra una tarjeta con la skill «cloudflow». Guárdala.')), h('li', T('Desde ahí, «Trabajar con Claude» abre un chat con la memoria de tu cerebro.'))), h('p', h('a.chat', { href: chat(pedido()), target: '_blank', rel: 'noopener', onclick: () => copiar(pedido(), T('Si el chat se abre vacío, pega: el mensaje ya quedó copiado.')) }, icono('hablar', 21), T('Abrir el chat'))), pie(nuevo.id ? T('Entrar a mi cerebro') : T('Ver mis cerebros'))] }),
  ];
  /** Terminó de traer una copia. Si venía con su núcleo, ya está casi todo: falta conectar a Claude. */
  const traida = () => { if (!proyectos.has('nucleo')) return aviso(T('Tus notas ya están. Falta saber cómo te llamas.')); app.instalarMotor(); app.alGusto(); paso = 4; pintarHola(v); };
  const p = PASOS[paso](), cuerpo = h('form', { novalidate: true, onsubmit: e => { e.preventDefault(); seguir('', p.fn); } }, p.e);
  v.replaceChildren(h('div.hola', h('div.dice', paso < 1 && lenguas(true), cuerpo, h('div.puntos', { role: 'img', 'aria-label': T('Paso {0} de {1}', paso + 1, PASOS.length) }, PASOS.map((_, i) => h('i' + (i === paso ? '.va' : i < paso ? '.ya' : ''))))), cara)); v.scrollTop = 0;
  tinte(p.color || miColor()); dibujar(lienzo, { forma: p.color ? nuevo.forma : 'cerebro', color: () => p.color ? nuevo.color : miColor(), datos: app.MUESTRA }); if (!matchMedia('(pointer:coarse)').matches) cuerpo.querySelector('input:not([type=radio]):not([type=checkbox]):not([type=color])')?.focus();
}
function listo() { paso = 0; if (nuevo.id) { const id = nuevo.id; nuevo.id = null; abrirProyecto(id); } else ir('cerebros'); }

function soltar() { dibujo?.destruir(); dibujo = null; cajaReglas = null; refrescar = () => {}; }
return { plantilla: ESTA_ES, enlace, chat, copiar, pintarPersonalizar, pintarHola, conectar, quieroLaMia, tirita, colores, skill, alLlegar, alCambiarYo: () => cajaReglas?.pon(), soltar, repintar: () => { dibujo?.medir(); refrescar(); }, empezar: () => { paso = 0; } };
};
}
