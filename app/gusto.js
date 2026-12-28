// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Gusto: cómo se ve la app y cómo le habla Claude a cada persona. Aquí están las opciones; app.js las guarda y personal.js las muestra.
//   proyectos/nucleo.lengua   el idioma de la app: es, en o pt (ver idioma.js)
//   proyectos/nucleo.persona  {nombre, nota, idioma, trato, tono, largo, zona, conectado, avisos, modelo, modeloLiviano, modeloMedio, modeloPesado}   modelo…: ver modelo.js. idioma: en cuál le responde Claude, si no es el de la app
//   proyectos/nucleo.aspecto  {modo, fondo, letra, tamPc, tamTel, inicio, mueve, titulo, css, grande, grandeLineas}   grande y grandeLineas: la forma y las líneas del cerebro grande (ver formas.js)
//   proyectos/nucleo.color    el color de la persona: pinta «Tus cerebros», el núcleo y «Personalizar»
// Las mismas claves están en motor/cerebro.py, para que también se puedan cambiar desde un chat.
{
const COLORES = {
  violeta: ['#4a1d7c', '#d6ef4e'], petroleo: ['#0a4a58', '#ffb38a'], rojo: ['#98141f', '#bfe4ff'], azul: ['#1733b8', '#ffe04a'], bosque: ['#1c4a2c', '#ffc0da'], naranja: ['#a63c06', '#cdeaf7'],
  magenta: ['#8f0f5f', '#b8f0d8'], grafito: ['#2b2b33', '#ffd23f'], turquesa: ['#00625d', '#ffd3ef'], vino: ['#5c1030', '#ffd79a'], cafe: ['#5a3518', '#b9f0e2'], noche: ['#13294b', '#9dffb5'],
};
const MODOS = T.tabla({ auto: 'Como el aparato', claro: 'Claro', oscuro: 'Oscuro' });
const FONDOS = T.tabla({ blanco: 'Liso', crema: 'Cálido', gris: 'Gris', color: 'Con color', negro: 'Negro' });
// nombre, familia de los títulos, familia del texto, cuánto se achica para que todas se vean del mismo porte, y cómo se le pide a Google
const LETRAS = T.tabla({
  clara: { nombre: 'Clara', titulo: 'Gabarito,"Trebuchet MS",sans-serif', letra: '"Atkinson Hyperlegible Next","Atkinson Hyperlegible",Verdana,system-ui,sans-serif', z: 1 },
  redonda: { nombre: 'Redonda', titulo: 'Nunito,"Trebuchet MS",sans-serif', letra: 'Nunito,"Trebuchet MS",sans-serif', z: 1, pide: 'Nunito:ital,wght@0,400..900;1,400..700' },
  libro: { nombre: 'De libro', titulo: 'Literata,Georgia,serif', letra: 'Literata,Georgia,serif', z: .97, pide: 'Literata:ital,wght@0,400..800;1,400..700' },
  maquina: { nombre: 'De código', titulo: '"JetBrains Mono",ui-monospace,Consolas,monospace', letra: '"JetBrains Mono",ui-monospace,Consolas,monospace', z: .9, pide: 'JetBrains+Mono:ital,wght@0,400..800;1,400..700' },
  facil: { nombre: 'Fácil de leer', titulo: 'Lexend,Verdana,sans-serif', letra: 'Lexend,Verdana,sans-serif', z: .95, pide: 'Lexend:wght@400..800' },
  mano: { nombre: 'A mano', titulo: '"Playpen Sans","Comic Sans MS",cursive', letra: '"Playpen Sans","Comic Sans MS",cursive', z: .93, pide: 'Playpen+Sans:wght@400..800' },
  sistema: { nombre: 'La del aparato', titulo: 'system-ui,sans-serif', letra: 'system-ui,sans-serif', z: .98 },
}, 'nombre');
const TEMAS = T.tabla({
  original: { nombre: 'Original', modo: 'auto', fondo: 'blanco', letra: 'clara', color: 'grafito' },
  cuaderno: { nombre: 'Cuaderno', modo: 'claro', fondo: 'crema', letra: 'mano', color: 'azul' },
  biblioteca: { nombre: 'Biblioteca', modo: 'auto', fondo: 'crema', letra: 'libro', color: 'vino' },
  medianoche: { nombre: 'Medianoche', modo: 'oscuro', fondo: 'negro', letra: 'clara', color: 'noche' },
  consola: { nombre: 'Consola', modo: 'oscuro', fondo: 'gris', letra: 'maquina', color: 'turquesa' },
  chicle: { nombre: 'Chicle', modo: 'claro', fondo: 'color', letra: 'redonda', color: 'magenta' },
  jardin: { nombre: 'Jardín', modo: 'auto', fondo: 'color', letra: 'redonda', color: 'bosque' },
  sencillo: { nombre: 'Sencillo', modo: 'auto', fondo: 'gris', letra: 'facil', color: 'petroleo' },
}, 'nombre');
const IDIOMAS = { es: 'español', en: 'inglés', pt: 'portugués' };       // así se los dice el motor a Claude; en la pantalla van con su propio nombre
const TRATOS = T.tabla({ tu: 'De tú', usted: 'De usted', vos: 'De vos' });
const TONOS = T.tabla({ directo: 'Directo', cercano: 'Cercano', paciente: 'Paso a paso', formal: 'Formal' });
const LARGOS = T.tabla({ corto: 'Cortas', medio: 'Normales', largo: 'Con detalle' });
const FRASE = { tu: 'de tú', usted: 'de usted', vos: 'de vos', directo: 'directo y sin rodeos', cercano: 'cercano y con calidez', paciente: 'paso a paso, explicando simple', formal: 'formal' };

// ---------------------------------------------------------------- color
const aLineal = v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4, deLineal = v => v <= .0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - .055;
const lineal = hex => [1, 3, 5].map(i => aLineal(parseInt(hex.slice(i, i + 2), 16) / 255));
const luz = hex => { const [r, g, b] = lineal(hex); return .2126 * r + .7152 * g + .0722 * b; };
const contraste = (a, b) => { const [x, y] = [luz(a), luz(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };
function aLch(hex) {
  const [r, g, b] = lineal(hex), l = Math.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b), m = Math.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b), s = Math.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b);
  const L = .2104542553 * l + .7936177850 * m - .0040720468 * s, A = 1.9779984951 * l - 2.4285922050 * m + .4505937099 * s, B = .0259040371 * l + .7827717662 * m - .8086757660 * s;
  return [L, Math.hypot(A, B), (Math.atan2(B, A) * 180 / Math.PI + 360) % 360];
}
function deLch(L, C, H) {        // si el color no existe en pantalla, se apaga hasta que exista
  for (let c = C; ; c = Math.max(0, c - .008)) {
    const A = c * Math.cos(H * Math.PI / 180), B = c * Math.sin(H * Math.PI / 180), l = (L + .3963377774 * A + .2158037573 * B) ** 3, m = (L - .1055613458 * A - .0638541728 * B) ** 3, s = (L - .0894841775 * A - 1.2914855480 * B) ** 3;
    const rgb = [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.7076147010 * s];
    if (c === 0 || rgb.every(v => v > -.0005 && v < 1.0005)) return '#' + rgb.map(v => Math.round(Math.min(1, Math.max(0, deLineal(Math.max(0, v)))) * 255).toString(16).padStart(2, '0')).join('');
  }
}
const ES_HEX = /^#[0-9a-f]{6}$/i, hechos = new Map();
/** El color de un cerebro y su acento. Con un color propio, se oscurece lo justo para leer blanco encima y el acento es el opuesto. */
function par(k) {
  if (COLORES[k]) return COLORES[k]; if (!ES_HEX.test(k || '')) return COLORES.violeta;
  k = k.toLowerCase(); if (hechos.has(k)) return hechos.get(k);
  const [L, C, H] = aLch(k); let l = Math.max(L, .24), base = l > L ? deLch(l, C, H) : k; while (contraste(base, '#ffffff') < 6.6 && l > .1) { l -= .015; base = deLch(l, C, H); }
  const p = [base, deLch(.91, C < .03 ? .14 : .12, C < .03 ? 92 : (H + 180) % 360)]; hechos.set(k, p); return p;
}

