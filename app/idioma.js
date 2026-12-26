// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Idioma: la app habla español, inglés y portugués. El texto de origen es el español, escrito en el código dentro de T('…');
// los demás están en idiomas/<código>.js y se bajan solo cuando hacen falta. Para sumar uno: docs/traducir.md.
{
const NOMBRES = { es: 'Español', en: 'English', pt: 'Português' }, REGION = { es: 'es', en: 'en-US', pt: 'pt-BR' };
const textos = { es: {} }, faltan = new Set(), oyen = [];
let actual = 'es', pedido = null;

/** El texto en el idioma puesto. {0}, {1}… se cambian por lo que venga después. */
const T = (t, ...x) => {
  let s = textos[actual][t]; if (s === undefined) { s = t; if (actual !== 'es' && t) faltan.add(t); }
  return x.length ? s.replace(/\{(\d)\}/g, (_, i) => x[i]) : s;
};
/** Lo mismo, eligiendo entre uno y varios. {0} es el número. */
T.n = (n, uno, varios, ...x) => T(n === 1 ? uno : varios, n, ...x);
/** Una tabla de nombres que responde siempre en el idioma puesto. Con «campo», traduce ese campo de cada fila. */
T.tabla = (o, campo) => {
  for (const k of Object.keys(o)) { const de = campo ? o[k] : o, c = campo || k, t = de[c]; Object.defineProperty(de, c, { get: () => T(t), enumerable: true }); }
  return o;
};

const hay = l => Object.hasOwn(NOMBRES, l || ''), guarda = { get lee() { try { return localStorage.getItem('cerebro:idioma'); } catch { return null; } }, pon(l) { try { localStorage.setItem('cerebro:idioma', l); } catch { /* se vuelve a elegir la próxima vez */ } } };
/** El primero de los idiomas del aparato que la app sabe hablar. */
function delAparato() { for (const l of navigator.languages?.length ? navigator.languages : [navigator.language || '']) { const c = String(l).slice(0, 2).toLowerCase(); if (hay(c)) return c; } return 'en'; }
function bajar(l) {
  if (textos[l]) return Promise.resolve();
  return new Promise((ok, mal) => { const s = document.createElement('script'); s.src = `idiomas/${l}.js`; s.onload = () => textos[l] ? ok() : mal(new Error(l)); s.onerror = () => { s.remove(); mal(new Error(l)); }; document.head.append(s); });
}
/** Lo que está escrito en index.html: data-t es el texto, y data-t-<atributo>, un atributo. */
function fijos() {
  document.documentElement.lang = actual;
  for (const e of document.querySelectorAll('[data-t]')) e.textContent = T(e.dataset.t);
  for (const a of ['placeholder', 'aria-label']) for (const e of document.querySelectorAll(`[data-t-${a}]`)) e.setAttribute(a, T(e.getAttribute('data-t-' + a)));
}
/** Cambia el idioma. Devuelve true si cambió. Si no se pudo bajar, la app sigue como estaba. */
async function poner(l, recordar = true) {
  if (!hay(l)) return false; pedido = l; if (recordar) guarda.pon(l);
  try { await bajar(l); } catch { return false; }
  if (pedido !== l || actual === l) return false; actual = l; fijos(); for (const fn of oyen) fn(l); return true;
}
/** Un número con los puntos o comas de cada idioma. */
const numero = n => { const suyo = navigator.language || ''; return n.toLocaleString(suyo.slice(0, 2) === actual ? suyo : REGION[actual]); };

window.T = T;
window.Idioma = { NOMBRES, textos, faltan, hay, poner, delAparato, fijos, numero, get actual() { return actual; }, get guardado() { return guarda.lee; }, alCambiar: fn => oyen.push(fn), agregar: (l, t) => { textos[l] = t; } };
// el de la última vez, o el del aparato, mientras llegan los datos. Lo escrito en index.html se llena cuando ya se sabe cuál es
Idioma.listo = poner(hay(guarda.lee) ? guarda.lee : delAparato(), false).then(r => { document.readyState === 'loading' ? addEventListener('DOMContentLoaded', fijos, { once: true }) : fijos(); return r; });
}
