#!/usr/bin/env python3
# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
"""Prueba la app como la usaría una persona: en los tres idiomas, desde cero, con notas, con copias y con versiones nuevas.

    python3 pruebas/probar_app.py             todo
    python3 pruebas/probar_app.py copias      una parte: icono, idiomas, nueva, notas, grande, juntos, copias, versiones, medidas, red, modelo, zoom, ficha
    python3 pruebas/probar_app.py --fotos     deja además una foto de cada pantalla en pruebas/fotos
"""
import base64, io, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from base import App, RAIZ, abrir, malas, ok, semilla, terminar

MOTOR = int(re.search(r"^VERSION = (\d+)", (RAIZ / "motor" / "cerebro.py").read_text(encoding="utf-8"), re.M)[1])       # el motor que la app tiene que dejar instalado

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
        ok(a.doc("motor/cerebro")["version"] == MOTOR if "version" in a.doc("motor/cerebro") else "VERSION = " in a.doc("motor/cerebro")["texto"], f"[{l}] queda instalado el motor")
        ok(a.errores == [] and p.evaluate("()=>[...Idioma.faltan]") == [], f"[{l}] sin errores {a.errores[:3]}"); a.fin()
    a = App(pw, "es", datos={}); a.p.locator(".lenguas [lang=pt]").click(); a.esperar(700); ok("Qual é o seu nome" in a.texto(".hola h1"), "cambia el idioma en la bienvenida"); a.p.fill("#h-nombre", "Ana"); a.p.keyboard.press("Enter"); a.esperar(700)
    ok(a.doc("proyectos/nucleo")["lengua"] == "pt" and a.doc("proyectos/nucleo")["nombre"] == "Núcleo", "y ese es el que queda"); a.fin()
    a = App(pw, "en", datos={}, previo="window.__sinClaude=true"); a.esperar(4000); ok("Plant shop" in a.texto("#vista"), "quien abre la página de otro ve la muestra, en su idioma"); ok(a.errores == [], f"sin errores {a.errores[:3]}"); a.fin()
    d = semilla(pw, "es"); a = App(pw, "en", datos={**d, "proyectos/secreto": {"nombre": "Secreto", "orden": 9, "color": "azul"}}, previo="window.__manda=false"); a.esperar(1500)
    ok("Plant shop" in a.texto("#vista") and "Secreto" not in a.texto("body"), "y nunca las notas del dueño"); a.fin()


def icono(pw):
    """Instalada como programa, la app se pone su ícono. En el navegador ni lo carga."""
    a = App(pw, "es", datos=semilla(pw, "es"), previo="window.__programa=true"); a.esperar(800); u = a.p.evaluate("()=>window.__icono||''"); b = base64.b64decode(u.split(",")[-1])
    ok(u.startswith("data:image/png;base64,") and b[:8] == b"\x89PNG\r\n\x1a\n" and int.from_bytes(b[16:20], "big") == int.from_bytes(b[20:24], "big") == 256 and len(u) < 256 * 1024 and a.errores == [], f"como programa, se pone la C de cromo de ícono ({len(b)} bytes) {a.errores[:2]}"); a.fin()
    a = App(pw, "es", datos=semilla(pw, "es")); a.esperar(500); ok(a.p.evaluate("()=>window.ICONO===undefined&&window.__icono===undefined"), "en el navegador no carga el ícono"); a.fin()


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
        d = semilla(pw, l); ids = sorted(k.split("/")[1] for k in d if k.count("/") == 1 and k != "proyectos/nucleo")
        sueltos = [i for i in ids if not d[f"proyectos/{i}"].get("dentro")]; d[f"proyectos/{sueltos[1]}"]["dentro"] = sueltos[0]       # la muestra ya trae uno dentro de otro: aquí va uno más
        d["proyectos/nucleo"]["aspecto"] = {**(d["proyectos/nucleo"].get("aspecto") or {}), "grande": "arbol", "grandeLineas": "circuito"}       # la forma que eligió para el cerebro grande
        a = App(pw, l, datos=d); vista_personalizar(a); z = baja(a); a.fin(); nombres = zipfile.ZipFile(io.BytesIO(z)).namelist()
        ok(zipfile.ZipFile(io.BytesIO(z)).testzip() is None and "Cloudflow/cloudflow.json" in nombres and f"Cloudflow/{SI[l]}/MEMORY.md" in nombres, f"[{l}] baja un .zip sano, con una carpeta por cerebro")
        ok(any(x.startswith(f"Cloudflow/{SI[l]}/{ {'es': 'Diario', 'en': 'Diary', 'pt': 'Diário'}[l]}/") or "/diario/" in x for x in nombres), f"[{l}] el diario va en su idioma")
        b = App(pw, l, datos={}); trae(b, z, ".hola .nota-chica button, .hola .nota-chica a"); foto(b, f"{l}-traer"); sobra_espanol(b, l, "traer una copia"); b.p.locator("dialog .si").click(); b.esperar(1500); sobra_espanol(b, l, "copia traída"); foto(b, f"{l}-traida")
        x = b.todo(); ok("1.0.0" not in b.texto("#avisos"), f"[{l}] sin avisar de una versión que no cambió"); ok(notas_de(x) == notas_de(d), f"[{l}] en una app vacía quedan las mismas {len(notas_de(d))} notas, letra por letra")
        ok(all(x[k].get(c) == d[k].get(c) for k in d if k.count("/") == 1 for c in ("nombre", "color", "forma", "que_es")), f"[{l}] con sus colores y formas"); ok(all(x[k]["por"] == d[k]["por"] and x[k]["act"] == d[k]["act"] for k in d if "/notas/" in k), f"[{l}] y quién y cuándo escribió cada una")
        ok(sum(1 for i in ids if d[f"proyectos/{i}"].get("dentro")) == 2 and all(x[f"proyectos/{i}"].get("dentro") == d[f"proyectos/{i}"].get("dentro") for i in ids), f"[{l}] y los que iban dentro de otro siguen dentro del mismo")
        ok(((x["proyectos/nucleo"].get("aspecto") or {}).get("grande"), (x["proyectos/nucleo"].get("aspecto") or {}).get("grandeLineas")) == ("arbol", "circuito"), f"[{l}] y el cerebro grande llega con la forma que tenía")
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
            sale["cerebros"] = a.p.evaluate(CORTADOS); foto(a, f"{l}-{ancho}-cerebros")
            a.p.locator(".arriba .juego button").nth(1).click(); a.esperar(1500); a.p.locator(".rama summary").nth(1).click(); a.esperar(200); sale["cerebro grande"] = a.p.evaluate(CORTADOS); foto(a, f"{l}-{ancho}-grande")
            a.p.locator(".macro .abre").click(); a.esperar(900); sale["formas del cerebro grande"] = a.p.evaluate(CORTADOS); foto(a, f"{l}-{ancho}-formas-grande"); a.p.locator(".macro .abre").click(); a.esperar(300)
            a.p.fill("#q-todo", SI[l].split()[0]); a.esperar(500); sale["buscar en todos"] = a.p.evaluate(CORTADOS); a.p.fill("#q-todo", ""); a.p.locator(".arriba .juego button").nth(0).click(); a.esperar(900)
            boton(a, SI[l], "#vista"); a.esperar(600); sale["inicio"] = a.p.evaluate(CORTADOS); foto(a, f"{l}-{ancho}-inicio")
            for v in VISTAS[l][1 if ancho < 700 else 2:]:
                a.p.locator(f":is(#tabs,#irs) button:visible:has-text('{v}')").first.click(); a.esperar(700); sale[v] = a.p.evaluate(CORTADOS)
            a.p.locator(f":is(#tabs,#irs) button:visible:has-text('{VISTAS[l][0]}')").first.click(); a.esperar(400); vista_personalizar(a); sale["personalizar"] = a.p.evaluate(CORTADOS); foto(a, f"{l}-{ancho}-personalizar")
            a.fin(); b = App(pw, l, ancho, 740, datos={}, tactil=ancho < 700); sale["bienvenida"] = b.p.evaluate(CORTADOS); foto(b, f"{l}-{ancho}-hola"); b.fin()
            sale = {k: v for k, v in sale.items() if v}; ok(not sale, f"[{l}] a {ancho} px, letra ×{letra}: nada se corta {sale or ''}")


GRANDE = {"es": "Cerebro grande", "en": "Big brain", "pt": "Cérebro grande"}


