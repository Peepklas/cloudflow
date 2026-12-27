#!/usr/bin/env python3
# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
"""Prueba la app como la usaría una persona: en los tres idiomas, desde cero, con notas, con copias y con versiones nuevas.

    python3 pruebas/probar_app.py             todo
    python3 pruebas/probar_app.py copias      una parte: idiomas, nueva, notas, copias, versiones, medidas
    python3 pruebas/probar_app.py --fotos     deja además una foto de cada pantalla en pruebas/fotos
"""
import base64, io, json, re, sys, zipfile
from base import App, abrir, malas, ok, semilla, terminar

VISTAS = {"es": ["Inicio", "Notas", "Mapa", "Preguntar"], "en": ["Home", "Notes", "Map", "Ask"], "pt": ["Início", "Notas", "Mapa", "Perguntar"]}
# palabras que solo existen en español: si salen en la app en otro idioma, algo quedó sin traducir
SOLO_ES = re.compile(r"\b(tus|cerebros?|todavía|ningun[oa]|guardad[oa]|cómo|dónde|cuando|después|aquí|ahora|más|qué|está[ns]?|hoy|ayer|los|las|del|una?|con|para|por|el|y)\b", re.I)
SOLO_ES_PT = re.compile(r"\b(tus|cerebros?|todavía|ningun[oa]|guardad[oa]|cómo|dónde|cuando|después|aquí|ahora|más|qué|hoy|ayer|los|las|del|una|con|el|y)\b", re.I)
SI = {"es": "Tienda de plantas", "en": "Plant shop", "pt": "Loja de plantas"}
FOTOS = "--fotos" in sys.argv


def foto(a, n):
    if FOTOS:
        a.foto(n)


def sobra_espanol(a, l, donde):
    """Lo que se lee en pantalla, y los nombres de los botones, no puede tener español si la app está en otro idioma."""
    t = a.p.evaluate("""()=>{const o=[document.body.innerText];for(const e of document.querySelectorAll('[aria-label],[placeholder],[title]'))o.push(e.getAttribute('aria-label')||'',e.getAttribute('placeholder')||'',e.getAttribute('title')||'');return o.join('\\n')}""")
    raro = re.findall(r"\bfalse\b|falsefalse|undefined|\bnull\b|NaN|\[object|\{\d\}", t)
    if raro:
        ok(False, f"[{l}] {donde}: se ve algo que no va {raro[:5]}")
    if l == "es":
        return
    t = re.sub(r"Español|\(tú\)|\(usted\)|\(vos\)", "", t)
    sale = sorted({m.group(0).lower() for m in (SOLO_ES if l == "en" else SOLO_ES_PT).finditer(t)})
    ok(not sale, f"[{l}] {donde}: sin restos de español {sale[:8] if sale else ''}")


def boton(a, texto, donde="body"):
    a.p.locator(f"{donde} :is(button,a):has-text('{texto}')").first.click()


