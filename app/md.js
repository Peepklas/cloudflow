// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Dibuja el Markdown de Obsidian como nodos de la página. Nunca usa innerHTML: lo que dice una nota siempre es texto.
{
const { plano, idDe, MESES, POR_CONFIRMAR, esTitulo } = window.Texto;

/** h('a.clase', {href:'…', onclick:fn}, hijos…) */
function h(sel, at, ...hijos) {
  const [tag, ...cl] = sel.split('.'), e = document.createElement(tag);
  if (cl.length) e.className = cl.join(' ');
  if (at && (typeof at !== 'object' || at.nodeType || Array.isArray(at))) { hijos.unshift(at); at = null; }
  for (const k in at) {
    const v = at[k];
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k in e && typeof v !== 'string') e[k] = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const x of hijos.flat(9)) if (x != null && x !== false) e.append(x);
  return e;
}

const ICONOS = {
  forma: 'M12 5.2C11 3.300 8 3.200 7 5.400 4.700 5.300 3.500 7.700 4.500 9.500 2.600 10.900 2.900 13.900 4.900 14.900 4.700 17.300 7 19 9 18.200 9.900 20 12 19.700 12 18V5.200C13 3.300 16 3.200 17 5.400 19.300 5.300 20.500 7.700 19.500 9.500 21.400 10.900 21.100 13.900 19.100 14.900 19.300 17.300 17 19 15 18.200 14.100 20 12 19.700 12 18M7.400 9.300C8.600 9 9.400 9.700 9.400 10.800M16.600 9.300C15.400 9 14.600 9.700 14.600 10.800M7.600 14.700C8.900 14.900 9.700 14.200 9.700 13.200M16.400 14.700C15.100 14.900 14.300 14.200 14.300 13.200',
  rectas: 'M4 18 20 6', curvas: 'M4 18C12 18 12 6 20 6', fibras: 'M4 5C12 5 9 12 20 12M4 12H20M4 19C12 19 9 12 20 12', circuito: 'M3.500 18H9V12H15V6H20.500', punteadas: 'M4 18 20 6',
  rejilla: 'M4.500 5h6v6h-6zM13.500 5h6v6h-6zM4.500 14h6v6h-6zM13.500 14h6v6h-6z',
  casa: 'M4 11.5 12 5l8 6.5M6.5 10v9h11v-9', red: 'M6.5 7.5 17 6M7 9l9.5 8M17.5 8.5l-.5 7M5 10a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5M18.5 8a2 2 0 1 0 0-4 2 2 0 0 0 0 4M17.5 20a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5',
  hablar: 'M4.5 5.5h15v10.5h-8L7 20v-4H4.5z', lupa: 'M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13M15.5 15.5 20 20', mas: 'M12 5v14M5 12h14', menos: 'M5 12h14',
  lapiz: 'M4.5 19.5l1-4L16 5l3 3L8.500 18.500zM14 7l3 3', listo: 'M5 12.500l4.500 4.500L19 7.500', puntos: 'M5.500 12h.01M12 12h.01M18.500 12h.01',
  gusto: 'M4.500 8.500h7M17.500 8.500h2M14.500 11a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5M4.500 15.500h2M12.500 15.500h7M9.500 18a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5', sube: 'M7 14l5-5 5 5',
  baja: 'M7 10l5 5 5-5', der: 'M10 7l5 5-5 5', atras: 'M19 12H5.500M11 6.500 5.500 12l5.500 5.500', adelante: 'M5 12h13.500M13 6.500l5.500 5.500-5.500 5.500',
  hoja: 'M7 4h7l4 4v12H7zM14 4v4h4', hojas: 'M5 7.500V20h10M8.500 4H15l4 4v9H8.500z', carpeta: 'M4 6.500h5.500l2 2.500H20v9.500H4z', reloj: 'M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16M12 7.500V12l3 2',
  tacho: 'M5 7h14M9.500 7V4.500h5V7M7 7l.8 12.500h8.400L17 7', bajar: 'M12 4.500v10M7.500 10.500 12 15l4.500-4.500M5 19.500h14', subir: 'M12 15.500V5M7.500 9 12 4.500 16.500 9M5 19.500h14', pc: 'M4 5h16v10.500H4zM9 20h6M12 15.500V20',
  enlace: 'M10 14l4-4M8.500 11.500 6 14a3 3 0 0 0 4 4l2.500-2.500M15.500 12.500 18 10a3 3 0 0 0-4-4l-2.500 2.500', cerrar: 'M6 6l12 12M18 6 6 18', copiar: 'M8.500 8.500h11v11h-11zM5 15.500V4.500h11', volver: 'M5 9h9.500a5 5 0 0 1 0 10H9M8.500 5.500 5 9l3.500 3.500', enviar: 'M12 19V5M6.500 10.500 12 5l5.500 5.500', alto: 'M7.500 7.500h9v9h-9z',
};
function icono(n, t = 20) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  for (const [k, v] of Object.entries({ viewBox: '0 0 24 24', width: t, height: t, 'aria-hidden': 'true', class: 'ic' })) s.setAttribute(k, v);
  p.setAttribute('d', ICONOS[n]); if (n === 'puntos') p.setAttribute('stroke-width', 3.4); if (n === 'punteadas') { p.setAttribute('stroke-width', 2.8); p.setAttribute('stroke-dasharray', '.1 4.9'); } s.append(p);
  return s;
}