def grande(pw):
    print("\nEl cerebro grande")
    for l in ("es", "en", "pt"):
        d = semilla(pw, l); ids = sorted(k.split("/")[1] for k in d if k.count("/") == 1 and k != "proyectos/nucleo")
        a = App(pw, l, datos=d); p = a.p; a.esperar(5600)
        ok(a.docs("indice/") == sorted("indice/" + i for i in ids + ["nucleo"]), f"[{l}] cada cerebro le pasa sus conceptos al grande, sin que nadie lo pida")
        primero = next(i for i in ids if d[f"proyectos/{i}"].get("orden") == 1); uno = a.doc("indice/" + primero); cs = json.loads(uno["conceptos"])
        suyas = [x["ruta"] for k, x in d.items() if k.startswith(f"proyectos/{primero}/notas/") and x["ruta"] != "MEMORY" and not x["ruta"].startswith(("diario/", "archivo/"))]
        ok(uno["v"] == 1 and uno["n"] == len(cs) == len(suyas) and sorted(c[0] for c in cs) == sorted(suyas) and all(len(c) == 6 for c in cs), f"[{l}] un concepto por nota, sin el resumen ni el diario")
        ok(any(c[2] for c in cs) and any(c[4] for c in cs) and "texto" not in json.dumps(uno), f"[{l}] con para qué sirve y sus palabras clave, sin los datos")
        ok(len(json.loads(a.doc("vistas/" + primero)["dibujo"])["n"][0]) == 4, f"[{l}] la galería sabe qué nota es cada punto")
        sobra_espanol(a, l, "la portada con buscador")
        con = next(c for c in cs if c[2]); nombre = con[0].split("/")[-1]
        p.fill("#q-todo", nombre); a.esperar(500); ok(a.texto(".hallado b") == nombre and SI[l] in a.texto(".hallado .de"), f"[{l}] el buscador de la portada dice en qué cerebro está cada cosa")
        sobra_espanol(a, l, "lo que encuentra"); foto(a, f"{l}-busca-todo")
        p.locator(".mas-hondo").click(); a.esperar(900); ok(p.locator(".hondo .hallado").count() > 0 and p.locator(".hondo mark").count() > 0, f"[{l}] y si se le pide, busca dentro de las notas de todos"); sobra_espanol(a, l, "dentro de las notas")
        p.fill("#q-todo", "zzqqzz"); a.esperar(1700); ok(p.locator(".hallado").count() == 0 and p.locator(".hondo .nota-chica").count() == 1, f"[{l}] lo que no está, no aparece"); sobra_espanol(a, l, "nada encontrado")
        p.fill("#q-todo", nombre); a.esperar(400); p.keyboard.press("Enter"); a.esperar(1500); ok(a.texto("#nota>h1") == nombre, f"[{l}] Enter abre la nota dentro de su cerebro")
        p.keyboard.press("Alt+c"); a.esperar(900); ok(p.input_value("#q-todo") == nombre and p.locator(".hallado").count() > 0, f"[{l}] al volver, la búsqueda sigue ahí")
        p.fill("#q-todo", ""); p.locator(f".arriba .juego button:has-text('{GRANDE[l]}')").click(); a.esperar(2600)
        ok(p.locator(".lamina-grande>canvas").count() == 1 and p.locator(".rama").count() == len(ids) + 1 and p.locator(".mosaico").count() == 0, f"[{l}] el cerebro grande muestra todos los cerebros y el Núcleo")
        sobra_espanol(a, l, "el cerebro grande"); foto(a, f"{l}-grande")
        fila = p.locator(f'.rama:has(summary b:text-is("{SI[l]}"))'); fila.locator("summary").click(); a.esperar(250)       # por su nombre exacto: otro cerebro puede nombrarlo en lo que es
        ok(fila.locator(".concepto").count() == len(cs) and nombre in fila.inner_text() and con[2] in fila.inner_text(), f"[{l}] y cada uno abre sus conceptos"); sobra_espanol(a, l, "el índice general")
        fila.locator(".concepto", has_text=nombre).first.click(); a.esperar(1500); ok(a.texto("#nota>h1") == nombre, f"[{l}] un concepto abre su nota")
        p.keyboard.press("Alt+c"); a.esperar(900); ok(p.locator(".macro").count() == 1 and p.locator(".rama[open]").count() == 1, f"[{l}] la portada recuerda cómo la dejaste")
        ok(sum(1 for o in p.evaluate("()=>window.__log") if o[1].startswith("indice/")) == len(ids) + 1, f"[{l}] el índice se escribe una vez por cerebro, no cada vez que se mira")
        ok(a.errores == [] and p.evaluate("()=>[...Idioma.faltan]") == [], f"[{l}] sin errores {a.errores[:3]}"); a.fin()
    # un cerebro dentro de otro
    a = App(pw, "es", datos=semilla(pw, "es")); p = a.p; a.esperar(5600); T = "proyectos/tesis/notas/"
    boton(a, "Pódcast del barrio", "#vista"); a.esperar(900); p.click("#proyecto"); p.click(".menu button:has-text('Cambiar nombre')"); a.esperar(300)
    ok(p.locator("#p-dentro option").count() == 5 and "Viaje al sur" in a.texto("#p-dentro") and "Feria de plantas" in a.texto("#p-dentro"), "al cambiar un cerebro se puede elegir dentro de cuál va")
    p.select_option("#p-dentro", "tesis"); p.click("dialog .si"); a.esperar(900)
    ok(a.doc("proyectos/podcast").get("dentro") == "tesis" and "Tesis" in a.texto(".sube"), "queda guardado, y arriba del nombre dice dentro de cuál va")
    ok("Va dentro de Tesis" in a.texto(".tablero"), "y que lo de ese cerebro también vale aquí")
    p.locator(".sube button").first.click(); a.esperar(1200); ok(a.texto(".dicho h1") == "Tesis" and "Pódcast del barrio" in a.texto(".adentro"), "desde ahí se sube al de arriba, que muestra los que lleva adentro")
    p.click("#proyecto"); p.click(".menu button:has-text('Cambiar nombre')"); a.esperar(300)
    ok("podcast" not in p.evaluate("()=>[...document.querySelectorAll('#p-dentro option')].map(o=>o.value)"), "un cerebro no puede ir dentro de uno que ya va dentro de él"); p.keyboard.press("Escape")
    a.claude("proyectos/viaje", {**a.doc("proyectos/viaje"), "dentro": "podcast"}); p.keyboard.press("Alt+c"); a.esperar(1500)
    ok("En Tesis" in a.texto(".cer:has-text('Pódcast del barrio')") and "En Pódcast del barrio" in a.texto(".cer:has-text('Viaje al sur')"), "en el mosaico cada carta dice dentro de cuál va, también si lo cambió Claude")
    orden = [x.strip().split("\n")[-1] for x in p.locator(".otros .cer b").all_inner_texts()]; ok(orden.index("Pódcast del barrio") + 1 == orden.index("Viaje al sur"), f"y los de adentro van después del suyo {orden}")
    p.locator(".arriba .juego button:has-text('Cerebro grande')").click(); a.esperar(2500)
    hondos = p.evaluate("()=>[...document.querySelectorAll('.rama')].map(e=>[e.querySelector('b').textContent,+e.style.getPropertyValue('--hondo')])")
    ok(dict(map(tuple, hondos)) == {"Núcleo": 0, "Tienda de plantas": 0, "Feria de plantas": 1, "Tesis": 0, "Pódcast del barrio": 1, "Viaje al sur": 2}, f"el índice general los muestra uno dentro de otro {hondos}")
    p.fill("#q-todo", "ruta"); a.esperar(500); ok("Tesis › Pódcast del barrio › Viaje al sur" in a.texto(".hallado .de"), "y la búsqueda dice toda la familia")
    p.fill("#q-todo", ""); p.locator(".indice .nuevo").click(); a.esperar(300); p.fill("#p-nombre", "Capítulo uno"); p.select_option("#p-dentro", "tesis"); p.click("dialog .si"); a.esperar(1500)
    ok(a.doc("proyectos/capitulo-uno").get("dentro") == "tesis" and "Tesis" in a.texto(".sube"), "un cerebro nuevo puede nacer dentro de otro")
    # el índice se mantiene solo
    antes = a.doc("indice/tesis")
    p.keyboard.press("Alt+c"); a.esperar(900); k = next(k for k in a.docs(T) if not k.endswith("/memory")); nota = a.doc(k)
    a.claude(k, {**nota, "texto": nota["texto"] + "\n\n## Ballenas\n\n- Las ballenas jorobadas cantan. Las ballenas azules no tanto.\n", "act": "2099-01-01T00:00:00.000Z", "por": "Claude"}); a.esperar(1800)
    ok("Ballenas" in a.doc("indice/tesis")["conceptos"] and a.doc("indice/tesis") != antes, "si Claude cambia una nota con la app abierta, el índice se pone al día")
    p.fill("#q-todo", "ballenas"); a.esperar(500); ok(a.texto(".hallado b") == nota["ruta"].split("/")[-1], "y la portada ya lo encuentra")
    a.claude("indice/tesis", {"v": 2, "n": 0, "conceptos": "[]"}); a.claude(k, {**nota, "texto": nota["texto"] + "\n- Otra cosa sobre focas.\n", "act": "2099-01-02T00:00:00.000Z", "por": "Claude"}); a.esperar(1800)
    ok(a.doc("indice/tesis")["v"] == 2, "el índice que escribió una app más nueva no se pisa")
    a.claude("proyectos/podcast", {**a.doc("proyectos/podcast"), "dentro": "viaje"}); a.esperar(900)       # un círculo mal guardado: Pódcast dentro de Viaje y Viaje dentro de Pódcast
    ok(p.locator(".rama").count() == 7 and a.errores == [], f"un círculo mal guardado no cuelga la app ni esconde cerebros {a.errores[:3]}"); a.fin()
    # quien mira la app de otra persona ve la muestra, también con su cerebro grande, y en la base del dueño no se escribe nada
    a = App(pw, "en", datos=semilla(pw, "es"), previo="window.__manda=false;localStorage.setItem('cerebro:portada', JSON.stringify('grande'))"); a.esperar(7500)
    ok(a.p.locator(".lamina-grande>canvas").count() == 1 and a.p.locator(".rama").count() >= 5 and "concepts" in a.texto(".indice") and "Reading" not in a.texto(".indice"), "la muestra también trae su cerebro grande, con su índice")
    a.p.fill("#q-todo", "shipping"); a.esperar(600); ok(a.p.locator(".hallado").count() > 0 and "Plant shop" in a.texto(".hallazgos"), "y su buscador")
    ok(a.p.evaluate("()=>window.__log") == [] and a.docs("indice/") == [] and a.errores == [], f"y la visita no escribe nada en la base del dueño {a.errores[:3]}"); a.fin()
    # con menos movimiento, el cerebro grande no gira, y al buscar se vuelve de una vez hacia lo encontrado
    a = App(pw, "es", datos=semilla(pw, "es"), previo="localStorage.setItem('cerebro:portada', JSON.stringify('grande'))"); a.p.emulate_media(reduced_motion="reduce"); a.p.reload(); a.esperar(6500)
    uno = a.p.locator(".lamina-grande>canvas").screenshot(); a.esperar(1500); dos = a.p.locator(".lamina-grande>canvas").screenshot(); ok(uno == dos, "con menos movimiento, el cerebro grande se queda quieto")
    a.p.fill("#q-todo", "riego"); a.esperar(700); ok(a.p.locator(".hallado").count() > 0 and a.p.locator(".lamina-grande>canvas").screenshot() != dos and a.errores == [], f"y al buscar marca lo encontrado {a.errores[:3]}"); a.fin()
    # en teléfono
    a = App(pw, "es", 390, 780, datos=semilla(pw, "es"), tactil=True, previo="localStorage.setItem('cerebro:portada', JSON.stringify('grande'))"); a.esperar(5600)
    ok(a.p.evaluate(CORTADOS) == [] or not a.p.evaluate(CORTADOS), f"en teléfono el cerebro grande no corta nada {a.p.evaluate(CORTADOS) or ''}"); foto(a, "es-390-grande")
    ok(a.errores == [], f"sin errores en teléfono {a.errores[:3]}"); a.fin()
    forma_del_grande(pw)


