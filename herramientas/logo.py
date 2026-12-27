#!/usr/bin/env python3
# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
"""El logo: la C de Cloudflow hecha de tres corrientes, cada una con su nota en la punta. SVG de 512 x 512, sin texto ni filtros.

    python3 herramientas/logo.py                 escribe docs/imagenes/logo.svg
    python3 herramientas/logo.py otro.svg "#d6ef4e" "#4a1d7c"     otro archivo, otra tinta y otro fondo
"""
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TINTA, FONDO, FONDO2 = "#ffd23f", "#2b2b33", "#19191f"


def n(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def polar(cx: float, cy: float, r: float, grados: float) -> tuple[float, float]:
    return cx + r * math.cos(math.radians(grados)), cy + r * math.sin(math.radians(grados))


def logo(tinta: str = TINTA, fondo: str = FONDO, fondo2: str | None = None) -> str:
    cx, cy = 264, 256
    arcos, notas = [], []
    for r, (a0, a1) in zip((166, 110, 54), ((34, 304), (50, 320), (66, 336))):      # de afuera hacia adentro, cada una abre un poco más tarde
        p0, p1 = polar(cx, cy, r, a0), polar(cx, cy, r, a1)
        arcos.append(f'<path d="M{n(p0[0])} {n(p0[1])}A{r} {r} 0 1 1 {n(p1[0])} {n(p1[1])}"/>')
        notas.append(f'<circle cx="{n(p1[0])}" cy="{n(p1[1])}" r="{27 if r > 60 else 25}"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Cloudflow">'
            f'<defs><linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{fondo}"/><stop offset="1" stop-color="{fondo2 or (FONDO2 if fondo == FONDO else fondo)}"/></linearGradient></defs>'
            '<rect width="512" height="512" rx="116" fill="url(#f)"/><g transform="translate(256 256) scale(.9) translate(-272 -256)">'
            f'<g fill="none" stroke="{tinta}" stroke-width="34" stroke-linecap="round">{"".join(arcos)}</g><g fill="{tinta}">{"".join(notas)}</g></g></svg>\n')


if __name__ == "__main__":
    a = sys.argv[1:]
    sale = Path(a[0]) if a else RAIZ / "docs/imagenes/logo.svg"
    sale.write_text(logo(*a[1:3]), encoding="utf-8")
    print("Logo en", sale)