def idiomas(pw):
    print("\nIdiomas")
    for l in ("es", "en", "pt"):
        a = App(pw, l, datos=semilla(pw, l), previo="window.__respuesta=['Va en la caja alta [[%s]].']" % {"es": "Despacho", "en": "Shipping", "pt": "Envio"}[l])
        ok(a.p.evaluate("()=>document.documentElement.lang") == l, f"[{l}] la página dice su idioma")
        sobra_espanol(a, l, "tus cerebros"); foto(a, f"{l}-cerebros")
        boton(a, SI[l], "#vista"); a.esperar(700)
        for v in VISTAS[l]:
            if v in ("Notas", "Notes"):
                continue        # en el computador las notas están siempre a la vista, al lado
            a.p.locator(f"#irs button:has-text('{v}')").click(); a.esperar(900 if v in ("Mapa", "Map") else 350)
            sobra_espanol(a, l, v); foto(a, f"{l}-{VISTAS[l].index(v)}")
        a.p.locator("textarea, #pregunta").first.fill("?"); a.p.keyboard.press("Enter"); a.esperar(500)
        ok(a.p.locator(".resp a[data-nota]").count() == 1, f"[{l}] responde con el enlace a la nota")
        pide = json.dumps(a.p.evaluate("()=>window.__pedido.mensajes"), ensure_ascii=False)
        ok({"es": "Responde en español", "en": "Answer in English", "pt": "Responda em português"}[l].lower() in pide.lower(), f"[{l}] a Claude se le pide su idioma")
        a.p.locator("#lado button:has-text('MEMORY'), #lado button:has-text('%s')" % {"es": "Resumen", "en": "Summary", "pt": "Resumo"}[l]).first.click(); a.esperar(400); sobra_espanol(a, l, "una nota")
        a.p.locator("#opciones").click(); a.esperar(100); sobra_espanol(a, l, "opciones de la nota"); a.p.keyboard.press("Escape")
        a.p.locator("#mas").click(); a.esperar(100); sobra_espanol(a, l, "más opciones"); a.p.keyboard.press("Escape")
        vista_personalizar(a); sobra_espanol(a, l, "personalizar"); foto(a, f"{l}-personalizar")
        a.p.evaluate("()=>{const v=document.querySelector('#vista');v.scrollTop+=document.querySelector('#g-app').getBoundingClientRect().top-v.getBoundingClientRect().top}"); a.esperar(200); foto(a, f"{l}-tu-app")
        for b in (0, 1):
            a.p.locator("#g-app .botones button").nth(b).click(); a.esperar(400); sobra_espanol(a, l, ["actualizar", "qué trae"][b]); foto(a, f"{l}-{['actualizar', 'trae'][b]}"); a.p.keyboard.press("Escape"); a.esperar(150)
        ok(a.p.evaluate("()=>[...Idioma.faltan]") == [], f"[{l}] nada sin traducir {a.p.evaluate('()=>[...Idioma.faltan]')}")
        ok(a.errores == [], f"[{l}] sin errores {a.errores[:3]}")
        a.fin()
    a = App(pw, "es", datos=semilla(pw, "es")); a.esperar(400)
    ok(a.p.locator(".abajo .instala").is_visible() and "Instalar en este computador" in a.texto(".abajo .instala"), "instalar la app como programa está a la vista en la portada")
    a.p.locator("#gusto").click(); a.esperar(500); ok(a.p.locator("#g-pc button").is_visible(), "y en Personalizar")
    a.p.locator("#g-pc button").click(); a.esperar(300); ok(a.p.locator("#g-pc").is_hidden(), "una vez instalada, el botón se va")
    a.p.locator("#cerebros").click(); a.esperar(500); ok(a.p.locator(".abajo .instala").is_hidden(), "también de la portada"); a.fin()
    a = App(pw, "es", datos=semilla(pw, "es")); a.p.evaluate("()=>{window.__instala='unavailable'}"); a.p.locator("#gusto").click(); a.esperar(500)
    ok(a.p.locator("#g-pc").is_hidden(), "donde no se puede instalar, como en el teléfono, no se ofrece"); a.fin()
    a = App(pw, "es", datos=semilla(pw, "es")); a.p.locator("#gusto").click(); a.esperar(500)
    a.p.locator("#g-ve label:has(input[value=en])").click(); a.esperar(900)
    ok(a.p.evaluate("()=>document.documentElement.lang") == "en" and "How it looks" in a.texto("#vista"), "cambia de idioma sin recargar")
    ok(a.doc("proyectos/nucleo")["lengua"] == "en", "y queda guardado para sus otros aparatos y para Claude")
    ok("Tienda de plantas" in a.texto("#vista") or "Tienda de plantas" in json.dumps(a.todo(), ensure_ascii=False), "las notas quedan como las escribió")
    ok("Cloudflow app" in a.doc("motor/skill")["texto"], "las instrucciones de Claude pasan al idioma nuevo"); a.fin()
    a = App(pw, "fr-FR", datos={}); ok(a.p.evaluate("()=>document.documentElement.lang") == "en", "un aparato en otro idioma parte en inglés"); a.fin()
    d = semilla(pw, "es"); d["proyectos/nucleo"].pop("lengua"); a = App(pw, "en", datos=d); ok("Tus cerebros" in a.texto("#miga"), "unas notas de antes, sin idioma anotado, siguen en español"); a.fin()


NUEVA = {"es": ("Rosa", "Huerto", "va", "sigue"), "en": ("Rose", "Garden", "Where it stands", "Next"), "pt": ("Rosa", "Horta", "Como está", "Próximo")}