FORMAS = ["red", "cerebro", "capas", "cortes", "malla", "nube", "neurona", "arbol", "circulo", "arcos"]
PINTADOS = "()=>[...document.querySelectorAll('.macro button.forma canvas')].map(c=>{const g=c.getContext('2d').getImageData(0,0,c.width,c.height).data;for(let i=3;i<g.length;i+=4)if(g[i])return 1;return 0})"


def forma_del_grande(pw):
    """Al cerebro grande se le cambia la forma igual que a un cerebro, y lo elegido va con el aspecto de la persona."""
    grande_puesto = "localStorage.setItem('cerebro:portada', JSON.stringify('grande'))"
    d = semilla(pw, "es"); d["proyectos/nucleo"]["aspecto"] = {"modo": "claro", "titulo": "Mi cabeza"}; a = App(pw, "es", datos=d, previo=grande_puesto); p = a.p; a.esperar(5600)
    lam, dib, panel = p.locator(".lamina-grande"), p.locator(".lamina-grande>canvas"), p.locator(".macro .formas")
    ok(lam.get_attribute("data-forma") == "cerebro" and panel.is_hidden() and p.locator(".macro .abre").get_attribute("aria-expanded") == "false", "el cerebro grande parte como un cerebro, con las formas guardadas")
    p.locator(".macro .abre").click(); a.esperar(2200)
    ok(panel.is_visible() and [b.get_attribute("data-forma") for b in p.locator(".macro button.forma").all()] == FORMAS and p.locator(".macro .tipos [data-lineas]").count() == 5, "el botón «Forma» muestra las diez formas y los cinco tipos de línea")
    ok(p.locator(".macro button.forma[aria-pressed=true]").get_attribute("data-forma") == "cerebro" and p.locator(".macro .tipos [aria-pressed=true]").get_attribute("data-lineas") == "curvas", "y marca lo que está puesto")
    ok(p.evaluate(PINTADOS) == [1] * 10, f"cada forma se ve en chico, dibujada con los cerebros de la persona {p.evaluate(PINTADOS)}")
    antes = dib.screenshot(); p.locator(".macro button.forma[data-forma=arbol]").click(); a.esperar(2100); n = a.doc("proyectos/nucleo")["aspecto"]
    ok((n.get("grande"), n.get("grandeLineas")) == ("arbol", "curvas") and lam.get_attribute("data-forma") == "arbol" and dib.screenshot() != antes, "al elegir otra, el dibujo cambia y queda guardada con el aspecto de la persona")
    ok((n.get("modo"), n.get("titulo")) == ("claro", "Mi cabeza") and [x for x in p.evaluate("()=>window.__log") if "/notas/" in x[1]] == [], "sin tocar lo demás que había elegido ni ninguna nota")
    p.locator(".macro .tipos [data-lineas=circuito]").click(); a.esperar(1300); n = a.doc("proyectos/nucleo")["aspecto"]
    ok((n.get("grande"), n.get("grandeLineas")) == ("arbol", "circuito") and p.locator(".macro .tipos [aria-pressed=true]").get_attribute("data-lineas") == "circuito" and panel.is_visible(), "las líneas se cambian aparte, y el panel sigue abierto mientras se elige")
    fotos_ = {}
    for f in FORMAS:
        p.locator(f".macro button.forma[data-forma={f}]").click(); a.esperar(1300); fotos_[f] = dib.screenshot()
    ok(len(set(fotos_.values())) == 10 and a.errores == [], f"las diez formas se dibujan, cada una distinta, sin errores {a.errores[:3]}")
    ok(a.doc("proyectos/nucleo")["aspecto"].get("grande") == "arcos" and p.locator(".macro .tipos [aria-pressed=true]").get_attribute("data-lineas") == "curvas", "y cada forma trae sus líneas de siempre")
    # buscar sigue marcando lo encontrado, con cualquier forma
    quieta = dib.screenshot(); p.fill("#q-todo", "riego"); a.esperar(900); ok(p.locator(".hallado").count() > 0 and dib.screenshot() != quieta and a.errores == [], "con otra forma, buscar sigue marcando lo encontrado"); p.fill("#q-todo", ""); a.esperar(300)
    # desde otro aparato o desde un chat
    nuc = a.doc("proyectos/nucleo"); a.claude("proyectos/nucleo", {**nuc, "aspecto": {**nuc["aspecto"], "grande": "circulo", "grandeLineas": "fibras"}}); a.esperar(1200)
    ok(lam.get_attribute("data-forma") == "circulo" and lam.get_attribute("data-lineas") == "fibras" and p.locator(".macro button.forma[aria-pressed=true]").get_attribute("data-forma") == "circulo" and panel.is_visible(), "si se cambia desde otro aparato o desde un chat, aquí cambia sola, sin cerrar el panel")
    a.claude("proyectos/nucleo", {**nuc, "aspecto": {**nuc["aspecto"], "grande": "estrella", "grandeLineas": 7}}); a.esperar(1200)
    ok((lam.get_attribute("data-forma"), lam.get_attribute("data-lineas")) == ("cerebro", "curvas") and a.errores == [], "una forma que no existe no rompe nada: se ve como un cerebro")
    p.locator(".macro .cerrar").click(); a.esperar(500); ok(panel.is_hidden() and p.locator(".macro .abre").get_attribute("aria-expanded") == "false", "«Listo» guarda el panel"); a.fin()
    # al abrir de nuevo, o en otro aparato, sigue con la forma elegida; «Personalizar» dibuja todos los cerebros con esa forma, y «Volver al original» la devuelve
    d = semilla(pw, "es"); d["proyectos/nucleo"]["aspecto"] = {"grande": "neurona", "grandeLineas": "punteadas"}; a = App(pw, "es", datos=d, previo=grande_puesto); p = a.p; a.esperar(5600)
    lam = p.locator(".lamina-grande"); ok((lam.get_attribute("data-forma"), lam.get_attribute("data-lineas")) == ("neurona", "punteadas") and a.errores == [], "al abrir la app de nuevo, el cerebro grande sigue con la forma elegida")
    p.locator("#gusto").click(); a.esperar(1500); ok(p.locator(".gusto .tu canvas").count() == 1 and a.errores == [], f"«Personalizar» se abre con esa forma {a.errores[:3]}")
    p.locator(".a-medida button", has_text="Volver al original").click(); a.esperar(1400); n = a.doc("proyectos/nucleo")["aspecto"]
    ok((n.get("grande"), n.get("grandeLineas")) == ("cerebro", "curvas"), "«Volver al original» deja el cerebro grande como un cerebro")
    p.locator("#avisos button", has_text="Deshacer").click(); a.esperar(1400); n = a.doc("proyectos/nucleo")["aspecto"]
    ok((n.get("grande"), n.get("grandeLineas")) == ("neurona", "punteadas") and a.errores == [], "y «Deshacer» devuelve la que tenía"); a.fin()
    # en teléfono, con el panel abierto, nada se corta
    a = App(pw, "es", 390, 780, datos=semilla(pw, "es"), tactil=True, previo=grande_puesto); a.esperar(5600); a.p.locator(".macro .abre").click(); a.esperar(1800)
    ok(not a.p.evaluate(CORTADOS) and a.p.locator(".macro .formas").is_visible(), f"en teléfono las formas del cerebro grande no cortan nada {a.p.evaluate(CORTADOS) or ''}"); foto(a, "es-390-formas-grande")
    a.p.locator(".macro button.forma[data-forma=arbol]").scroll_into_view_if_needed(); a.p.locator(".macro button.forma[data-forma=arbol]").click(); a.esperar(1900)
    ok(a.doc("proyectos/nucleo")["aspecto"].get("grande") == "arbol" and a.errores == [], f"y se elige con el dedo {a.errores[:3]}"); foto(a, "es-390-grande-arbol"); a.fin()


