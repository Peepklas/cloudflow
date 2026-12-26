#!/usr/bin/env python3
# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
"""Dibuja el logo: una red neuronal cromada. Escribe un SVG sin texto, sin filtros y sin nada de afuera.

    python3 herramientas/logo.py                         escribe docs/imagenes/logo.svg
    python3 herramientas/logo.py 2-3-2 chico.svg         otra red, para tamaños chicos

Cada número es una capa de la red. El cromo sale de tres capas de pintura por esfera: el cielo que refleja arriba,
el suelo que refleja abajo, con el horizonte oscuro entre los dos, y una sombra en el borde que le da volumen.
"""
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LADO = 512
RADIO = {2: 46, 3: 48, 4: 40, 5: 30}      # de las esferas, según cuántas tiene la capa más alta
GRUESO = {2: 15, 3: 14, 4: 9, 5: 8}       # de las varillas


def n(v: float, decimales: int = 1) -> str:
    return f"{v:.{decimales}f}".rstrip("0").rstrip(".")


def degradado(nombre: str, pasos: list[tuple[float, str, float]], extra: str, tipo: str = "linear") -> str:
    s = "".join(f'<stop offset="{n(p, 2)}" stop-color="{c}"' + (f' stop-opacity="{n(o, 2)}"' if o < 1 else "") + "/>" for p, c, o in pasos)
    return f'<{tipo}Gradient id="{nombre}" {extra}>{s}</{tipo}Gradient>'


def logo(capas: list[int]) -> str:
    alta, medio = max(capas), len(capas) // 2
    if alta not in RADIO or len(capas) < 2:
        sys.exit("Cada capa lleva de 1 a 5 neuronas, y hacen falta dos capas o más.")
    r0, grueso = RADIO[alta], GRUESO[alta]
    paso = (LADO - 2 * r0 - 24) / (alta - 1)
    nodos = []
    for i, cuantas in enumerate(capas):
        x = LADO / 2 + (LADO * (i + 1) / (len(capas) + 1) - LADO / 2) * 1.34      # abre las capas hacia los lados
        for k in range(cuantas):
            nodos.append((i, x, LADO / 2 - paso * (cuantas - 1) / 2 + paso * k))
    arriba = 'x1="0" y1="0" x2="0" y2="1"'
    partes = [
        degradado("cielo", [(0, "#ffffff", 1), (.22, "#eaf1f9", 1), (.44, "#b4c3d4", 1), (.6, "#7d8ea2", 1), (1, "#7d8ea2", 1)], arriba),
        degradado("suelo", [(0, "#10151c", 1), (.07, "#2b343f", 1), (.2, "#77848f", 1), (.36, "#c3ccd6", 1), (.48, "#f2f5f8", 1), (1, "#f2f5f8", 1)], arriba),
        degradado("bola", [(.6, "#0c1016", 0), (.88, "#0c1016", .16), (1, "#0c1016", .5)], 'cx=".5" cy=".46" r=".5"', "radial"),
        degradado("brillo", [(0, "#ffffff", 1), (.55, "#ffffff", .75), (1, "#ffffff", 0)], 'cx=".5" cy=".5" r=".5"', "radial"),
        degradado("borde", [(0, "#394350", 1), (.6, "#1d232b", 1), (1, "#8793a1", 1)], arriba),
    ]
    varillas, esferas = [], []
    for k, ((_, x1, y1), (_, x2, y2)) in enumerate((a, b) for a in nodos for b in nodos if b[0] == a[0] + 1):
        largo = math.hypot(x2 - x1, y2 - y1)
        nx, ny = (y2 - y1) / largo, -(x2 - x1) / largo
        if ny > 0:
            nx, ny = -nx, -ny                                   # la luz cae desde arriba
        mx, my, h = (x1 + x2) / 2, (y1 + y2) / 2, grueso / 2
        partes.append(degradado(f"v{k}", [(0, "#aab5c1", 1), (.2, "#ffffff", 1), (.44, "#b3bdc9", 1), (.6, "#232a32", 1), (.8, "#77838f", 1), (1, "#d3dae2", 1)],
                                f'gradientUnits="userSpaceOnUse" x1="{n(mx + nx * h)}" y1="{n(my + ny * h)}" x2="{n(mx - nx * h)}" y2="{n(my - ny * h)}"'))
        linea = f'x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}"'
        varillas.append(f'<line {linea} stroke="#10151b" stroke-opacity=".55" stroke-width="{n(grueso + 2.5)}"/><line {linea} stroke="url(#v{k})" stroke-width="{n(grueso)}"/>')
    for k, (i, x, y) in enumerate(nodos):
        r = r0 * (1.12 if i == medio and len(capas) % 2 else 1)      # la capa del medio va un poco más grande
        circulo = f'cx="{n(x)}" cy="{n(y)}" r="{n(r)}"'
        bx, by = x - r * .3, y - r * .46
        partes.append(f'<clipPath id="c{k}"><circle {circulo}/></clipPath>')
        esferas.append(f'<circle {circulo} fill="url(#cielo)"/>'
                       f'<ellipse cx="{n(x)}" cy="{n(y + r * 1.16)}" rx="{n(r * 1.7)}" ry="{n(r * .98)}" fill="url(#suelo)" clip-path="url(#c{k})"/>'
                       f'<circle {circulo} fill="url(#bola)"/>'
                       f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r - .9)}" fill="none" stroke="url(#borde)" stroke-width="1.8"/>'
                       f'<ellipse cx="{n(bx)}" cy="{n(by)}" rx="{n(r * .36)}" ry="{n(r * .2)}" fill="url(#brillo)" transform="rotate(-24 {n(bx)} {n(by)})"/>')
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LADO} {LADO}" role="img" aria-label="Cloudflow">',
                      "<!-- Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later. Lo dibuja herramientas/logo.py -->",
                      "<title>Cloudflow</title>", "<defs>", *partes, "</defs>", '<g stroke-linecap="round">', *varillas, "</g>", *esferas, "</svg>"]) + "\n"


if __name__ == "__main__":
    capas = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "3-4-3").split("-")]
    sale = Path(sys.argv[2]) if len(sys.argv) > 2 else RAIZ / "docs" / "imagenes" / "logo.svg"
    sale.write_text(logo(capas), encoding="utf-8")
    print(f"{sale}: {sum(capas)} neuronas en {len(capas)} capas")
