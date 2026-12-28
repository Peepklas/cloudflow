// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Muestra: cinco cerebros inventados, uno de ellos dentro de otro, y una base que vive solo en esta pantalla. Se carga cuando alguien mira la app de otra persona,
// o cuando quiere probarla antes de empezar. Nada de lo que se haga aquí se guarda. Los textos están en muestras/<idioma>.js.
{
const dos = n => String(n).padStart(2, '0'), dia = d => { const x = new Date(Date.now() - d * 864e5); return `${x.getFullYear()}-${dos(x.getMonth() + 1)}-${dos(x.getDate())}`; };
function semilla(armar) {
  const nombres = {}, firma = q => d => `(${q === 'yo' ? nombres.yo : q}, ${dia(d)})`; nombres.yo = armar({ A: () => '', C: () => '', P: () => '', dia }).persona;
  const m = armar({ A: firma('yo'), C: firma('Claude'), P: firma('prueba'), dia }), out = {}, act = h => new Date(Date.now() - h * 36e5).toISOString(), cab = h => `---\nactualizado: ${dia(h / 24)}\n---\n`, id = Texto.idDe;
  const pon = (p, l) => { for (const [ruta, h, por, texto] of l) out[`proyectos/${p}/notas/${ruta === 'MEMORY' ? 'memory' : id((ruta.startsWith('diario/') ? 'diario-' : '') + ruta.split('/').at(-1))}`] = { p, ruta, texto: (ruta.startsWith('diario/') ? '' : cab(h)) + texto + '\n', act: act(h), por }; };
  for (const [p, [ficha, notas]] of Object.entries(m.cerebros)) { out['proyectos/' + p] = { apodos: [], lineas: Formas.FORMAS[ficha.forma].lineas, ...ficha }; pon(p, notas); }
  out['proyectos/' + Object.keys(m.cerebros)[0]].abierto = act(2);
  out['proyectos/nucleo'] = { nombre: 'Núcleo', que_es: '', color: 'grafito', orden: 0, apodos: [], lugares: '', persona: { nombre: m.persona, nota: m.yo, trato: 'tu', tono: 'directo', conectado: true }, aspecto: {} };
  pon('nucleo', m.nucleo); return out;
}

/** Hace lo mismo que la base de verdad, con lo que usa la app: leer, escribir, borrar, mirar en vivo, filtrar y ordenar. */
window.Muestra = async l => {
  if (!window.Muestras?.[l]) await new Promise((ok, mal) => { const s = document.createElement('script'); s.src = `muestras/${l}.js`; s.onload = ok; s.onerror = mal; document.head.append(s); });
  const docs = new Map(Object.entries(semilla(window.Muestras[l])).map(([p, d]) => [p, { d, v: 1 }])), oyen = new Set(), meta = { fromCache: false, hasPendingWrites: false }, hechas = new Map();
  const copia = x => JSON.parse(JSON.stringify(x)), quieto = x => { if (x && typeof x === 'object') { Object.values(x).forEach(quieto); Object.freeze(x); } return x; }, ultimo = p => p.split('/').at(-1), de = p => p.slice(0, p.lastIndexOf('/'));
  const juntar = (a, b) => { const o = { ...a }; for (const k in b) o[k] = b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) ? juntar(o[k], b[k]) : b[k]; return o; };
  const foto = p => { const e = docs.get(p), h = hechas.get(p); if (!e) return { id: ultimo(p), exists: false, data: () => undefined, metadata: meta }; if (h?.v === e.v) return h.s; const d = quieto(copia(e.d)), s = { id: ultimo(p), exists: true, data: () => d, metadata: meta }; hechas.set(p, { v: e.v, s }); return s; };
  const buscar = q => { let l = [...docs.keys()].filter(p => de(p) === q.path).sort().map(foto); for (const [c, , v] of q.w) l = l.filter(s => s.data()[c] === v); if (q.o) l.sort((a, b) => (a.data()[q.o[0]] < b.data()[q.o[0]] ? -1 : 1) * (q.o[1] === 'desc' ? -1 : 1)); return q.n ? l.slice(0, q.n) : l; };
  const lista = (q, antes = []) => { const l = buscar(q), a = new Map(antes.map(s => [s.id, s])), ch = []; l.forEach((doc, i) => { const o = a.get(doc.id); if (o !== doc) ch.push({ type: o ? 'modified' : 'added', doc, oldIndex: o ? 0 : -1, newIndex: i }); a.delete(doc.id); }); for (const doc of a.values()) ch.push({ type: 'removed', doc, oldIndex: 0, newIndex: -1 }); return { docs: l, size: l.length, empty: !l.length, docChanges: () => ch, metadata: meta }; };
  const avisar = () => { for (const s of [...oyen]) { if (s.uno) { const v = docs.get(s.uno)?.v || 0; if (v !== s.v) { s.v = v; s.f(foto(s.uno)); } continue; } const n = lista(s.q, s.a); if (n.docChanges().length) { s.a = n.docs; s.f(n); } } };
  let vuelta = 1; const pon = async (p, d) => { d ? docs.set(p, { d: copia(d), v: ++vuelta }) : docs.delete(p); await null; avisar(); }, oye = (s, parte) => { setTimeout(() => { if (s.fuera) return; oyen.add(s); parte(); }); return () => { s.fuera = true; oyen.delete(s); }; };
  const doc = p => ({ id: ultimo(p), path: p, get: async () => foto(p), set: d => pon(p, d), update: async d => { if (!docs.has(p)) throw { code: 'invalid_argument', message: 'no existe' }; return pon(p, juntar(docs.get(p).d, d)); }, delete: () => pon(p), onSnapshot: f => { const s = { uno: p, f }; return oye(s, () => { s.v = docs.get(p)?.v || 0; f(foto(p)); }); } });
  const consulta = q => ({ where: (...w) => consulta({ ...q, w: [...q.w, w] }), orderBy: (...o) => consulta({ ...q, o }), limit: n => consulta({ ...q, n }), get: async () => lista(q), onSnapshot: f => { const s = { q, f }; return oye(s, () => { const n = lista(q); s.a = n.docs; f(n); }); } });
  return { doc, collection: p => ({ path: p, doc: id => doc(p + '/' + (id || Math.random().toString(36).slice(2))), ...consulta({ path: p, w: [] }) }) };
};
}