// ---------------------------------------------------------------- aplicar
const chico = matchMedia('(max-width:759px)'), calma = matchMedia('(prefers-reduced-motion:reduce)');
let puesto = {}, sello = 0;
/** ¿Hay que quedarse quieto? Porque lo pide el aparato o porque la persona lo eligió. */
const quieto = { get matches() { return calma.matches || puesto.mueve === false; } };
const pedidas = new Set();
function cargarLetras(...cuales) {        // cada letra se baja recién cuando hace falta
  for (const k of cuales) {
    const l = LETRAS[k]; if (!l?.pide || pedidas.has(k)) continue; pedidas.add(k);
    const e = document.createElement('link'); e.rel = 'stylesheet'; e.href = `https://fonts.googleapis.com/css2?family=${l.pide}&display=swap`; document.head.append(e);
  }
}
const tamano = (a = puesto) => { const v = +(chico.matches ? a.tamTel : a.tamPc); return v >= .8 && v <= 1.6 ? v : 1; };
function poner(a) {
  puesto = a || {}; sello++; const r = document.documentElement, l = LETRAS[puesto.letra] ? puesto.letra : 'clara';
  for (const [k, v, vale] of [['modo', puesto.modo, MODOS], ['fondo', puesto.fondo, FONDOS]]) v in vale && v !== 'auto' ? r.dataset[k] = v : delete r.dataset[k];
  l === 'clara' ? delete r.dataset.letra : r.dataset.letra = l; puesto.mueve === false ? r.dataset.quieto = '' : delete r.dataset.quieto;
  r.style.setProperty('--z', +(tamano() * LETRAS[l].z).toFixed(3)); cargarLetras(l);
  const css = location.hash === '#original' ? '' : String(puesto.css || ''); let e = document.getElementById('a-medida');
  if (css && !e) { e = document.createElement('style'); e.id = 'a-medida'; document.head.append(e); } if (e && e.textContent !== css) e.textContent = css;
  try { localStorage.setItem('cerebro:aspecto', JSON.stringify(puesto)); } catch { /* se aplica igual cuando llegan los datos */ }
}
chico.addEventListener('change', () => poner(puesto));