class Chat:
    """Lo que hace Claude en un chat, con el motor de verdad: pide colecciones a la app, corre órdenes y escribe lo que «llevar» prepara."""

    def __init__(s, a):
        s.a, s.tmp = a, Path(tempfile.mkdtemp()).resolve(); (s.tmp / "res").mkdir()

    def C(s, *orden):
        r = subprocess.run([sys.executable, str(RAIZ / "motor" / "cerebro.py"), *orden], capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "CEREBRO_RAIZ": str(s.tmp / "cerebro"), "CEREBRO_RESULTADOS": str(s.tmp / "res"), "CEREBRO_SIN_RED": "1", "PYTHONIOENCODING": "utf-8"})
        return r.stdout + r.stderr

    def pide(s, *colecciones):
        """db_query con as_file: un archivo por colección. Si viene vacía, no deja archivo."""
        for f in (s.tmp / "res").glob("*"):
            f.unlink()
        for col in colecciones:
            docs = s.a.p.evaluate("c=>window.__volcar(c)", col)
            if docs:
                (s.tmp / "res" / (col.replace("/", "_") + ".txt")).write_text("\n".join(json.dumps({"notice": "datos", **d}, ensure_ascii=False) for d in docs), encoding="utf-8")
        return s.C("traer")

    def lleva(s, *mas):
        """db_write_files con lo que prepara «llevar». Devuelve cuántos documentos escribió, o el que había cambiado."""
        sale = s.C("llevar", *mas); ops = [o for l in sale.splitlines() if l.startswith("[") for o in json.loads(l)]
        if not ops:
            return sale.strip()
        r = s.a.p.evaluate("o=>window.__lleva(o)", [{"path": o["path"], "ifVersion": o.get("ifVersion"), "data": json.loads(Path(o["file_path"]).read_text(encoding="utf-8"))} for o in ops])
        if "listo" in r:
            s.C("llevado"); return [o["path"] for o in ops]
        return r["cambio"]

    def fin(s):
        shutil.rmtree(s.tmp, ignore_errors=True)


def juntos(pw):
    print("\nLa app y el motor, juntos")
    escritos = lambda a, col: [o[1] for o in a.p.evaluate("()=>window.__log") if o[1].startswith(col)]
    for l in ("es", "en", "pt"):
        d = semilla(pw, l); ids = sorted(k.split("/")[1] for k in d if k.count("/") == 1 and k != "proyectos/nucleo")
        (uno, dos), (hijo, padre) = [i for i in ids if not d[f"proyectos/{i}"].get("dentro")][:2], next((i, d[f"proyectos/{i}"]["dentro"]) for i in ids if d[f"proyectos/{i}"].get("dentro"))
        N = lambda i: d[f"proyectos/{i}"]["nombre"]
        a = App(pw, l, datos=d); a.esperar(5600); c = Chat(a); todas = ["proyectos", "indice", "proyectos/nucleo/notas", *[f"proyectos/{i}/notas" for i in ids]]
        ok(str(len(ids) + 1) in c.pide(*todas).split("índice de ")[-1][:3], f"[{l}] el motor trae el índice que armó la app")
        ok("No hay nada que llevar" in str(c.lleva()), f"[{l}] y con las mismas notas arma el mismo: no tiene nada que corregir")
        # el cerebro de la muestra que va dentro de otro le llega al motor con su familia
        t = c.C("macro"); ok(f"\n- **{N(padre)}**" in t and f"\n  - **{N(hijo)}**" in t and t.index(N(padre)) < t.index(N(hijo)), f"[{l}] el motor ve la familia que trae la app")
        t = c.C("cargar", hijo); regla = next(x for x in d[f"proyectos/{padre}/notas/memory"]["texto"].split("\n") if x.startswith("- ") and x in d[f"proyectos/{padre}/notas/memory"]["texto"].split("## ")[3])
        ok(f"## Va dentro de {N(padre)}" in t and regla in t, f"[{l}] al cargar el de adentro, también valen las reglas del de arriba")
        ok(f"{N(padre)} › {N(hijo)}" in c.C("donde", d[f"proyectos/{hijo}/notas/memory"]["texto"].split("[[")[1].split("]]")[0]), f"[{l}] y «donde» dice por dónde se llega")
        # Claude guarda: el índice que escribe el motor es el mismo que armaría la app, así que la app no lo vuelve a escribir
        c.C("cargar", uno); antes = len(escritos(a, "indice/")); nota = {"es": "Faros", "en": "Lighthouses", "pt": "Faróis"}[l]
        c.C("guardar", uno, nota, "--texto", {"es": "Los faros del sur se visitan en marzo. Los faros del norte, en mayo.", "en": "The southern lighthouses are visited in March. The northern lighthouses, in May.", "pt": "Os faróis do sul se visitam em março. Os faróis do norte, em maio."}[l], "--indice", "x")
        r = c.lleva(); ok(isinstance(r, list) and f"indice/{uno}" in r and any(x.startswith(f"proyectos/{uno}/notas/") for x in r), f"[{l}] al guardar, el motor manda la nota y el índice de ese cerebro {r if not isinstance(r, list) else ''}")
        a.esperar(2600); ok(len(escritos(a, "indice/")) == antes and nota in a.doc(f"indice/{uno}")["conceptos"], f"[{l}] la app ve el cambio y no reescribe el índice: los dos dicen lo mismo")
        a.p.fill("#q-todo", nota); a.esperar(500); ok(a.texto(".hallado b") == nota, f"[{l}] y la portada ya encuentra lo que guardó Claude"); a.p.fill("#q-todo", "")
        # la persona escribe en la app mientras Claude trabaja: el índice cambia de versión, y el motor sale del paso sin perder nada
        k = next(x for x in a.docs(f"proyectos/{uno}/notas/") if not x.endswith("/memory") and "diario" not in x and a.doc(x)["ruta"] != nota); n = a.doc(k)       # otra nota que la que guarda Claude
        a.p.evaluate("([p,d])=>claude.use('db').then(b=>b.doc(p).set({...d,act:new Date().toISOString()}))", [k, {**n, "texto": n["texto"] + "\n- Un dato nuevo sobre murciélagos escrito en la app.\n", "por": "Ana"}]); a.esperar(2600)
        ok(len(escritos(a, f"indice/{uno}")) == 2, f"[{l}] si la persona cambia una nota en la app, la app pone al día el índice")
        c.C("guardar", uno, nota, "--texto", {"es": "Los faros se pintan cada dos años.", "en": "The lighthouses are painted every two years.", "pt": "Os faróis são pintados a cada dois anos."}[l])
        r = c.lleva(); ok(isinstance(r, str) and (r == k or r == f"indice/{uno}"), f"[{l}] el motor nota que algo cambió y no escribe nada encima ({r})")
        c.pide(f"proyectos/{uno}/notas", "indice"); r = c.lleva(); ok(isinstance(r, list) and f"indice/{uno}" in r, f"[{l}] trae lo nuevo, y entonces sí guarda {r if not isinstance(r, list) else ''}")
        a.esperar(2600); n2 = a.doc(k); ok("murciélagos" in n2["texto"] and len(escritos(a, f"indice/{uno}")) == 2, f"[{l}] lo que escribió la persona sigue ahí, y la app tampoco reescribe este índice")
        c.pide(*todas); ok("No hay nada que llevar" in str(c.lleva()), f"[{l}] al final los dos tienen lo mismo")
        # el atajo: si lo único que cambió fue el índice, el motor guarda sin él, la app lo pone al día y ese chat no vuelve a chocar
        n = a.doc(k); a.p.evaluate("([p,d])=>claude.use('db').then(b=>b.doc(p).set({...d,act:new Date().toISOString()}))", [k, {**n, "texto": n["texto"] + "\n- Otro dato sobre luciérnagas escrito en la app.\n", "por": "Ana"}]); a.esperar(2600)
        c.C("guardar", uno, nota, "--texto", {"es": "Los faros tienen guardián hasta abril.", "en": "The lighthouses have a keeper until April.", "pt": "Os faróis têm guardião até abril."}[l])
        r = c.lleva(); ok(r == f"indice/{uno}", f"[{l}] si solo cambió el índice, el motor lo dice ({r})")
        r = c.lleva("--sin-indice"); ok(isinstance(r, list) and r and not any(x.startswith("indice/") for x in r), f"[{l}] con «llevar --sin-indice» guarda sus notas y deja el índice a la app {r if not isinstance(r, list) else ''}")
        a.esperar(2600); van = len(escritos(a, f"indice/{uno}")); ok(van == 4, f"[{l}] y la app lo pone al día sola ({van})")
        c.C("guardar", uno, nota, "--texto", {"es": "Los faros cierran con viento fuerte.", "en": "The lighthouses close in strong wind.", "pt": "Os faróis fecham com vento forte."}[l])
        r = c.lleva(); ok(isinstance(r, list) and r and not any(x.startswith("indice/") for x in r), f"[{l}] ese chat sigue guardando sin volver a chocar {r if not isinstance(r, list) else ''}")
        a.esperar(2600); ok(len(escritos(a, f"indice/{uno}")) == 5, f"[{l}] la app sigue poniendo al día ese índice ({len(escritos(a, f'indice/{uno}'))})")
        c.pide(*todas); ok("No hay nada que llevar" in str(c.lleva()), f"[{l}] y cuando vuelve a pedir el índice, otra vez tienen lo mismo"); van = len(escritos(a, "indice/"))
        # familias: lo que hace el motor se ve en la app
        ok("Falta «llevar»" in c.C("mover", dos, "--dentro", uno), f"[{l}] el motor mete un cerebro dentro de otro"); r = c.lleva()
        a.esperar(900); ok(a.doc(f"proyectos/{dos}").get("dentro") == uno and d[f"proyectos/{uno}"]["nombre"] in a.texto(f".cer:has-text('{d[f'proyectos/{dos}']['nombre']}') .entra span"), f"[{l}] y la app lo muestra en su carta {r if not isinstance(r, list) else ''}")
        c.C("nuevo", "Zeta Nueve", "--que-es", "x", "--dentro", dos); r = c.lleva(); a.esperar(1200)
        ok(a.doc("proyectos/zeta-nueve").get("dentro") == dos and a.doc("indice/zeta-nueve") == {"v": 1, "n": 0, "conceptos": "[]"}, f"[{l}] un cerebro que crea Claude dentro de otro llega con su índice {r if not isinstance(r, list) else ''}")
        a.esperar(2600); ok(len(escritos(a, "indice/")) == van and a.errores == [], f"[{l}] y la app no vuelve a escribir ningún índice que ya está bien {a.errores[:3]}")
        t = c.C("macro"); ok(f"\n    - **Zeta Nueve**" in t and t.index(f"**{N(uno)}**") < t.index(f"**{N(dos)}**") < t.index("Zeta Nueve"), f"[{l}] «macro» muestra la familia entera")
        ok(nota in c.C("donde", nota) and "murci" in c.C("buscar", uno, "murciélagos"), f"[{l}] «donde» y «buscar» encuentran lo de los dos")
        c.fin(); a.fin()