def nueva(pw):
    print("\nUna persona nueva")
    for l in ("es", "en", "pt"):
        a = App(pw, l, datos={}); p = a.p; nombre, cerebro, *_ = NUEVA[l]
        ok(p.locator(".hola #h-nombre").count() == 1, f"[{l}] la recibe la bienvenida"); foto(a, f"{l}-hola")
        ok(p.locator(".lenguas button").count() == 3 and p.locator(f".lenguas [lang={l}]").get_attribute("aria-pressed") == "true", f"[{l}] puede elegir el idioma ahí mismo")
        sobra_espanol(a, l, "bienvenida 1")
        p.fill("#h-nombre", nombre); p.keyboard.press("Enter"); a.esperar(900); sobra_espanol(a, l, "bienvenida 2")
        n = a.doc("proyectos/nucleo"); ok(n["persona"]["nombre"] == nombre and n["lengua"] == l and n["formato"] == 1, f"[{l}] queda su nombre, su idioma y el formato")
        ok(n.get("app", {}).get("version") == p.evaluate("()=>Copias.VERSION") and "1.0.0" not in a.texto("#avisos"), f"[{l}] queda anotada la versión, sin avisar de nada")
        p.locator(".hola .si").click(); a.esperar(500); sobra_espanol(a, l, "bienvenida 3"); foto(a, f"{l}-hola3")
        ok((p.locator(".hola [name=trato]").count() > 0) == (l == "es"), f"[{l}] el trato de tú o usted sale solo en español")
        p.locator(".hola .chips input[type=checkbox]").first.check(force=True); p.locator(".hola .si").click(); a.esperar(500); sobra_espanol(a, l, "bienvenida 4")
        p.fill("#h-pro", cerebro); p.fill("#h-que", "abc"); p.locator(".hola .si").click(); a.esperar(700); sobra_espanol(a, l, "bienvenida 5"); foto(a, f"{l}-hola5")
        p.locator(".hola .si").click(); a.esperar(900); ok(a.texto(".dicho h1") == cerebro, f"[{l}] entra a su primer cerebro"); sobra_espanol(a, l, "su primer cerebro"); foto(a, f"{l}-primero")
        t = a.doc(f"proyectos/{cerebro.lower()}/notas/memory")["texto"]
        ok({"es": "## En qué va", "en": "## Where it stands", "pt": "## Como está"}[l] in t, f"[{l}] el resumen nace en su idioma"); s = a.doc("motor/skill")["texto"]
        ok(nombre in s and "{{" not in s and {"es": "## 1. Abrir", "en": "## 1. Open", "pt": "## 1. Abrir"}[l] in s, f"[{l}] y las instrucciones para Claude también")
        ok(a.doc("motor/cerebro")["version"] == p.evaluate("()=>11") if "version" in a.doc("motor/cerebro") else "VERSION = " in a.doc("motor/cerebro")["texto"], f"[{l}] queda instalado el motor")
        ok(a.errores == [] and p.evaluate("()=>[...Idioma.faltan]") == [], f"[{l}] sin errores {a.errores[:3]}"); a.fin()
    a = App(pw, "es", datos={}); a.p.locator(".lenguas [lang=pt]").click(); a.esperar(700); ok("Qual é o seu nome" in a.texto(".hola h1"), "cambia el idioma en la bienvenida"); a.p.fill("#h-nombre", "Ana"); a.p.keyboard.press("Enter"); a.esperar(700)
    ok(a.doc("proyectos/nucleo")["lengua"] == "pt" and a.doc("proyectos/nucleo")["nombre"] == "Núcleo", "y ese es el que queda"); a.fin()
    a = App(pw, "en", datos={}, previo="window.__sinClaude=true"); a.esperar(4000); ok("Plant shop" in a.texto("#vista"), "quien abre la página de otro ve la muestra, en su idioma"); ok(a.errores == [], f"sin errores {a.errores[:3]}"); a.fin()
    d = semilla(pw, "es"); a = App(pw, "en", datos={**d, "proyectos/secreto": {"nombre": "Secreto", "orden": 9, "color": "azul"}}, previo="window.__manda=false"); a.esperar(1500)
    ok("Plant shop" in a.texto("#vista") and "Secreto" not in a.texto("body"), "y nunca las notas del dueño"); a.fin()


