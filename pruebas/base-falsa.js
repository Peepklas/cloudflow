// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// Imita lo que Claude le da a la app: una base privada, archivos, y Claude para preguntar. Solo para las pruebas.
//   window.__SEMILLA  los documentos con que parte        window.__sin = ['db']  lo que no está disponible
//   window.__manda    si quien mira es el dueño           window.__falla         el error que dan todas las escrituras
//   __doc(ruta), __docs(prefijo)  leer                    __escribe(ruta, datos) escribir como si fuera Claude
//   __volcar(colección)           lo que entrega db_query: [{id, data, version}]
//   __lleva(escrituras)           lo que hace db_write_files: todas o ninguna, y cada una con la versión que conocía
(() => {
  const docs = new Map(Object.entries(window.__SEMILLA || {}).map(([p, d]) => [p, { d, v: 1 }])), oyen = new Set(), log = window.__log = [], meta = { fromCache: false, hasPendingWrites: false };
  const de = p => p.slice(0, p.lastIndexOf('/')), ultimo = p => p.split('/').at(-1), copia = x => JSON.parse(JSON.stringify(x)), espera = () => new Promise(r => setTimeout(r, window.__demora ?? 5));
  const quieto = x => { if (x && typeof x === 'object') { Object.values(x).forEach(quieto); Object.freeze(x); } return x; }, juntar = (a, b) => { const o = { ...a }; for (const k in b) o[k] = b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) ? juntar(o[k] || {}, b[k]) : b[k]; return o; };
  const hechas = new Map(), foto = p => { const e = docs.get(p), h = hechas.get(p); if (!e) return { id: ultimo(p), exists: false, data: () => undefined, metadata: meta }; if (h?.v === e.v) return h.s; const d = quieto(copia(e.d)), s = { id: ultimo(p), exists: true, data: () => d, metadata: meta }; hechas.set(p, { v: e.v, s }); return s; };
  const buscar = q => { let l = [...docs.keys()].filter(p => de(p) === q.path).sort().map(foto); for (const [c, , v] of q.w) l = l.filter(s => s.data()[c] === v); if (q.o) l.sort((a, b) => (a.data()[q.o[0]] < b.data()[q.o[0]] ? -1 : 1) * (q.o[1] === 'desc' ? -1 : 1)); return q.n ? l.slice(0, q.n) : l; };
  const lista = (q, antes = []) => { const l = buscar(q), a = new Map(antes.map(s => [s.id, s])), ch = []; l.forEach((doc, i) => { const o = a.get(doc.id); if (o !== doc) ch.push({ type: o ? 'modified' : 'added', doc, oldIndex: o ? 0 : -1, newIndex: i }); a.delete(doc.id); }); for (const doc of a.values()) ch.push({ type: 'removed', doc, oldIndex: 0, newIndex: -1 }); return { docs: l, size: l.length, empty: !l.length, docChanges: () => ch, metadata: meta }; };
  const avisar = () => { for (const s of [...oyen]) { if (s.uno) { const v = docs.get(s.uno)?.v || 0; if (v !== s.v) { s.v = v; s.f(foto(s.uno)); } continue; } const n = lista(s.q, s.a); if (n.docChanges().length) { s.a = n.docs; s.f(n); } } };
  const poner = (p, d) => { docs.set(p, { d: copia(d), v: (docs.get(p)?.v || 0) + 1 }); avisar(); }, oye = (s, parte) => { setTimeout(() => { if (s.fuera) return; oyen.add(s); parte(); }, window.__demora ?? 5); return () => { s.fuera = true; oyen.delete(s); }; };
  const puede = (p, d) => { if (window.__falla) throw { code: window.__falla, message: 'prueba' }; if (d && new Blob([JSON.stringify(d)]).size > 256e3) throw { code: 'invalid_argument', message: 'muy grande' }; };
  const doc = p => {
    if (p.split('/').length % 2) throw new TypeError('un documento va en un número par de partes: ' + p); if (!/^[\w\-.~:@+/]+$/.test(p)) throw new TypeError('ruta con caracteres raros: ' + p);
    return { id: ultimo(p), path: p, get: async () => { await espera(); return foto(p); }, set: async d => { puede(p, d); log.push(['set', p]); poner(p, d); await espera(); },
      update: async d => { puede(p, d); if (!docs.has(p)) throw { code: 'invalid_argument', message: 'no existe' }; log.push(['update', p]); poner(p, juntar(docs.get(p).d, d)); await espera(); },
      delete: async () => { puede(p); log.push(['delete', p]); docs.delete(p); avisar(); await espera(); }, onSnapshot: f => { const s = { uno: p, f }; return oye(s, () => { s.v = docs.get(p)?.v || 0; f(foto(p)); }); } };
  };
  const consulta = q => ({ where: (...w) => consulta({ ...q, w: [...q.w, w] }), orderBy: (...o) => consulta({ ...q, o }), limit: n => consulta({ ...q, n }), get: async () => { await espera(); return lista(q); }, onSnapshot: f => { const s = { q, f }; return oye(s, () => { const n = lista(q); s.a = n.docs; f(n); }); } });
  const db = { doc, collection: p => { if (!(p.split('/').length % 2)) throw new TypeError('una colección va en un número impar de partes: ' + p); return { path: p, doc: id => doc(p + '/' + (id || Math.random().toString(36).slice(2))), ...consulta({ path: p, w: [] }) }; } };
  const sample = async (mensajes, op) => { window.__pedido = { mensajes, op }; let t = ''; for (const x of window.__respuesta || ['Listo.']) { if (op.signal?.aborted) throw { code: 'cancelled', message: '', text: t }; t += x; op.onText?.({ text: t, delta: x }); await espera(); } return { text: t, truncated: false, modelTierApplied: op.modelTier || 'default' }; };
  sample.json = async (pide, op) => { window.__pesado = { pide, op }; await espera(); if (window.__peso === undefined) throw { code: 'not_granted', message: '' }; return { peso: window.__peso }; };
  sample.limits = async () => ({ maxPromptBytes: 262144, tools: { maxCount: 8 } });
  const caps = { user: { canEdit: async () => window.__manda ?? true, isOwner: async () => window.__manda ?? true }, db, sample, desktop: { install: { state: async () => window.__instala ?? 'available', request: async () => (window.__instala = 'installed') }, ...(window.__programa && { app: { dock: { setIcon: async u => { window.__icono = u; return { written: true }; } } } }) },
    downloads: { save: async r => { window.__archivo = { nombre: r.filename, bytes: Array.from(new Uint8Array(await r.data.arrayBuffer())) }; return { status: 'saved' }; } }, assets: { upload: async b => ({ id: 'imagen1', url: '/_blob/imagen1', sizeBytes: b.size, contentType: b.type }) } };
  if (!window.__sinClaude) window.claude = { use: async n => window.__sin?.includes(n) ? null : caps[n] ?? null };
  window.__volcar = col => [...docs].filter(([p]) => de(p) === col).map(([p, e]) => ({ id: ultimo(p), data: copia(e.d), version: e.v }));
  window.__lleva = ops => { const mal = ops.find(o => (docs.get(o.path)?.v ?? null) !== (o.ifVersion ?? null)); if (mal) return { cambio: mal.path }; for (const o of ops) docs.set(o.path, { d: copia(o.data), v: (docs.get(o.path)?.v || 0) + 1 }); avisar(); return { listo: ops.length }; };
  window.__escribe = poner; window.__doc = p => docs.has(p) ? copia(docs.get(p).d) : null; window.__docs = pre => [...docs.keys()].filter(k => k.startsWith(pre)).sort(); window.__todo = () => Object.fromEntries([...docs].map(([p, e]) => [p, copia(e.d)]));
})();