# para mirar dentro del mapa: guarda el último que escribió títulos y todo lo que escribió
ESPIA = """()=>{const s=Mapa.prototype.sueltos,e=Mapa.prototype.escribir;Mapa.prototype.sueltos=function(...a){this.__t=[];const r=s.apply(this,a);if(this.titulos){window.__red=this;window.__escritos=this.__t}return r};Mapa.prototype.escribir=function(t,...a){this.__t?.push(t);return e.call(this,t,...a)}}"""
# las islas de la red: cuántas hay, si alguna zona pisa a otra, si alguna nota quedó fuera de su zona o del lienzo, y dónde está cada nota
ISLAS = """()=>{const m=window.__red,gs=m.plan.gs,A=1.25,O=9;let pisan=0,fuera=0,afuera=0;for(let i=0;i<gs.length;i++)for(let j=i+1;j<gs.length;j++)if(Math.hypot(gs[i].hx-gs[j].hx,gs[i].hy-gs[j].hy)<gs[i].hr+gs[j].hr+2*O-.5)pisan++;
for(const n of m.nodos){if(Math.hypot(n.x/A-n.g.hx,n.y-n.g.hy)>n.g.hr-n.r+1)fuera++;if(n.px<4||n.py<4||n.px>m.w-4||n.py>m.h-4)afuera++}
const cj=m.cajas||[];let montados=0;for(let i=0;i<cj.length;i++)for(let j=i+1;j<cj.length;j++)if(cj[i][0]<cj[j][2]&&cj[i][2]>cj[j][0]&&cj[i][1]<cj[j][3]&&cj[i][3]>cj[j][1])montados++;
return{forma:m.forma,islas:gs.length,zonas:(m.plan.capas||[]).length,pisan,fuera,afuera,montados,k:m.k,escritos:window.__escritos,donde:Object.fromEntries(m.nodos.map(n=>[n.id,[Math.round(n.px),Math.round(n.py),n.grupo]]))}}"""


def red(pw):
    print("\nLa forma «Red»: cada carpeta en su zona")
    PID = "proyectos/tienda-de-plantas"; CARPETAS = ("Catálogo", "Venta", "Cuidados", "Redes")
    def datos(**mas):
        d = semilla(pw, "es"); d[PID] = {**d[PID], "forma": "red", "lineas": "rectas"}; d["proyectos/nucleo"] = {**d["proyectos/nucleo"], **mas}; return d
    def abre(ancho=1280, alto=800, **mas):
        a = App(pw, "es", ancho, alto, datos=datos(**mas), tactil=ancho < 700); a.p.evaluate(ESPIA); boton(a, SI["es"], "#vista"); a.esperar(900)
        a.p.locator(":is(#tabs,#irs) button:visible:has-text('Mapa')").first.click(); a.esperar(2600); return a
    a = abre(); p = a.p; r = p.evaluate(ISLAS); notas = len(r["donde"])
    ok(r["forma"] == "red" and r["islas"] == 5 and r["zonas"] == 5, f"cada carpeta es una isla con su zona, y las notas sueltas van en la suya ({r['islas']} islas, {r['zonas']} zonas)")
    ok(r["pisan"] == 0 and r["fuera"] == 0 and r["afuera"] == 0, f"ninguna zona pisa a otra y cada nota queda dentro de la suya {[r['pisan'], r['fuera'], r['afuera']]}")
    ok(all(c in r["escritos"] for c in CARPETAS) and r["montados"] == 0, f"cada carpeta lleva su título y ningún texto se monta sobre otro {r['escritos'][:6]}")
    ok(len(r["escritos"]) >= 4 + notas - 1, f"caben los nombres de las notas ({len(r['escritos']) - 4} de {notas})")
    # arrastrar una nota: se mueve su isla, las demás se quedan quietas, y al soltarla vuelve a su zona
    caja = p.locator(".mapa>canvas").bounding_box(); quien = next(k for k, v in r["donde"].items() if v[2] == "Catálogo"); x, y = caja["x"] + r["donde"][quien][0], caja["y"] + r["donde"][quien][1]
    p.mouse.move(x, y); p.mouse.down(); p.mouse.move(x + 30, y + 20, steps=4); p.mouse.move(x + 170, y + 120, steps=10); a.esperar(500); m = p.evaluate(ISLAS)
    ok(abs(m["donde"][quien][0] - r["donde"][quien][0] - 170) < 14 and abs(m["donde"][quien][1] - r["donde"][quien][1] - 120) < 14, "una nota se puede arrastrar")
    ok(all(m["donde"][k][:2] == v[:2] for k, v in r["donde"].items() if v[2] != "Catálogo"), "y mientras tanto las otras carpetas no se mueven")
    p.mouse.up(); p.mouse.move(caja["x"] + 8, caja["y"] + caja["height"] - 8); a.esperar(3200); f = p.evaluate(ISLAS)
    ok(f["fuera"] == 0 and f["pisan"] == 0 and all(f["donde"][k][:2] == v[:2] for k, v in r["donde"].items() if v[2] != "Catálogo"), f"al soltarla vuelve a su zona {[f['fuera'], f['pisan']]}")
    # otra forma y de vuelta: las notas siguen donde estaban, con sus títulos
    p.locator(".mapa button.forma[data-forma=arbol]").click(); a.esperar(1800); p.locator(".mapa button.forma[data-forma=red]").click(); a.esperar(2200); v = p.evaluate(ISLAS)
    ok(v["forma"] == "red" and v["donde"] == f["donde"] and all(c in v["escritos"] for c in CARPETAS), "pasa a otra forma y vuelve: todo sigue en su sitio")
    boton(a, "Lo reciente", ".mapa"); a.esperar(1200); v2 = p.evaluate(ISLAS); ok(v2["donde"] == v["donde"] and v2["zonas"] == 5, "«Lo reciente» cambia los colores, no el orden")
    # la ventana cambia de proporción: reparte de nuevo, sin pisarse y sin salirse
    p.set_viewport_size({"width": 900, "height": 1000}); a.esperar(2200); t = p.evaluate(ISLAS)
    ok(t["pisan"] == 0 and t["fuera"] == 0 and t["afuera"] == 0 and t["donde"] != v["donde"] and t["montados"] == 0, f"en una ventana más alta se reparte de nuevo {[t['pisan'], t['fuera'], t['afuera'], t['montados']]}")
    ok(a.errores == [], f"sin errores {a.errores[:3]}"); a.fin()
    b = abre(); ok(b.p.evaluate(ISLAS)["donde"] == r["donde"], "el dibujo sale igual cada vez que se abre"); b.fin()
    # teléfono
    c = abre(390, 740); t = c.p.evaluate(ISLAS); ok(t["islas"] == 5 and t["pisan"] == 0 and t["fuera"] == 0 and t["afuera"] == 0 and t["montados"] == 0 and c.errores == [], f"en teléfono tampoco se pisan ni se salen {[t['pisan'], t['fuera'], t['afuera'], t['montados']]} {c.errores[:2]}")
    ok(sum(x in t["escritos"] for x in CARPETAS) >= 3, f"y los títulos de las carpetas se leen {t['escritos'][:5]}"); c.fin()
    # el cerebro grande, en la portada: una isla por cerebro, con su nombre
    for ancho in (1280, 390):
        g = App(pw, "es", ancho, 800, datos=datos(aspecto={"grande": "red", "grandeLineas": "rectas"}), tactil=ancho < 700); g.p.evaluate(ESPIA); g.p.locator(".arriba .juego button").nth(1).click(); g.esperar(2800); t = g.p.evaluate(ISLAS)
        ok(t["forma"] == "red" and t["islas"] >= 5 and t["zonas"] == t["islas"] and t["pisan"] == 0 and t["fuera"] == 0 and t["montados"] == 0 and g.errores == [], f"a {ancho} px el cerebro grande en «Red» pone cada cerebro en su isla {[t['islas'], t['pisan'], t['fuera'], t['montados']]} {g.errores[:2]}")
        if ancho > 700:
            ok(SI["es"] in t["escritos"], f"con el nombre de cada cerebro {t['escritos'][:4]}")
        g.fin()
    # un cerebro sin carpetas: una sola isla, sin zona de color
    d = datos(); sin = next(k.split("/")[1] for k, x in d.items() if k.count("/") == 1 and k != "proyectos/nucleo" and x.get("forma") and all("/" not in n["ruta"] for q, n in d.items() if q.startswith(k + "/notas/")))
    d["proyectos/" + sin] = {**d["proyectos/" + sin], "forma": "red"}; s = App(pw, "es", 1280, 800, datos=d); s.p.evaluate(ESPIA); boton(s, d["proyectos/" + sin]["nombre"], "#vista"); s.esperar(900)
    s.p.locator("#irs button:has-text('Mapa')").click(); s.esperar(2600); t = s.p.evaluate(ISLAS)
    ok(t["islas"] == 1 and t["zonas"] == 0 and t["fuera"] == 0 and t["afuera"] == 0 and s.errores == [], f"un cerebro sin carpetas queda como una sola red, sin zonas {[t['islas'], t['zonas'], t['fuera']]} {s.errores[:2]}"); s.fin()