def notas(pw):
    print("\nNotas")
    N = "proyectos/plant-shop/notas/"; a = App(pw, "en", datos=semilla(pw, "en"), ancla="#n--plant-shop--shipping"); p = a.p
    ok(a.texto("#nota>h1") == "Shipping", "un enlace abre directo su nota")
    p.keyboard.press("Control+e"); a.esperar(150); p.keyboard.press("Control+End"); p.keyboard.type("\n- Fragile stickers, see [[Pest"); a.esperar(150); p.keyboard.press("Enter"); a.esperar(1800)
    d = a.doc(N + "shipping"); ok(d["texto"].rstrip().endswith("see [[Pests]]") and d["por"] == "Anna", "escribe, enlaza y se guarda solo")
    ok(len(a.docs("proyectos/plant-shop/versiones/")) == 1, "queda la versión anterior")
    t = d["texto"].replace("Fragile stickers", "Red fragile stickers"); a.claude(N + "shipping", {**d, "texto": t, "por": "Claude"}); p.keyboard.type(" and tape"); a.esperar(1900)
    t = a.doc(N + "shipping")["texto"]; ok(t.rstrip().endswith("- Red fragile stickers, see [[Pests]] and tape"), "si Claude escribe a la vez en la misma línea, quedan los dos cambios y el cursor sigue en su lugar"); p.keyboard.press("Control+e"); a.esperar(400)
    p.click("#opciones"); p.click(".menu button:has-text('Change name')"); p.fill("dialog #f-nombre", "Delivery"); p.click("dialog .si"); a.esperar(700)
    ok("[[Delivery]]" in a.doc(N + "ferns")["texto"] and "[[Shipping]]" not in a.doc(N + "ferns")["texto"], "cambia el nombre y se arreglan los enlaces")
    n = a.texto("#nota>h1"); ok(n == "Delivery", "y el título"); p.click("#opciones"); p.click(".menu button:has-text('Delete')"); a.esperar(400)
    idn = next((k for k in a.docs("proyectos/plant-shop/papelera/")), None); ok(idn, "lo borrado va a la papelera"); p.click("#avisos button:has-text('Undo')"); a.esperar(400); ok(not a.docs("proyectos/plant-shop/papelera/"), "y se puede deshacer")
    p.locator("#irs button:has-text('Home')").click(); a.esperar(500); ok("Do the Ferns go in the tall box" in a.texto(".duda"), "la portada muestra lo que falta responder")
    p.locator(".duda button:has-text('Answer')").first.click(); p.locator(".duda textarea, .duda input").first.fill("Tall box"); p.keyboard.press("Enter"); a.esperar(500)
    if p.locator(".duda .si").count():
        p.locator(".duda .si").first.click(); a.esperar(500)
    ok("**Answer:** Tall box" in json.dumps(a.todo(), ensure_ascii=False), "la respuesta queda en la nota, en su idioma")
    p.fill("#q", "damp paper"); a.esperar(400); ok("Delivery" in a.texto("#lado"), "busca dentro de las notas")
    a.p.evaluate("()=>{window.__falla='quota_exceeded'}"); p.fill("#q", "mealybugs"); a.esperar(300); p.keyboard.press("Enter"); a.esperar(400); p.keyboard.press("Control+e"); a.esperar(100); p.keyboard.type("x"); a.esperar(1900)
    ok("Not saved" in a.texto("body") and "run out of space" in a.texto("body"), "si no pudo guardar, lo dice"); ok(a.errores == [], f"sin errores {a.errores[:3]}"); a.fin()


def baja(a) -> bytes:
    a.p.evaluate("()=>{window.__archivo=null}"); a.p.locator("#g-app .botones button:has-text('%s')" % {"es": "Descargar", "en": "Download", "pt": "Baixar"}[a.p.evaluate("()=>Idioma.actual")]).click()
    a.p.wait_for_function("()=>window.__archivo", timeout=8000); return bytes(a.p.evaluate("()=>window.__archivo.bytes"))


def trae(a, contenido: bytes, boton_="#g-app .botones button"):
    with a.p.expect_file_chooser() as f:
        a.p.locator(boton_).last.click() if not boton_.startswith("#g-app") else a.p.locator("#g-app .fila-op").first.locator("button").last.click()
    f.value.set_files({"name": "copia.zip", "mimeType": "application/zip", "buffer": contenido}); a.esperar(600)