/** «2026-12-26» → «26 dic», o «Dec 26» en inglés; con año solo si no es el actual. */
function fecha(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || ''); if (!m) return iso || '';
  const l = Idioma.actual, mes = MESES[l][m[2] - 1], otro = +m[1] !== new Date().getFullYear();
  return l === 'en' ? `${mes[0].toUpperCase() + mes.slice(1)} ${+m[3]}${otro ? ', ' + m[1] : ''}` : `${+m[3]} ${mes}${otro ? ' ' + m[1] : ''}`;
}

const LINEA = new RegExp([
  String.raw`\\([\\\x60*_{}\[\]()#+\-.!|>~=])`,                               // 1 escapado
  String.raw`(\x60+)([\s\S]*?[^\x60])\2(?!\x60)`,                             // 2,3 código
  String.raw`!\[\[([^\]]+)\]\]`,                                              // 4 imagen o nota incrustada
  String.raw`\[\[([^\]]+)\]\]`,                                               // 5 enlace a nota
  String.raw`!\[([^\]]*)\]\((\S+?)(?:\s+"[^"]*")?\)`,                         // 6,7 imagen
  String.raw`\[([^\]]+)\]\((\S+?)(?:\s+"[^"]*")?\)`,                          // 8,9 enlace
  String.raw`\*\*([\s\S]+?)\*\*(?!\*)`,                                       // 10 negrita
  String.raw`(?<![\w_])__([\s\S]+?)__(?![\w_])`,                              // 11 negrita
  String.raw`~~([\s\S]+?)~~`,                                                 // 12 tachado
  String.raw`==([\s\S]+?)==`,                                                 // 13 destacado
  String.raw`\*(?![\s*])([\s\S]*?[^\s*])\*(?!\*)`,                            // 14 cursiva
  String.raw`(?<![\w_])_(?![\s_])([\s\S]*?[^\s_])_(?![\w_])`,                 // 15 cursiva
  String.raw`(https?:\/\/[^\s<>"»)\]]*[^\s<>"»)\].,;:!?'])`,                  // 16 dirección suelta
].join('|'), 'g');

