// Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
// El mapa: dibuja las notas en la forma elegida, con sus líneas, los pulsos de lo que cambió hace poco y los nombres.
{
const { FORMAS, M, acomodar, trazar, empuje, zonas } = Formas;
const { quieto } = Gusto;
const { min, max, abs, sqrt, hypot, cos, sin, PI } = Math, TAU = PI * 2, entre = (v, a, b) => min(b, max(a, v)), suave = t => t < .5 ? 4 * t * t * t : 1 - (2 - 2 * t) ** 3 / 2;
const corta = (s, k) => s.length > k ? s.slice(0, k - 1).trimEnd() + '…' : s;
// óvalos que tapan lo que queda detrás: dos por hemisferio y el cerebelo
const TAPAN = [[-33, -18, 23, 27, 74, 42, 0], [-46, -15, -18, 15, 36, 15, 0], [33, -18, 23, 27, 74, 42, 1], [46, -15, -18, 15, 36, 15, 1], [0, -60, -34, 42, 23, 17, 2]];
const CY = -18, CZ = 5;                          // centro del giro

class Mapa {
  /** op: {tema(), abrir(nodo), elegir(nodo|null), mirar(nodo|null), forma, lineas, mueve, nombre, grande, tope, abajo, arriba, junto, mini, alZoom(s, mas, menos), corrida()}   arriba y abajo: lo que tapan los botones que van encima del dibujo. junto: al abrir, todo tiene que caber; se puede acercar, pero no alejar más que eso. alZoom: cuánto está acercado, y si se puede más o menos. corrida: si la página que lo lleva se está moviendo */
  constructor(lienzo, op) {
    this.c = lienzo; this.g = lienzo.getContext('2d'); this.op = op; this.forma = op.forma in FORMAS ? op.forma : 'red'; this.lineas = op.lineas in Formas.LINEAS ? op.lineas : FORMAS[this.forma].lineas; this.mueve = op.mueve ?? !quieto.matches;
    Object.assign(this, { nodos: [], lazos: [], pulsos: [], k: 1, dx: 0, dy: 0, k0: 1, dx0: 0, dy0: 0, az: 1.06, el: .2, vg: 0, al: 0, visible: true, dedos: new Map() });
    if (op.mini) return;
    this.ro = new ResizeObserver(() => this.medir()); this.ro.observe(lienzo);
    this.io = new IntersectionObserver(e => { this.visible = e[e.length - 1].isIntersecting; if (this.visible) this.pedir(); }); this.io.observe(lienzo);
    document.addEventListener('visibilitychange', this.alVer = () => this.pedir());
    // se mueve mientras alguien mira; después de un rato sin tocar nada descansa, para no gastar batería
    this.alTocar = () => { const dormia = performance.now() > this.hasta; this.hasta = performance.now() + 60000; if (dormia) this.pedir(); }; this.hasta = performance.now() + 60000; for (const e of ['pointerdown', 'pointermove', 'scroll', 'keydown']) document.addEventListener(e, this.alTocar, { capture: true, passive: true });
    if (op.carta) return;
    lienzo.style.touchAction = op.grande ? 'none' : 'pan-y';
    for (const [e, f] of [['pointerdown', 'baja'], ['pointermove', 'mover'], ['pointerup', 'sube'], ['pointercancel', 'cancela'], ['pointerleave', 'sale']]) lienzo.addEventListener(e, ev => this[f](ev));
    if (op.grande || op.junto) lienzo.addEventListener('wheel', ev => this.rueda(ev), { passive: false });
    if (op.junto) lienzo.addEventListener('touchstart', ev => { if (ev.touches.length > 1) ev.preventDefault(); }, { passive: false });       // con dos dedos se acerca; con uno, la página sigue bajando
  }
  destruir() { this.muerto = true; this.ro?.disconnect(); this.io?.disconnect(); cancelAnimationFrame(this.raf); clearTimeout(this.seguro); if (this.alVer) { document.removeEventListener('visibilitychange', this.alVer); for (const e of ['pointerdown', 'pointermove', 'scroll', 'keydown']) document.removeEventListener(e, this.alTocar, { capture: true }); } }
  static mini(lienzo, w, h, op, datos) { const m = new Mapa(lienzo, { ...op, mini: true, mueve: false }); Object.assign(m, { w, h, d: min(devicePixelRatio || 1, 2) }); lienzo.width = w * m.d; lienzo.height = h * m.d; m.datos(...datos); return m; }

  get cuerpo() { return !!FORMAS[this.forma].cuerpo; }
  /** Lo que hay que dejar libre arriba, donde van los botones. */
  get arriba() { return this.op.grande ? 56 : this.op.arriba || 0; }
  get lado() { return this.w / max(1, this.h - (this.op.abajo || 0) - this.arriba); }
  /** Cuánto está acercado: 1 es el dibujo entero. */
  get s() { return this.k / this.k0; }
  get cerca() { return !this.op.mini && this.s > 1.02; }
  /** Hasta dónde llegan los botones de arriba: de cerca, ningún nombre se escribe debajo de ellos. */
  get techo() { return this.op.grande ? 54 : this.op.junto ? this.op.arriba : 0; }
  /** Si la red escribe el título de cada carpeta: en el mapa entero y en el cerebro grande. */
  get titulos() { return !!(this.op.grande || this.op.junto); }

  // ---- datos y forma
  datos(nodos, lazos) {
    const antes = new Map(this.nodos.map(n => [n.id, n])), habia = this.listo;
    if (habia) this.recordar();
    this.nodos = nodos.map(n => { const v = antes.get(n.id) || n; return { ...n, vecinos: new Set(), redx: v.redx, redy: v.redy, redg: v.redg, redt: v.redt, ox: v.px, oy: v.py }; });
    const por = new Map(this.nodos.map(n => [n.id, n]));
    this.lazos = lazos.map(([a, b]) => ({ a: por.get(a), b: por.get(b) })).filter(({ a, b }) => a && b && a !== b);
    for (const { a, b } of this.lazos) { a.vecinos.add(b); b.vecinos.add(a); }
    for (const n of this.nodos) n.r = n.porte || 3.2 + sqrt(n.vecinos.size) * 1.75;      // porte: el tamaño, cuando no depende de los enlaces
    this.sel = this.sel && por.get(this.sel.id) || null; this.sobre = null; this.pulsos = [];
    if (this.op.mini) { this.arreglar(); this.encuadrar(); return this.pintar(); }
    if (habia) { this.arreglar(); this.pasar(600); } else { this.listo = false; this.medir(); }
  }
  medir() {
    const r = this.c.getBoundingClientRect(), z = Gusto.escala(), w = r.width / z, h = r.height / z, d = (this.ligero ? 1 : min(devicePixelRatio || 1, 2)) * z; if (!w || !h) return;       // z: el zoom de la app entera. El mapa mide en las unidades de la página, y pinta con más o menos detalle
    const cambio = abs(w - (this.w || 0)) > .01 || abs(h - (this.h || 0)) > .01; if (cambio) { this.w = w; this.h = h; } this.d = d;
    this.c.width = Math.round(w * d); this.c.height = Math.round(h * d);
    if (this.cuerpo && !window.Cerebros) { if (!this.espera) { this.espera = true; addEventListener('cerebros', () => { this.espera = false; if (!this.muerto) this.medir(); }, { once: true }); } return; }
    if (!this.listo && this.nodos.length) { this.arreglar(); this.encuadrar(); this.listo = true; for (const n of this.nodos) n.ox = undefined; this.viejo = null; if (this.irA) { this.centrar(this.irA); this.irA = null; } if (this.op.carta) this.asomar(); else this.pasar(800); }
    else if (cambio && this.listo) { if (this.otroLado()) this.arreglar(); this.encuadrar(); this.pintar(); }
    else this.pintar();
  }
  /** Una carta no arma su dibujo desde cero: termina de girar hacia quien mira. */
  asomar() { if (this.cuerpo && !quieto.matches && !document.hidden) { this.az -= .7; this.meta = { az: .7, el: 0 }; this.pedir(); } this.pintar(); }
  /** Prende o apaga el giro, para cuando se pasa el cursor por encima. */
  girar(si) { this.mueve = si; if (si) { this.hasta = performance.now() + 60000; this.pedir(); } }
  arreglar() {
    const alto = this.h - this.arriba - (this.op.abajo || 0), como = { lado: this.lado, nombre: this.op.nombre || '', amplio: this.op.grande, junto: this.op.junto && this.h ? max(120, alto) / .62 : 0, sitio: this.titulos && this.w ? [max(80, this.w - 100), max(80, alto - 60), this.op.tema().z || 1] : null };
    this.plan = acomodar(this.forma, this.lineas, this.nodos, this.lazos, como);
    if (!this.plan) { this.forma = 'red'; this.plan = acomodar('red', this.lineas, this.nodos, this.lazos, como); }
    this.plan.lado = this.lado; this.al = 0; this.movida = null;
  }
  /** Cambia la forma, las líneas o el movimiento. Las notas viajan de un dibujo al otro. */
  poner({ forma, lineas, mueve }) {
    if (mueve !== undefined) { this.mueve = mueve; this.pulsos = []; }
    const cf = forma in FORMAS && forma !== this.forma, cl = lineas in Formas.LINEAS && lineas !== this.lineas;
    if (cf || cl) {
      if (this.listo) this.recordar();
      if (cl) this.lineas = lineas;
      if (cf) { this.forma = forma; this.sobre = null; if (this.sel) { this.sel = null; this.op.elegir?.(null); } this.az = 1.06; this.el = .2; }
      if (this.listo) { this.arreglar(); if (cf) this.encuadrar(); this.pulsos = []; this.pasar(cf ? 950 : 500); }
    }
    this.pedir();
  }
  espacio(abajo) { if (abajo === this.op.abajo) return; this.op.abajo = abajo; if (!this.listo) return; this.recordar(); if (this.otroLado()) this.arreglar(); this.encuadrar(); this.pasar(420); }
  /** Si el lienzo cambió tanto de proporción que conviene acomodar de nuevo. La red olvida dónde estaba cada nota y reparte otra vez sus islas. */
  otroLado() { if (this.cuerpo || !this.plan?.lado || abs(Math.log(this.plan.lado / this.lado)) <= .12) return false; if (this.forma === 'red') for (const n of this.nodos) n.redx = undefined; return true; }
  recordar() {                 // cómo se ve ahora, para partir desde ahí
    this.viejo = { plan: this.plan, forma: this.forma, lineas: this.lineas, k: this.k, dx: this.dx, dy: this.dy, az: this.az, el: this.el };
    for (const n of this.nodos) { n.ox = n.px; n.oy = n.py; } for (const l of this.lazos) l.o = l.s?.slice();
  }
  pasar(ms) {
    if (quieto.matches || document.hidden) { this.va = this.viejo = null; return this.pintar(); }
    this.va = { t0: performance.now(), ms, p: 0 }; clearTimeout(this.seguro); this.seguro = setTimeout(() => { if (this.va && !this.muerto) { this.va = this.viejo = null; this.pintar(); } }, ms + 700); this.pedir();
  }
  /** Pone el dibujo entero en el lienzo. Desde ahí se cuenta el zoom. */
  encuadrar() { this.encajar(); this.k0 = this.k; this.dx0 = this.dx; this.dy0 = this.dy; this.zm = null; this.alAcercar(); }
  encajar() {
    if (!this.nodos.length || !this.plan) return;
    const { w, plan } = this, { grande, mini } = this.op, arriba = this.arriba, H = this.h - arriba - (this.op.abajo || 0), my = mini ? 4 : this.op.carta ? 10 : 18;
    if (this.cuerpo) {
      this.aire = !mini && !this.op.carta && w > (grande ? 620 : 440); const mx = mini ? 4 : this.op.carta ? 12 : this.aire ? (grande ? 128 : 96) : 14;
      this.k = min((w - 2 * mx) / 176, (H - 2 * my) / 150); this.dx = w / 2; this.dy = arriba + H / 2 + this.k * 1; return;
    }
    let [x0, y0, x1, y1] = [1e9, 1e9, -1e9, -1e9];
    if (plan.caja) [x0, y0, x1, y1] = plan.caja;
    else for (const n of this.nodos) { x0 = min(x0, n.x - n.r); y0 = min(y0, n.y - n.r); x1 = max(x1, n.x + n.r); y1 = max(y1, n.y + n.r); }
    for (const [x, y] of plan.mas || []) { x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y); }
    if (plan.largo && grande) { this.k = entre((w - 20) / (x1 - x0), .5, 1.05); this.dx = (w - (x1 - x0) * this.k) / 2 - x0 * this.k; this.dy = arriba + 14 - y0 * this.k; if ((y1 - y0) * this.k < H - 20) this.dy = arriba + (H - (y1 - y0) * this.k) / 2 - y0 * this.k; return; }
    if (plan.margen && grande && w > 420) { x0 -= plan.margen; x1 += plan.margen; if (plan.rotulo === 'radial') { y0 -= plan.margen; y1 += plan.margen; } }
    if (plan.rotulo === 'radial') { this.sinNombres = !grande || w <= 420 || 12 * min((w - 64) / (2 * (plan.R + plan.margen)), (H - 24) / (2 * (plan.R + plan.margen))) < 9.4; if (this.sinNombres && w > 420 && grande) { x0 += plan.margen; x1 -= plan.margen; y0 += plan.margen; y1 -= plan.margen; } }
    const red = plan.rotulo === 'libre', aro = plan.rotulo === 'radial', mx = mini ? 5 : red ? (grande ? 56 : 44) : aro ? 32 : 14, m2 = mini ? 5 : red ? (grande ? 34 : 24) : aro ? 28 : 12;
    this.k = min(mini ? 9 : red ? 3.2 : 2.2, max(.03, min((w - 2 * mx) / (x1 - x0 || 1), (H - 2 * m2) / (y1 - y0 || 1))));          // la red de un cerebro chico se acerca más, para no quedar perdida en el lienzo
    this.dx = w / 2 - (x0 + x1) / 2 * this.k; this.dy = arriba + H / 2 - (y0 + y1) / 2 * this.k; this.kf = this.k;
  }
  centrar(id) {
    const n = this.nodos.find(x => x.id === id); if (!n) return; if (!this.plan) { this.irA = id; return; }
    this.sel = n; this.op.elegir?.(n);
    if (this.cuerpo) { this.az = Math.atan2(-n.nx, n.ny); this.el = entre(Math.asin(entre(n.nz, -1, 1)) * .7, -.3, 1.3); }
    else { this.k = max(this.k, 1.1); this.dx = this.w / 2 - n.x * this.k; this.dy = this.h / 2 - n.y * this.k; }
    this.alAcercar(); this.pedir();
  }

  // ---- el tiempo
  pedir() { if (!this.raf && !this.muerto && !this.op.mini) this.raf = requestAnimationFrame(t => this.cuadro(t)); }
  cuadro(t) {
    this.raf = 0; if (this.muerto || !this.listo) return;
    const ambiente = this.mueve && this.visible && !document.hidden && t < this.hasta, activo = this.va || this.al > .01 || this.cogido || this.arrastra || this.zm;
    if (ambiente && !activo && t - (this.ta || 0) < 26) return this.pedir();
    const real = this.ta ? (t - this.ta) / 1000 : .016, dt = min(.06, real); this.ta = t;
    if (real < .4) { this.ritmo = (this.ritmo || .03) * .94 + real * .06; if (this.ritmo > .055 && this.d > 1 && !this.va) { this.ligero = true; this.ritmo = .03; this.medir(); } }      // equipo lento: menos detalle
    if (this.va) { this.va.p = min(1, max(0, (performance.now() - this.va.t0) / this.va.ms)); if (this.va.p >= 1) { this.va = this.viejo = null; } }
    if (this.forma === 'red' && (this.al > .01 || this.cogido)) { const m = this.movida || { N: this.nodos, L: this.lazos }; if (!this.cogido) this.al *= .95; empuje(m.N, m.L, this.lado, this.al, this.cogido); for (const n of m.N) { n.redx = n.x; n.redy = n.y; } for (const l of this.lazos) trazar(l, this.lineas, 'red', this.plan); }
    if (this.zm) this.pasoZoom(min(1, dt * 11));
    if (this.cuerpo) {
      const libre = ambiente && !this.cerca && !this.sobre && !this.sel && !this.dentro && !this.destacando && !this.dedos.size && t > (this.pausa || 0); this.vg += ((libre ? 1 : 0) - this.vg) * min(1, dt * 2.4); this.az += this.vg * .15 * dt;
      if (this.meta) { const m = this.meta, q = min(1, dt * 7); this.az += m.az * q; this.el += m.el * q; m.az *= 1 - q; m.el *= 1 - q; if (abs(m.az) + abs(m.el) < .004) this.meta = null; }
    }
    if (ambiente) this.latir(dt);
    this.reloj = (this.reloj || 0) + dt; this.pintar();
    if (activo || this.va || ambiente || this.meta || this.quedan) this.pedir(); else this.ta = 0;
  }
  latir(dt) {                  // lo que cambió hace poco manda pulsos por sus líneas
    const R = this.plan.rutas || this.lazos; if (!R.length || this.va) return;
    const quiero = min(this.op.grande ? 24 : 13, Math.ceil(R.length * .4)), nuevas = this.nuevas?.de === R ? this.nuevas.l : (this.nuevas = { de: R, l: R.filter(x => x.n ? x.n.luz : x.a.luz || x.b.luz) }).l;
    while (this.pulsos.length < quiero) this.pulsos.push({ t: 1, espera: Math.random() * 2.6 });
    for (const q of this.pulsos) {
      if (q.t >= 1) { q.espera -= dt; if (q.espera > 0) continue; const L = nuevas.length && Math.random() < .88 ? nuevas : R; q.x = L[Math.random() * L.length | 0]; q.t = 0; q.ida = q.x.n ? true : q.x.a.luz === q.x.b.luz ? Math.random() < .5 : !!q.x.a.luz; q.v = q.x.r ? 13 / (q.x.r.length + 8) * (.8 + Math.random() * .5) : .42 + Math.random() * .4; }
      q.t += q.v * dt; if (q.t >= 1) { const n = q.x.r ? null : q.ida ? q.x.b : q.x.a; if (n) n.brillo = 1; q.espera = .2 + Math.random() * 1.6; }
    }
    for (const n of this.nodos) if (n.brillo) n.brillo = max(0, n.brillo - dt * 1.5);
  }

  // ---- de las unidades de cada forma a la pantalla
  camara(v = this) { const a = v.az, e = v.el, ca = cos(a), sa = sin(a), ce = cos(e), se = sin(e); return [-ca, -sa, 0, sa * se, -ca * se, ce, -sa * ce, ca * ce, se]; }
  tapas(R) { return TAPAN.map(([x, y, z, a, b, c, p]) => { const vx = R[6] / a, vy = R[7] / b, vz = R[8] / c; return { x, y, z, a, b, c, p, vx, vy, vz, vv: vx * vx + vy * vy + vz * vz }; }); }
  proyectar() {
    const { k, dx, dy } = this, p = this.va ? suave(this.va.p) : 1, nace = this.va && !this.viejo;
    if (this.cuerpo) {
      const R = this.R = this.camara(), Ta = this.Ta = this.tapas(R);
      for (const n of this.nodos) { const x = n.x, y = n.y - CY, z = n.z - CZ; n.px = dx + k * (x * R[0] + y * R[1]); n.py = dy - k * (x * R[3] + y * R[4] + z * R[5]); n.frente = n.nx * R[6] + n.ny * R[7] + n.nz * R[8]; n.atras = n.frente < -.06 || tapado(Ta, n.x, n.y, n.z, n.x < 0 ? 0 : 1); }
      for (const l of this.lazos) { const s = l.s ||= new Float32Array(M * 2), q = l.p; for (let i = 0; i < M; i++) { const x = q[i * 3], y = q[i * 3 + 1] - CY, z = q[i * 3 + 2] - CZ; s[i * 2] = dx + k * (x * R[0] + y * R[1]); s[i * 2 + 1] = dy - k * (x * R[3] + y * R[4] + z * R[5]); } }
    } else {
      for (const n of this.nodos) { n.px = n.x * k + dx; n.py = n.y * k + dy; n.frente = 1; n.atras = false; }
      for (const l of this.lazos) { const s = l.s ||= new Float32Array(M * 2), q = l.p; for (let i = 0; i < M; i++) { s[i * 2] = q[i * 3] * k + dx; s[i * 2 + 1] = q[i * 3 + 1] * k + dy; } }
    }
    if (p >= 1) return;
    const cx = this.w / 2, cy = this.h / 2;
    for (const n of this.nodos) { const x = n.ox ?? (nace ? cx + (n.px - cx) * .25 : n.px), y = n.oy ?? (nace ? cy + (n.py - cy) * .25 : n.py); n.px = x + (n.px - x) * p; n.py = y + (n.py - y) * p; }
    for (const l of this.lazos) { const s = l.s, o = l.o; for (let i = 0; i < M * 2; i++) { const c = i & 1 ? cy : cx, v = o ? o[i] : nace ? c + (s[i] - c) * .25 : s[i]; s[i] = v + (s[i] - v) * p; } }
  }

  // ---- dibujar
  pintar() {
    if (!this.w || this.muerto || !this.plan) return;
    const { g, d, w, h, plan, k } = this, T = this.op.tema(), foco = this.sobre || this.sel, mini = this.op.mini, p = this.va ? this.va.p : 1, F = FORMAS[this.forma];
    g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h); g.lineCap = g.lineJoin = 'round'; g.globalAlpha = 1; this.quedan = false;
    this.proyectar();
    const entra = p >= 1 ? 1 : this.viejo ? entre((p - .35) / .65, 0, 1) : p, sale = p < .5 && this.viejo ? 1 - p / .5 : 0, cerca = n => !foco || n === foco || foco.vecinos.has(n);
    const esc = mini ? this.cuerpo ? .17 : entre(k * 1.25, .16, .42) : this.cuerpo ? entre(sqrt(k / 3.6), this.op.carta ? .4 : .62, 1.5) : entre(sqrt(k), .75, 1.5); this.esc = esc;
    if (sale > 0 && this.viejo.plan) this.detras(this.viejo, sale, T, false);
    let C = null;
    if (this.cuerpo) { C = this.carne(plan, this, T); this.capaCarne(C, 0, entra * (foco ? .8 : 1), T); this.puntos(T, foco, cerca, esc, true); }
    if (!mini || !C) this.hilos(T, foco, F);
    if (C) this.capaCarne(C, 1, entra * (foco ? .55 : 1), T); else this.detras(this, entra * (foco ? .45 : 1), T, true);
    if (this.mueve && !mini) this.luces(T, foco);
    this.puntos(T, foco, cerca, esc, false);
    if (!mini && !this.op.carta && p > .75) { g.globalAlpha = 1; this.nombres(T, foco, cerca, esc, entre((p - .75) * 4, 0, 1)); }
    g.globalAlpha = 1;
  }
  radio(n) { const r = (this.cuerpo && !this.op.mini ? max(this.op.carta ? 1.9 : 3.2, n.r * this.esc) : n.r * this.esc) * (n.destaca ? 1.7 : 1); return this.plan.paso ? min(r, this.plan.paso * this.k * .46) : r; }
  /** Destaca los puntos que diga fn y apaga los demás. El cerebro deja de girar y se vuelve hacia el primero que diga «hacia». Sin fn, todo vuelve a lo normal. */
  destacar(fn, hacia) {
    for (const n of this.nodos) n.destaca = fn ? !!fn(n) : undefined; this.destacando = !!fn;
    const n = fn && this.cuerpo && this.listo && (hacia && this.nodos.find(hacia) || this.nodos.find(x => x.destaca));
    if (n) { const g = Math.atan2(-n.nx, n.ny) - this.az; this.meta = { az: Math.atan2(sin(g), cos(g)), el: entre(Math.asin(entre(n.nz, -1, 1)) * .6, -.3, 1.2) - this.el }; }
    this.pedir(); if (!this.mueve || quieto.matches) { if (this.meta) { this.az += this.meta.az; this.el += this.meta.el; this.meta = null; } this.pintar(); }
  }
  hilos(T, foco, F) {
    const { g, op } = this, mini = op.mini, punteada = this.lineas === 'punteadas', porColor = (this.lineas === 'fibras' || F.color) && T.modo !== 'luz', cubos = new Map(), fuerte = new Path2D;
    const angulos = this.lineas === 'circuito' || this.lineas === 'rectas', U = M * 2 - 2;
    const traza = (q, s) => {
      q.moveTo(s[0], s[1]); if (this.lineas === 'rectas' && !this.va && this.forma !== 'arcos') return q.lineTo(s[U], s[U + 1]);
      if (angulos) { for (let i = 2; i <= U; i += 2) q.lineTo(s[i], s[i + 1]); return; }
      for (let i = 2; i < U; i += 2) q.quadraticCurveTo(s[i], s[i + 1], i + 2 === U ? s[U] : (s[i] + s[i + 2]) / 2, i + 2 === U ? s[U + 1] : (s[i + 1] + s[i + 3]) / 2);
    };
    const red = this.forma === 'red', lejos = new Map();          // en la red, las líneas que cruzan de una carpeta a otra van más suaves
    for (const l of this.lazos) { if (foco && (l.a === foco || l.b === foco)) { traza(fuerte, l.s); continue; } const c = porColor ? T.grupo(l.a) : T.hilo, donde = red && l.a.g !== l.b.g ? lejos : cubos; let q = donde.get(c); if (!q) donde.set(c, q = new Path2D); traza(q, l.s); }
    const base = (F.rama || 1) * (this.cuerpo ? T.dentro : 1) * (mini ? .8 : 1);
    g.lineWidth = punteada ? (mini ? .9 : 2.1) : mini ? .5 : this.cuerpo ? .9 : 1; if (punteada) g.setLineDash(mini ? [.1, 2] : [.1, 5.5]);
    for (const [c, q] of cubos) { g.globalAlpha = entre((porColor ? .5 : T.hiloA) * base * (foco ? .3 : 1) * (red && lejos.size ? 1.25 : 1), 0, 1); g.strokeStyle = c; g.stroke(q); }
    for (const [c, q] of lejos) { g.globalAlpha = entre((porColor ? .5 : T.hiloA) * base * (foco ? .3 : 1) * .6, 0, 1); g.strokeStyle = c; g.stroke(q); }
    if (foco) { g.globalAlpha = 1; g.lineWidth = punteada ? 2.6 : 1.9; g.strokeStyle = T.lazoFuerte; g.stroke(fuerte); }
    g.setLineDash([]);
  }
  puntos(T, foco, cerca, esc, atras) {
    const { g } = this, mini = this.op.mini;
    for (const n of this.nodos) {
      if (n.atras !== atras) continue; const r = this.radio(n) * (atras ? .8 : 1);
      if (n.brillo > 0 && !atras) { g.globalAlpha = n.brillo * .55; g.strokeStyle = T.acento; g.lineWidth = 1.6; g.beginPath(); g.arc(n.px, n.py, r + 2 + (1 - n.brillo) * 10, 0, TAU); g.stroke(); }
      if (this.cuerpo && !atras && !mini) { g.globalAlpha = 1; g.fillStyle = T.fondo; g.beginPath(); g.arc(n.px, n.py, r + 1.8, 0, TAU); g.fill(); }
      g.globalAlpha = (cerca(n) && n.destaca !== false ? 1 : .22) * (atras ? .34 : 1); g.fillStyle = T.nodo(n); g.beginPath(); g.arc(n.px, n.py, r, 0, TAU); g.fill();
      if (n.destaca && !atras) { g.globalAlpha = .9; g.lineWidth = 1.6; g.strokeStyle = T.texto; g.beginPath(); g.arc(n.px, n.py, r + 3, 0, TAU); g.stroke(); }
      if (n === foco) { g.globalAlpha = 1; g.lineWidth = 2; g.strokeStyle = T.texto; g.beginPath(); g.arc(n.px, n.py, r + 3.5, 0, TAU); g.stroke(); }
    }
  }
  luces(T, foco) {
    const { g, k, dx, dy } = this; g.fillStyle = T.acento;
    for (const q of this.pulsos) {
      if (!q.x || q.t >= 1 || q.t <= 0) continue; if (foco && q.x.a && q.x.a !== foco && q.x.b !== foco) continue;
      const s = q.x.s, r = q.x.r, n = (r ? r.length : M) - 1;
      for (let c = 0; c < 6; c++) {
        const t = q.t - c * (r ? .45 / n : .018); if (t < 0) break; const u = (q.ida ? t : 1 - t) * n, i = min(n - 1, u | 0), e = u - i;
        const x = r ? (r[i][0] + (r[i + 1][0] - r[i][0]) * e) * k + dx : s[i * 2] + (s[i * 2 + 2] - s[i * 2]) * e, y = r ? (r[i][1] + (r[i + 1][1] - r[i][1]) * e) * k + dy : s[i * 2 + 1] + (s[i * 2 + 3] - s[i * 2 + 1]) * e;
        g.globalAlpha = (1 - c / 6) * entre(q.t * 8, 0, 1) * entre((1 - q.t) * 8, 0, 1); g.beginPath(); g.arc(x, y, 2.5 - c * .28, 0, TAU); g.fill();
      }
    }
  }
  /** Lo que va detrás de las notas en las formas planas. */
  detras(v, alfa, T, ahora) {
    const { g } = this, { plan } = v;
    if (plan.cuerpo) { const C = this.carne(plan, v, T); this.capaCarne(C, 0, alfa, T); return this.capaCarne(C, 1, alfa, T); }
    if (!plan.capas) return;
    g.save(); g.translate(v.dx, v.dy); g.scale(v.k, v.k);
    for (const c of plan.capas) {
      const color = c.hoyo ? T.fondo : c.base ? T.linea : T.modo === 'luz' ? c.luz ? T.acento : T.linea : T.grupo(c.g.notas[0]);
      g.globalAlpha = alfa * c.alfa * (T.modo === 'luz' && !c.luz && !c.base && !c.hoyo ? .5 : 1); g.lineCap = c.tapa || 'round';
      if (c.lleno) { g.fillStyle = color; g.fill(c.p); continue; }
      g.strokeStyle = color; g.lineWidth = c.fijo ? (this.op.mini ? c.ancho * .45 : c.ancho * entre(v.k, .7, 1.3)) / v.k : c.ancho; if (c.punto) { g.lineWidth *= 1.5; g.setLineDash([.1, (this.op.mini ? 2.2 : 5.5) / v.k]); } g.stroke(c.p); g.setLineDash([]);
    }
    g.restore();
  }

  // ---- el cerebro: cada tramo de línea va a un cubo según si mira de frente, en qué zona está y si está encendido
  carne(plan, v, T) {
    const c = plan.cuerpo, R = this.camara(v), Ta = this.tapas(R), { k, dx, dy } = v, porLuz = T.modo === 'luz', cubos = new Map(), { zona, luz } = plan, barre = this.mueve && !this.op.mini && (v.forma === 'capas' || v.forma === 'cortes');
    const dame = q => { let p = cubos.get(q); if (!p) cubos.set(q, p = new Path2D); return p; };
    const nivel = (x, y, z, f, parte) => { if (f < -.03 || tapado(Ta, x, y, z, parte)) return 0; if (parte === 3) return z < -74 ? 0 : z < -58 ? 1 : f < .3 ? 1 : 2; return f < .16 ? 1 : f < .42 ? 2 : 3; };
    const tinta = (i, parte) => porLuz ? luz[i] : parte > 1 ? 63 : zona[i] + 3;
    if (c.tipo === 'lineas') {
      const { n, P, N, ini, parte, tag } = c, pos = barre ? (this.reloj || 0) * 7.5 % 52 - 14 : 0; let px = 0, py = 0, pn = 0, ult = -1, q = null, ub = -1, b = null;
      for (let i = 0, j = 0; i < n; i++, j += 3) {
        const x = P[j], y = P[j + 1], z = P[j + 2], y2 = y - CY, z2 = z - CZ, sx = dx + k * (x * R[0] + y2 * R[1]), sy = dy - k * (x * R[3] + y2 * R[4] + z2 * R[5]), nv = nivel(x, y, z, N[j] * R[6] + N[j + 1] * R[7] + N[j + 2] * R[8], parte[i]);
        if (ini[i]) ult = ub = -1;
        else {
          const m = nv < pn ? nv : pn, llave = m * 64 + (m ? tinta(i, parte[i]) : 0); if (llave !== ult) { q = dame(llave); q.moveTo(px, py); ult = llave; } q.lineTo(sx, sy);
          if (barre && m) { const e = pos - (v.forma === 'cortes' ? -tag[i] : tag[i]); if (e >= 0 && e < 4) { const l2 = 1000 + (e | 0); if (l2 !== ub) { b = dame(l2); b.moveTo(px, py); ub = l2; } b.lineTo(sx, sy); } else ub = -1; }
        }
        px = sx; py = sy; pn = nv;
      }
    } else if (c.tipo === 'puntos') {
      const { n, P, N, U, parte } = c, t = entre(k / 2.7, .3, 1.9);
      for (let i = 0, j = 0; i < n; i++, j += 3) { const x = P[j], y = P[j + 1], z = P[j + 2], y2 = y - CY, z2 = z - CZ, nv = nivel(x, y, z, N[j] * R[6] + N[j + 1] * R[7] + N[j + 2] * R[8], parte[i]), r = (nv ? U[i] > 20 ? 1.7 : 1 : .7) * t, sx = dx + k * (x * R[0] + y2 * R[1]), sy = dy - k * (x * R[3] + y2 * R[4] + z2 * R[5]), q = dame(nv * 64 + (nv ? tinta(i, parte[i]) : 0)); q.moveTo(sx + r, sy); q.arc(sx, sy, r, 0, TAU); }
    } else {
      const { n, P, F, nf, C, N, K, lados } = c, X = this.mx?.length === n ? this.mx : this.mx = new Float32Array(n), Y = this.my?.length === n ? this.my : this.my = new Float32Array(n), V = this.mv?.length === nf ? this.mv : this.mv = new Uint8Array(nf);
      for (let i = 0, j = 0; i < n; i++, j += 3) { const y2 = P[j + 1] - CY, z2 = P[j + 2] - CZ; X[i] = dx + k * (P[j] * R[0] + y2 * R[1]); Y[i] = dy - k * (P[j] * R[3] + y2 * R[4] + z2 * R[5]); }
      for (let f = 0, j = 0; f < nf; f++, j += 3) { const e = N[j] * R[6] + N[j + 1] * R[7] + N[j + 2] * R[8]; V[f] = e > 0 && !tapado(Ta, C[j], C[j + 1], C[j + 2], K[f]) ? 1 : 0; if (!V[f]) continue; const s = entre((e * .55 + (N[j + 2] * .5 + .5) * .45) * 5 | 0, 0, 4), q = dame(2000 + s * 64 + tinta(f, K[f])); q.moveTo(X[F[j]], Y[F[j]]); q.lineTo(X[F[j + 1]], Y[F[j + 1]]); q.lineTo(X[F[j + 2]], Y[F[j + 2]]); q.closePath(); }
      for (const [a, b, f, h] of lados) { const e = V[f] || V[h], q = dame(e ? 2 * 64 + tinta(V[f] ? f : h, K[f]) : 0); q.moveTo(X[a], Y[a]); q.lineTo(X[b], Y[b]); }
    }
    return { cubos, tipo: c.tipo, plan, k };
  }
  capaCarne({ cubos, tipo, plan, k }, adelante, alfa, T) {
    const { g } = this, mini = this.op.mini, gordo = mini ? .75 : entre(k / 2.9, .75, 1.7), A = T.fuerza; g.lineCap = 'round';
    const color = c => c === 0 && T.modo === 'luz' ? T.linea : T.modo === 'luz' ? T.acento : c === 63 || !plan.gs[c - 3] ? T.linea : T.grupo(plan.gs[c - 3].notas[0]);
    for (const [q, p] of [...cubos].sort((a, b) => a[0] - b[0])) {
      if ((q > 63) !== !!adelante) continue;
      if (q >= 2000) { const s = (q - 2000) >> 6, c = (q - 2000) & 63; g.globalAlpha = alfa * (T.modo === 'luz' && !c ? .03 + s * .035 : .1 + s * .1); g.fillStyle = color(c); g.fill(p); continue; }
      if (q >= 1000) { g.globalAlpha = alfa * (1 - (q - 1000) / 4) * .95; g.strokeStyle = T.acento; g.lineWidth = gordo * 1.5; g.stroke(p); continue; }
      const nv = q >> 6, c = q & 63, encendida = T.modo === 'luz' && c > 0, a = nv ? (encendida ? min(1, A[nv] * (c === 2 ? 1.5 : 1.15)) : A[nv] * (T.modo === 'luz' ? .8 : 1)) : A[0];
      g.globalAlpha = alfa * (mini ? nv ? min(1, a * 1.15) : 0 : a) * (tipo === 'malla' && nv ? .75 : 1);
      if (tipo === 'puntos') { g.fillStyle = nv ? color(c) : T.linea; g.fill(p); } else { g.strokeStyle = nv ? color(c) : T.linea; g.lineWidth = gordo * (nv ? encendida && c === 2 ? 1.45 : 1 : .8); g.stroke(p); }
    }
  }

  // ---- nombres
  nombres(T, foco, cerca, esc, alfa) {
    const { g, plan } = this; this.cajas = []; g.textBaseline = 'middle';
    if (plan.textos) for (const t of plan.textos) this.texto(t, T, alfa * (foco && !(t.g && foco.g === t.g) ? .35 : 1));
    if (plan.puntos) for (const c of plan.puntos) { g.globalAlpha = alfa * (foco && foco.g !== c ? .3 : 1); g.fillStyle = T.modo === 'luz' ? T.linea : T.grupo(c.notas[0]); g.beginPath(); g.arc(c.px * this.k + this.dx, c.py * this.k + this.dy, 4.6 * esc, 0, TAU); g.fill(); }
    if (plan.rotulo === 'libre' || this.cuerpo && foco) return this.sueltos(T, foco, cerca, esc, alfa);
    if (this.cuerpo) { this.avisos(T, alfa); if (this.titulos && this.s > 1.7) this.sueltos(T, foco, cerca, esc, alfa * entre((this.s - 1.7) * 4, 0, 1)); return; }      // de cerca, además de las carpetas se leen las notas
    const px = entre((plan.rotulo === 'lado' ? 12.6 : 12) * this.k, 0, 14.5), todos = (this.op.grande || this.titulos && this.s > 1.15) && px >= 7.6 && (plan.rotulo !== 'radial' || !this.sinNombres || this.k > this.kf * 1.35);
    if (plan.rotulo === 'radial' && !todos) this.enArco(T, foco, alfa); if (!todos && !foco) return; g.textBaseline = 'middle';
    g.font = `500 ${todos ? px : 12.5}px ${T.letra}`; g.fillStyle = T.texto;
    const justo = plan.rotulo === 'lado' && !this.op.grande;          // en el cerebro grande las notas del árbol van en varias columnas: se escribe el nombre que cabe, y más mientras más cerca
    if (justo) this.bultos = this.nodos.map(n => { const r = this.radio(n); return [n.px - r, n.py - r, n.px + r, n.py + r]; });
    for (const n of this.nodos) {
      if (!todos && !cerca(n)) continue; if (n.px < -260 || n.px > this.w + 260 || n.py < -160 || n.py > this.h + 160) continue;
      g.globalAlpha = alfa * (cerca(n) ? 1 : .25); const r = this.radio(n) + 6;
      if (plan.rotulo === 'lado') { if (justo) { const an = g.measureText(corta(n.nombre, 38)).width, x = n.px + r * (n.lado || 1); if (!this.cabe(n.lado < 0 ? x - an : x, n.py - 6, an, 12, true) && n !== foco) continue; } g.textAlign = n.lado < 0 ? 'right' : 'left'; this.escribir(corta(n.nombre, 38), n.px + r * (n.lado || 1), n.py + .5, T); continue; }
      g.save(); g.translate(n.px, n.py);
      if (plan.rotulo === 'radial') { const iz = cos(n.ang) < 0; g.rotate(iz ? n.ang + PI : n.ang); g.textAlign = iz ? 'right' : 'left'; g.fillText(corta(n.nombre, 22), (17 * this.k + 3) * (iz ? -1 : 1), .5); }
      else { g.rotate(-.92); g.textAlign = 'right'; g.fillText(corta(n.nombre, 25), -r - 1, 3); }
      g.restore();
    }
  }
  enArco(T, foco, alfa) {      // el nombre de cada carpeta sigue la curva de su tramo
    const { g, plan, k } = this, r = plan.R * k + 13, cx = this.dx, cy = this.dy; g.font = `600 14px ${T.titulo}`; g.textBaseline = 'alphabetic'; g.textAlign = 'center';
    for (const o of plan.gs) {
      if (!o.nombre) continue; const an = g.measureText(o.nombre).width + 2, abajo = sin(o.dir) > .15, rr = abajo ? r + 11 : r; if (an / rr > o.abre) continue;
      g.fillStyle = T.modo === 'luz' ? T.texto : T.grupo(o.notas[0]); g.globalAlpha = alfa * (foco && foco.g !== o ? .3 : 1); let a = o.dir - (abajo ? -1 : 1) * an / rr / 2;
      for (const c of o.nombre) { const w = g.measureText(c).width / rr, m = a + (abajo ? -1 : 1) * w / 2; g.save(); g.translate(cx + cos(m) * rr, cy + sin(m) * rr); g.rotate(m + (abajo ? -PI / 2 : PI / 2)); g.fillText(c, 0, 0); g.restore(); a += (abajo ? -1 : 1) * w; }
    }
  }
  escribir(t, x, y, T) { const { g } = this; g.lineWidth = 4; g.strokeStyle = T.fondo; g.strokeText(t, x, y); g.fillText(t, x, y); }
  texto(t, T, alfa) {
    const { g } = this, px = entre(13.5 * this.k, 9, 16), x = t.x * this.k + this.dx, y = t.y * this.k + this.dy; g.globalAlpha = alfa; g.font = `700 ${px}px ${T.titulo}`; g.textAlign = t.alin || 'left';
    if (t.raiz) { const a = g.measureText(t.t).width, x0 = t.alin === 'center' ? x - a / 2 : x; g.fillStyle = T.linea; g.beginPath(); g.roundRect(x0 - 11, y - px * .95, a + 22, px * 1.9, px); g.fill(); g.fillStyle = T.fondo; g.fillText(t.t, x, y + .5); return; }
    g.fillStyle = t.g && T.modo !== 'luz' ? T.grupo(t.g.notas[0]) : T.texto; this.escribir(t.t, x, y, T);
  }
  cabe(x, y, an, al, limpio) {
    const c = [x - 3, y - 2, x + an + 3, y + al + 2], pisa = l => l.some(o => c[0] < o[2] && c[2] > o[0] && c[1] < o[3] && c[3] > o[1]);
    if (c[0] < 2 || c[2] > this.w - 2 || c[1] < (this.cerca && this.titulos ? this.techo : 0) || c[3] > this.h - (this.op.abajo || 0) || pisa(this.cajas) || limpio && pisa(this.bultos)) return false; this.cajas.push(c); return true;
  }
  sueltos(T, foco, cerca, esc, alfa) {        // nombres junto a cada nota, sin que se tapen
    const { g, w } = this, { grande } = this.op, z = T.z || 1; this.bultos = this.nodos.filter(n => (!foco || cerca(n)) && !n.atras).map(n => { const r = n.r * esc * .8; return [n.px - r, n.py - r, n.px + r, n.py + r]; });
    for (const [a, b, c, e] of this.plan.bultos || []) this.bultos.push([a * this.k + this.dx, b * this.k + this.dy, c * this.k + this.dx, e * this.k + this.dy]);
    g.textBaseline = 'top'; g.textAlign = 'left'; g.globalAlpha = alfa;
    const pon = (t, x, y, c) => { g.fillStyle = c; this.escribir(t, x, y, T); };
    if (this.titulos && !foco && this.forma === 'red') {          // el título de cada carpeta, justo encima de su zona
      g.font = `700 ${16 * z}px ${T.titulo}`;
      const justos = this.plan.justos;                              // sin sitio guardado, van solo los que caben limpios, primero los de las islas más grandes
      for (const o of justos ? [...this.plan.gs].sort((a, b) => b.notas.length - a.notas.length) : this.plan.gs) if (o.nombre && o.notas.length > 1 && (!this.cerca || this.asoma(o))) {
        const techo = this.cerca ? this.techo + 6 : 4, an = g.measureText(o.nombre).width, x = o.tx * this.k + this.dx - an / 2, y = o.ty * this.k + this.dy, sitios = (justos ? [21] : [21, 41, 61, 81]).flatMap(b => (justos ? [0] : [0, 34, -34, 70, -70]).map(a => [min(w - an - 8, max(8, x + a)), max(techo, y - b * z)]));
        const s = sitios.find(([x, y]) => this.cabe(x, y, an, 17 * z, true)) || !justos && sitios.find(([x, y]) => this.cabe(x, y, an, 17 * z)); if (s) pon(o.nombre, ...s, T.modo === 'luz' ? T.texto : T.grupo(o.notas[0]));
      }
    }
    g.font = `500 ${(grande ? 13 : 12.5) * z}px ${T.letra}`;
    const orden = [...this.nodos].sort((a, b) => (b === foco) - (a === foco) || (foco ? foco.vecinos.has(b) - foco.vecinos.has(a) : 0) || b.vecinos.size - a.vecinos.size);
    let puestos = 0; const tope = foco ? foco.vecinos.size + 1 : this.op.tope || 1e9;
    for (const n of orden) {
      if (puestos >= tope || (foco && !cerca(n))) break;
      if (n.atras && n !== foco || n.px < -20 || n.px > w + 20 || n.py < -20 || n.py > this.h + 20) continue;
      const r = n.r * esc + 5, zurda = this.forma === 'red' && n.g?.c && n.x < n.g.c[0] - 2, poner = (t, limpio) => {       // en la red, el nombre sale hacia afuera de su isla
        const an = g.measureText(t).width, de = n.px + r, iz = n.px - r - an, y = n.py, [u, v] = zurda ? [[iz, 4], [de, -4]] : [[de, -4], [iz, 4]];
        const s = [[u[0], y - 7 * z], [v[0], y - 7 * z], [n.px - an / 2, y + r - 2], [n.px - an / 2, y - r - 13 * z], [u[0] + u[1], y + 3], [v[0] + v[1], y + 3], [u[0] + u[1], y - 18 * z], [v[0] + v[1], y - 18 * z]].find(([a, b]) => this.cabe(a, b, an, 14 * z, limpio));
        if (s) { pon(t, ...s, T.texto); puestos++; } return s;
      };
      // entero si cabe sin tapar puntos; si no, más corto. El que se toca va siempre, y en pantalla ancha también los tres más enlazados
      poner(corta(n.nombre, 30), true) || poner(corta(n.nombre.replace(/\s*\(.*\)$/, ''), 16), true) || ((n === foco || w > 640 && puestos < 3) && poner(corta(n.nombre, 30)));
    }
  }
  /** Si algo de una isla se ve en el lienzo: mirando de cerca, solo esas llevan título, pegado al borde si hace falta. */
  asoma(o) { const { k, dx, dy, w, h } = this, x = (o.hx || 0) * 1.25 * k + dx, y = (o.hy || 0) * k + dy, r = (o.hr || 0) * k; return x + r * 1.25 > 0 && x - r * 1.25 < w && y + r > this.techo && y - r < h; }
  avisos(T, alfa) {            // carpetas señaladas alrededor del cerebro, como en una lámina de anatomía
    const { g, k, dx, dy, R, Ta, plan } = this, { grande } = this.op, z = T.z || 1, pocas = this.nodos.length <= 12, L = pocas ? this.nodos : plan.gs.filter(x => x.nombre), arriba = this.arriba + 8, abajo = this.h - (this.op.abajo || 0) - 10;
    const lista = L.map(o => { const e = o.notas ? o.guia ||= [...o.notas].sort((a, b) => hypot(a.x - o.c[0], a.y - o.c[1], a.z - o.c[2]) - hypot(b.x - o.c[0], b.y - o.c[1], b.z - o.c[2]))[0] : o, c = [e.x, e.y, e.z], q = [e.nx, e.ny, e.nz], x = c[0], y = c[1] - CY, z = c[2] - CZ; return { o, e, t: corta(o.nombre, 24), x: dx + k * (x * R[0] + y * R[1]), y: dy - k * (x * R[3] + y * R[4] + z * R[5]), f: q[0] * R[6] + q[1] * R[7] + q[2] * R[8], color: T.modo === 'luz' ? T.texto : T.grupo(o.notas ? o.notas[0] : o) }; });
    for (const a of lista) { const v = !a.e.atras && a.f > (a.o.va ? -.02 : .1) ? 1 : 0; a.o.va = v; a.o.aa = this.mueve ? (a.o.aa ?? 0) + (v - (a.o.aa ?? 0)) * .16 : v; if (abs(a.o.aa - v) > .02) this.quedan = true; }
    g.font = `600 ${(grande ? 14 : 13) * z}px ${T.titulo}`; g.textBaseline = 'middle';
    if (!this.aire || this.s > 1.25) {          // pantalla angosta, o mirando de cerca: el nombre va encima de su zona
      this.bultos = []; const dentro = a => !this.cerca || a.x > 0 && a.x < this.w && a.y > arriba && a.y < abajo; for (const a of lista.filter(a => a.o.aa > .05 && dentro(a)).sort((a, b) => b.f - a.f)) { const an = g.measureText(a.t).width, x = entre(a.x - an / 2, 6, this.w - an - 6), y = entre(a.y - 20 * z, arriba, abajo - 16 * z); if (!this.cabe(x, y, an, 15 * z)) continue; g.globalAlpha = alfa * a.o.aa; g.textAlign = 'left'; g.fillStyle = a.color; this.escribir(a.t, x, y + 8, T); }
      return;
    }
    for (const sg of [-1, 1]) {
      const l = lista.filter(a => a.o.aa > .02 && ((a.o.sg ??= a.x < dx ? -1 : 1), abs(a.x - dx) > 14 && (a.o.sg = a.x < dx ? -1 : 1), a.o.sg === sg)).sort((a, b) => a.y - b.y), alto = (grande ? 25 : 22) * z;
      let y = arriba; for (const a of l) { a.ly = max(y, a.y); y = a.ly + alto; } let tope = abajo; for (let i = l.length - 1; i >= 0; i--) { l[i].ly = min(l[i].ly, tope - 8); tope = l[i].ly - alto + 8; }
      const borde = min(k * 92, this.w / 2 - 20 - l.reduce((m, a) => max(m, g.measureText(a.t).width), 0));
      for (const a of l) {
        const o = a.o; o.ly = this.mueve && o.ly !== undefined && abs(o.ly - a.ly) < 90 ? o.ly + (a.ly - o.ly) * .18 : a.ly; if (abs(o.ly - a.ly) > .6) this.quedan = true;
        const x = dx + sg * (borde + 12), fin = x - sg * 6; g.globalAlpha = alfa * o.aa * .55; g.strokeStyle = a.color; g.lineWidth = 1; g.beginPath(); g.moveTo(fin, o.ly); g.lineTo(fin - sg * 12, o.ly); g.lineTo(a.x, a.y); g.stroke();
        g.globalAlpha = alfa * o.aa; g.fillStyle = a.color; g.textAlign = sg < 0 ? 'right' : 'left'; this.escribir(a.t, x, o.ly + .5, T);
      }
    }
  }

  // ---- dedos y ratón
  donde(ev) { const r = this.c.getBoundingClientRect(), z = Gusto.escala(); return [(ev.clientX - r.left) / z, (ev.clientY - r.top) / z]; }
  cual(x, y, holgura = 7) { let m = null, md = 1e9; for (const n of this.nodos) { if (n.atras) continue; const e = hypot(n.px - x, n.py - y) - this.radio(n); if (e < holgura && e < md) { m = n; md = e; } } return m; }
  /** Entre cuánto y cuánto se puede acercar. */
  get topes() { const [a, b] = this.cuerpo ? [.8, 16] : [.1, 5]; return [this.op.junto ? this.k0 : min(a, this.k0 * .6), max(b, this.k0 * (this.op.junto ? 8 : 4))]; }
  acercar(f, x, y) { this.zm = null; this.escalar(f, x, y); this.pedir(); }
  escalar(f, x, y) {           // el punto x, y se queda donde está
    const [a, b] = this.topes, k = min(b, max(a, this.k * f)); f = k / this.k; this.k = k; this.dx = x - (x - this.dx) * f; this.dy = y - (y - this.dy) * f; this.sujetar(); this.alAcercar();
  }
  /** Donde todo cabe al abrir, el dibujo no se puede sacar del lienzo: al alejarlo del todo vuelve solo a su lugar. */
  sujetar() { if (!this.op.junto) return; const { s, w, h, dx0, dy0 } = this; this.dx = entre(this.dx, dx0 * s + w * (1 - s), dx0 * s); this.dy = entre(this.dy, dy0 * s + h * (1 - s), dy0 * s); }
  alAcercar() {
    if (this.op.junto) this.c.style.touchAction = this.cerca ? 'none' : 'pan-y';          // de cerca, el dedo mueve el dibujo y no la página
    const s = Math.round(this.s * 100), [a, b] = this.topes; if (s === this.dicho) return; this.dicho = s; this.op.alZoom?.(s / 100, this.k < b * .999, this.k > a * 1.001);
  }
  /** Acerca o aleja desde el centro, como hacen los botones. Sin decir cuánto, vuelve a mostrar todo. */
  zoom(f) {
    if (!this.listo) return; const [a, b] = this.topes, k = f ? min(b, max(a, (this.zm?.k || this.k) * f)) : this.k0; this.meta = null; this.zm = { k, todo: !f || this.op.junto && k <= this.k0 * 1.001 };
    if (quieto.matches || document.hidden) { this.pasoZoom(1); this.pintar(); } else this.pedir();
  }
  pasoZoom(q) {
    const z = this.zm, f = (z.k / this.k) ** q, fin = q >= 1 || abs(Math.log(z.k / this.k)) < .004;
    if (!z.todo) { this.escalar(fin ? z.k / this.k : f, this.w / 2, this.arriba + (this.h - this.arriba - (this.op.abajo || 0)) / 2); if (fin) this.zm = null; return; }
    if (fin && (q >= 1 || hypot(this.dx - this.dx0, this.dy - this.dy0) < .6)) { this.k = this.k0; this.dx = this.dx0; this.dy = this.dy0; this.zm = null; } else { this.k *= f; this.dx += (this.dx0 - this.dx) * q; this.dy += (this.dy0 - this.dy) * q; }
    this.alAcercar();
  }
  rueda(ev) {
    const d = ev.deltaY * (ev.deltaMode === 1 ? 33 : 1), ya = performance.now();
    // en la portada la rueda también baja la página: ahí solo acerca si la página está arriba y quieta, y al volver a verlo todo se la devuelve
    if (this.op.junto && !ev.ctrlKey && !this.cerca) { if (d > 0) { if (ya - (this.rodo || 0) < 450) { this.rodo = ya; ev.preventDefault(); } return; } if (this.op.corrida?.()) return; }
    ev.preventDefault(); this.rodo = ya; this.acercar(Math.exp(-d * (ev.ctrlKey ? .01 : .0016)), ...this.donde(ev));
  }
  baja(ev) {
    const [x, y] = this.donde(ev); this.dedos.set(ev.pointerId, [x, y]); this.meta = null;
    if (this.dedos.size === 2) { this.cogido = null; this.arrastra = false; this.pellizco = this.separacion(); return; }
    this.ini = [x, y]; this.movio = false; this.tocado = this.cual(x, y, ev.pointerType === 'touch' ? 16 : 7);
    if (this.op.grande || this.cerca || this.cuerpo && ev.pointerType === 'mouse') this.c.setPointerCapture(ev.pointerId);
    this.arrastra = this.op.grande ? !this.tocado || this.forma !== 'red' : this.cuerpo || this.cerca; if (this.arrastra) this.zm = null;
  }
  separacion() { const [a, b] = [...this.dedos.values()]; return [hypot(a[0] - b[0], a[1] - b[1]), (a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; }
  mover(ev) {
    const [x, y] = this.donde(ev), p = this.dedos.get(ev.pointerId);
    if (!p) { if (ev.pointerType === 'mouse') { this.dentro = true; const n = this.cual(x, y); if (n !== this.sobre) { this.sobre = n; this.c.style.cursor = n ? 'pointer' : this.op.grande || this.cuerpo || this.cerca ? 'grab' : ''; this.op.mirar?.(n); this.pedir(); } } return; }
    this.dedos.set(ev.pointerId, [x, y]);
    if (this.pellizco && this.dedos.size === 2) { const s = this.separacion(), a = this.pellizco; this.dx += s[1] - a[1]; this.dy += s[2] - a[2]; this.pellizco = s; this.acercar(s[0] / (a[0] || 1), s[1], s[2]); this.movio = true; return; }
    if (!this.movio && hypot(x - this.ini[0], y - this.ini[1]) < 6) return;
    if (!this.movio) { this.movio = true; if (this.tocado && this.forma === 'red' && this.op.grande) { const g = this.tocado.g; this.cogido = this.tocado; this.al = .5; this.movida = { N: g.notas, L: this.lazos.filter(l => l.a.g === g && l.b.g === g) }; for (const n of g.notas) n.vx = n.vy = 0; } }          // al arrastrar una nota se mueve solo su isla: el resto del mapa se queda quieto
    if (this.cogido) { this.cogido.x = (x - this.dx) / this.k; this.cogido.y = (y - this.dy) / this.k; this.pedir(); }
    else if (this.arrastra) {
      if (this.cuerpo && !(ev.shiftKey && this.cerca)) { const v = 1 / max(1, this.s) ** .8; this.az -= (x - p[0]) * .0078 * v; this.el = entre(this.el + (y - p[1]) * (this.op.grande || this.cerca || ev.pointerType === 'mouse' ? .0065 : 0) * v, -.5, 1.5); this.pausa = performance.now() + 3500; this.vg = 0; }
      else { this.dx += x - p[0]; this.dy += y - p[1]; this.sujetar(); }
      if (this.sobre) { this.sobre = null; this.op.mirar?.(null); } this.c.style.cursor = 'grabbing'; this.pedir();
    }
  }
  sube(ev) {
    this.dedos.delete(ev.pointerId); const n = this.tocado, clic = !this.movio && !this.pellizco;
    if (!this.dedos.size) this.pellizco = null;
    if (this.cogido) this.al = .5; this.cogido = null; this.arrastra = false; this.c.style.cursor = this.op.grande || this.cuerpo || this.cerca ? 'grab' : ''; this.pedir();
    if (!clic) return;
    if (n && (ev.pointerType !== 'touch' || !this.op.elegir || this.sel === n)) return this.op.abrir(n);
    if (this.op.elegir) { this.sel = n; this.op.elegir(n); if (n && this.cuerpo) { const g = Math.atan2(-n.nx, n.ny) - this.az; this.meta = { az: Math.atan2(sin(g), cos(g)) * .8, el: (entre(Math.asin(entre(n.nz, -1, 1)) * .6, -.3, 1.2) - this.el) * .8 }; } this.pedir(); }
  }
  cancela(ev) { this.dedos.delete(ev.pointerId); this.pellizco = null; this.cogido = null; this.arrastra = false; this.movio = true; this.pedir(); }
  sale() { this.dentro = false; if (this.sobre) { this.sobre = null; this.op.mirar?.(null); } this.pedir(); }
}
function tapado(Ta, x, y, z, parte) {
  for (const o of Ta) {
    if (o.p === parte) continue; const a = (x - o.x) / o.a, b = (y - o.y) / o.b, c = (z - o.z) / o.c, m = a * o.vx + b * o.vy + c * o.vz, s = m * m - o.vv * (a * a + b * b + c * c - 1);
    if (s > 0 && (sqrt(s) - m) / o.vv > 5) return true;
  }
  return false;
}
window.Mapa = Mapa;
}