def modelo(pw):
    print("\nEl modelo que basta")
    N = "proyectos/nucleo"; ME = {"es": "Haiku", "en": "Haiku", "pt": "Haiku"}
    for l in ("es", "en", "pt"):
        a = App(pw, l, datos=semilla(pw, l), previo="window.__peso='liviano'"); p = a.p; boton(a, SI[l], "#vista"); a.esperar(900)
        p.fill("#tarea", {"es": "Cambia el precio en la nota", "en": "Change the price in the note", "pt": "Mude o preço na nota"}[l]); p.keyboard.press("Enter"); a.esperar(500)
        ok(a.texto(".veredicto .cual b") == ME[l] and p.evaluate("()=>window.__pesado.op.modelTier") == "quick", f"[{l}] lo pesa el modelo más chico y dice cuál basta")
        sobra_espanol(a, l, "qué modelo basta"); foto(a, f"{l}-modelo"); from urllib.parse import unquote
        u = unquote(p.get_attribute(".veredicto a.chat", "href")); ok(u.startswith("https://claude.ai/new?q=") and SI[l] in u and "Haiku" in u, f"[{l}] el chat queda listo, con el cerebro, el trabajo y el modelo")
        ok(p.evaluate("()=>[...Idioma.faltan]") == [] and a.errores == [], f"[{l}] sin errores {a.errores[:2]}"); vista_personalizar(a); sobra_espanol(a, l, "elegir modelo"); a.fin()
    a = App(pw, "es", datos=semilla(pw, "es"), previo="window.__peso='pesado'"); p = a.p; boton(a, SI["es"], "#vista"); a.esperar(900)
    p.fill("#tarea", "Una tienda en línea completa"); p.click(".quehacer form button"); a.esperar(500); ok(a.texto(".veredicto .cual b") == "Opus", "lo difícil va al modelo grande")
    p.locator(".veredicto label:has-text('Medio')").click(); a.esperar(150); ok(a.texto(".veredicto .cual b") == "Sonnet" and "Sonnet" in p.get_attribute(".veredicto a.chat", "href"), "si no está de acuerdo, cambia el peso con un toque")
    n = a.doc(N); a.claude(N, {**n, "persona": {**n["persona"], "tono": "cercano"}}); a.esperar(700); ok(p.input_value("#tarea") == "Una tienda en línea completa" and a.texto(".veredicto .cual b") == "Sonnet", "lo escrito no se pierde si algo cambia desde un chat")
    p.fill("#tarea", "Otra cosa"); a.esperar(100); ok(p.locator(".veredicto").is_hidden(), "al escribir otra cosa, el resultado de antes se va")
    p.evaluate("()=>{delete window.__peso;window.__peso=undefined}"); p.fill("#tarea", "Quiero armar un juego desde cero"); p.keyboard.press("Enter"); a.esperar(500); ok(a.texto(".veredicto .cual b") == "Opus", "sin permiso o sin cuota, lo pesa igual por las palabras")
    p.evaluate("()=>{window.__peso='<b>raro'}"); p.fill("#tarea", "Cambia una palabra del texto"); p.keyboard.press("Enter"); a.esperar(500); ok(a.texto(".veredicto .cual b") == "Haiku", "una respuesta rara de Claude no se usa")
    # preguntar
    p.locator("#irs button:has-text('Preguntar')").click(); a.esperar(400); nivel = lambda: p.evaluate("()=>window.__pedido.op.modelTier")
    p.fill("#pregunta", "¿Cuánto cuesta el despacho?"); p.keyboard.press("Enter"); a.esperar(500); ok(nivel() == "default" and "todos los días" in a.texto(".tras"), "buscar un dato va al modelo de todos los días, y lo dice")
    p.click(".piensa"); a.esperar(500); ok(nivel() == "complex" and p.locator(".hilo .yo").count() == 1 and "más capaz" in a.texto(".tras") and p.locator(".piensa").count() == 0, "«Pensarlo más» la vuelve a hacer con el más capaz, sin repetirla en la charla")
    p.fill("#pregunta", "Compara las dos cajas y dime cuál me conviene"); p.keyboard.press("Enter"); a.esperar(500); ok(nivel() == "complex", "una pregunta que pide pensar va sola al más capaz")
    # personalizar
    vista_personalizar(a); p.select_option("#modelo-liviano", "sonnet"); p.locator("#g-modelo label:has-text('Que solo me avise')").click(); a.esperar(900); q = a.doc(N)["persona"]
    ok(q["modeloLiviano"] == "sonnet" and q["modelo"] == "avisa" and q["nombre"] == n["persona"]["nombre"], "lo elegido se guarda sin tocar lo demás")
    p.locator("#g-modelo label:has-text('No usarlo')").click(); a.esperar(800); ok(p.locator(".pesos").is_hidden(), "apagado, la tabla se esconde"); p.locator("#cerebros").click(); a.esperar(500); boton(a, SI["es"], "#vista"); a.esperar(800); ok(p.locator("#tarea").count() == 0, "y la caja del inicio también")
    p.locator("#irs button:has-text('Preguntar')").click(); a.esperar(400); p.fill("#pregunta", "Compara todo"); p.keyboard.press("Enter"); a.esperar(500); ok(nivel() is None and p.locator(".hilo>div:last-child .con").count() == 0, "y las preguntas van como antes")
    ok(not [k for k in a.docs("proyectos/tienda-de-plantas/versiones/")] and a.errores == [], f"nada de esto toca las notas {a.errores[:3]}"); a.fin()
    for l, ancho, letra in (("es", 360, 1.3), ("en", 360, 1.3), ("pt", 390, 1), ("pt", 1280, 1)):
        d = semilla(pw, l); a = App(pw, l, ancho, 760, datos=d, tactil=ancho < 700, previo="window.__peso='medio'"); a.p.evaluate("z=>document.documentElement.style.setProperty('--z',z)", str(letra)); boton(a, SI[l], "#vista"); a.esperar(800)
        a.p.fill("#tarea", "x " * 70); a.p.locator(".quehacer form button").click(); a.esperar(500); a.p.locator(".quehacer").scroll_into_view_if_needed(); c = a.p.evaluate(CORTADOS); foto(a, f"{l}-{ancho}-modelo")
        vista_personalizar(a); c2 = a.p.evaluate(CORTADOS); ok(not c and not c2 and a.errores == [], f"[{l}] a {ancho} px, letra ×{letra}: nada se corta {c or c2 or ''} {a.errores[:2]}"); a.fin()