const IMAGEN = /\.(png|jpe?g|gif|webp|svg)$/i;
function enlaceNota(dentro, ctx) {
  const [destino, alias] = dentro.split('|'), [nombre, sec] = destino.split('#');
  const n = nombre.trim().split('/').at(-1), hay = n ? ctx.existe(n) : ctx.yo;
  return h('a.nota' + (hay ? '' : '.falta'), { href: '#', 'data-nota': n, 'data-sec': sec || null, title: hay ? null : T('Todavía no existe: toca para crearla') }, (alias || destino).trim());
}
function imagen(nombre, ctx, pie) {
  const u = ctx.imagen(nombre);
  return u ? h('img', { src: u, alt: pie || nombre, loading: 'lazy' }) : h('span.sinimagen', T('Falta la imagen {0}', nombre));
}
function enLinea(t, ctx) {
  const out = []; let i = 0;
  const texto = s => s.split('\n').forEach((x, k) => { if (k) out.push(h('br')); if (x) out.push(x); });
  for (const m of t.matchAll(LINEA)) {
    if (m.index > i) texto(t.slice(i, m.index));
    i = m.index + m[0].length;
    const sub = s => enLinea(s, ctx);
    if (m[1]) out.push(m[1]);
    else if (m[2]) out.push(h('code', m[3].trim() || m[3]));
    else if (m[4]) { const [n, pie] = m[4].split('|'); out.push(IMAGEN.test(n) ? imagen(n.trim().split('/').at(-1), ctx, pie) : enlaceNota(m[4], ctx)); }
    else if (m[5]) out.push(enlaceNota(m[5], ctx));
    else if (m[7]) out.push(/^https:|^data:image\//.test(m[7]) ? h('span.sinimagen', T('Imagen de otra página:'), ' ', /^https:/.test(m[7]) ? h('a', { href: m[7], target: '_blank', rel: 'noopener noreferrer' }, m[6] || m[7]) : (m[6] || 'data:')) : imagen(decodeURI(m[7]).split('/').at(-1), ctx, m[6]));
    else if (m[9]) out.push(/^(https?:|mailto:)/i.test(m[9]) ? h('a', { href: m[9], target: '_blank', rel: 'noopener' }, sub(m[8])) : h('span', sub(m[8]), ' (', h('code', m[9]), ')'));
    else if (m[10] || m[11]) out.push(h('strong', sub(m[10] || m[11])));
    else if (m[12]) out.push(h('s', sub(m[12])));
    else if (m[13]) out.push(h('mark', sub(m[13])));
    else if (m[14] || m[15]) out.push(h('em', sub(m[14] || m[15])));
    else if (m[16]) out.push(h('a', { href: m[16], target: '_blank', rel: 'noopener' }, m[16].replace(/^https?:\/\/(www\.)?/, '')));
  }
  if (i < t.length) texto(t.slice(i));
  return out;
}

// «(Ana, 2026-12-26)» al final de un dato: quién lo dijo y cuándo. firman() dice cómo se llama la persona
let FIRMA; const CONFIRMAR = new RegExp(',?\\s*' + POR_CONFIRMAR);
const firman = (...nombres) => { FIRMA = new RegExp(String.raw`\s*\((?:(${['Claude', 'prueba', 'dato', ...nombres.filter(Boolean).map(n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))].join('|')}),?\s*([^()]*)|([^\s(),][^(),]{0,39}),\s*(\d{4}-\d\d-\d\d[^()]*))\)\s*$`); }; firman();
function conFirma(t, ctx) {
  let m = FIRMA.exec(t);
  if (!m) return enLinea(t, ctx); if (m[3]) { m[1] = m[3]; m[2] = m[4]; }
  const duda = CONFIRMAR.test(m[2]), cuando = m[2].replace(CONFIRMAR, '').replace(/\d{4}-\d{2}-\d{2}/, fecha).replace(/^del /, '').trim();
  return [...enLinea(t.slice(0, m.index), ctx), ' ', h('span.firma' + (duda ? '.duda' : ''), [m[1] === 'prueba' ? T('Probado') : m[1] === 'dato' ? T('Dato') : m[1], cuando, duda && T('por confirmar')].filter(Boolean).join(' · '))];
}

const PUNTO = /^(\s*)([-*+]|\d+[.)])(\s+|$)/;
const pon = (e, a, b) => { e.dataset.l = a; e.dataset.f = b; return e; };
const celdas = t => t.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(c => c.trim().replace(/\\\|/g, '|'));

