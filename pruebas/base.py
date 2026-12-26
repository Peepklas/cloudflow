# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
"""Abre la app en un navegador de verdad, con una base de mentira. Todos los datos de las pruebas son inventados.

Hace falta Playwright y un Chrome o Chromium:   pip install playwright && playwright install chromium
"""
import json, mimetypes, os, shutil
from pathlib import Path
from urllib.parse import unquote
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
APP, FALSA = RAIZ / "app", (RAIZ / "pruebas" / "base-falsa.js").read_text(encoding="utf-8")
FOTOS = RAIZ / "pruebas" / "fotos"
LUGAR = "http://cerebro.localhost/"      # así el navegador la trata como página segura
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium") or None
IDIOMA = {"es": "es", "en": "en-US", "pt": "pt-BR"}
_semillas: dict = {}
malas: list[str] = []


def ok(cumple, dice: str) -> None:
    if not cumple:
        malas.append(dice)
    print(("  bien  " if cumple else "  MAL   ") + dice)


class App:
    """Una pantalla con la app abierta. `previo` es código que corre antes que ella; `version` cambia archivos solo en esta pantalla."""

    def __init__(s, pw, lengua="es", ancho=1280, alto=800, datos=None, previo="", ancla="", tactil=False, oscuro=False, archivos=None, pagina="index.html"):
        s.archivos = archivos or {}
        s.nav = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--no-first-run", "--disable-background-networking", "--disable-component-update", "--disable-sync"])
        s.ctx = s.nav.new_context(viewport={"width": ancho, "height": alto}, locale=IDIOMA.get(lengua, lengua), timezone_id="UTC", color_scheme="dark" if oscuro else "light",
                                  has_touch=tactil, is_mobile=tactil, device_scale_factor=2 if tactil else 1, permissions=["clipboard-read", "clipboard-write"], accept_downloads=True)
        s.p, s.errores = s.ctx.new_page(), []
        s.p.set_default_timeout(6000)
        s.p.on("console", lambda m: m.type == "error" and s.errores.append(m.text[:400]))
        s.p.on("pageerror", lambda e: s.errores.append("ERROR " + str(e.stack or e)[:900]))
        s.ctx.route("**/*", s._ruta)
        s.p.add_init_script(f"window.__SEMILLA={json.dumps(datos or {})};{previo};{FALSA}")
        s.p.goto(LUGAR + pagina + ancla)
        s.p.wait_for_timeout(1200)

    def _ruta(s, r):
        u = r.request.url
        if u.startswith("https://fonts."):
            return r.fulfill(status=200, content_type="text/css", body="")      # las letras de internet no se prueban aquí
        if not u.startswith(LUGAR):
            return r.abort()
        a = unquote(u[len(LUGAR):].split("#")[0].split("?")[0]) or "index.html"
        tipo = mimetypes.guess_type(a)[0] or "text/plain"
        if a in s.archivos:
            return r.fulfill(status=200, body=s.archivos[a], content_type=tipo)
        f = APP / a
        if not f.is_file():
            return r.fulfill(status=404, body="")
        r.fulfill(status=200, body=f.read_bytes(), content_type=tipo)

    def doc(s, ruta):
        return s.p.evaluate("p=>window.__doc(p)", ruta)

    def docs(s, prefijo):
        return s.p.evaluate("p=>window.__docs(p)", prefijo)

    def todo(s):
        return s.p.evaluate("()=>window.__todo()")

    def claude(s, ruta, datos):
        s.p.evaluate("([p,d])=>window.__escribe(p,d)", [ruta, datos])

    def esperar(s, ms=300):
        s.p.wait_for_timeout(ms)

    def texto(s, que="body"):
        return s.p.locator(que).first.inner_text()

    def foto(s, nombre):
        FOTOS.mkdir(exist_ok=True)
        s.p.screenshot(path=str(FOTOS / f"{nombre}.png"))

    def fin(s):
        s.nav.close()


def semilla(pw, lengua="es") -> dict:
    """Los cerebros inventados de la muestra, como documentos de la base."""
    if lengua not in _semillas:
        hoja = "<!doctype html><meta charset=utf-8>" + "".join(f'<script src="{x}.js"></script>' for x in ("idioma", "gusto", "texto", "md", "formas", "muestra"))
        a = App(pw, lengua, archivos={"semilla.html": hoja}, pagina="semilla.html")
        _semillas[lengua] = a.p.evaluate("""async l => {
            await Idioma.listo; const db = await window.Muestra(l), o = {};
            for (const d of (await db.collection('proyectos').get()).docs) { o['proyectos/' + d.id] = d.data(); for (const n of (await db.collection(`proyectos/${d.id}/notas`).get()).docs) o[`proyectos/${d.id}/notas/${n.id}`] = n.data(); }
            o['proyectos/nucleo'] = { ...o['proyectos/nucleo'], lengua: l, formato: Copias_formato }; return o; }""".replace("Copias_formato", "1"), lengua)
        if a.errores:
            raise SystemExit(f"La muestra no se armó: {a.errores}")
        a.fin()
    return json.loads(json.dumps(_semillas[lengua]))


def abrir():
    return sync_playwright()


def terminar() -> int:
    print("\nFALLAS: " + ("ninguna" if not malas else f"{len(malas)}\n- " + "\n- ".join(malas)))
    return 1 if malas else 0