def ficha(pw):
    """El texto de un punto, en el cerebro grande: no puede taparlo, porque le quitaría el mouse y se abriría y cerraría sin parar."""
    print("\nEl texto de un punto")
    G = "localStorage.setItem('cerebro:portada', JSON.stringify('grande'));"
    MIRA = "()=>{document.getElementById('avisos').replaceChildren();const f=Mapa.prototype.pintar;Mapa.prototype.pintar=function(){if(this.op.alZoom)window.__m=this;return f.call(this)};window.__c=0;new MutationObserver(l=>{__c+=l.filter(x=>x.attributeName==='hidden').length}).observe(document.querySelector('.macro .ficha'),{attributes:true})}"
    PUNTOS = "()=>__m.nodos.filter(n=>!n.atras&&n.py>70&&n.py<__m.h-4&&n.px>4&&n.px<__m.w-4&&__m.c.getBoundingClientRect().top+n.py*Gusto.escala()<innerHeight-6).map(n=>[n.id,n.px,n.py]).sort((a,b)=>b[2]-a[2])"
    TAPA = "()=>{const r=document.querySelector('.macro .ficha').getBoundingClientRect(),c=document.querySelector('.lamina-grande>canvas').getBoundingClientRect(),z=Gusto.escala(),n=__m.sobre||__m.sel;if(!n)return null;const x=c.left+n.px*z,y=c.top+n.py*z;return x>r.left&&x<r.right&&y>r.top&&y<r.bottom}"
    for forma, z, app in (("neurona", 0, 1), ("red", 0, 1), ("cerebro", 0, 1), ("red", 1, 1), ("neurona", 1, 1), ("neurona", 0, 1.4)):
        d = semilla(pw, "es"); d["proyectos/nucleo"]["aspecto"] = {"grande": forma, "mueve": False}; a = App(pw, "es", 1280, 800, datos=d, previo=G + f"localStorage.setItem('cerebro:zoom','{app}')"); p = a.p; a.esperar(3500); p.evaluate(MIRA); a.esperar(100)
        if z:
            p.locator(".macro .lupas button").last.click()
        else:
            p.set_viewport_size({"width": 1281, "height": 800})
        a.esperar(900); c = p.locator(".lamina-grande>canvas").bounding_box(); mal, tapados = [], 0; puntos = p.evaluate(PUNTOS)
        for i, x, y in puntos:
            p.mouse.move(c["x"] + 3, c["y"] + 3); a.esperar(360); p.evaluate("()=>{__c=0}")
            for k in range(5):
                p.mouse.move(c["x"] + (x + (k % 2) * .5) * app, c["y"] + y * app); a.esperar(35)
            tapados += p.evaluate(TAPA) is not False; n = p.evaluate("()=>__c"); mal += [(i, n)] if n != 1 else []
        ok(len(puntos) > 2 and not mal and not tapados and a.errores == [], f"[{forma}{', de cerca' if z else ''}{', app al 140 %' if app > 1 else ''}] el texto se abre una vez y no tapa su punto ({len(puntos)} puntos) {mal[:3]} {tapados or ''} {a.errores[:2]}"); a.fin()
    # alcanza a llegar a «Abrir», y si se va a otra parte se cierra
    d = semilla(pw, "es"); d["proyectos/nucleo"]["aspecto"] = {"grande": "neurona", "mueve": False}; a = App(pw, "es", 1280, 800, datos=d, previo=G); p = a.p; a.esperar(3500); p.evaluate(MIRA); p.set_viewport_size({"width": 1281, "height": 800}); a.esperar(900)
    c = p.locator(".lamina-grande>canvas").bounding_box(); i, x, y = p.evaluate(PUNTOS)[-3]; f = p.locator(".macro .ficha"); p.mouse.move(c["x"] + x, c["y"] + y); a.esperar(200); quien = f.locator("b").inner_text(); b = f.locator("button").bounding_box()
    p.mouse.move(b["x"] + 20, b["y"] + 15, steps=4); a.esperar(700); ok(f.is_visible() and f.locator("b").inner_text() == quien, "se puede llevar el mouse hasta «Abrir» sin que se cierre"); p.mouse.move(c["x"] + 3, c["y"] + 3); a.esperar(600); ok(f.is_hidden(), "y al irse a otra parte, se cierra")
    p.mouse.move(c["x"] + x, c["y"] + y); a.esperar(150); p.mouse.move(b["x"] + 20, b["y"] + 15, steps=4); a.esperar(150); f.locator("button").click(); a.esperar(1500); ok(a.texto("#nota>h1") == quien and a.errores == [], f"«Abrir» abre esa nota {a.errores[:2]}"); a.fin()
    # en teléfono: se toca un punto, se ve su texto sin taparlo, y se queda ahí
    a = App(pw, "es", 390, 780, datos=d, previo=G, tactil=True); p = a.p; a.esperar(3500); p.evaluate(MIRA); p.set_viewport_size({"width": 391, "height": 780}); a.esperar(900); c = p.locator(".lamina-grande>canvas").bounding_box(); f = p.locator(".macro .ficha")
    for i, x, y in p.evaluate(PUNTOS)[:4]:
        p.evaluate("()=>{__c=0}"); p.touchscreen.tap(c["x"] + x, c["y"] + y); a.esperar(500); ok(f.is_visible() and p.evaluate(TAPA) is False and p.evaluate("()=>__c") <= 1, "en teléfono, al tocar un punto de abajo su texto no lo tapa y no parpadea")
        p.touchscreen.tap(c["x"] + 8, c["y"] + c["height"] / 2); a.esperar(400)
    ok(a.errores == [], f"sin errores {a.errores[:2]}"); a.fin()