function bloques(L, ctx) {
  const out = []; let i = 0;
  while (i < L.length) {
    const { t, n } = L[i]; let m;
    if (!t.trim()) { i++; continue; }
    if ((m = /^\s*(```+|~~~+)\s*([\w+-]*)/.exec(t))) {
      let j = i + 1;
      while (j < L.length && !L[j].t.trimStart().startsWith(m[1])) j++;
      const cod = L.slice(i + 1, j).map(x => x.t).join('\n');
      out.push(pon(h('div.codigo', h('button.copiar', { type: 'button', 'data-copiar': cod, 'aria-label': T('Copiar el código') }, icono('copiar', 18), T('Copiar')), h('pre', h('code', cod))), n, (L[j] || L.at(-1)).n + 1));
      i = j + 1; continue;
    }
    if ((m = /^(#{1,6})\s+(.*?)\s*#*$/.exec(t))) {
      const e = h('h' + m[1].length, enLinea(m[2], ctx)); e.dataset.nivel = m[1].length; e.id = 's-' + idDe(m[2]);
      out.push(pon(e, n, n + 1)); i++; continue;
    }
    if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(t)) { out.push(h('hr')); i++; continue; }
    if (/^\s*\|/.test(t)) {
      let j = i; while (j < L.length && /^\s*\|/.test(L[j].t)) j++;
      const filas = L.slice(i, j), guia = filas[1] && /^[|:\-\s]+$/.test(filas[1].t) ? celdas(filas[1].t) : null;
      const lado = guia?.map(g => /^:.*:$/.test(g) ? 'center' : /:$/.test(g) ? 'right' : null) || [];
      const fila = (f, tag) => pon(h('tr', celdas(f.t).map((c, k) => { const e = h(tag, enLinea(c, ctx)); if (lado[k]) e.style.textAlign = lado[k]; return e; })), f.n, f.n + 1);
      out.push(pon(h('div.tabla', h('table', guia && h('thead', fila(filas[0], 'th')), h('tbody', (guia ? filas.slice(2) : filas).map(f => fila(f, 'td'))))), n, n + j - i));
      i = j; continue;
    }
    if (/^\s*>/.test(t)) {
      let j = i; while (j < L.length && /^\s*>/.test(L[j].t)) j++;
      const d = L.slice(i, j).map(x => ({ t: x.t.replace(/^\s*> ?/, ''), n: x.n })), a = /^\[!(\w+)\][+-]?\s*(.*)$/.exec(d[0].t);
      if (a) d.shift();
      out.push(pon(h('blockquote' + (a ? '.aviso' : ''), a && h('strong', enLinea(a[2] || a[1], ctx)), bloques(d, ctx)), n, n + j - i));
      i = j; continue;
    }
    if ((m = PUNTO.exec(t))) {
      const base = m[1].length, num = /\d/.test(m[2]), items = [];
      let j = i;
      while (j < L.length) {
        const k = PUNTO.exec(L[j].t);
        if (!k || k[1].length !== base || /\d/.test(k[2]) !== num) break;
        const sangria = k[0].length, d = [{ t: L[j].t.slice(k[0].length), n: L[j].n }]; let q = j + 1;
        while (q < L.length) {
          const x = L[q].t, s = x.search(/\S/);
          if (s < 0) { if (q + 1 < L.length && L[q + 1].t.search(/\S/) > base) { d.push({ t: '', n: L[q].n }); q++; continue; } break; }
          if (s <= base && (PUNTO.test(x) || /^\s*(#{1,6}\s|```|~~~|\||>)/.test(x) || !L[q - 1].t.trim())) break;
          d.push({ t: x.slice(Math.min(s, sangria)), n: L[q].n }); q++;
        }
        items.push([d, L[j].n, d.at(-1).n + 1]); j = q;
        while (j < L.length && !L[j].t.trim() && PUNTO.test(L[j + 1]?.t || '') && PUNTO.exec(L[j + 1].t)[1].length === base) j++;
      }
      out.push(h(num ? 'ol' : 'ul', num ? { start: parseInt(m[2]) } : null, items.map(([d, a, b]) => {
        const c = /^\[([ xX])\]\s+/.exec(d[0].t);
        if (c) d[0].t = d[0].t.slice(c[0].length);
        let k = 1; while (k < d.length && d[k].t.trim() && !PUNTO.test(d[k].t) && !/^\s*(```|~~~|\||>)/.test(d[k].t)) k++;
        const li = h('li' + (c ? '.tarea' : ''), c && h('input', { type: 'checkbox', checked: c[1] !== ' ', 'data-tarea': a, 'aria-label': T('Hecho') }), h('span.dato', conFirma(d.slice(0, k).map(x => x.t).join('\n').trimEnd(), ctx)), bloques(d.slice(k), ctx));
        return pon(li, a, b);
      })));
      i = j; continue;
    }
    let j = i + 1;
    while (j < L.length && L[j].t.trim() && !PUNTO.test(L[j].t) && !/^\s*(#{1,6}\s|```|~~~|\||>)/.test(L[j].t)) j++;
    const tx = L.slice(i, j).map(x => x.t.trim()).join('\n');
    out.push(pon(h('p' + (/^!\[\[[^\]]+\]\]$/.test(tx) ? '.figura' : ''), conFirma(tx, ctx)), n, L[j - 1].n + 1));
    i = j;
  }
  return out;
}

/** Dibuja el cuerpo de una nota. «Antes» queda plegado y «Por confirmar», destacado. */
function pintar(cuerpo, ctx) {
  const raiz = document.createDocumentFragment(); let caja = raiz, nivel = 0;
  for (const e of bloques(cuerpo.split('\n').map((t, n) => ({ t, n })), ctx)) {
    const k = +e.dataset?.nivel || 0, titulo = k ? plano(e.textContent).trim() : '';
    if (k && nivel && k <= nivel) { caja = raiz; nivel = 0; }
    if (k && esTitulo(titulo, 'antes')) { caja = h('details.antes', h('summary', T('Antes: lo que ya no vale'))); raiz.append(caja); nivel = k; continue; }
    if (k && esTitulo(titulo, 'confirmar')) { caja = h('section.dudas'); raiz.append(caja); nivel = k; }
    caja.append(e);
  }
  return raiz;
}

/** Texto sin marcas, para los resultados de búsqueda. */
const pelar = t => t.replace(/^\s*(?:[-*+]|\d+[.)]|>|#{1,6})\s+/gm, '').replace(/^\s*\|?[\s:|-]+\|?\s*$/gm, '').replace(/!?\[\[([^\]|]*\|)?([^\]]*)\]\]/g, '$2').replace(/!?\[([^\]]*)\]\([^)]*\)/g, '$1')
  .replace(/\*\*|__|~~|==|`/g, '').replace(/\s*\|\s*/g, ' · ').replace(/\s+/g, ' ').replace(/^[ ·]+|[ ·]+$/g, '');
/** Un pedazo de texto con lo buscado marcado. */
function resaltar(t, rs, largo = 170) {
  const set = new Set(rs), partes = pelar(t).split(/([\p{L}\p{N}]+)/u), es = partes.map((p, i) => i % 2 === 1 && set.has(Texto.raiz(plano(p))));
  let ini = 0, primera = es.indexOf(true), antes = 0;
  if (primera > 0) { ini = primera; while (ini > 0 && antes < 50) antes += partes[--ini].length; }
  const out = ini > 0 ? ['…'] : []; let usado = 0;
  for (let i = ini; i < partes.length; i++) { if (usado > largo) { out.push('…'); break; } usado += partes[i].length; out.push(es[i] ? h('mark', partes[i]) : partes[i]); }
  return out;
}

window.Md = { h, icono, fecha, pintar, enLinea, conFirma, firman, pelar, resaltar, IMAGEN };
}
