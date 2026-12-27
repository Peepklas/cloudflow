#!/usr/bin/env python3
# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
"""Arma lo que se saca de otros archivos: el motor que lleva la app, version.json, CHANGELOG.md y las insignias de la página de GitHub.

    python3 herramientas/armar.py                   deja la app lista para probar
    python3 herramientas/armar.py --version 1.1.0   prepara una versión: antes hay que escribirla en novedades.json
    python3 herramientas/armar.py --revisar         dice si la versión está completa. No cambia nada
    python3 herramientas/armar.py --notas           escribe lo nuevo de esta versión, para «Releases»

version.json lleva la huella de cada archivo. Con ella, cada copia de la app comprueba que recibió justo lo que salió.
"""
import argparse, hashlib, json, re, sys, unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
APP = RAIZ / "app"
IDIOMAS = {"es": "Español", "en": "English", "pt": "Português"}
INSIGNIAS = {"version": {"es": "versión", "en": "version", "pt": "versão"}, "licencia": {"es": "licencia", "en": "license", "pt": "licença"}, "idiomas": {"es": "idiomas", "en": "languages", "pt": "idiomas"}}
# Cuánto mide cada letra en Verdana de 11 px, la letra de las insignias. Con eso se calcula su ancho sin abrir un navegador.
ANCHOS = {c: a for a, letras in {3.0: "il", 3.9: " fj", 4.0: ".·", 4.3: "t", 4.7: "r", 5.0: "-IJ", 5.7: "cs", 5.8: "z", 6.1: "L", 6.3: "F", 6.5: "evxyk", 6.6: "aP", 6.7: "oTY", 6.9: "bdgpqhnuE",
                                    7.0: "0123456789", 7.5: "ASVXZK", 7.6: "BCR", 8.0: "U", 8.2: "HN", 8.5: "DG", 8.7: "OQ", 9.0: "w", 9.3: "M", 10.7: "m", 10.9: "W"}.items() for c in letras}


def lee(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def numero(patron: str, p: Path) -> str:
    m = re.search(patron, lee(p), re.M)
    if not m:
        sys.exit(f"No encontré {patron} en {p.relative_to(RAIZ)}")
    return m[1]


def version() -> str:
    return numero(r"^const VERSION = '([\d.]+)'", APP / "copias.js")


def en_tres(n: dict) -> str:
    return "\n".join(f"**{t}**\n\n" + "\n".join("- " + x for x in n[l]) + "\n" for l, t in IDIOMAS.items())


def insignia(nombre: str, valor: str) -> str:
    """Una insignia como las de shields.io, pero dibujada aquí: la página de GitHub no depende de otro sitio para mostrarla."""
    mide = lambda t: sum(ANCHOS.get(unicodedata.normalize("NFD", c)[0], 7.0) for c in t)
    a, b = round(mide(nombre)) + 11, round(mide(valor)) + 11
    letra = lambda t, x, color: f'<text x="{x:g}" y="14" fill="{color}" textLength="{round(mide(t))}" lengthAdjust="spacingAndGlyphs">{t}</text>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{a + b}" height="20" role="img" aria-label="{nombre}: {valor}"><title>{nombre}: {valor}</title>'
            f'<clipPath id="r"><rect width="{a + b}" height="20" rx="3"/></clipPath><g clip-path="url(#r)"><rect width="{a}" height="20" fill="#2b2b33"/><rect x="{a}" width="{b}" height="20" fill="#ffd23f"/></g>'
            f'<g text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">{letra(nombre, a / 2, "#fff")}{letra(valor, a + b / 2, "#19191f")}</g></svg>\n')


def armado() -> dict[Path, str]:
    """Cada archivo que se arma, con lo que debería decir."""
    v, motor = version(), numero(r"^VERSION = (\d+)", RAIZ / "motor" / "cerebro.py")
    nov, per = json.loads(lee(RAIZ / "novedades.json")), json.loads(lee(RAIZ / "permisos.json"))
    if numero(r"\bMOTOR = (\d+)", APP / "app.js") != motor:
        sys.exit("El número MOTOR de app/app.js no es el VERSION de motor/cerebro.py. Tienen que ser iguales: así cada app sabe que tiene que renovar el suyo.")
    if nov[0]["version"] != v:
        sys.exit(f"La app es la {v} y lo primero de novedades.json es la {nov[0]['version']}.")
    for n in nov:
        for l in IDIOMAS:
            if not n.get(l) or len(n[l]) != len(n["es"]):
                sys.exit(f"En novedades.json, la {n['version']} no está completa en {IDIOMAS[l]}.")
    sale = {APP / "motor" / "cerebro.txt": lee(RAIZ / "motor" / "cerebro.py")}
    huellas = {}
    for p in sorted(APP.rglob("*")):
        a = p.relative_to(APP).as_posix()
        if p.is_file() and a != "version.json" and not any(x.startswith(".") for x in a.split("/")):
            huellas[a] = hashlib.sha256(sale[p].encode() if p in sale else p.read_bytes()).hexdigest()
    huellas.setdefault("motor/cerebro.txt", hashlib.sha256(sale[APP / "motor" / "cerebro.txt"].encode()).hexdigest())
    m = {"version": v, "fecha": nov[0]["fecha"], "formato": int(numero(r"\bFORMATO = (\d+)", APP / "copias.js")), "motor": int(motor),
         "archivos": dict(sorted(huellas.items())), "permisos": per["permisos"], "permisos_desde": per["desde"], "quitar": per["quitar"], "historial": nov}
    sale[APP / "version.json"] = json.dumps(m, ensure_ascii=False, indent=1) + "\n"
    sale[RAIZ / "CHANGELOG.md"] = "# Novedades · What's new · Novidades\n\n" + "\n".join(f"## {n['version']} · {n['fecha']}\n\n{en_tres(n)}" for n in nov)
    for l in IDIOMAS:                                 # las insignias de cada README: la de versión cambia sola con cada versión
        for que, valor in (("version", v), ("licencia", "GPL-3.0-or-later"), ("idiomas", " · ".join(x.upper() for x in IDIOMAS))):
            nombre = INSIGNIAS[que].get(l, INSIGNIAS[que]["en"])   # un idioma nuevo sale en inglés hasta que tenga las suyas
            sale[RAIZ / "docs" / "imagenes" / "insignias" / f"{l}-{que}.svg"] = insignia(nombre, valor)
    return sale


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--version", help="número de la versión nueva, como 1.1.0")
    ap.add_argument("--revisar", action="store_true", help="solo comprueba")
    ap.add_argument("--notas", action="store_true", help="escribe lo nuevo de esta versión")
    a = ap.parse_args()
    if a.notas:
        print(en_tres(json.loads(lee(RAIZ / "novedades.json"))[0]))
        return 0
    if a.version:
        if not re.fullmatch(r"\d+\.\d+\.\d+", a.version):
            sys.exit("El número va así: 1.1.0")
        p = APP / "copias.js"
        p.write_text(re.sub(r"^const VERSION = '[\d.]+'", f"const VERSION = '{a.version}'", lee(p), count=1, flags=re.M), encoding="utf-8")
    cambia = [p for p, t in armado().items() if not p.exists() or lee(p) != t]
    if a.revisar:
        for p in cambia:
            print("No está al día:", p.relative_to(RAIZ))
        print("Falta correr: python3 herramientas/armar.py" if cambia else f"La {version()} está completa.")
        return 1 if cambia else 0
    for p, t in armado().items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t, encoding="utf-8")
    print(f"Lista la {version()}." + (" Cambió: " + ", ".join(str(p.relative_to(RAIZ)) for p in cambia) if cambia else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