def de_antes(z: bytes) -> bytes:
    """La misma copia, con los nombres que llevaba cuando la app se llamaba Cerebro."""
    e, s = zipfile.ZipFile(io.BytesIO(z)), io.BytesIO()
    with zipfile.ZipFile(s, "w", zipfile.ZIP_DEFLATED) as w:
        for n in e.namelist():
            t, m = e.read(n), "Cerebro/" + n[len("Cloudflow/"):]
            if n == "Cloudflow/cloudflow.json":
                j = json.loads(t); j["app"] = "Cerebro"; j["archivos"] = {"Cerebro/" + k[len("Cloudflow/"):]: v for k, v in j["archivos"].items()}; t, m = json.dumps(j).encode(), "Cerebro/cerebro.json"
            w.writestr(m, t)
    return s.getvalue()


def vista_personalizar(a):
    a.p.evaluate("()=>document.querySelector('#cerebros').click()"); a.esperar(500); a.p.locator("#gusto").click(); a.esperar(700)


def notas_de(d):
    return {k: v["texto"] for k, v in d.items() if "/notas/" in k}


def copias(pw):
    print("\nCopias")
    for l in ("es", "en", "pt"):
        d = semilla(pw, l); a = App(pw, l, datos=d); vista_personalizar(a); z = baja(a); a.fin(); nombres = zipfile.ZipFile(io.BytesIO(z)).namelist()
        ok(zipfile.ZipFile(io.BytesIO(z)).testzip() is None and "Cloudflow/cloudflow.json" in nombres and f"Cloudflow/{SI[l]}/MEMORY.md" in nombres, f"[{l}] baja un .zip sano, con una carpeta por cerebro")
        ok(any(x.startswith(f"Cloudflow/{SI[l]}/{ {'es': 'Diario', 'en': 'Diary', 'pt': 'Diário'}[l]}/") or "/diario/" in x for x in nombres), f"[{l}] el diario va en su idioma")
        b = App(pw, l, datos={}); trae(b, z, ".hola .nota-chica button, .hola .nota-chica a"); foto(b, f"{l}-traer"); sobra_espanol(b, l, "traer una copia"); b.p.locator("dialog .si").click(); b.esperar(1500); sobra_espanol(b, l, "copia traída"); foto(b, f"{l}-traida")
        x = b.todo(); ok("1.0.0" not in b.texto("#avisos"), f"[{l}] sin avisar de una versión que no cambió"); ok(notas_de(x) == notas_de(d), f"[{l}] en una app vacía quedan las mismas {len(notas_de(d))} notas, letra por letra")
        ok(all(x[k].get(c) == d[k].get(c) for k in d if k.count("/") == 1 for c in ("nombre", "color", "forma", "que_es")), f"[{l}] con sus colores y formas"); ok(all(x[k]["por"] == d[k]["por"] and x[k]["act"] == d[k]["act"] for k in d if "/notas/" in k), f"[{l}] y quién y cuándo escribió cada una")
        ok(b.errores == [], f"[{l}] sin errores {b.errores[:3]}"); b.fin()
    b = App(pw, "pt", datos={}); trae(b, de_antes(z), ".hola .nota-chica button, .hola .nota-chica a"); b.p.locator("dialog .si").click(); b.esperar(1500); x = b.todo()
    ok(notas_de(x) == notas_de(d) and all(x[k].get(c) == d[k].get(c) for k in d if k.count("/") == 1 for c in ("nombre", "color", "forma", "que_es")) and all(x[k]["por"] == d[k]["por"] and x[k]["act"] == d[k]["act"] for k in d if "/notas/" in k),
       "una copia de cuando la app se llamaba Cerebro se trae igual, con sus colores y fechas"); ok(b.errores == [], f"sin errores {b.errores[:3]}"); b.fin()
    for raiz in ("Cloudflow", "Cerebro"):
        s = io.BytesIO(); w = zipfile.ZipFile(s, "w"); w.writestr(f"{raiz}/Uno/A.md", "# A\n\nUna nota.\n"); w.writestr(f"{raiz}/Dos/Notas/B.md", "# B\n\nOtra nota.\n"); w.close()
        b = App(pw, "es", datos={}); trae(b, s.getvalue(), ".hola .nota-chica button, .hola .nota-chica a"); b.p.locator("dialog .si").click(); b.esperar(1200); x = b.todo()
        ok((x.get("proyectos/uno/notas/a") or {}).get("ruta") == "A" and (x.get("proyectos/dos/notas/b") or {}).get("ruta") == "notas/B" and not any(k.startswith(f"proyectos/{raiz.lower()}") for k in x), f"una carpeta «{raiz}» sin su índice: cada subcarpeta llega como un cerebro"); b.fin()
    d = semilla(pw, "en"); a = App(pw, "en", datos=d); vista_personalizar(a); z = baja(a); trae(a, z); a.p.locator("dialog .si").click(); a.esperar(1200)
    ok("were already the same" in a.texto("dialog") and notas_de(a.todo()) == notas_de(d) and not a.docs("proyectos/plant-shop/versiones/"), "traerla de nuevo no repite ni cambia nada"); a.p.keyboard.press("Escape"); a.esperar(200)
    x = a.doc("proyectos/plant-shop/notas/prices"); a.claude("proyectos/plant-shop/notas/prices", {**x, "texto": x["texto"] + "- New fact.\n", "act": "2099-01-01T00:00:00.000Z"}); y = a.doc("proyectos/plant-shop/notas/light"); a.claude("proyectos/plant-shop/notas/light", {**y, "texto": y["texto"] + "- Old fact.\n", "act": "2001-01-01T00:00:00.000Z"}); a.esperar(300)
    trae(a, z); a.p.locator("dialog .si").click(); a.esperar(1200)
    ok("New fact." in a.doc("proyectos/plant-shop/notas/prices")["texto"] and "Old fact." not in a.doc("proyectos/plant-shop/notas/light")["texto"], "si una nota es distinta, queda la más nueva")
    v = json.dumps([a.doc(k) for k in a.docs("proyectos/plant-shop/versiones/")]); ok("Old fact." in v and len(a.docs("proyectos/plant-shop/versiones/")) == 2, "y la otra queda en sus versiones"); a.p.keyboard.press("Escape"); a.esperar(200)
    a.claude("proyectos/trip", {**a.doc("proyectos/trip"), "borrado": "2026-01-01T00:00:00.000Z"}); a.esperar(300); trae(a, z); a.p.locator("dialog .si").click(); a.esperar(1000); ok(not a.doc("proyectos/trip").get("borrado"), "un cerebro borrado vuelve si se trae de nuevo"); a.p.keyboard.press("Escape")
    s = io.BytesIO(); w = zipfile.ZipFile(s, "w", zipfile.ZIP_DEFLATED); [w.writestr(n, t) for n, t in {"My vault/.obsidian/app.json": "{}", "My vault/Home.md": "# Home\n\nSee [[Seeds]].\n", "My vault/Lists/Seeds.md": "- Basil\n- Password: hunter2hunter2\n", "My vault/foto.png": base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")}.items()]; w.close()
    trae(a, s.getvalue()); a.p.locator("dialog .si").click(); a.esperar(1000); ok(a.doc("proyectos/my-vault/notas/seeds")["ruta"] == "Lists/Seeds" and "MEMORY" == a.doc("proyectos/my-vault/notas/memory")["ruta"], "una bóveda de Obsidian llega como un cerebro nuevo, con su resumen")
    ok("key or password in Seeds" in a.texto("dialog"), "y avisa si trae algo que parece una clave"); ok(len(a.docs("proyectos/my-vault/adjuntos/")) == 1, "con sus imágenes"); a.p.keyboard.press("Escape"); a.esperar(200)
    for mal, dice in ((b"hola", "couldn't open that file"), (z[:len(z) // 2], "couldn't open that file")):
        trae(a, mal); ok(dice in a.texto("dialog"), "un archivo que no es una copia no rompe nada"); a.p.keyboard.press("Escape"); a.esperar(200)
    s = io.BytesIO(); w = zipfile.ZipFile(s, "w"); w.writestr("Cerebro/cerebro.json", json.dumps({"formato": 99, "proyectos": {}, "notas": {}})); w.writestr("Cerebro/X/Y.md", "z"); w.close()
    trae(a, s.getvalue()); ok("newer version of the app" in a.texto("dialog"), "una copia de una versión más nueva no se mezcla a ciegas"); ok(a.errores == [], f"sin errores {a.errores[:3]}"); a.fin()


def versiones(pw):
    print("\nVersiones nuevas")
    # como quedan los datos de alguien que usaba la app de antes: sin idioma, sin formato y sin versión
    d = semilla(pw, "es"); [d["proyectos/nucleo"].pop(k) for k in ("lengua", "formato")]; antes = {k: v for k, v in d.items() if k != "proyectos/nucleo"}
    a = App(pw, "en", datos=d); a.esperar(600); x = a.todo(); n = x["proyectos/nucleo"]
    ok({k: x[k] for k in antes} == antes, f"al abrir la versión nueva, los {len(antes)} documentos quedan idénticos")
    ok(n["app"]["version"] == a.p.evaluate("()=>Copias.VERSION") and n["formato"] == 1 and n["lengua"] == "es", "anota la versión, el formato y el idioma que tenía"); ok("Tus notas están igual" in a.texto("#avisos"), "y se lo cuenta"); a.fin()
    d = semilla(pw, "es"); v = "9.9.9"; d["proyectos/nucleo"].update(app={"version": "1.0.0"}, novedad={"version": v, "act": "2026-12-26T00:00:00.000Z"}); a = App(pw, "es", datos=d)
    ok(f"Hay una versión nueva: {v}" in a.texto("#vista"), "si Claude vio una versión nueva, la portada lo dice"); foto(a, "es-novedad"); boton(a, "Actualizar", ".falta"); a.esperar(300)
    q = a.p.locator("dialog a.si").get_attribute("href"); ok("actualizar" in q and "claude.ai/new" in q, "y el botón abre el chat con el mensaje escrito"); a.p.keyboard.press("Escape"); a.fin()
    d["proyectos/nucleo"]["novedad"]["version"] = "1.0.0"; a = App(pw, "es", datos=d); ok("Hay una versión nueva" not in a.texto("#vista"), "no avisa de la que ya tiene"); a.fin()
    d = semilla(pw, "es"); d["proyectos/nucleo"]["formato"] = 99; a = App(pw, "es", datos=d, ancla="#n--tienda-de-plantas--despacho"); ok("versión más nueva de la app" in a.texto("#avisos"), "si los datos son de una app más nueva, avisa"); a.p.keyboard.press("Control+e"); a.esperar(100); a.p.keyboard.type("x"); a.esperar(1700); ok(a.todo() == d, "se pueden leer y no se cambia ni una letra"); a.fin()
    d = semilla(pw, "es"); a = App(pw, "es", datos=d, ancla="#n--tienda-de-plantas--despacho"); a.p.keyboard.press("Control+e"); a.esperar(100); n = a.doc("proyectos/nucleo"); a.claude("proyectos/nucleo", {**n, "formato": 99}); a.esperar(200); a.p.keyboard.type("x"); a.esperar(1700)
    ok(a.doc("proyectos/tienda-de-plantas/notas/despacho") == d["proyectos/tienda-de-plantas/notas/despacho"], "una pantalla vieja que quedó abierta tampoco escribe encima"); a.fin()
    # un cambio futuro en cómo se guardan los datos: se ensaya con un paso inventado
    d = semilla(pw, "es"); paso = "addEventListener('DOMContentLoaded',()=>{});window.__paso=true"; a = App(pw, "es", datos=d, previo=paso)
    r = a.p.evaluate("""async()=>{const db=await claude.use('db');let falla=true;const pasos=[{a:2,hacer:async({leer,poner})=>{for(const x of await leer('proyectos/tesis/notas')){if(falla&&x.id==='metodo')throw new Error('se cortó');await poner(x.ruta,{...x.datos,etiquetas:[]})}}}];
        let corte=null;try{await Copias.convertir(db,1,pasos,2)}catch(e){corte=e.message}const medio=(await db.doc('proyectos/nucleo').get()).data().formato;falla=false;await Copias.convertir(db,1,pasos,2);return{corte,medio,fin:(await db.doc('proyectos/nucleo').get()).data().formato}}""")
    ok(r == {"corte": "se cortó", "medio": 1, "fin": 2}, f"si una conversión se corta, sigue la próxima vez {r}"); x = a.todo(); t = "proyectos/tesis/notas/"
    ok(all(x[k].get("etiquetas") == [] and x[k]["texto"] == d[k]["texto"] for k in d if k.startswith(t)), "convierte todas las notas sin tocar su texto"); g = {x[k]["ruta"]: x[k]["datos"] for k in x if k.startswith("respaldos/2/docs/")}
    ok(g == {k: d[k] for k in d if k.startswith(t)}, f"y deja las {len(g)} como estaban en respaldos"); a.fin()
    # cambios propios: se anotan para no llevárselos por delante
    a = App(pw, "es", datos=semilla(pw, "es"), archivos={"app.css": (__import__("base").APP / "app.css").read_text(encoding="utf-8") + "/* mío */"}); a.esperar(7500); ok(a.doc("proyectos/nucleo")["app"].get("cambiados") == ["app.css"], f"nota qué archivos cambió la persona por su cuenta {a.doc('proyectos/nucleo')['app']}"); a.fin()


CORTADOS = """()=>{const o=[];for(const e of document.querySelectorAll('button,a,h1,h2,h3,b,span,p,label,li,small')){const s=getComputedStyle(e),r=e.getBoundingClientRect();if(!r.width||!r.height||s.visibility==='hidden'||!e.innerText?.trim())continue;
  if(e.scrollWidth>e.clientWidth+1&&s.overflowX!=='visible'&&s.textOverflow!=='ellipsis'&&!['auto','scroll'].includes(s.overflowX)&&e.clientWidth)o.push('cortado: '+e.innerText.slice(0,40));
  let p=e.parentElement,rueda=false;while(p){if(['auto','scroll'].includes(getComputedStyle(p).overflowX))rueda=true;p=p.parentElement}if(!rueda&&(r.right>innerWidth+1||r.left<-1))o.push('fuera: '+e.innerText.slice(0,40))}
  if(document.documentElement.scrollWidth>innerWidth)o.push('la página se corre de lado');return[...new Set(o)]}"""


def medidas(pw):
    print("\nEn teléfono y con letra grande")
    for l in ("es", "en", "pt"):
        for ancho, letra in ((360, 1), (390, 1.3), (1280, 1)):
            d = semilla(pw, l); d["proyectos/nucleo"]["aspecto"] = {"letras": {"chico": letra, "grande": letra}}; d["proyectos/nucleo"]["novedad"] = {"version": "9.9.9"}
            a = App(pw, l, ancho, 740, datos=d, tactil=ancho < 700); sale = {}
            if letra > 1:
                a.p.evaluate("z=>document.documentElement.style.setProperty('--z',z)", str(letra)); a.esperar(100)
            sale["cerebros"] = a.p.evaluate(CORTADOS); foto(a, f"{l}-{ancho}-cerebros"); boton(a, SI[l], "#vista"); a.esperar(600); sale["inicio"] = a.p.evaluate(CORTADOS); foto(a, f"{l}-{ancho}-inicio")
            for v in VISTAS[l][1 if ancho < 700 else 2:]:
                a.p.locator(f":is(#tabs,#irs) button:visible:has-text('{v}')").first.click(); a.esperar(700); sale[v] = a.p.evaluate(CORTADOS)
            a.p.locator(f":is(#tabs,#irs) button:visible:has-text('{VISTAS[l][0]}')").first.click(); a.esperar(400); vista_personalizar(a); sale["personalizar"] = a.p.evaluate(CORTADOS); foto(a, f"{l}-{ancho}-personalizar")
            a.fin(); b = App(pw, l, ancho, 740, datos={}, tactil=ancho < 700); sale["bienvenida"] = b.p.evaluate(CORTADOS); foto(b, f"{l}-{ancho}-hola"); b.fin()
            sale = {k: v for k, v in sale.items() if v}; ok(not sale, f"[{l}] a {ancho} px, letra ×{letra}: nada se corta {sale or ''}")


PARTES = {"idiomas": idiomas, "nueva": nueva, "notas": notas, "copias": copias, "versiones": versiones, "medidas": medidas}
if __name__ == "__main__":
    pide = [x for x in sys.argv[1:] if not x.startswith("--")] or list(PARTES)
    with abrir() as pw:
        for x in pide:
            PARTES[x](pw)
    sys.exit(terminar())