def zoom(pw):
    print("\nEl zoom")
    G = "localStorage.setItem('cerebro:portada', JSON.stringify('grande'));"
    ESPIA_Z = "()=>{const p=Mapa.prototype.pintar;Mapa.prototype.pintar=function(){if(this.op.alZoom)window.__m=this;return p.call(this)}}"
    M = "()=>{const m=window.__m;return{s:m.s,k:m.k,dx:m.dx,dy:m.dy,dx0:m.dx0,dy0:m.dy0,w:m.w,h:m.h,az:m.az,toca:m.c.style.touchAction}}"
    cien = lambda a: a.texto(".lupas .cien")
    def abre(l="es", ancho=1280, alto=800, previo=G, **aspecto):
        d = semilla(pw, l); d["proyectos/nucleo"]["aspecto"] = aspecto; a = App(pw, l, ancho, alto, datos=d, tactil=ancho < 700, previo=previo); a.p.evaluate(ESPIA_Z); a.esperar(3800); return a
    # el cerebro grande, con la rueda: el punto bajo el cursor se queda en su lugar
    for forma in ("cerebro", "red", "arbol"):
        a = abre(grande=forma); p = a.p; c = p.locator(".lamina-grande>canvas").bounding_box(); x, y = c["width"] * .6, c["height"] * .5; p.mouse.move(c["x"] + x, c["y"] + y); m = p.evaluate(M)
        ok(cien(a) == "100 %" and p.locator(".lupas button").first.is_disabled(), f"[{forma}] parte mostrando todo, y no se puede alejar más")
        for _ in range(4):
            p.mouse.wheel(0, -120); a.esperar(50)
        a.esperar(500); n = p.evaluate(M); fijo = [(x - m["dx"]) / m["k"] - (x - n["dx"]) / n["k"], (y - m["dy"]) / m["k"] - (y - n["dy"]) / n["k"]]
        ok(n["s"] > 1.9 and max(map(abs, fijo)) < .5 and cien(a) == f"{round(n['s'] * 100)} %", f"[{forma}] la rueda acerca donde está el cursor, y se ve cuánto ({cien(a)})")
        # arrastrar: el dibujo se mueve y no se sale del lienzo; el cerebro gira
        p.mouse.move(c["x"] + 30, c["y"] + c["height"] - 30); p.mouse.down(); p.mouse.move(c["x"] + 90, c["y"] + c["height"] - 70, steps=6); q = p.evaluate(M); p.mouse.move(c["x"] + 4000, c["y"] + 3000, steps=6); p.mouse.up(); z = p.evaluate(M)
        ok(q["az"] != n["az"] if forma == "cerebro" else abs(q["dx"] - n["dx"]) > 20, f"[{forma}] de cerca se arrastra"); ok(z["dx"] <= z["dx0"] * z["s"] + .5 and z["dy"] <= z["dy0"] * z["s"] + .5, f"[{forma}] y no se puede sacar del lienzo")
        p.mouse.move(c["x"] + x, c["y"] + y)
        for _ in range(12):
            p.mouse.wheel(0, 120); a.esperar(30)
        a.esperar(300); z = p.evaluate(M); ok(cien(a) == "100 %" and abs(z["dx"] - z["dx0"]) < 1 and abs(z["dy"] - z["dy0"]) < 1 and p.evaluate("()=>document.getElementById('vista').scrollTop") == 0, f"[{forma}] al alejar del todo vuelve a su lugar, sin correr la página")
        ok(a.errores == [], f"[{forma}] sin errores {a.errores[:2]}"); a.fin()
    # la página sigue bajando con la rueda si ya se ve todo
    a = abre(alto=620, ancho=1000); p = a.p; c = p.locator(".lamina-grande>canvas").bounding_box(); p.mouse.move(c["x"] + 200, c["y"] + 200); p.mouse.wheel(0, 300); a.esperar(600); baja = p.evaluate("()=>document.getElementById('vista').scrollTop")
    ok(baja > 50 and cien(a) == "100 %", f"viendo todo, la rueda baja la página ({baja})"); p.mouse.wheel(0, -120); a.esperar(300); ok(p.evaluate("()=>document.getElementById('vista').scrollTop") < baja and cien(a) == "100 %", "y la sube, sin acercar"); a.fin()
    # botones y teclas
    a = abre(); p = a.p; mas = p.locator(".lupas button").last; mas.click(); mas.click(); a.esperar(900); ok(cien(a) == "225 %", f"dos toques en + acercan dos pasos ({cien(a)})")
    p.locator(".lupas button").first.click(); a.esperar(900); ok(cien(a) == "150 %", f"y − devuelve uno ({cien(a)})"); p.locator(".lupas .cien").click(); a.esperar(1200); ok(cien(a) == "100 %", "el porcentaje vuelve a mostrar todo")
    p.locator("body").press("+"); a.esperar(900); ok(cien(a) == "150 %", "la tecla + acerca"); p.keyboard.press("0"); a.esperar(1200); ok(cien(a) == "100 %", "y 0 muestra todo"); p.focus("#q-todo"); p.keyboard.type("2+0-1"); a.esperar(500); ok(p.input_value("#q-todo") == "2+0-1" and cien(a) == "100 %", "escribiendo, esas teclas solo escriben"); p.fill("#q-todo", "")
    for _ in range(9):
        mas.click()
    a.esperar(1200); ok(mas.is_disabled(), "al llegar al tope, + se apaga"); p.locator(".macro .abre").click(); a.esperar(900); ok(cien(a) == "100 %", "abrir las formas vuelve a mostrar todo"); p.locator(".macro button.forma[data-forma=red]").click(); a.esperar(1500); ok(cien(a) == "100 %" and a.errores == [], f"y otra forma también {a.errores[:2]}")
    # el mapa de un cerebro
    boton(a, "Mosaico", ".arriba"); a.esperar(700); boton(a, SI["es"], "#vista"); a.esperar(900); p.locator("#irs button:has-text('Mapa')").click(); a.esperar(2200)
    ok(cien(a) == "100 %", "el mapa de un cerebro también tiene su zoom"); p.keyboard.press("+"); a.esperar(900); ok(cien(a) == "150 %", "con las mismas teclas"); p.keyboard.press("-"); p.keyboard.press("-"); a.esperar(900); ok(cien(a) == "67 %", f"y ahí también se aleja ({cien(a)})"); ok(a.errores == [], "sin errores"); a.fin()
    # con menos movimiento va de una vez
    a = abre(mueve=False); a.p.locator(".lupas button").last.click(); a.esperar(60); ok(cien(a) == "150 %", "con menos movimiento, acerca de una vez"); a.fin()
    # con dos dedos
    a = abre(ancho=390, alto=780, grande="red"); p = a.p; ok(p.locator(".macro .lupas").is_hidden() and p.evaluate(M)["toca"] == "pan-y", "en teléfono no hay botones de más, y un dedo baja la página"); c = p.locator(".lamina-grande>canvas").bounding_box(); cdp = a.ctx.new_cdp_session(p); X, Y = c["x"] + c["width"] / 2, c["y"] + c["height"] / 2
    toque = lambda tipo, d: cdp.send("Input.dispatchTouchEvent", {"type": tipo, "touchPoints": [] if d is None else [{"x": X - d, "y": Y, "id": 0}, {"x": X + d, "y": Y, "id": 1}]})
    toque("touchStart", 30)
    for d in range(35, 95, 5):
        toque("touchMove", d); a.esperar(16)
    toque("touchEnd", None); a.esperar(500); n = p.evaluate(M); ok(n["s"] > 2 and n["toca"] == "none" and p.locator(".macro .cien").is_visible() and not p.evaluate(CORTADOS), f"con dos dedos se acerca ({cien(a)}), y aparece cómo volver"); foto(a, "es-390-zoom"); p.locator(".macro .cien").tap(); a.esperar(1200); ok(p.evaluate(M)["s"] == 1 and p.locator(".macro .lupas").is_hidden() and a.errores == [], f"un toque y se ve todo {a.errores[:2]}"); a.fin()
    # la app entera
    a = abre(); p = a.p; Z = "()=>[Gusto.zoom(),Gusto.escala(),document.body.getBoundingClientRect().width]"; ancho = p.locator("#gusto").bounding_box()["width"]
    p.keyboard.press("Control+Equal"); p.keyboard.press("Control+Equal"); a.esperar(400); r = p.evaluate(Z); ok(r == [1.2, 1.2, 1280] and abs(p.locator("#gusto").bounding_box()["width"] / ancho - 1.2) < .03 and "120 %" in a.texto("#avisos"), f"Ctrl + agranda todo, y avisa cuánto {r}")
    c = p.locator(".lamina-grande>canvas").bounding_box(); x, y = c["width"] * .6 / 1.2, c["height"] * .5 / 1.2; p.mouse.move(c["x"] + x * 1.2, c["y"] + y * 1.2); m = p.evaluate(M); p.mouse.wheel(0, -300); a.esperar(500); n = p.evaluate(M); fijo = [(x - m["dx"]) / m["k"] - (x - n["dx"]) / n["k"], (y - m["dy"]) / m["k"] - (y - n["dy"]) / n["k"]]; ok(max(map(abs, fijo)) < .5, f"con la app agrandada, el mapa sigue acercando donde está el cursor {[round(v, 2) for v in fijo]}")
    p.keyboard.down("Control"); p.mouse.wheel(0, -100); p.keyboard.up("Control"); a.esperar(300); ok(p.evaluate(Z)[0] == 1.2, "Ctrl y la rueda sobre el mapa acercan el mapa"); p.mouse.move(200, 30); p.keyboard.down("Control"); p.mouse.wheel(0, 100); p.keyboard.up("Control"); a.esperar(300); ok(p.evaluate(Z)[0] == 1.1, "y fuera de él, la app")
    antes = p.evaluate("()=>window.__log.length"); p.reload(); a.esperar(1500); ok(p.evaluate(Z)[:2] == [1.1, 1.1], "queda así en este aparato"); vista_personalizar(a); a.esperar(300); e = ".lupas.sueltas "
    p.locator(e + "button").last.click(); a.esperar(200); ok(a.texto(e + ".cien") == "120 %" and p.evaluate(Z)[0] == 1.2, "en «Personalizar» está el mismo zoom"); p.keyboard.press("Control+0"); a.esperar(300); ok(a.texto(e + ".cien") == "100 %" and p.evaluate(Z) == [1, 1, 1280], "Ctrl 0 vuelve a 100 %"); ok("zoom" not in json.dumps(a.doc("proyectos/nucleo")) and a.errores == [], f"y no se guarda con las notas {a.errores[:2]}"); a.fin()
    for l, z in (("es", .6), ("es", 1.7), ("en", 1.4), ("pt", 1.7)):
        a = App(pw, l, 1280, 800, datos=semilla(pw, l), previo=G + f"localStorage.setItem('cerebro:zoom','{z}')"); p = a.p; a.esperar(1800); sale = {"grande": p.evaluate(CORTADOS)}; sobra_espanol(a, l, "zoom"); foto(a, f"{l}-zoom-{z}")
        p.locator(".arriba .juego button").first.click(); a.esperar(700); sale["mosaico"] = p.evaluate(CORTADOS); boton(a, SI[l], "#vista"); a.esperar(800)
        sale["inicio"] = p.evaluate(CORTADOS); t = p.locator(".dicho h1").bounding_box(); ok(t["width"] > 200 * z, f"[{l}] a {round(z * 100)} % el nombre del cerebro no queda apretado"); foto(a, f"{l}-inicio-{z}")
        for boton_ in ("#proyecto", "#mas"):
            p.click(boton_); a.esperar(150); q = p.evaluate("b=>{const m=document.querySelector('.menu').getBoundingClientRect(),r=document.querySelector(b).getBoundingClientRect();return Math.max(-m.left,-m.top,m.right-innerWidth,m.bottom-innerHeight,Math.min(Math.abs(m.top-r.bottom),Math.abs(m.bottom-r.top))-14)}", boton_); ok(q <= 1, f"[{l}] a {round(z * 100)} % el menú se abre junto a su botón ({round(q)})"); p.keyboard.press("Escape")
        vista_personalizar(a); sobra_espanol(a, l, "zoom en personalizar"); sale["personalizar"] = p.evaluate(CORTADOS); p.keyboard.press("Alt+c"); a.esperar(500); sale = {k: v for k, v in sale.items() if v}; ok(not sale and a.errores == [] and p.evaluate("()=>[...Idioma.faltan]") == [], f"[{l}] a {round(z * 100)} % nada se corta {sale or ''} {a.errores[:2]}"); a.fin()


PARTES = {"icono": icono, "idiomas": idiomas, "nueva": nueva, "notas": notas, "grande": grande, "juntos": juntos, "copias": copias, "versiones": versiones, "medidas": medidas, "red": red, "modelo": modelo, "zoom": zoom, "ficha": ficha}
if __name__ == "__main__":
    pide = [x for x in sys.argv[1:] if not x.startswith("--")] or list(PARTES)
    with abrir() as pw:
        for x in pide:
            PARTES[x](pw)
    sys.exit(terminar())