// ---------------------------------------------------------------- el zoom de la app entera
// Va aparte del tamaño de la letra: agranda todo, como el zoom de un navegador. Se queda en este aparato, y app.css lo aplica en body.
const ZOOM = [.6, 1.7]; let lupa = 1;
/** Cambia el zoom de la app. Devuelve el que quedó. */
function zoom(v) {
  if (v !== undefined) {
    lupa = Math.round(Math.min(ZOOM[1], Math.max(ZOOM[0], +v || 1)) * 20) / 20; const r = document.documentElement; lupa === 1 ? r.style.removeProperty('--zoom') : r.style.setProperty('--zoom', lupa);
    try { localStorage.setItem('cerebro:zoom', JSON.stringify(lupa)); } catch { /* vale mientras esté abierta */ }
  }
  return lupa;
}
/** Cuántos píxeles de pantalla mide un píxel de la página: lo que hay que descontarle a la posición del ratón. En un navegador que no sabe de zoom es 1. */
const escala = () => { if (lupa === 1 || !document.body) return 1; const b = document.body, e = b.getBoundingClientRect().width / (b.offsetWidth || 1); return Math.abs(e - lupa) < .04 ? lupa : 1; };

// ---------------------------------------------------------------- cómo le habla Claude
/** Sin signos que confundan la firma de un dato, como «(Ana, 2026-12-26)». */
const nombreLimpio = n => String(n || '').replace(/[()[\]{}|,;:*_#<>`"\\/]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 40).trim();
/** En qué idioma le responde Claude: el que eligió, o el de la app. */
const habla = (p = {}) => String(p.idioma || '').replace(/\s+/g, ' ').trim() || Idioma.actual;
/** Lo que eligió, en una línea: es la misma que lee Claude al abrir cualquier cerebro. */
function estilo(p = {}) {
  const suyo = String(p.idioma || '').trim(), idioma = suyo || Idioma.actual !== 'es' ? habla(p) : '', como = [idioma && `en ${IDIOMAS[idioma] || idioma}`, (!idioma || idioma === 'es') && FRASE[p.trato], FRASE[p.tono]].filter(Boolean).join(', ');
  return [como && `Háblale ${como}.`, { corto: 'Respuestas cortas.', largo: 'Respuestas con detalle.' }[p.largo]].filter(Boolean).join(' ');
}
const EJEMPLOS = {
  es: {
    directo: ['Listo. {Revisa|Revise|Revisá} la nota Precios.', 'Listo. Los precios quedaron en la nota Precios. Falta el envío: ¿lo {cobras|cobra|cobrás} aparte?', 'Listo. Guardé los tres precios en la nota Precios y dejé los de noviembre en «Antes». Falta decidir el envío: si va incluido, el total sube a $12.900. ¿Lo {cobras|cobra|cobrás} aparte o incluido?'],
    cercano: ['¡Listo, {N}! Ya {puedes|puede|podés} ver los precios en su nota.', '¡Listo, {N}! Los precios ya están en su nota. Ahora falta el envío, ¿{quieres|quiere|querés} que lo veamos?', '¡Listo, {N}! Guardé los tres precios en su nota y dejé los de noviembre más abajo, por si {los necesitas|los necesita|los necesitás}. Solo falta el envío: incluido, el total queda en $12.900. ¿Cómo lo {prefieres|prefiere|preferís}?'],
    paciente: ['Ya guardé los precios en la nota Precios. Ahora {dime|dígame|decime} cuánto cuesta el envío.', 'Vamos de a un paso. Ya guardé los precios en la nota Precios. Ahora toca el envío, que es lo que paga el cliente para recibir su pedido. ¿Lo {cobras|cobra|cobrás} aparte?', 'Vamos de a un paso. Primero guardé los tres precios en la nota Precios. Después pasé los de noviembre a «Antes», donde queda lo que ya no vale. Ahora toca el envío, que es lo que paga el cliente para recibir su pedido: si va incluido, el total sube a $12.900. ¿Cuál {eliges|elige|elegís}?'],
    formal: ['Los precios quedaron registrados. {Puedes|Puede|Podés} revisarlos en la nota Precios.', 'Los precios quedaron registrados en la nota Precios. Queda pendiente el costo de envío: ¿cómo {prefieres|prefiere|preferís} cobrarlo?', 'Los tres precios quedaron registrados en la nota Precios y los de noviembre pasaron a «Antes». Queda pendiente el costo de envío: si se incluye, el total sería de $12.900. ¿{Prefieres|Prefiere|Preferís} incluirlo o cobrarlo aparte?'],
  },
  en: {
    directo: ['Done. Check the Prices note.', 'Done. The prices are in the Prices note. Shipping is still open: do you charge it separately?', 'Done. I saved the three prices in the Prices note and moved the November ones to “Earlier”. Shipping is still open: if it is included, the total goes up to $12.90. Included or separate?'],
    cercano: ['All set, {N}! The prices are in their note.', 'All set, {N}! The prices are in their note. Shipping is next. Want to look at it together?', 'All set, {N}! I saved the three prices in their note and left the November ones further down, in case you need them. Only shipping is left: included, the total comes to $12.90. Which one feels right to you?'],
    paciente: ['The prices are saved in the Prices note. Now tell me how much shipping costs.', 'One step at a time. The prices are saved in the Prices note. Next comes shipping, which is what the customer pays to receive the order. Do you charge it separately?', 'One step at a time. First I saved the three prices in the Prices note. Then I moved the November ones to “Earlier”, where things that no longer apply go. Next comes shipping, which is what the customer pays to receive the order: if you include it, the total goes up to $12.90. Which one do you choose?'],
    formal: ['The prices have been recorded. You may review them in the Prices note.', 'The prices have been recorded in the Prices note. The shipping cost is still pending: how would you like to charge it?', 'The three prices have been recorded in the Prices note and the November ones have been moved to “Earlier”. The shipping cost is still pending: if included, the total would be $12.90. Would you prefer to include it or to charge it separately?'],
  },
  pt: {
    directo: ['Pronto. Veja a nota Preços.', 'Pronto. Os preços estão na nota Preços. Falta o frete: você cobra à parte?', 'Pronto. Guardei os três preços na nota Preços e passei os de novembro para «Antes». Falta o frete: se for incluído, o total sobe para R$ 129,00. Incluído ou à parte?'],
    cercano: ['Pronto, {N}! Os preços já estão na nota deles.', 'Pronto, {N}! Os preços já estão na nota deles. Agora falta o frete. Vamos ver isso juntos?', 'Pronto, {N}! Guardei os três preços na nota deles e deixei os de novembro mais abaixo, caso você precise. Só falta o frete: incluído, o total fica em R$ 129,00. Como você prefere?'],
    paciente: ['Já guardei os preços na nota Preços. Agora me diga quanto custa o frete.', 'Um passo de cada vez. Já guardei os preços na nota Preços. Agora vem o frete, que é o que o cliente paga para receber o pedido. Você cobra à parte?', 'Um passo de cada vez. Primeiro guardei os três preços na nota Preços. Depois passei os de novembro para «Antes», onde fica o que já não vale. Agora vem o frete, que é o que o cliente paga para receber o pedido: se for incluído, o total sobe para R$ 129,00. Qual você escolhe?'],
    formal: ['Os preços foram registrados. O senhor ou a senhora pode consultá-los na nota Preços.', 'Os preços foram registrados na nota Preços. O custo do frete está pendente: como prefere cobrá-lo?', 'Os três preços foram registrados na nota Preços e os de novembro passaram para «Antes». O custo do frete está pendente: se for incluído, o total será de R$ 129,00. Prefere incluí-lo ou cobrá-lo à parte?'],
  },
};
/** Una respuesta de ejemplo con lo elegido, para que se note la diferencia antes de usarlo. */
function ejemplo(p = {}) {
  const i = { corto: 0, largo: 2 }[p.largo] ?? 1, t = { usted: 1, vos: 2 }[p.trato] ?? 0, l = EJEMPLOS[habla(p)] || EJEMPLOS[Idioma.actual], n = nombreLimpio(p.nombre);
  return (l[p.tono] || l.directo)[i].replace(/\{([^{}|]*)\|([^{}|]*)\|([^{}|]*)\}/g, (_, ...a) => a[t]).replace(', {N}', n ? ', ' + n : '');
}
/** Reglas que mucha gente pide. Se agregan con un toque y quedan como si las hubiera escrito ella. */
const REGLAS = T.tabla(['Explicar simple: estoy aprendiendo.', 'Hacer el trabajo completo y preguntar poco.', 'Mostrarme un plan corto antes de empezar.', 'No publicar ni enviar nada sin mi permiso.', 'No usar apps de pago.', 'Decirme claro cuando una idea es mala.', 'No usar emojis.', 'Dejarme siempre el paso que sigue.']);

window.Gusto = { COLORES, MODOS, FONDOS, LETRAS, TEMAS, IDIOMAS, TRATOS, TONOS, LARGOS, REGLAS, par, contraste, ES_HEX, poner, quieto, tamano, zoom, escala, cargarLetras, habla, estilo, ejemplo, nombreLimpio, get puesto() { return puesto; }, get sello() { return sello; }, letra: () => LETRAS[puesto.letra] || LETRAS.clara };
try { zoom(JSON.parse(localStorage.getItem('cerebro:zoom')) || 1); } catch { /* parte en 100 % */ }
try { poner(JSON.parse(localStorage.getItem('cerebro:aspecto')) || {}); } catch { poner({}); }       // lo de la última vez, para no parpadear mientras llegan los datos
}
