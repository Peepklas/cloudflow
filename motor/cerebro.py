#!/usr/bin/env python3
# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
"""Cloudflow: el motor que usa Claude para leer y guardar en la app Cloudflow.

Las notas viven en la base de datos de la app. Aquí se trabaja sobre una copia:

    traer      deja en una carpeta lo que se acaba de pedir a la app con db_query (as_file)
    cargar     abre un cerebro; mientras esté abierto, lo de otros no se lee ni se toca
    buscar, guardar, resumen…   trabajan sobre esa copia
    llevar     prepara lo que cambió para db_write_files
    llevado    confirma que ya se escribió
    actualizar    pone una versión nueva de la app sin tocar las notas

Quién es la persona, en qué idioma está su app y cómo le gusta trabajar lo elige ella, en «Personalizar»: aquí no hay ningún nombre fijo.

Usa solo la biblioteca estándar de Python 3.10 o más nuevo. Con --ayuda después de cada orden se ven sus opciones.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import tempfile
import time
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

RAIZ = Path(os.environ.get("CEREBRO_RAIZ") or Path(__file__).resolve().parent / "cerebro").resolve()

TOPE_BAJADA = 4 * 1024 * 1024      # ningún archivo de la app pesa más que esto
VERSION = 15            # la app instala este motor sola cuando el suyo es más viejo
FORMATO = 1             # cómo están guardados los datos: es el mismo número de copias.js. Con datos más nuevos que él, el motor no escribe
REPO = "Peepklas/cloudflow"
ORIGEN = os.environ.get("CEREBRO_ORIGEN") or f"https://raw.githubusercontent.com/{REPO}"       # para probar sirve una carpeta con {rama}/app/
TOPE_ARRANQUE = 8000    # caracteres; es el mismo tope que muestra la app
TOPE_NUCLEO = 2000
TOPE_BUSQUEDA = 2500
TOPE_MACRO = 6000       # el mapa de todos los cerebros, en caracteres
MAX_TROZOS = 5
TOPE_NOTA = 12000       # sobre esto conviene partir la nota
CAMBIOS_MANTENCION = 30
TOPE_DOC = 240 * 1024   # la base acepta 256 KB por nota
V_INDICE = 1            # cómo se escribe el índice de un cerebro: es el mismo número de app/texto.js
MAX_CLAVES, MAX_SECCIONES, MAX_CONCEPTOS = 12, 8, 300
YO = "Claude"
COLORES = "violeta petroleo rojo azul bosque naranja magenta grafito turquesa vino cafe noche".split()

# Lo que cada persona elige en la app. Las mismas opciones están en gusto.js.
IDIOMAS = {"es": "español", "en": "inglés", "pt": "portugués"}
TRATOS = {"tu": "de tú", "usted": "de usted", "vos": "de vos"}
TONOS = {"directo": "directo y sin rodeos", "cercano": "cercano y con calidez", "paciente": "paso a paso, explicando simple", "formal": "formal"}
LARGOS = {"corto": "Respuestas cortas.", "medio": "", "largo": "Respuestas con detalle."}
FORMAS = {"red": "rectas", "cerebro": "curvas", "capas": "curvas", "cortes": "curvas", "malla": "rectas", "nube": "curvas", "neurona": "curvas", "arbol": "curvas", "circulo": "fibras", "arcos": "curvas"}        # cada forma y sus líneas de siempre. Las mismas están en formas.js
LINEAS = ["rectas", "curvas", "fibras", "circuito", "punteadas"]
MODELOS = {"haiku": "Haiku", "sonnet": "Sonnet", "opus": "Opus", "fable": "Fable"}        # del más liviano al más capaz. Van sin número, porque cambia seguido
PESOS = {        # peso: (clave en la app, modelo de siempre, esfuerzo, ejemplos). Los mismos están en modelo.js
    "liviano": ("modeloLiviano", "haiku", "bajo", "Cambiar un texto de un documento, renombrar, pasar de un formato a otro, buscar un dato."),
    "medio": ("modeloMedio", "sonnet", "medio", "Escribir con material que ya existe, investigar un tema, hacer una función, revisar en busca de errores comunes."),
    "pesado": ("modeloPesado", "opus", "alto", "Un juego o una app entera, un plan de negocio, un error raro, una decisión que después cuesta deshacer.")}
MODOS_MODELO = ["auto", "avisa", "no"]
OPCIONES = {        # clave: (dónde se guarda, valores que acepta)
    "nombre": ("persona", None), "idioma": ("persona", None), "trato": ("persona", list(TRATOS)), "tono": ("persona", list(TONOS)), "largo": ("persona", list(LARGOS)),
    "modo": ("aspecto", ["auto", "claro", "oscuro"]), "fondo": ("aspecto", ["blanco", "crema", "gris", "negro", "color"]),
    "letra": ("aspecto", ["clara", "redonda", "libro", "maquina", "facil", "mano", "sistema"]), "tam_pc": ("aspecto", (.85, 1.5)), "tam_tel": ("aspecto", (.85, 1.5)),
    "inicio": ("aspecto", ["cerebros", "ultimo"]), "mueve": ("aspecto", ["si", "no"]), "titulo": ("aspecto", None), "color": ("", None),
    "lengua": ("", ["es", "en", "pt"]), "avisos": ("persona", ["si", "no"]),
    "modelo": ("persona", MODOS_MODELO), **{f"modelo_{k}": ("persona", list(MODELOS)) for k in PESOS},        # quién elige el modelo y cuál va para cada peso
    "grande": ("aspecto", list(FORMAS)), "grande_lineas": ("aspecto", LINEAS)}        # la forma y las líneas del cerebro grande
EN_LA_APP = {"tam_pc": "tamPc", "tam_tel": "tamTel", "grande_lineas": "grandeLineas", **{f"modelo_{k}": v[0] for k, v in PESOS.items()}}        # cómo se llama cada clave en la app, cuando no se llama igual
TOPE_CSS = 6000

# Carpetas que no son "lo vigente": se buscan solo con --historia. Se llaman igual en todos los idiomas; la app las muestra traducidas
HISTORIA = {"diario", "archivo"}

# Lo que queda escrito en las notas: en el idioma de la app, y se entiende en cualquiera de los tres. La misma tabla está en texto.js.
PALABRAS = {
    "es": {"va": "En qué va", "sigue": "Sigue", "reglas": "Reglas que siempre valen", "indice": "Índice", "antes": "Antes", "hasta": "Hasta {0}:", "confirmar": "por confirmar", "respuesta": "Respuesta",
           "definir": "Por definir.", "creado": "Cerebro recién creado ({0}).", "solo": "Este cerebro es solo de {0}.", "falta": "Falta una línea que diga qué es.", "trabajar": "Cómo trabajar con {0}",
           "sobremi": "Sobre mí", "trucos": "Trucos", "nucleo": "Núcleo", "nucleoes": "Lo que sirve para todos los proyectos",
           "nucleolee": "Claude lee «{0}» al empezar cualquiera de ellos y busca en «{1}» cuando algo se traba.", "trucoses": "lo que costó aprender",
           "trucoslargo": "Lo que costó aprender y sirve para cualquier proyecto.", "respondio": "{0} respondió en **{1}**: {2}", "hecho": "Hecho: {0}", "nueva": "nueva", "viejo": "antes: {0}",
           "proyecto": "proyecto creado.", "pregunta": "Pregunta de {0}: {1}", "traida": "Traída de una copia el {0}"},
    "en": {"va": "Where it stands", "sigue": "Next", "reglas": "Rules that always apply", "indice": "Index", "antes": "Earlier", "hasta": "Until {0}:", "confirmar": "to confirm", "respuesta": "Answer",
           "definir": "To be decided.", "creado": "Brain just created ({0}).", "solo": "This brain is only about {0}.", "falta": "It still needs a line that says what it is.", "trabajar": "How to work with {0}",
           "sobremi": "About me", "trucos": "Tricks", "nucleo": "Core", "nucleoes": "What is useful in every project",
           "nucleolee": "Claude reads “{0}” when starting any of them and looks in “{1}” when something gets stuck.", "trucoses": "what was hard to learn",
           "trucoslargo": "What was hard to learn and helps in any project.", "respondio": "{0} answered in **{1}**: {2}", "hecho": "Done: {0}", "nueva": "new", "viejo": "before: {0}", "proyecto": "project created.",
           "pregunta": "Question from {0}: {1}", "traida": "Brought in from a copy on {0}"},
    "pt": {"va": "Como está", "sigue": "Próximo", "reglas": "Regras que sempre valem", "indice": "Índice", "antes": "Antes", "hasta": "Até {0}:", "confirmar": "a confirmar", "respuesta": "Resposta",
           "definir": "A definir.", "creado": "Cérebro recém-criado ({0}).", "solo": "Este cérebro é só de {0}.", "falta": "Falta uma linha dizendo o que é.", "trabajar": "Como trabalhar com {0}",
           "sobremi": "Sobre mim", "trucos": "Truques", "nucleo": "Núcleo", "nucleoes": "O que serve para todos os projetos",
           "nucleolee": "Claude lê “{0}” ao começar qualquer um deles e procura em “{1}” quando algo trava.", "trucoses": "o que custou aprender", "trucoslargo": "O que custou aprender e serve para qualquer projeto.",
           "respondio": "{0} respondeu em **{1}**: {2}", "hecho": "Feito: {0}", "nueva": "nova", "viejo": "antes: {0}", "proyecto": "projeto criado.", "pregunta": "Pergunta de {0}: {1}",
           "traida": "Trazida de uma cópia em {0}"},
}
# con qué parte cada título, sin tildes: así una nota escrita en un idioma sirve en los otros
TITULOS = {"va": ["en que va", "where it stands", "where things stand", "como esta"], "sigue": ["sigue", "next", "proximo", "a seguir"], "reglas": ["reglas", "rules", "regras"],
           "indice": ["indice", "index"], "confirmar": ["por confirmar", "to confirm", "a confirmar"]}
ANTES = ["antes", "earlier"]
POR_CONFIRMAR = "(?:por confirmar|to confirm|a confirmar)"
RESPUESTA = re.compile(r"\*\*(?:Respuesta|Answer|Resposta):\*\*")

SECRETOS = [
    ("clave de API", re.compile(r"\b(?:sk|pk|rk)[-_][A-Za-z0-9_-]{16,}")),
    ("token de GitHub", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("token de Shopify", re.compile(r"\bshp(?:at|ss|ca|pa)_[A-Fa-f0-9]{16,}")),
    ("clave de Google", re.compile(r"\bAIza[A-Za-z0-9_-]{30,}")),
    ("clave de AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("token de Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("token de Telegram", re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b")),
    ("clave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("número de tarjeta", re.compile(r"\b(?:\d{4}[ -]){3}\d{4}\b")),
    ("contraseña", re.compile(
        r"(?i)\b(?:contrase(?:ñ|n)a|password|passwd|clave|token|api[ _-]?key|secret)\b\s*(?:es|:|=)\s*"
        r"(?=\S*\d)(?=\S*[A-Za-z])[^\s`*,.;)«»]{8,}")),
]


class Aviso(Exception):
    """Algo que Claude puede corregir. Se muestra sin rastreo."""


# ---------------------------------------------------------------- texto

_TILDES = str.maketrans("áéíóúüàèìòùâêîôûäëïöñçãõ", "aeiouuaeiouaeiouaeioncao")
MESES = {"es": "ene feb mar abr may jun jul ago sep oct nov dic", "en": "jan feb mar apr may jun jul aug sep oct nov dec", "pt": "jan fev mar abr mai jun jul ago set out nov dez"}
_MESES_LARGOS = {
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
    "en": "january february march april may june july august september october november december",
    "pt": "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro"}
# cada idioma tiene sus palabras vacías y sus terminaciones: las mismas de texto.js
_LISTAS = {
    "es": """a al algo ante aqui asi aun cada como con cual cuales cuando cuanta cuanto cuantas cuantos de del
        desde donde dos e el ella ellos en entre era es esa ese eso esta estan este esto fue ha hace hacemos hacen hacer hago hagas hagan
        hay la las le les lo los me mi mis mucho muy nada ni no nos o para pero por porque que quien quienes se sea
        segun ser si sin sobre son su sus tan te tiene tienen todo tu tus un una uno unos y ya yo usa usan usamos va van
        sale salen queda quedan dice dime saber""",
    "en": """a about all am an and any are as at be been being but by can could did do does doing done each every for from
        get gets go goes going got had has have having he her here his how i if in into is it its just know let made make makes may me might must
        my no nor not of off on only or our out over own say says shall she should so some than that the their them then there these they this those to too
        under up us use used uses using very was we were what when where which while who whom whose why will with without would you your""",
    "pt": """a ao aos aquela aquele aqui as assim ate cada com como da das de dela dele deles diz do dos dois e ela elas ele eles em entre era essa esse esta estao este
        eu faz fazem fazemos fazer foi ha isso isto ja la lhe mais mas me meu meus mim minha minhas muito na nada nao nas nem no nos nossa nosso num numa o onde os ou
        para pela pelas pelo pelos por porque qual quais quando quanta quantas quanto quantos que quem saber se sem ser seu seus so sobre sao sua suas tambem te tem temos
        ter toda todas todo todos tu um uma umas uns usa usam usamos vai vao voce voces fica ficam""",
}
_TERMINACIONES = {
    "es": """amientos amiento imientos imiento aciones acion uciones ucion adoras adores adora ador idades idad
        amente mente ancias ancia encias encia ismos ismo istas ista ables able ibles ible osos osas oso osa
        ariamos eriamos iriamos aremos eremos iremos aramos ieramos asemos abamos ariais arian erian irian aria eria iria
        aron ieron aban ando iendo yendo aran eran iran ados adas idos idas ado ada ido ida aba ia ian
        ar er ir an en as es os a e o i""",
    "en": """izations ization ations ation ments ment nesses ness ingly edly ings ing iest ier ied ies ers er est ed es ly s e y""",
    "pt": """amentos amento imentos imento acoes acao icoes icao ucoes ucao adoras adores adora ador idades idade
        amente mente ancias ancia encias encia ismos ismo istas ista aveis avel iveis ivel osos osas oso osa
        ariamos eriamos iriamos aremos eremos iremos assemos avamos ariam eriam iriam aria eria iria
        aram eram iram ando endo indo avam ados adas idos idas ado ada ido ida ava iam ia
        ar er ir am em ou eu iu as es os a e o i""",
}


class _Reglas:
    """Cómo se buscan las palabras y las fechas en un idioma."""

    def __init__(self, l: str):
        mes = {m: i for lista in (MESES[l], _MESES_LARGOS[l]) for i, m in enumerate(lista.split(), 1)}
        mes |= {"es": {"set": 9, "sept": 9, "setiembre": 9}, "en": {"sept": 9}}.get(l, {})
        m = "|".join(sorted(mes, key=len, reverse=True))
        numeros = re.compile(r"(?<![\d.,/-])(\d{1,2})[-/](\d{1,2})(?:[-/](?:\d{4}|\d{2}))?(?![\d-])")
        self.vacias = set(_LISTAS[l].split())
        self.sufijos = sorted(_TERMINACIONES[l].split(), key=len, reverse=True)
        self.fechas = [(re.compile(r"\b\d{4}-(\d{2})-(\d{2})\b"), lambda x: (int(x[2]), int(x[1])))]
        if l == "en":
            self.fechas += [(re.compile(rf"\b({m})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?!:)"), lambda x: (int(x[2]), mes[x[1]])),
                            (re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({m})\b"), lambda x: (int(x[1]), mes[x[2]])),
                            (numeros, lambda x: (int(x[1]), int(x[2])) if int(x[1]) > 12 else (int(x[2]), int(x[1])))]
        else:
            self.fechas += [(re.compile(rf"\b(\d{{1,2}})\s*(?:de\s+|-)?({m})\b"), lambda x: (int(x[1]), mes[x[2]])),
                            (numeros, lambda x: (int(x[1]), int(x[2])))]


_REGLAS: dict[str, _Reglas] = {}
_LENGUA: str | None = None


def lengua() -> str:
    """El idioma de la app: «es», «en» o «pt». Manda en cómo se busca y en qué idioma quedan los títulos de las notas."""
    global _LENGUA
    if _LENGUA is None:
        l = ficha("nucleo").get("lengua")
        _LENGUA = l if l in PALABRAS else "es"
    return _LENGUA


def reglas() -> _Reglas:
    l = lengua()
    if l not in _REGLAS:
        _REGLAS[l] = _Reglas(l)
    return _REGLAS[l]


def palabra(clave: str, *x) -> str:
    return re.sub(r"\{(\d)\}", lambda m: str(x[int(m[1])]), PALABRAS[lengua()][clave])


def es_titulo(t: str, clave: str) -> bool:
    """¿Este título es el de esa sección, en cualquiera de los idiomas?"""
    p = plano(t).strip(" :.¿?")
    return p in ANTES if clave == "antes" else any(p.startswith(x) for x in TITULOS[clave])


def plano(t: str) -> str:
    """Minúsculas y sin tildes, para comparar."""
    return t.lower().translate(_TILDES)


def sacar_fechas(p: str) -> tuple[list[str], str]:
    """Una ficha por cada fecha («31 dic», «31-12» y «2026-12-31» dan la misma) y el texto sin ellas."""
    out = []
    def cambia(m):
        d, mes = leer(m)
        if 1 <= d <= 31 and 1 <= mes <= 12:
            out.append(f"#{mes:02d}{d:02d}")
            return " "
        return m[0]
    for patron, leer in reglas().fechas:
        p = patron.sub(cambia, p)
    return out, p


def fichas(t: str) -> list[str]:
    """Palabras de un texto, más una ficha por cada fecha."""
    p = plano(t)
    return re.findall(r"[a-z0-9]+", p) + sacar_fechas(p)[0]


_PRONOMBRE = re.compile(r"(.{2,}(?:ar|er|ir|ando|iendo))(?:se)?(?:me|se|la|le|lo|las|les|los|nos)$")


def raiz(w: str) -> str:
    """Raíz simple: «subir», «subida», «subirlo» y «suben» dan lo mismo; en inglés, «ship», «shipping» y «shipped»."""
    if len(w) < 4 or not w.isalpha():
        return w
    l = lengua()
    m = _PRONOMBRE.match(w) if l == "es" else None
    if m:
        w = m[1]
    for suf in reglas().sufijos:
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)]
            break
    return re.sub(r"([bdgmnprt])\1$", r"\1", w) if l == "en" else w


def raices(t: str) -> list[str]:
    """Lo que vale la pena buscar de una pregunta."""
    fechas, resto = sacar_fechas(plano(t))
    out = fechas + [raiz(w) for w in re.findall(r"[a-z0-9]+", resto)
                    if w not in reglas().vacias and w != "00" and (len(w) > 1 or w.isdigit())]
    return list(dict.fromkeys(out))


def parejas(t: str) -> list[tuple[str, str]]:
    """Palabras útiles que van seguidas en la pregunta, como «más visto» o «primera frase»."""
    out, ant = [], None
    for w in re.findall(r"[a-z0-9]+", plano(t)):
        r = raiz(w) if w not in reglas().vacias and (len(w) > 1 or w.isdigit()) else None
        if ant and r:
            out.append((ant, r))
        ant = r
    return out


def parecido(a: str, b: str) -> float:
    """0 a 1: cuántas palabras comparten dos textos."""
    x = {f for f in fichas(a) if f not in reglas().vacias}
    y = {f for f in fichas(b) if f not in reglas().vacias}
    return len(x & y) / len(x | y) if x and y else 0.0


def buscar_secreto(t: str) -> str | None:
    for nombre, patron in SECRETOS:
        if patron.search(t):
            return nombre
    return None


# ---------------------------------------------------------------- notas

def leer(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def escribir(p: Path, t: str) -> None:
    """Escribe completo o no escribe: nunca deja una nota a medias."""
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(t.rstrip() + "\n")
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def separar(t: str) -> tuple[dict[str, str], str, str]:
    """Devuelve (propiedades, encabezado tal cual, cuerpo)."""
    m = re.match(r"---\n(.*?)\n---\n?", t, re.S)
    if not m:
        return {}, "", t
    props = {}
    for linea in m[1].splitlines():
        if re.match(r"[\w-]+\s*:", linea):
            k, v = linea.split(":", 1)
            props[k.strip()] = v.strip().strip("\"'")
    return props, m[0], t[m.end():]


def con_propiedad(t: str, clave: str, valor: str) -> str:
    props, cab, cuerpo = separar(t)
    if not cab:
        return f"---\n{clave}: {valor}\n---\n{t.lstrip()}"
    linea = f"{clave}: {valor}"
    if clave in props:
        cab = re.sub(rf"(?m)^{re.escape(clave)}\s*:.*$", lambda _: linea, cab, count=1)
    else:
        cab = cab[: cab.rindex("---")] + linea + "\n---\n"
    return cab + cuerpo


def nombre_nota(titulo: str) -> str:
    """Título que sirve como archivo en Windows y como enlace en Obsidian."""
    n = re.sub(r'[\\/:*?"<>|#^\[\]¿¡]', " ", titulo)
    n = re.sub(r"\s+", " ", n).strip(" .")
    if not n:
        raise Aviso("El título queda vacío.")
    if re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", n):
        n += " (nota)"
    return n[:90].strip(" .")


@dataclass
class Trozo:
    ruta: Path
    titulo: str
    apodos: str
    seccion: str
    texto: str
    antigua: bool
    estado: str


def trozar(ruta: Path, tope: int = 700) -> list[Trozo]:
    """Parte una nota en pedazos que se entienden solos: una viñeta, un párrafo o una fila de tabla."""
    props, _, cuerpo = separar(leer(ruta))
    estado = props.get("estado", "") or "vigente"
    out: list[Trozo] = []
    sec, vieja_en = "", 0            # vieja_en: nivel del título «Antes» que nos contiene
    buf: list[str] = []
    en_codigo = False
    tabla: list[str] = []

    def soltar():
        nonlocal buf
        t = "\n".join(buf).strip()
        buf = []
        if t and not re.fullmatch(r"[-*_\s]+", t):
            out.append(Trozo(ruta, ruta.stem, props.get("aliases", ""), sec, t,
                             bool(vieja_en) or plano(estado).startswith("reemplaz"), estado))

    for linea in cuerpo.split("\n"):
        if linea.lstrip().startswith("```"):
            en_codigo = not en_codigo
            buf.append(linea)
            if not en_codigo:
                soltar()
            continue
        if en_codigo:
            buf.append(linea)
            if sum(map(len, buf)) > tope:
                soltar()
            continue
        m = re.match(r"(#{1,6})\s+(.*)", linea)
        if m:
            soltar()
            tabla = []
            nivel = len(m[1])
            if vieja_en and nivel <= vieja_en:
                vieja_en = 0
            if es_titulo(m[2], "antes"):
                vieja_en = nivel
            sec = m[2].strip() if nivel > 1 else ""
            continue
        if linea.lstrip().startswith("|"):
            if not tabla:
                soltar()
                tabla = [linea]
            elif len(tabla) == 1 and re.fullmatch(r"[|:\-\s]+", linea):
                tabla.append(linea)
            else:
                buf = [*tabla, linea]
                soltar()
            continue
        tabla = []
        if not linea.strip():
            soltar()
            continue
        if re.match(r"([-*+]|\d+[.)])\s", linea) or sum(map(len, buf)) + len(linea) > tope:
            soltar()
        buf.append(linea)
    soltar()
    return out


# ---------------------------------------------------------------- proyectos

@dataclass
class Proyecto:
    nombre: str
    carpeta: str
    apodos: list[str]
    lugares: str
    estado: str

    @property
    def dir(self) -> Path:
        return RAIZ / self.carpeta


NUCLEO = Proyecto("Núcleo", "nucleo", ["núcleo", "nucleo", "trucos", "core", "tricks", "truques"], "", "activo")


def ficha(pid: str) -> dict:
    f = RAIZ / pid / ".proyecto.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def poner_ficha(pid: str, d: dict) -> None:
    global _LENGUA
    if pid == "nucleo":
        _LENGUA = None
    escribir(RAIZ / pid / ".proyecto.json", json.dumps(d, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- la persona

def persona() -> dict:
    """Quién es y cómo le gusta que le hablen. Lo elige en la app, en «Personalizar»."""
    return ficha("nucleo").get("persona") or {}


def nombre_limpio(n) -> str:
    """Sin signos que confundan la firma de un dato, como «(Ana, 2026-12-26)»."""
    return " ".join(re.sub(r"[()\[\]{}|,;:*_#<>`\"\\/]", " ", str(n or "")).split())[:40].strip()


def quien(inicio: bool = False) -> str:
    n = nombre_limpio(persona().get("nombre")) or "la persona"
    return n[0].upper() + n[1:] if inicio else n


def nota_persona() -> str:
    """La nota del núcleo que habla de ella."""
    return persona().get("nota") or palabra("sobremi")


def estilo() -> str:
    """Lo que eligió para que Claude le hable, en una línea. La app arma la misma frase para mostrársela."""
    p = persona()
    idioma = " ".join(str(p.get("idioma") or "").split()) or ("" if lengua() == "es" else lengua())       # la app en otro idioma ya dice cuál prefiere
    como = [f"en {IDIOMAS.get(idioma, idioma)}" if idioma else "", TRATOS.get(p.get("trato"), "") if idioma in ("", "es") else "", TONOS.get(p.get("tono"), "")]
    t = ", ".join(x for x in como if x)
    return " ".join(x for x in (f"Háblale {t}." if t else "", LARGOS.get(p.get("largo"), "")) if x)


def modelo_de(peso: str) -> str:
    """El modelo que la persona usa para un peso: el que eligió, o el de siempre."""
    clave, siempre = PESOS[peso][:2]
    v = persona().get(clave)
    return v if v in MODELOS else siempre


def texto_modelos() -> str:
    """Cómo se elige el modelo de cada trabajo. Se muestra al abrir un cerebro, así vale aunque la skill guardada sea vieja."""
    modo = persona().get("modelo")
    if modo == "no":
        return ""
    q = quien()
    t = ["# El modelo que basta", "",
         f"Vale en todo el chat, no solo al empezar. Cada vez que {q} te pide un trabajo, o el proyecto pasa a otra etapa, pésalo por cuánto hay que pensar y cuánto cuesta equivocarse, no por lo largo que es. Hazlo solo, sin que te lo pida, y dilo en una línea antes de partir: «Peso medio: basta {MODELOS[modelo_de('medio')]}». Si el que sigue pesa lo mismo que el anterior, no lo repitas. Las preguntas rápidas no se pesan.", ""]
    t += [f"- {k.capitalize()}: {MODELOS[modelo_de(k)]}, esfuerzo {v[2]}. {v[3]}" for k, v in PESOS.items()]
    t += ["", f"- El modelo de este chat lo elige {q} en el selector: tú no lo cambias ni digas que lo cambiaste.",
          "- Si el trabajo pide uno mayor que el de este chat, dilo antes de empezar y espera su respuesta. Si te dice que sigas así, sigue."]
    if modo == "avisa":
        t.append(f"- No lances ayudantes por esto: {q} prefirió que solo le avises.")
    else:
        t += [f"- Si una parte es más liviana que el modelo de este chat y es grande (diez acciones o varias páginas), se entiende sola y se comprueba barato, pásala a un ayudante con el modelo y el esfuerzo de su peso. {quien(True)} lo eligió así en su app: no hace falta preguntarle. Nunca uno más caro que el de este chat. Si aquí no puedes lanzar ayudantes o elegirles modelo, hazla tú.",
              "- Lo chico hazlo tú: lanzar un ayudante ya cuesta más que la tarea.",
              "- Nunca se reparte: entender qué quiere, el plan, las decisiones, publicar, enviar, pagar, borrar, guardar en su app, lo que lleva claves y la revisión final. Lo que vuelve se comprueba antes de darlo por bueno."]
    t += ["- Al terminar una etapa, di en una línea qué viene y con qué modelo basta. Si es más liviano que el de este chat, propón cambiarlo en el selector; si es más pesado, avísalo ahora y no a mitad de camino.",
          f"- Si {q} corrige qué modelo va para algo, guárdalo: «gusto modelo_medio=opus», o «gusto --regla» si es un caso puntual."]
    return "\n".join(t)


def recordar_modelo() -> str:
    """Una línea que sale cada vez que se guarda. En un chat largo, lo que se leyó al abrir queda lejos: así Claude lo sigue diciendo."""
    if persona().get("modelo") == "no":
        return ""
    return f"El próximo trabajo, pésalo antes de partir y dile a {quien()} qué modelo basta, si cambió: " + ", ".join(f"{k} {MODELOS[modelo_de(k)]}" for k in PESOS) + "."


def sin_firma(t: str) -> str:
    """Le saca a un dato quién lo dijo y cuándo."""
    return re.sub(rf"\s*\((?:Claude|prueba|dato|{re.escape(quien())}|[^\s(),][^(),]{{0,39}}, \d{{4}}-\d\d-\d\d)[^()]*\)\s*$", "", t)


def mapa() -> list[Proyecto]:
    out = []
    for f in RAIZ.glob("*/.proyecto.json"):
        d = ficha(f.parent.name)
        if f.parent.name != "nucleo" and not d.get("pendiente") and not d.get("borrado"):
            out.append((d.get("orden", 99), Proyecto(d.get("nombre", f.parent.name), f.parent.name, list(d.get("apodos") or []), d.get("lugares", ""), "activo")))
    return [p for _, p in sorted(out, key=lambda x: (x[0], x[1].nombre))]


def padres(p: Proyecto) -> list[Proyecto]:
    """Los cerebros dentro de los que va este, del más cercano al más general."""
    if p is NUCLEO:
        return []
    ps, out, vistos = {x.carpeta: x for x in mapa()}, [], {p.carpeta}
    d = ficha(p.carpeta).get("dentro")
    while d and d in ps and d not in vistos:
        out.append(ps[d])
        vistos.add(d)
        d = ficha(d).get("dentro")
    return out


def hijos(p: Proyecto) -> list[Proyecto]:
    """Los cerebros que van dentro de este."""
    return [] if p is NUCLEO else [x for x in mapa() if x.carpeta != p.carpeta and ficha(x.carpeta).get("dentro") == p.carpeta]


def poner_dentro(nombre: str, donde: str | None) -> str:
    """Mete un cerebro dentro de otro, o lo deja suelto. No mueve ni mezcla notas: solo dice de quién hereda."""
    p = buscar_proyecto(nombre)
    if p is NUCLEO:
        raise Aviso("El Núcleo ya vale para todos: no va dentro de otro.")
    d = ficha(p.carpeta)
    if not donde:
        if not d.get("dentro"):
            return f"{p.nombre} ya está suelto, directo en el cerebro grande."
        d.pop("dentro")
        poner_ficha(p.carpeta, d)
        return f"{p.nombre} quedó suelto, directo en el cerebro grande. Falta «llevar»."
    q = buscar_proyecto(donde)
    if q is NUCLEO:
        raise Aviso("Nada va dentro del Núcleo: lo que tiene ya vale para todos.")
    if q.carpeta == p.carpeta or p.carpeta in {x.carpeta for x in padres(q)}:
        raise Aviso(f"{q.nombre} va dentro de {p.nombre}: no pueden quedar uno dentro del otro.")
    d["dentro"] = q.carpeta
    poner_ficha(p.carpeta, d)
    return (f"{p.nombre} ahora va dentro de {q.nombre}. Sus notas siguen separadas: lo de {q.nombre} también vale en {p.nombre}, "
            f"y lo que sirva para todo {q.nombre} se guarda en {q.nombre}. Falta «llevar».")


def pendientes() -> list[tuple[str, str, list[str]]]:
    """Proyectos que ya salen en la app, pero con sus notas todavía en otra parte."""
    fs = [ficha(f.parent.name) for f in RAIZ.glob("*/.proyecto.json")]
    return [(d["nombre"], d["pendiente"], list(d.get("apodos") or [])) for d in fs if d.get("pendiente")]


def avisar_pendiente(texto: str, creando: bool = False, otro: bool = False) -> None:
    q = f" {' '.join(fichas(texto))} "
    for nombre, donde, apodos in pendientes():
        for n in (" ".join(fichas(x)) for x in [nombre, *apodos]):
            igual = f" {n} " in q
            if igual or (len(q) >= 6 and q in f" {n} " and not otro):
                raise Aviso(f"{nombre} todavía no está pasado a la app. Sus notas siguen en {donde}. "
                            "Trabaja con esas y no lo crees aquí: quedaría partido en dos."
                            + (" Si de verdad es otro proyecto, repite con --otro." if creando and not igual else ""))


def buscar_proyecto(texto: str) -> Proyecto:
    q = " ".join(fichas(texto))
    ps = mapa()
    if q in {" ".join(fichas(a)) for a in NUCLEO.apodos}:
        return NUCLEO
    def nombres(p):
        return {" ".join(fichas(n)) for n in [p.nombre, p.carpeta, *p.apodos]}
    exactos = [p for p in ps if q in nombres(p)]
    if len(exactos) == 1:
        return exactos[0]
    if not exactos:
        avisar_pendiente(texto)
    if not exactos and len(q) >= 3:
        cerca = [p for p in ps if any(q in n or (len(n) >= 4 and n in q) for n in nombres(p))]
        if len(cerca) == 1:
            return cerca[0]
        exactos = cerca
    lista = ", ".join(p.nombre for p in (exactos or ps)) or "ninguno todavía"
    if exactos:
        raise Aviso(f"«{texto}» puede ser más de un proyecto: {lista}. Usa el nombre completo.")
    raise Aviso(f"No hay un proyecto «{texto}». Los que hay: {lista}. Para crear uno: cerebro.py nuevo \"{texto}\"")


def notas(p: Proyecto, historia: bool = False) -> list[Path]:
    out = []
    for f in sorted(p.dir.rglob("*.md")):
        partes = f.relative_to(p.dir).parts
        if any(x.startswith(".") for x in partes) or f.name in {"MEMORY.md", "examen.md"}:
            continue
        if p is NUCLEO and f.stem == nota_persona():
            continue
        if not historia and partes[0] in HISTORIA:
            continue
        out.append(f)
    return out


def dentro(p: Proyecto, f: Path) -> Path:
    """La frontera: ninguna nota de un proyecto puede caer en la carpeta de otro."""
    f = f.resolve()
    if p.dir.resolve() not in f.parents:
        raise Aviso(f"BLOQUEADO: esa nota quedaría fuera de {p.nombre}. Cada proyecto escribe solo en su cerebro.")
    return f


def ubicar_nota(p: Proyecto, titulo: str) -> Path | None:
    q = plano(nombre_nota(titulo.removesuffix(".md")))
    iguales = [f for f in notas(p, historia=True) if plano(f.stem) == q]
    vigentes = [f for f in iguales if f.relative_to(p.dir).parts[0] not in HISTORIA]
    return (vigentes or iguales or [None])[0]


# ---------------------------------------------------------------- leer: cargar y buscar

def cambios_desde_mantencion(p: Proyecto) -> tuple[int, str]:
    props = separar(leer(p.dir / "MEMORY.md"))[0] if (p.dir / "MEMORY.md").exists() else {}
    desde = props.get("mantenido", "0000-00-00")
    n = 0
    for f in (p.dir / "diario").glob("*.md"):
        if f.stem > desde:
            n += sum(1 for l in leer(f).splitlines() if l.startswith("- "))
    return n, desde


def texto_nucleo() -> str:
    """Lo primero que lee Claude, en cualquier cerebro: cómo le gusta trabajar a la persona."""
    f = RAIZ / "nucleo" / f"{nota_persona()}.md"
    t, e = separar(leer(f))[2].strip() if f.exists() else "", estilo()
    if not e:
        return t
    m = re.match(r"# .*", t)
    cab, resto = (m[0], t[m.end():].strip()) if m else ("# " + palabra("trabajar", quien()), t)
    return f"{cab}\n\n- {e}" + (("\n" if re.match(r"[-*+] ", resto) else "\n\n") + resto if resto else "")


def dudas(p: Proyecto) -> tuple[list[str], list[str]]:
    """(lo que la persona tiene que responder, lo que ya respondió y falta pasar en limpio)"""
    faltan, listas = [], []
    for f in notas(p):
        for t in trozar(f):
            if t.antigua or not (es_titulo(t.seccion, "confirmar") or re.search(rf"\([^()]*{POR_CONFIRMAR}\)\s*$", t.texto) or RESPUESTA.search(t.texto)):
                continue
            (listas if RESPUESTA.search(t.texto) else faltan).append(f"- [[{f.stem}]]: {corto(t.texto, 260)}")
    return faltan, listas


def tocadas_a_mano(p: Proyecto, dias: int = 7) -> list[str]:
    """Notas que la persona cambió en la app hace poco."""
    base, desde = leer_base(), (datetime.now(timezone.utc) - timedelta(days=dias)).isoformat()
    xs = sorted(((d["d"]["act"], d["d"]["ruta"]) for r, d in base.items() if r.startswith(f"proyectos/{p.carpeta}/notas/")
                 and d["d"].get("por") not in (None, "", YO) and d["d"].get("act", "") > desde and not d["d"]["ruta"].startswith("diario/")), reverse=True)
    return [f"{ruta.split('/')[-1]} ({act[:10]})" for act, ruta in xs[:6]]


def activo() -> Proyecto | None:
    """El cerebro con el que está trabajando este chat."""
    a = leer_json("activo.json").get("id")
    return next((p for p in mapa() if p.carpeta == a), None)


def abierto_en_la_app(ahora: datetime | None = None) -> tuple[Proyecto, str] | None:
    """El cerebro que la persona abrió último en la app, si fue hace menos de medio día: ese es el que quiere usar."""
    xs = sorted(((ficha(p.carpeta).get("abierto") or "", i, p) for i, p in enumerate(mapa())), key=lambda x: x[:2])
    if not xs or not xs[-1][0]:
        return None
    m = ((ahora or datetime.now(timezone.utc)) - datetime.fromisoformat(xs[-1][0].replace("Z", "+00:00"))).total_seconds() / 60
    return (xs[-1][2], "recién" if m < 2 else f"hace {m:.0f} minutos" if m < 90 else f"hace {m / 60:.0f} horas") if m < 720 else None


def abrir(nombre: str) -> str:
    """Abre un cerebro: desde aquí, este chat lee y guarda solo en él."""
    p, antes = buscar_proyecto(nombre), activo()
    t = texto_cargar(nombre)
    if p is NUCLEO:
        return t
    guardar_json("activo.json", {"id": p.carpeta})
    aviso = (f"# Cerebro activo: {p.nombre}\n\nEsta es tu memoria en este chat, más lo de {quien()} que vale para todos. "
             "Lo de sus otros proyectos no se usa ni se guarda aquí, aunque lo recuerdes por otro lado, salvo que lo pida. "
             "Si tu memoria general dice otra cosa, valen estas notas. Para cambiar de cerebro: «cargar <otro>». "
             "Si pide cambiar cómo le hablas o cómo se ve su app: «gusto».")
    if antes and antes.carpeta != p.carpeta:
        aviso += f"\n\nAntes estaba abierto {antes.nombre}. Lo que leíste de ahí ya no cuenta."
    return "\n\n".join(x for x in (aviso, t, texto_familia(p), texto_modelos(), falta_indice(), aviso_version()) if x)


def del_activo(nombre: str) -> Proyecto:
    """Un chat trabaja con un cerebro a la vez. Aquí se corta lo que sea de otro."""
    p, a = buscar_proyecto(nombre), activo()
    if p is NUCLEO or (a and a.carpeta == p.carpeta):
        return p
    if a and p.carpeta in {x.carpeta for x in padres(a)}:      # uno de los que van arriba: lo de toda la familia se guarda ahí
        if not (p.dir / "MEMORY.md").exists():                  # sin sus notas aquí se escribiría encima de lo que ya tiene
            raise Aviso(f"Falta traer las notas de {p.nombre}, que va arriba de {a.nombre}: pide proyectos/{p.carpeta}/notas (db_query con as_file), «traer» y repite.")
        return p
    if a:
        raise Aviso(f"Este chat está con el cerebro {a.nombre}, y eso es de {p.nombre}. No se mezclan. "
                    f"Si {quien()} quiere pasar a {p.nombre}, ábrelo primero: cargar {p.carpeta}")
    guardar_json("activo.json", {"id": p.carpeta})
    return p


def texto_cargar(nombre: str | None) -> str:
    partes = [texto_nucleo()]
    if not nombre:
        filas, vistos = [], set()

        def fila(p: Proyecto, nivel: int) -> None:
            if p.carpeta not in vistos:
                vistos.add(p.carpeta)
                filas.append(f"{'  ' * nivel}- **{p.nombre}** ({p.carpeta}): {ficha(p.carpeta).get('que_es') or 'sin descripción'}")
                for h in hijos(p):
                    fila(h, nivel + 1)

        for p in [x for x in mapa() if not padres(x)] + mapa():
            fila(p, 0)
        partes.append("# Cerebros\n" + ("\n".join(filas) or "Todavía no hay ninguno."))
        if filas:
            partes.append("Qué conceptos tiene cada uno: «macro». En cuál hay algo sobre un tema: «donde \"pregunta\"».")
        if filas:
            u = abierto_en_la_app()
            partes.append("Se trabaja con uno a la vez, y ese es la memoria del chat. " + (
                f"{quien(True)} abrió **{u[0].nombre}** en la app {u[1]}. Si no dijo otro, es ese: pide proyectos/{u[0].carpeta}/notas, «traer», «cargar {u[0].carpeta}», y dile en una línea en cuál entraste."
                if u else f"Pregúntale a {quien()} con cuál, y ábrelo con «cargar <id>».")
                + " Si solo pide cambiar cómo le hablas o cómo se ve su app, no hace falta abrir ninguno: «gusto».")
        if pendientes():
            partes.append("Con sus notas todavía en otra parte: " + ", ".join(n for n, *_ in pendientes()) + ".")
        return "\n\n".join(x for x in partes if x)
    p = buscar_proyecto(nombre)
    mem = p.dir / "MEMORY.md"
    if not mem.exists():
        raise Aviso(f"Falta traer las notas de {p.nombre}: pide la colección proyectos/{p.carpeta}/notas y pásala con «traer {p.carpeta}=archivo».")
    partes.append(separar(leer(mem))[2].strip())
    faltan, listas = dudas(p)
    if listas:
        partes.append(f"## {quien(True)} ya respondió\n\nPásalo en limpio a su nota y borra la pregunta.\n\n" + "\n".join(listas))
    if faltan:
        partes.append(f"## Falta que {quien()} responda\n\n" + "\n".join(faltan))
    pie = []
    if tocadas_a_mano(p):
        pie.append(f"{quien(True)} cambió en la app: " + ", ".join(tocadas_a_mano(p)) + ".")
    if p.lugares:
        pie.append(f"Fuera de la app: {p.lugares}")
    n, desde = cambios_desde_mantencion(p)
    if n >= CAMBIOS_MANTENCION:
        pie.append(f"TOCA MANTENCIÓN: {n} cambios desde {desde}. Antes de terminar: revisar, unir lo repetido, bajar lo viejo a «Antes», achicar MEMORY y poner la fecha de hoy en «mantenido».")
    partes.append("\n".join(pie))
    t = "\n\n".join(x for x in partes if x)
    if len(t) > TOPE_ARRANQUE:
        t = t[: TOPE_ARRANQUE - 120] + f"\n\n[CORTADO: el arranque pasa de {TOPE_ARRANQUE} caracteres. Achica MEMORY.md.]"
    return t


# ---------------------------------------------------------------- el cerebro grande

def para_que(memoria: str) -> dict[str, str]:
    """De la sección «Índice» del resumen: nombre de la nota, sin tildes → para qué sirve."""
    out, en_indice = {}, False
    for linea in separar(memoria)[2].split("\n"):
        m = re.match(r"(#{1,6})\s+(.*)", linea)
        if m:
            en_indice = es_titulo(m[2], "indice")
            continue
        m = en_indice and re.search(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]\s*[:—–-]?\s*(.*)$", linea)
        if m:
            out.setdefault(plano(m[1].strip().split("/")[-1]), m[2].strip()[:140])
    return out


def conceptos(pid: str) -> dict | None:
    """Lo que el cerebro grande sabe de un cerebro: sus conceptos, uno por nota, sin los datos.

    Cada concepto es [ruta, apodos, para qué sirve, secciones, palabras clave, cuántos datos tiene].
    La app arma el mismo en Texto.conceptos, y pruebas/iguales.js revisa que salgan iguales."""
    carpeta = RAIZ / pid
    rutas = {f.relative_to(carpeta).with_suffix("").as_posix(): f for f in carpeta.rglob("*.md")} if carpeta.is_dir() else {}
    if "MEMORY" not in rutas and not (pid == "nucleo" and rutas):       # sus notas no están aquí: no se puede saber qué tiene
        return None
    para, lista = para_que(leer(rutas["MEMORY"])) if "MEMORY" in rutas else {}, []
    for ruta in sorted(rutas):
        if any(x.startswith(".") for x in ruta.split("/")) or ruta in ("MEMORY", "examen") or ruta.startswith(("diario/", "archivo/")):
            continue
        f = rutas[ruta]
        trozos = [t for t in trozar(f) if not t.antigua]
        titulo, apodos = ruta.split("/")[-1], (separar(leer(f))[0].get("aliases") or "").strip()[:120]
        secciones = [s[:60] for s in list(dict.fromkeys(t.seccion for t in trozos if t.seccion))[:MAX_SECCIONES]]
        pq = para.get(plano(titulo), "")
        cuenta = Counter(raiz(x) for t in trozos for x in fichas(t.texto) if len(x) >= 4 and x.isalpha() and x not in reglas().vacias)
        ya = {raiz(x) for campo in (titulo, apodos, pq, *secciones) for x in fichas(campo)}
        claves = [r for r, _ in sorted(cuenta.items(), key=lambda x: (-x[1], x[0])) if r not in ya][:MAX_CLAVES]
        lista.append([ruta, apodos, pq, secciones, claves, len(trozos)])
    total = len(lista)
    if total > MAX_CONCEPTOS:           # un cerebro enorme pasa los que más dicen: primero los que el resumen explica, después los que tienen más datos
        lista = sorted(sorted(lista, key=lambda c: (not c[2], -c[5], c[0]))[:MAX_CONCEPTOS], key=lambda c: c[0])
    return {"v": V_INDICE, "n": total, "conceptos": json.dumps(lista, ensure_ascii=False, separators=(",", ":"))}


def mismo_indice(a: dict | None, b: dict | None) -> bool:
    try:
        return bool(a and b) and a.get("v") == b.get("v") and a.get("n") == b.get("n") and json.loads(a.get("conceptos") or "[]") == json.loads(b.get("conceptos") or "[]")
    except ValueError:
        return False


def indice_de(pid: str) -> list | None:
    """Los conceptos de un cerebro: recién sacados si sus notas están aquí; si no, lo último que guardó la app."""
    d = conceptos(pid) or (leer_base().get(f"indice/{pid}") or {}).get("d") or {}
    try:
        l = json.loads(d.get("conceptos") or "null")
    except ValueError:
        return None
    return [c for c in l if isinstance(c, list) and len(c) >= 6] if isinstance(l, list) else None


def hay_indice() -> bool:
    """¿Ya se pidió a la app la colección «indice»? Sin eso no se sabe qué versión tiene cada uno, y no se escribe."""
    return bool(leer_json("indice.json").get("traido"))


def falta_indice() -> str:
    return "" if hay_indice() else ("Para buscar en todos los cerebros de una vez y dejar al día el índice general: pide la colección «indice» "
                                    "(db_query con as_file y limit 1000) y «traer». Si viene vacía: «traer @indice=-».")


def linaje(p: Proyecto) -> str:
    return " › ".join(x.nombre for x in [*reversed(padres(p)), p])


def titulos_de(pid: str, n: int = 12) -> str:
    idx = indice_de(pid)
    if idx is None:
        return ""
    ts = [str(c[0]).split("/")[-1] for c in idx]
    return " · ".join(ts[:n]) + (f" · y {len(ts) - n} más" if len(ts) > n else "") if ts else "sin notas todavía"


def texto_macro() -> str:
    """El cerebro grande: todos los cerebros, cuál va dentro de cuál y qué conceptos tiene cada uno."""
    ps = mapa()
    if not ps:
        return "Todavía no hay cerebros."
    ids, de = {p.carpeta for p in ps}, {}
    for p in ps:
        d = ficha(p.carpeta).get("dentro")
        de.setdefault(d if d in ids and d != p.carpeta else "", []).append(p)

    def armar(n: int) -> str:
        lineas, vistos = [], set()

        def poner(p: Proyecto, nivel: int) -> None:
            if p.carpeta in vistos:
                return
            vistos.add(p.carpeta)
            sangria, ts = "  " * nivel, titulos_de(p.carpeta, n)
            lineas.append(f"{sangria}- **{p.nombre}** ({p.carpeta}): {corto(ficha(p.carpeta).get('que_es') or 'sin descripción', 110)}")
            lineas.append(f"{sangria}  Conceptos: {ts}" if ts else f"{sangria}  Sin índice todavía.")
            for h in de.get(p.carpeta, []):
                poner(h, nivel + 1)

        for p in de.get("", []):
            poner(p, 0)
        for p in ps:                # si dos quedaron uno dentro del otro por error, igual salen
            poner(p, 0)
        return "\n".join(lineas)

    cuerpo = next((t for t in map(armar, (12, 6, 3)) if len(t) <= TOPE_MACRO), armar(1))
    nuc = titulos_de("nucleo")
    return "\n\n".join(x for x in (
        f"# Cerebro grande: {len(ps)} cerebros y el Núcleo",
        "El Núcleo vale para todos" + (f" ({nuc})" if nuc else "") + ". Cada cerebro guarda solo lo suyo. Lo del que va arriba también vale en los de adentro.",
        cuerpo,
        "Para saber en cuál hay algo: «donde \"pregunta\"». Un concepto es una nota; sus datos se leen con «buscar» o «ideas».",
        falta_indice()) if x)


def pesos_concepto(c: list) -> dict[str, float]:
    """Cuánto pesa cada palabra de un concepto: su nombre y apodos más que para qué sirve, y eso más que sus secciones y palabras clave."""
    ruta, apodos, pq, secciones, claves = str(c[0]), str(c[1] or ""), str(c[2] or ""), c[3] or [], c[4] or []
    w: dict[str, float] = {}

    def pon(texto: str, peso: float) -> None:
        for f in fichas(texto):
            r = raiz(f)
            if w.get(r, 0) < peso:
                w[r] = peso

    partes = ruta.split("/")
    pon(partes[-1], 4); pon(apodos, 4); pon(pq, 3)
    for s in secciones:
        pon(str(s), 2)
    for k in claves:
        w[str(k)] = max(w.get(str(k), 0), 1.5)
    for x in partes[:-1]:
        pon(x, 1)
    return w


def donde(pregunta: str, omitir: frozenset[str] = frozenset()) -> list[tuple[float, Proyecto, list[tuple[float, list, list[str]]]]]:
    """En qué cerebros y en qué conceptos hay algo sobre la pregunta. Mira solo el índice: no abre ninguno.

    Devuelve [(puntos, cerebro, [(puntos, concepto, palabras que calzan)])], el mejor primero."""
    rs = raices(pregunta)
    if not rs:
        raise Aviso("La pregunta no tiene palabras para buscar.")
    ps = [p for p in [NUCLEO, *mapa()] if p.carpeta not in omitir]
    de = {p.carpeta: [(c, pesos_concepto(c)) for c in indice_de(p.carpeta) or []] for p in ps}
    total = sum(len(v) for v in de.values()) or 1
    df = [sum(1 for v in de.values() for _, w in v if r in w) for r in rs]
    idf = [math.log(1 + (total - d + 0.5) / (d + 0.5)) for d in df]
    todo = sum(idf) or 1
    sal = []
    for p in ps:
        f, wb = ficha(p.carpeta), {}
        for texto, peso in ((p.nombre, 3.0), (" ".join(p.apodos), 3.0), (f.get("que_es") or "", 1.5)):
            for x in fichas(texto):
                wb[raiz(x)] = max(wb.get(raiz(x), 0), peso)
        suyo = sum(i * wb.get(r, 0) for r, i in zip(rs, idf)) * 0.5
        cs = []
        for c, w in de[p.carpeta]:
            calza = [r for r in rs if r in w]
            if calza:
                pts = sum(i * w[r] for r, i in zip(rs, idf) if r in w) * (0.4 + 0.6 * sum(i for r, i in zip(rs, idf) if r in w) / todo)
                cs.append((pts, c, calza))
        cs.sort(key=lambda x: (-x[0], str(x[1][0])))
        pts = (cs[0][0] + 0.25 * sum(x[0] for x in cs[1:3]) if cs else 0) + suyo
        if pts > 0:
            sal.append((pts, p, [x for x in cs if x[0] >= 0.3 * cs[0][0]][:3]))
    sal.sort(key=lambda x: (-x[0], x[1].carpeta))
    return [x for x in sal if x[0] >= 0.25 * sal[0][0]]


def linea_concepto(c: list, calza: list[str]) -> str:
    de_que = str(c[2] or "") or ", ".join(str(s) for s in (c[3] or [])[:4])
    return f"- {c[0]}" + (f": {corto(de_que, 110)}" if de_que else "") + f" · {c[5]} datos"


def texto_donde(pregunta: str, n: int = 4) -> str:
    a, lista = activo(), donde(pregunta)[:n]
    if not lista:
        return ("Nada sobre eso en el índice de ningún cerebro. Prueba con otras palabras: el índice busca por palabras, no por idea."
                + ("\n\n" + falta_indice() if falta_indice() else ""))
    sal, pedir = [], []
    for _, p, cs in lista:
        aqui = (p.dir / "MEMORY.md").exists()
        cab = f"## {linaje(p)} ({p.carpeta})" + (" · es el de este chat" if a and a.carpeta == p.carpeta else "")
        cuerpo = "\n".join(linea_concepto(c, calza) for _, c, calza in cs) or "- Calza por su nombre o por lo que es, no por una nota."
        if aqui and p is not NUCLEO and cs:
            t = texto_buscar(p.carpeta, pregunta, n=2, tope=700)
            if not t.startswith("Nada en ") and not t.endswith("todavía no tiene notas."):
                cuerpo += "\n\n" + t
        elif not aqui:
            pedir.append(f"proyectos/{p.carpeta}/notas")
        sal.append(f"{cab}\n\n{cuerpo}")
    pie = []
    if pedir:
        pie.append("Para leer los datos de los que no están aquí: pide " + ", ".join(pedir) + " (db_query con as_file), «traer», y «ideas» o repite esto.")
    pie.append(f"Aquí solo se lee. Si usas algo de otro cerebro, dile a {quien()} de cuál sale, y guarda lo que sirva en el de este chat.")
    if falta_indice():
        pie.append(falta_indice())
    return "\n\n".join([*sal, *pie])


def texto_familia(p: Proyecto) -> str:
    """Lo que un cerebro recibe de los que van arriba, y a quiénes tiene adentro."""
    if p is NUCLEO:
        return ""
    partes = []
    for a in padres(p):
        t = f"## Va dentro de {a.nombre}\n\n" + (ficha(a.carpeta).get("que_es") or "").strip()
        mem = a.dir / "MEMORY.md"
        if mem.exists():
            cuerpo = separar(leer(mem))[2]
            m = next((x for x in re.finditer(r"(?m)^##\s+(.*?)\s*$", cuerpo) if es_titulo(x[1], "reglas")), None)
            if m:
                sig = re.search(r"(?m)^## ", cuerpo[m.end():])
                suya = {plano(PALABRAS[l]["solo"].format(a.nombre)).strip(" .") for l in PALABRAS}       # «Este cerebro es solo de …» es del de arriba y no baja
                reglas_ = "\n".join(x for x in cuerpo[m.end(): m.end() + sig.start() if sig else len(cuerpo)].splitlines()
                                    if plano(x.lstrip("-*+ ").strip()).strip(" .") not in suya).strip()
                if reglas_:
                    t += f"\n\nSus reglas también valen aquí:\n{corto_bloque(reglas_, 900)}"
            t += (f"\n\nTiene: {titulos_de(a.carpeta)}. «buscar {p.carpeta} …» también busca ahí. "
                  f"Lo que sirva para todo {a.nombre} se guarda en {a.nombre}; lo propio de {p.nombre}, aquí.")
        else:
            ts = titulos_de(a.carpeta)
            t += ((f"\n\nTiene: {ts}." if ts else "") + f"\n\nSus notas no están aquí y también valen en {p.nombre}: "
                  f"pide proyectos/{a.carpeta}/notas (db_query con as_file), «traer» y repite «cargar {p.carpeta}».")
        partes.append(t)
    hs = hijos(p)
    if hs:
        partes.append("## Adentro van\n\n" + "\n".join(f"- **{h.nombre}** ({h.carpeta}): {corto(ficha(h.carpeta).get('que_es') or 'sin descripción', 120)}" for h in hs)
                      + f"\n\nLo que sirve para todos ellos se guarda aquí, en {p.nombre}. Lo propio de cada uno va en el suyo: ábrelo con «cargar».")
    return "\n\n".join(partes)


def corto_bloque(t: str, n: int) -> str:
    """Las primeras líneas de un bloque, sin cortar ninguna por la mitad."""
    out, largo = [], 0
    for linea in t.split("\n"):
        if largo + len(linea) > n and out:
            out.append("- […hay más en su resumen]")
            break
        out.append(linea)
        largo += len(linea) + 1
    return "\n".join(out)


def texto_buscar_arriba(nombre: str, pregunta: str, historia: bool = False, n: int = MAX_TROZOS, tope: int = TOPE_BUSQUEDA) -> str:
    """Busca en un cerebro y, además, en los que van arriba de él: lo general baja a lo particular."""
    p = buscar_proyecto(nombre)
    sal = [texto_buscar(p.carpeta, pregunta, historia, n, tope)]
    for a in padres(p):
        if not (a.dir / "MEMORY.md").exists():
            sal.append(f"(No se buscó en {a.nombre}, que va arriba: faltan sus notas. Pide proyectos/{a.carpeta}/notas, «traer» y repite.)")
            continue
        t = texto_buscar(a.carpeta, pregunta, historia, 2, 900)
        if not t.startswith("Nada en ") and not t.endswith("todavía no tiene notas."):
            sal.append(f"## De {a.nombre}, que va arriba de {p.nombre}\n\n{t}")
    return "\n\n".join(sal)


def texto_ideas(pregunta: str, de: list[str] | None = None) -> str:
    """Lo que ya se aprendió en los otros cerebros sobre algo, para no partir de cero. Solo lee: no abre ni cambia ninguno."""
    a = activo()
    otros = [p for p in ([buscar_proyecto(x) for x in de] if de else mapa()) if p is not NUCLEO and not (a and p.carpeta == a.carpeta)]
    if not otros:
        return "No hay otros cerebros donde buscar."
    sal, faltan, pedir = [], [], []
    orden = {p.carpeta: (i, cs) for i, (_, p, cs) in enumerate(donde(pregunta, frozenset({"nucleo", a.carpeta} if a else {"nucleo"})))}
    for p in sorted(otros, key=lambda p: orden.get(p.carpeta, (len(orden),))[0]):
        if not (p.dir / "MEMORY.md").exists():
            if indice_de(p.carpeta) is None:
                faltan.append(p)                   # ni notas ni índice: no se sabe si tiene algo
            elif p.carpeta in orden and orden[p.carpeta][1] and len(pedir) < 3:
                pedir.append(p)
                sal.append(f"## En {p.nombre} ({p.carpeta}) hay algo, según el índice\n\n" + "\n".join(linea_concepto(c, calza) for _, c, calza in orden[p.carpeta][1]))
            continue
        t = texto_buscar(p.carpeta, pregunta, n=2, tope=800)
        if not t.startswith("Nada en ") and not t.endswith("todavía no tiene notas."):
            sal.append(f"## De {p.nombre} ({p.carpeta})\n\n{t}")
    pie = []
    if sal:
        pie.append(f"Son ideas de otros proyectos de {quien()}: al usarlas, dile de cuál cerebro sale cada una. Aquí solo se lee. "
                   + (f"Lo que sirva se guarda en {a.nombre}, con palabras de este proyecto, y en los otros no se escribe nada."
                      if a else "Lo que sirva se guarda en el cerebro de este chat, y en los otros no se escribe nada."))
    else:
        pie.append("Nada sobre eso en los cerebros que hay aquí." if len(faltan) < len(otros) else "")
    if pedir:
        pie.append("Para leer sus datos: pide " + ", ".join(f"proyectos/{p.carpeta}/notas" for p in pedir) + " (db_query con as_file), «traer» y repite.")
    if faltan:
        pie.append("Sin sus notas aquí: " + ", ".join(f"{p.nombre} (proyectos/{p.carpeta}/notas)" for p in faltan)
                   + ". Si pueden servir, pide esas colecciones, «traer» y repite.")
    if falta_indice() and (faltan or not sal):
        pie.append(falta_indice())
    return "\n\n".join(x for x in [*sal, *pie] if x)


def solo_enlaces(t: str) -> bool:
    """Líneas como «Ver: [[A]] · [[B]]»: sirven para navegar, no para responder."""
    resto = re.sub(r"!?\[\[[^\]]*\]\]|https?://\S+", "", t)
    return len(re.findall(r"\w", resto)) < 0.35 * len(re.findall(r"\w", t)) or bool(re.match(r"(Ver|Relacionado|Fuentes|See|Related|Sources|Veja|Relacionadas|Fontes)\b.{0,12}:", t))


def texto_buscar(nombre: str, pregunta: str, historia: bool = False, n: int = MAX_TROZOS, tope: int = TOPE_BUSQUEDA) -> str:
    p = buscar_proyecto(nombre)
    rs = raices(pregunta)
    if not rs:
        raise Aviso("La pregunta no tiene palabras para buscar.")
    trozos = [t for f in notas(p, historia) for t in trozar(f) if historia or not t.antigua]
    if not trozos:
        return f"{p.nombre} todavía no tiene notas."

    # cada trozo, con el título de su nota y de su sección pesando más que el texto
    pesos, dentro_del_texto = [], []
    for t in trozos:
        c = Counter(map(raiz, fichas(t.texto)))
        dentro_del_texto.append({r for r in rs if c[r]})
        for texto, peso in ((t.titulo, 3), (t.apodos, 3), (t.seccion, 2)):
            for f in fichas(texto):
                c[raiz(f)] += peso
        pesos.append(c)
    largo = sum(sum(c.values()) for c in pesos) / len(pesos)
    df = [sum(1 for c in pesos if c[r]) for r in rs]
    idf = [math.log(1 + (len(trozos) - d + 0.5) / (d + 0.5)) for d in df]
    total = sum(w for w, d in zip(idf, df) if d) or 1
    duplas = set(parejas(pregunta))
    puntos = []
    for t, c in zip(trozos, pesos):
        norma = 0.35 + 0.65 * sum(c.values()) / largo
        hay = [(w, c[r]) for r, w in zip(rs, idf) if c[r]]
        pts = sum(w * x * 2.2 / (x + 1.2 * norma) for w, x in hay) * (0.3 + 0.7 * sum(w for w, _ in hay) / total)
        if pts and duplas:
            fs = [raiz(x) for x in re.findall(r"[a-z0-9]+", plano(f"{t.titulo} . {t.texto}"))]
            pts *= 1 + 0.35 * len(duplas & set(zip(fs, fs[1:])))
        if solo_enlaces(t.texto):
            pts *= 0.3
        if t.antigua or t.ruta.relative_to(p.dir).parts[0] in HISTORIA:
            pts *= 0.7
        elif t.estado != "vigente":
            pts *= 0.85
        puntos.append(pts)
    if not max(puntos):
        return f"Nada en {p.nombre} sobre eso." + ("" if historia else " Prueba con otras palabras o con --historia.")

    # se responde por secciones: la mejor primero, completa si es corta
    grupos: dict[tuple, list[int]] = {}
    for i, t in enumerate(trozos):
        grupos.setdefault((t.ruta, t.seccion, t.antigua), []).append(i)
    def valor(ids):
        v = sorted((puntos[i] for i in ids), reverse=True)
        return v[0] + 0.15 * sum(v[1:4])
    orden = sorted(grupos.items(), key=lambda g: -valor(g[1]))
    mejor = valor(orden[0][1])
    sal, usado, vistos = [], 0, set()
    for (ruta, seccion, antigua), ids in orden:
        if len(sal) >= n or valor(ids) < 0.3 * mejor:
            break
        cab = ruta.relative_to(p.dir).as_posix() + (f" › {seccion}" if seccion else "")
        if antigua:
            cab += " · ANTES, ya no vale"
        elif trozos[ids[0]].estado != "vigente":
            cab += f" · {trozos[ids[0]].estado}"
        libre = tope - usado - len(cab) - 3
        entera = sum(len(trozos[i].texto) + 1 for i in ids)
        if entera <= min(libre, 900):
            elegidos = ids
        else:
            # el título y la sección son iguales para todos: aquí manda lo que dice cada trozo
            peso = dict(zip(rs, idf))
            propio = {i: (sum(peso[r] for r in dentro_del_texto[i]), puntos[i]) for i in ids}
            tope_propio = max(propio.values())[0]
            elegidos, suma = [], 0
            for i in sorted(ids, key=lambda i: propio[i], reverse=True)[:4]:
                if propio[i][0] < 0.4 * tope_propio or suma + len(trozos[i].texto) > min(libre, 1200):
                    continue
                elegidos.append(i)
                suma += len(trozos[i].texto) + 1
            elegidos.sort()
        lineas = []
        for i in elegidos:
            x = trozos[i].texto
            clave = " ".join(fichas(x))
            if clave in vistos:
                continue
            vistos.add(clave)
            if x.startswith("|") and lineas and lineas[-1].startswith("|"):
                x = x.split("\n")[-1]          # filas seguidas de una tabla: el encabezado va una vez
            lineas.append(x)
        if not lineas:
            if not sal and libre > 200:         # un solo trozo más largo que el espacio
                x = trozos[max(ids, key=lambda j: puntos[j])].texto
                lineas = [x[: libre - 30] + "\n[…sigue en la nota]"]
            else:
                continue
        bloque = f"[{cab}]\n" + "\n".join(lineas)
        sal.append(bloque)
        usado += len(bloque) + 2
    return "\n\n".join(sal)


# ---------------------------------------------------------------- escribir

def hoy() -> str:
    if os.environ.get("CEREBRO_HOY"):
        return os.environ["CEREBRO_HOY"]
    try:                        # la zona de la persona, para fechar bien también desde la nube
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(persona()["zona"])).date().isoformat()
    except Exception:           # todavía no se sabe, o Windows sin la base de zonas: vale la hora del computador
        return date.today().isoformat()


def anotar(p: Proyecto, texto: str) -> None:
    texto = " ".join(texto.split())
    revisar_texto(texto)
    f = dentro(p, p.dir / "diario" / f"{hoy()}.md")
    t = leer(f) if f.exists() else f"# {hoy()}\n"
    escribir(f, t.rstrip() + f"\n- {texto}\n")


def revisar_texto(t: str) -> None:
    s = buscar_secreto(t)
    if s:
        raise Aviso(f"BLOQUEADO: parece {'una' if s.startswith(('clave', 'contr')) else 'un'} {s}. Eso no se guarda en el cerebro.")
    if re.search(r"(?m)^(<{7}|={7}|>{7})( |$)", t):
        raise Aviso("BLOQUEADO: el texto trae marcas de choque de git.")


def corto(t: str, n: int = 140) -> str:
    t = " ".join(re.sub(r"^[-*+]\s+", "", t.strip()).split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def partir_antes(cuerpo: str) -> tuple[str, str, str]:
    """Separa lo vigente de la sección «Antes» final. Devuelve también cómo está escrito su título."""
    m = re.search(r"(?mi)^##\s+(antes|earlier)\s*$", cuerpo)
    if not m:
        return cuerpo.rstrip(), "", palabra("antes")
    return cuerpo[: m.start()].rstrip(), cuerpo[m.end():].strip(), m[1]


def unir_antes(vigente: str, antes: str, titulo: str) -> str:
    return vigente.rstrip() + (f"\n\n## {titulo}\n\n" + antes.strip() if antes.strip() else "")


def lineas_con(cuerpo: str, frase: str) -> list[int]:
    q = " ".join(re.findall(r"[a-z0-9]+", plano(frase)))
    if not q:
        return []
    ls = cuerpo.split("\n")
    return [i for i, l in enumerate(ls) if q in " ".join(re.findall(r"[a-z0-9]+", plano(l)))]


def guardar(nombre: str, titulo: str, texto: str, *, fuente: str = "Claude", tipo: str = "nota",
            carpeta: str = "notas", cambia: str | None = None, indice: str | None = None,
            igual: bool = False, confirmar: bool = False) -> str:
    p = buscar_proyecto(nombre)
    texto, fuente = texto.strip(), nombre_limpio(fuente) or YO
    if not texto:
        raise Aviso("No hay texto que guardar.")
    revisar_texto(titulo + "\n" + texto)
    f = ubicar_nota(p, titulo)
    if f and f.relative_to(p.dir).parts[0] in HISTORIA:
        f = None
    if cambia and not f:
        raise Aviso(f"No existe la nota «{titulo}» en {p.nombre}, así que no hay nada que cambiar.")

    avisos = []
    if not cambia and not igual:
        for g in notas(p):
            for t in trozar(g):
                if t.antigua:
                    continue
                s = parecido(texto, sin_firma(t.texto))
                if s >= 0.8:
                    raise Aviso(f"Ya está guardado en «{g.stem}»: {corto(t.texto)}\n"
                                "Si cambió, usa --cambia con un pedazo del texto viejo. Si es otra cosa, agrega --igual.")
                if s >= 0.5:
                    avisos.append(f"Se parece a lo de «{g.stem}»: {corto(t.texto)}")

    firma = f" ({fuente}, {hoy()}{', ' + palabra('confirmar') if confirmar else ''})"
    suelto = "\n" not in texto and not re.match(r"(#|\||```|>)", texto)
    nuevo = f"- {re.sub(r'^[-*+] ', '', texto)}{firma}" if suelto else texto

    if f is None:
        f = dentro(p, p.dir / carpeta / f"{nombre_nota(titulo)}.md")
        cab = f"---\ntipo: {tipo}\nestado: {'por confirmar' if confirmar else 'vigente'}\nfuente: {fuente}\nactualizado: {hoy()}\n---\n"
        escribir(f, f"{cab}# {titulo.strip()}\n\n{nuevo}\n")
        hecho = f"Nota nueva «{f.stem}»"
        bitacora = f"**{f.stem}** ({palabra('nueva')}): {corto(texto)}"
    else:
        f = dentro(p, f)
        t = leer(f)
        props, cab, cuerpo = separar(t)
        vigente, antes, titulo_antes = partir_antes(cuerpo)
        if cambia:
            donde = lineas_con(vigente, cambia)
            if not donde:
                raise Aviso(f"No encontré «{corto(cambia, 60)}» entre lo vigente de «{f.stem}». Búscalo y copia un pedazo tal cual.")
            if len(donde) > 1:
                raise Aviso(f"«{corto(cambia, 60)}» aparece en {len(donde)} líneas de «{f.stem}». Copia un pedazo más largo.")
            ls = vigente.split("\n")
            i = donde[0]
            vieja = ls[i]
            sangria = re.match(r"\s*", vieja)[0]
            if re.match(r"\s*\|", vieja) and suelto and not texto.startswith("|"):
                raise Aviso("Esa línea es una fila de tabla: manda la fila nueva completa, con sus «|».")
            if re.match(r"\s*(#|>|\|)", vieja) or not re.match(r"\s*([-*+]|\d+[.)])\s", vieja):
                ls[i] = sangria + (texto if texto.startswith(("|", "#", ">")) else texto + firma)
            elif suelto:
                vineta = re.match(r"\s*((?:[-*+]|\d+[.)])\s+)", vieja)[1]
                ls[i] = f"{sangria}{vineta}{re.sub(r'^[-*+] ', '', texto)}{firma}"
            else:
                ls[i] = texto
            vigente = "\n".join(ls)
            antes = f"- {palabra('hasta', hoy())} {corto(vieja, 400)}" + ("\n" + antes if antes else "")
            hecho = f"Cambiado en «{f.stem}»; lo viejo quedó en «Antes»"
            bitacora = f"**{f.stem}**: {corto(texto)} ({palabra('viejo', corto(sin_firma(vieja), 80))})"
        else:
            vigente += ("\n" if suelto and re.search(r"\n[-*+] [^\n]*$", "\n" + vigente) else "\n\n") + nuevo
            hecho = f"Agregado a «{f.stem}»"
            bitacora = f"**{f.stem}**: {corto(texto)}"
        t = (cab or "") + unir_antes(vigente, antes, titulo_antes)
        escribir(f, con_propiedad(t, "actualizado", hoy()))
        if len(t) > TOPE_NOTA:
            avisos.append(f"«{f.stem}» ya tiene {len(t)} caracteres: conviene partirla.")
    if indice:
        linea = indice.strip().removeprefix("- ")
        cambiar_resumen(p, "indice", f"- {linea}" if f"[[{f.stem}" in linea else f"- [[{f.stem}]]: {linea}", agrega=True)
    if p is not NUCLEO:
        anotar(p, bitacora)
    if len(leer(f).encode()) > TOPE_DOC:
        avisos.append(f"«{f.stem}» pasa del tamaño que acepta la app: pártela antes de llevarla.")
    return "\n".join([hecho + f" ({f.relative_to(RAIZ).as_posix()}).", *dict.fromkeys(avisos)])


def cambiar_resumen(p: Proyecto, seccion: str, texto: str, agrega: bool = False, quita: str | None = None) -> str:
    """Cambia una sección de MEMORY.md: la reemplaza, le agrega una línea o le quita una."""
    f = dentro(p, p.dir / "MEMORY.md")
    t = leer(f)
    revisar_texto(texto or "")
    titulos = list(re.finditer(r"(?m)^##\s+(.*?)\s*$", t))
    q = plano(seccion).strip(" :.¿?")
    clave = next((k for k in TITULOS if q and (es_titulo(q, k) or any(x.startswith(q) for x in TITULOS[k]))), None)
    m = next((x for x in titulos if plano(x[1]) == q), None) or next((x for x in titulos if q and plano(x[1]).startswith(q)), None) \
        or next((x for x in titulos if clave and es_titulo(x[1], clave)), None)
    if not m:
        raise Aviso(f"MEMORY.md no tiene la sección «{seccion}». Tiene: {', '.join(x[1] for x in titulos)}.")
    sig = re.search(r"(?m)^## ", t[m.end():])
    fin = m.end() + sig.start() if sig else len(t)
    cuerpo = t[m.end():fin].strip("\n")
    if quita:
        idx = lineas_con(cuerpo, quita)
        if len(idx) != 1:
            raise Aviso(f"«{corto(quita, 60)}» aparece {len(idx)} veces en «{seccion}». Copia un pedazo único.")
        ls = cuerpo.split("\n")
        ls.pop(idx[0])
        cuerpo = "\n".join(ls)
    if texto:
        cuerpo = (cuerpo.rstrip() + "\n" + texto.strip()) if agrega or quita else "\n" + texto.strip()
    nuevo = t[: m.end()] + "\n" + cuerpo.strip("\n") + "\n\n" + t[fin:].lstrip("\n")
    nuevo = con_propiedad(nuevo, "actualizado", hoy())
    libre = TOPE_ARRANQUE - len(texto_nucleo()) - 400
    if len(separar(nuevo)[2]) > libre:
        raise Aviso(f"El resumen quedaría en {len(separar(nuevo)[2])} caracteres y el tope es {libre}. "
                    "Pasa el detalle a una nota y deja aquí solo la línea que apunta a ella.")
    escribir(f, nuevo)
    return f"Resumen de {p.nombre}: «{seccion}» al día. Usa {len(separar(nuevo)[2])} de {libre} caracteres."


def gusto(pares: list[str], regla: str | None = None, cambia: str | None = None, quita: str | None = None, css: str | None = None) -> str:
    """Cómo le gusta a la persona que Claude trabaje y que se vea la app. Vale en todos sus cerebros."""
    d, hecho = json.loads(json.dumps(ficha("nucleo"))), []
    if not d:
        raise Aviso("Falta traer el núcleo: pide la colección proyectos y pásala con «traer».")
    for par in pares:
        k, igual_, v = par.partition("=")
        k, v = plano(k.strip()), v.strip()
        if not igual_ or k not in OPCIONES:
            raise Aviso(f"«{par}» no se entiende. Se escribe clave=valor, con una de estas claves: {', '.join(OPCIONES)}.")
        donde, vale = OPCIONES[k]
        if k in ("nombre", "titulo"):
            v = nombre_limpio(v) if k == "nombre" else " ".join(v.split())[:40]
            if k == "nombre" and not v:
                raise Aviso("El nombre no puede quedar vacío.")
        elif k == "color":
            v = plano(v)
            if v not in COLORES and not re.fullmatch(r"#[0-9a-f]{6}", v):
                raise Aviso(f"El color es uno de estos: {', '.join(COLORES)}. O uno propio, como #7a1fa2.")
        elif isinstance(vale, tuple):
            try:
                v = round(min(vale[1], max(vale[0], float(v.replace(",", ".")))), 2)
            except ValueError:
                raise Aviso(f"«{k}» es un número entre {vale[0]} y {vale[1]}; 1 es el tamaño normal.")
        elif vale and v:
            v = plano(v)
            if v not in vale:
                raise Aviso(f"«{k}» puede ser: {', '.join(vale)}.")
        revisar_texto(str(v))
        v = {"si": True, "no": False}.get(v, v) if k in ("mueve", "avisos") else v
        (d.setdefault(donde, {}) if donde else d)[EN_LA_APP.get(k, k)] = v
        if k == "grande" and not any(plano(x.partition("=")[0].strip()) == "grande_lineas" for x in pares):
            d["aspecto"]["grandeLineas"] = FORMAS.get(v, "")        # al cambiar de forma vuelven sus líneas de siempre, igual que en la app
        hecho.append(f"{k}: {v if v != '' else 'sin preferencia'}")
    if css is not None:
        t = leer(Path(css)).strip() if css.strip() and len(css) < 260 and Path(css).is_file() else css.strip()
        if len(t) > TOPE_CSS:
            raise Aviso(f"Son {len(t)} caracteres de estilos; el tope es {TOPE_CSS}.")
        if re.search(r"(?i)@import|url\(\s*[\"']?(?!data:)|</?style|expression\(", t) or t.count("{") != t.count("}"):
            raise Aviso("Esos estilos no sirven: sin @import ni direcciones de afuera, y con todas las llaves cerradas.")
        d.setdefault("aspecto", {})["css"] = t
        hecho.append("estilos a medida: " + (f"{len(t)} caracteres" if t else "quitados"))
    if hecho:
        poner_ficha("nucleo", d)

    f = dentro(NUCLEO, NUCLEO.dir / f"{nota_persona()}.md")
    if regla or quita:
        revisar_texto(regla or "")
        t = leer(f) if f.exists() else f"---\nactualizado: {hoy()}\n---\n# {palabra('trabajar', quien())}\n"
        ls, nueva = t.rstrip().split("\n"), f"- {re.sub(r'^[-*+] ', '', ' '.join((regla or '').split()))}"
        if cambia or quita:
            idx = [i for i in lineas_con(t.rstrip(), cambia or quita) if re.match(r"[-*+] ", ls[i])]
            if len(idx) != 1:
                raise Aviso(f"«{corto(cambia or quita, 60)}» aparece en {len(idx)} de sus reglas. Copia un pedazo que esté en una sola.")
            ls[idx[0]:idx[0] + 1] = [nueva] if regla else []
        else:
            ya = next((l for l in ls if l.startswith("- ") and parecido(l, nueva) >= 0.6), None)
            if ya:
                raise Aviso(f"Ya tiene una regla parecida: {corto(ya)}\nSi cambió, usa --cambia con un pedazo de esa.")
            ls += ([""] if not ls[-1].startswith("- ") else []) + [nueva]
        antes = leer(f) if f.exists() else None
        escribir(f, con_propiedad("\n".join(ls), "actualizado", hoy()))
        if len(texto_nucleo()) > TOPE_NUCLEO:
            largo = len(texto_nucleo())
            escribir(f, antes) if antes is not None else f.unlink()
            raise Aviso(f"Sus reglas quedarían en {largo} caracteres y el tope es {TOPE_NUCLEO}, porque se leen en cada chat. Junta o quita alguna primero.")
        hecho.append(("regla cambiada: " if cambia else "regla nueva: ") + nueva[2:] if regla else "regla quitada")
    if hecho:
        return f"Al gusto de {quien()}: " + "; ".join(hecho) + ". Vale en todos sus cerebros. Falta «llevar»."

    p, a = d.get("persona") or {}, d.get("aspecto") or {}
    grande = a.get("grande") if a.get("grande") in FORMAS else "cerebro"
    ahora = {"color": d.get("color", ""), "tam_pc": a.get("tamPc", 1), "tam_tel": a.get("tamTel", 1), "mueve": "no" if a.get("mueve") is False else "si",
             "lengua": d.get("lengua") or "es", "avisos": "no" if p.get("avisos") is False else "si",
             "modelo": p.get("modelo") if p.get("modelo") in MODOS_MODELO else "auto", **{f"modelo_{k}": modelo_de(k) for k in PESOS},
             "grande": grande, "grande_lineas": a.get("grandeLineas") if a.get("grandeLineas") in LINEAS else FORMAS[grande]}
    fila = lambda k: f"- {k} = {ahora.get(k, p.get(k) or a.get(k) or '') or 'sin elegir'}" + (
        f"  (de {v[0]} a {v[1]})" if isinstance(v := OPCIONES[k][1], tuple) else f"  ({', '.join(v)})" if v else f"  ({', '.join(COLORES)}, o uno como #7a1fa2)" if k == "color" else "")
    return "\n".join([
        f"# Al gusto de {quien()}", "", "Cómo le habla Claude:", *(fila(k) for k in ("nombre", "idioma", "trato", "tono", "largo")), "",
        "Qué modelo usa («auto» reparte solo, «avisa» solo lo dice, «no» lo apaga):", *(fila(k) for k in ("modelo", *(f"modelo_{x}" for x in PESOS))), "",
        "La app («lengua» es su idioma; «avisos», si quiere saber de versiones nuevas; «grande» y «grande_lineas», la forma y las líneas del cerebro grande de la portada):",
        *(fila(k) for k in ("lengua", "avisos", "modo", "fondo", "letra", "tam_pc", "tam_tel", "color", "titulo", "inicio", "mueve", "grande", "grande_lineas")),
        f"- estilos a medida = {str(len(a['css'])) + ' caracteres' if a.get('css') else 'ninguno'}", "",
        "Sus reglas:", *([l for l in leer(f).split("\n") if re.match(r"[-*+] ", l)] if f.exists() else ["- ninguna todavía"]), "",
        "Se cambia así: gusto tono=directo letra=libro · gusto --regla \"…\" · --regla \"…\" --cambia \"pedazo de la vieja\" · --quita \"pedazo\" · --css archivo.css (o --css \"\" para quitarlos).",
        "Los estilos a medida son CSS, para lo que no está en la lista. Colores: --p y --a (del cerebro abierto), --papel, --tinta, --gris, --raya, --suave, --lado. Letras: --titulo, --letra. "
        "Partes: #lado, #barra, #vista, #tabs, .galeria, .cer, .grande, .banda, .tablero, .duda, #nota, .cuerpo, .mapa, .pregunta, .menu, dialog. Tienen que verse bien en claro y en oscuro."])


def plantilla_memoria(nombre: str, que_es: str) -> str:
    """El resumen en blanco de un cerebro nuevo. La app escribe el mismo."""
    w = palabra
    return (f"---\nactualizado: {hoy()}\nmantenido: {hoy()}\n---\n# {nombre}\n\n{que_es or w('falta')}\n\n## {w('va')}\n\n- {w('creado', hoy())}\n\n"
            f"## {w('sigue')}\n\n- {w('definir')}\n\n## {w('reglas')}\n\n- {w('solo', nombre)}\n\n## {w('indice')}\n")


def nuevo(nombre: str, que_es: str = "", apodos: str = "", lugares: str = "", otro: bool = False, dentro_de: str = "") -> str:
    n = nombre.strip()
    c = "-".join(f for f in fichas(n) if f[0] != "#")
    if not c or c == "nucleo":
        raise Aviso("Ese nombre no sirve para una carpeta.")
    ps = mapa()
    for p in ps:
        if plano(p.nombre) == plano(n) or p.carpeta == c or plano(n) in {plano(a) for a in p.apodos}:
            raise Aviso(f"Ya existe: {p.nombre} (proyectos/{p.carpeta}).")
    avisar_pendiente(n, creando=True, otro=otro)
    revisar_texto(" ".join([n, que_es, apodos, lugares]))
    if (RAIZ / c).exists():
        raise Aviso(f"Ya existe algo con el id «{c}».")
    arriba = buscar_proyecto(dentro_de) if dentro_de.strip() else None
    if arriba is NUCLEO:
        raise Aviso("Nada va dentro del Núcleo: lo que tiene ya vale para todos.")
    usados = {ficha(f.parent.name).get("color") for f in RAIZ.glob("*/.proyecto.json")}
    poner_ficha(c, {"nombre": n, "que_es": " ".join(que_es.split()), "color": next((x for x in COLORES if x not in usados), COLORES[0]),
                    "apodos": [a.strip() for a in apodos.split(",") if a.strip()], "lugares": lugares.strip(), "orden": 1 + max((ficha(p.carpeta).get("orden", 0) for p in ps), default=0)}
               | ({"dentro": arriba.carpeta} if arriba else {}))
    escribir(RAIZ / c / "MEMORY.md", plantilla_memoria(n, que_es.strip().rstrip(".") + "." if que_es.strip() else ""))
    anotar(buscar_proyecto(c), f"**{n}**: {palabra('proyecto')}")
    guardar_json("activo.json", {"id": c})
    return f"Cerebro «{n}» creado con el id {c}. Es el de este chat." + (f" Va dentro de {arriba.nombre}: lo de ese también vale aquí." if arriba else "")


def olvidar(nombre: str, frase: str, seguro: bool = False, viejas: list[str] | None = None) -> str:
    """Saca de las notas (y del diario) todas las líneas que contienen la frase. Con viejas, también las versiones que la tienen."""
    p = buscar_proyecto(nombre)
    if len(" ".join(fichas(frase))) < 4:
        raise Aviso("La frase es muy corta: borraría de más.")
    toca = []
    for f in [*notas(p, historia=True), p.dir / "MEMORY.md", p.dir / "examen.md"]:
        if f.exists():
            t = leer(f)
            idx = lineas_con(t, frase)
            if idx:
                toca.append((f, t, idx))
    q = " ".join(fichas(frase))
    borrar = {f"proyectos/{p.carpeta}/{col}/{o['id']}": o["version"] for a in viejas or [] for col, _, arch in [a.partition("=")]
              for o in leer_volcado(arch) if q in " ".join(fichas(o["data"].get("texto", "")))}
    if not toca and not borrar:
        return f"Nada en {p.nombre} dice eso."
    if not seguro:
        vista = [f"{f.relative_to(p.dir).as_posix()}: {corto(t.split(chr(10))[i])}" for f, t, idx in toca for i in idx]
        return f"Se borrarían estas líneas{f' y {len(borrar)} versiones viejas' if borrar else ''}. Repite con --seguro para hacerlo:\n" + "\n".join(vista)
    for f, t, idx in toca:
        ls = t.split("\n")
        for i in reversed(idx):
            ls.pop(i)
        escribir(f, "\n".join(ls))
    n = sum(len(i) for *_, i in toca)
    b = leer_json("borrar.json") | borrar
    guardar_json("borrar.json", b)
    guardar_json("sin_version.json", sorted({*leer_json("sin_version.json", []), *(f.relative_to(RAIZ).as_posix() for f, *_ in toca)}))
    return f"Borradas {n} líneas en {len(toca)} notas. Falta «llevar»." + ("" if viejas else
           f" La app guarda versiones anteriores y papelera: para borrarlas de ahí también, pide proyectos/{p.carpeta}/versiones y proyectos/{p.carpeta}/papelera, y repite con --viejas versiones=archivo papelera=archivo.")


# ---------------------------------------------------------------- revisar y examen

def revisar(nombre: str | None = None) -> tuple[list[str], list[str], list[str]]:
    """Devuelve (graves, errores, avisos). Con algo grave no se lleva nada a la app."""
    grave, err, avi = [], [], []
    ps = [buscar_proyecto(nombre)] if nombre else [p for p in mapa() if (p.dir / "MEMORY.md").exists()]
    if len(texto_nucleo()) > TOPE_NUCLEO:
        err.append(f"La nota «{nota_persona()}» del núcleo tiene {len(texto_nucleo())} caracteres; el tope es {TOPE_NUCLEO}.")
    for p in ps + ([NUCLEO] if not nombre else []):
        mem = p.dir / "MEMORY.md"
        if p is not NUCLEO:
            if not mem.exists():
                err.append(f"{p.nombre}: falta MEMORY.md.")
                continue
            try:
                largo = len(texto_cargar(p.carpeta))
                if largo >= TOPE_ARRANQUE:
                    err.append(f"{p.nombre}: el arranque llega al tope de {TOPE_ARRANQUE}.")
            except Aviso as e:
                err.append(str(e))
        todas = notas(p, historia=True) + ([mem] if mem.exists() else [])
        nombres = {plano(f.stem) for f in todas} | ({plano(nota_persona())} if p.carpeta == "nucleo" else set())
        adjuntos = {plano(x) for x in leer_json("adjuntos.json").get(p.carpeta, [])}
        enlazadas = set()
        vistos: list[tuple[str, str]] = []
        repes = Counter(plano(f.stem) for f in notas(p))
        for n_, c in repes.items():
            if c > 1:
                err.append(f"{p.nombre}: hay {c} notas que se llaman «{n_}».")
        for f in todas:
            t = leer(f)
            r = f.relative_to(p.dir).as_posix()
            s = buscar_secreto(t)
            if s:
                grave.append(f"{p.nombre}: {r} parece tener {'una' if s.startswith(('clave', 'contr')) else 'un'} {s}.")
            if re.search(r"(?m)^(<{7}|>{7})( |$)", t):
                grave.append(f"{p.nombre}: {r} tiene marcas de choque sin resolver.")
            for e in re.findall(r"\[\[([^\]|#^\"']+)", re.sub(r"```.*?```|`[^`]*`", "", t, flags=re.S)):
                e = e.strip().rstrip("\\")
                enlazadas.add(plano(e.split("/")[-1]))
                if plano(e.split("/")[-1]) not in nombres and plano(e.split("/")[-1]) not in adjuntos and not re.search(r"\.(png|jpe?g|gif|webp|svg)$", e, re.I):
                    avi.append(f"{p.nombre}: enlace roto [[{e}]] en {r}.")
            if f in notas(p):
                if len(t) > TOPE_NOTA:
                    avi.append(f"{p.nombre}: {r} tiene {len(t)} caracteres; conviene partirla.")
                vistos += [(r, x.texto) for x in trozar(f) if not x.antigua and x.estado == "vigente"
                           and len(x.texto) > 40 and not re.match(r"\||```|(?:Ver|Relacionado|Fuentes|See|Related|Sources|Veja|Relacionadas|Fontes)\b", x.texto)]
        sueltas = [f.stem for f in notas(p) if plano(f.stem) not in enlazadas] if p is not NUCLEO else []
        if sueltas:
            avi.append(f"{p.nombre}: {len(sueltas)} notas sin ningún enlace: {', '.join(sueltas[:6])}{'…' if len(sueltas) > 6 else ''}.")
        juegos = [(r, x, {k for k in fichas(x) if k not in reglas().vacias}) for r, x in vistos]
        for i, (r1, x1, a) in enumerate(juegos):
            for r2, x2, b in juegos[i + 1:]:
                if a and b and min(len(a), len(b)) / max(len(a), len(b)) >= 0.7 and len(a & b) / len(a | b) >= 0.7:
                    avi.append(f"{p.nombre}: repetido en {r1} y {r2}: {corto(x1, 90)}")
        if p is not NUCLEO:
            n, desde = cambios_desde_mantencion(p)
            if n >= CAMBIOS_MANTENCION:
                avi.append(f"{p.nombre}: {n} cambios desde la última mantención ({desde}).")
    return grave, err, avi


def examen(nombre: str, detalle: bool = False) -> tuple[int, int, str]:
    """Pregunta lo de examen.md y ve si la respuesta aparece en el arranque o en la búsqueda."""
    p = buscar_proyecto(nombre)
    f = p.dir / "examen.md"
    if not f.exists():
        raise Aviso(f"{p.nombre} no tiene examen.md.")
    arr = texto_cargar(p.carpeta)
    ok, sal, largos, total = 0, [], [], 0
    for linea in leer(f).splitlines():
        c = [x.strip() for x in linea.strip().strip("|").split("|")]
        if not linea.startswith("|") or len(c) < 2 or plano(c[0]) in ("pregunta", "question", "pergunta") or set(c[0]) <= {"-", ":", " "}:
            continue
        total += 1
        esperadas = [plano(x) for x in c[1].split(" / ")]
        en = any(e in plano(arr) for e in esperadas)
        r = "" if en else texto_buscar(p.carpeta, c[0])
        bien = en or any(e in plano(r) for e in esperadas)
        ok += bien
        if r:
            largos.append(len(r))
        if detalle or not bien:
            sal.append(f"{'✓' if bien else '✗'} {c[0]} → {'arranque' if en else f'búsqueda, {len(r)} caracteres' if bien else 'no encontrado: ' + c[1]}")
    prom = round(sum(largos) / len(largos)) if largos else 0
    sal.append(f"Examen de {p.nombre}: {ok} de {total}. Arranque: {len(arr)} caracteres. Búsqueda promedio: {prom}.")
    return ok, total, "\n".join(sal)


# ---------------------------------------------------------------- la app

def leer_json(nombre: str, falta=None):
    f = RAIZ / ".app" / nombre
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else ({} if falta is None else falta)


def guardar_json(nombre: str, d) -> None:
    escribir(RAIZ / ".app" / nombre, json.dumps(d, ensure_ascii=False))


def leer_base() -> dict:
    """Lo último que se sabe de la app: {ruta del documento: {"v": versión, "d": datos}}"""
    return leer_json("base.json")


def leer_volcado(archivo: str) -> list[dict]:
    """El archivo que deja db_query o db_get con as_file: un documento por línea."""
    try:
        out = [json.loads(l) for l in Path(archivo).read_text(encoding="utf-8").splitlines() if l.strip()]
    except (OSError, ValueError) as e:
        raise Aviso(f"No pude leer {archivo}: {e}. Tiene que ser el archivo que deja db_query con as_file.")
    if any("data" not in o or "id" not in o for o in out):
        raise Aviso(f"{archivo} no parece un archivo de db_query.")
    return out


def recientes() -> list[str]:
    """Los archivos que acaba de dejar db_query: el más nuevo de cada colección, como «tienda=archivo»."""
    out: dict[str, str] = {}
    lugar = Path(os.environ.get("CEREBRO_RESULTADOS") or "/tmp/claude-tool-results")
    fs = [f for f in lugar.rglob("*") if f.is_file() and time.time() - f.stat().st_mtime < 1800 and f.stat().st_size < 40e6]
    for f in sorted(fs, key=lambda f: f.stat().st_mtime, reverse=True):
        try:
            d = json.loads(f.read_text(encoding="utf-8").split("\n", 1)[0])["data"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        clave = d.get("p") if "ruta" in d and "texto" in d else "proyectos" if "nombre" in d and "orden" in d else "@indice" if "conceptos" in d and "v" in d else None
        if clave:
            out.setdefault(clave, str(f))
    if not out:
        raise Aviso("No encontré archivos recientes de db_query. Pide las colecciones con as_file, o pásalos a mano: traer proyectos=archivo tienda=archivo")
    return [f"{k}={v}" for k, v in sorted(out.items(), key=lambda x: (x[0] != "proyectos", x[0]))]


def ident(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", plano(t)).strip("-")[:80].strip("-") or "nota"


def parear(a: list[str], b: list[str]) -> list[int]:
    """Subsecuencia común más larga: para cada línea de a, su par en b, o -1."""
    i0, a1, b1, par = 0, len(a), len(b), [-1] * len(a)
    while i0 < a1 and i0 < b1 and a[i0] == b[i0]:
        par[i0] = i0
        i0 += 1
    while a1 > i0 and b1 > i0 and a[a1 - 1] == b[b1 - 1]:
        a1, b1 = a1 - 1, b1 - 1
        par[a1] = b1
    x, y = a[i0:a1], b[i0:b1]
    L = [[0] * (len(y) + 1) for _ in range(len(x) + 1)]
    for i in range(len(x) - 1, -1, -1):
        for j in range(len(y) - 1, -1, -1):
            L[i][j] = L[i + 1][j + 1] + 1 if x[i] == y[j] else max(L[i + 1][j], L[i][j + 1])
    i = j = 0
    while i < len(x) and j < len(y):
        if x[i] == y[j]:
            par[i0 + i] = i0 + j
            i, j = i + 1, j + 1
        elif L[i + 1][j] >= L[i][j + 1]:
            i += 1
        else:
            j += 1
    return par


def solo_agrega(x: list[str], y: list[str], z: list[str]) -> list[str] | None:
    """Si z es x con líneas de más antes o después, las pone junto a y, sin que caigan en «Antes»."""
    if not x:
        return [*y, *(l for l in z if l not in y)]
    if len(z) > len(x) and z[-len(x):] == x:
        return z[:-len(x)] + y
    if len(z) > len(x) and z[:len(x)] == x:
        k = next((i for i, l in enumerate(y) if l.startswith("## ") and es_titulo(l[3:], "antes")), len(y))
        while k < len(y) and k and not y[k - 1].strip():
            k -= 1
        return y[:k] + z[len(x):] + y[k:]
    return None


def unir(base: str, mio: str, suyo: str) -> tuple[str, int]:
    """Une dos cambios hechos a la vez. Donde chocan, quedan las dos versiones. Devuelve (texto, choques)."""
    if mio in (base, suyo):
        return suyo, 0
    if suyo == base:
        return mio, 0
    o, a, b = base.split("\n"), mio.split("\n"), suyo.split("\n")
    pa, pb = parear(o, a), parear(o, b)
    out: list[str] = []
    i = ia = ib = choques = 0
    for k in range(len(o) + 1):
        fin = k == len(o)
        if not fin and (pa[k] < 0 or pb[k] < 0):
            continue
        x, y, z = o[i:k], a[ia:len(a) if fin else pa[k]], b[ib:len(b) if fin else pb[k]]
        if y == z or z == x:
            out += y
        elif y == x:
            out += z
        elif (r := solo_agrega(x, y, z)) is not None or (r := solo_agrega(x, z, y)) is not None:
            out += r
        else:
            choques += 1
            out += [*y, *(l for l in z if l not in y)]
        if not fin:
            out.append(o[k])
            i, ia, ib = k + 1, pa[k] + 1, pb[k] + 1
    return "\n".join(out), choques


def con_fecha_mayor(t: str) -> str:
    """Al unir puede quedar una propiedad dos veces: vale la mayor, o sea la fecha más nueva."""
    _, cab, cuerpo = separar(t)
    lineas: list[str] = []
    donde: dict[str, int] = {}
    for l in cab.splitlines()[1:-1]:
        m = re.match(r"([\w-]+)\s*:", l)
        if m and m[1] in donde:
            lineas[donde[m[1]]] = max(lineas[donde[m[1]]], l)
            continue
        if m:
            donde[m[1]] = len(lineas)
        lineas.append(l)
    return "\n".join(["---", *lineas, "---", ""]) + cuerpo if cab else t


def archivo_de(pid: str, ruta: str) -> Path:
    f = (RAIZ / pid / f"{ruta}.md").resolve()
    if (RAIZ / pid).resolve() not in f.parents or f.name.startswith("."):
        raise Aviso(f"La app tiene una nota con una ruta rara: {ruta}")
    return f


def igual(a: str, b: str) -> bool:
    return a.rstrip() == b.rstrip()


def unir_ficha(antes: dict, aqui: dict, llega: dict) -> dict:
    """Los datos de un cerebro, campo por campo: vale lo que llega, salvo lo que se cambió aquí y no se ha llevado."""
    out = dict(llega)
    for k in {*antes, *aqui}:
        if aqui and aqui.get(k) != antes.get(k):
            if isinstance(aqui.get(k), dict) and isinstance(llega.get(k), dict):
                out[k] = unir_ficha(antes.get(k) or {}, aqui[k], llega[k])
            elif k in aqui:
                out[k] = aqui[k]
            else:
                out.pop(k, None)
    return out


def traer(partes: list[str]) -> str:
    """proyectos=archivo, tienda=archivo… Lo que se cambió aquí y no se ha llevado se conserva y se une."""
    base, sal, choques = leer_base(), [], []
    for parte in partes or recientes():
        pid, _, arch = parte.partition("=")
        if not arch:
            raise Aviso("Se escribe así: traer proyectos=archivo tienda=archivo nucleo=archivo")
        docs = leer_volcado(arch) if pid != "@indice" else []
        if pid == "proyectos":
            for o in docs:
                r = f"proyectos/{o['id']}"
                poner_ficha(o["id"], unir_ficha(base.get(r, {}).get("d") or {}, ficha(o["id"]), o["data"]))
                base[r] = {"v": o["version"], "d": o["data"]}
            sal.append(f"{len(docs)} proyectos")
            continue
        if pid == "@indice":                  # lo que el cerebro grande sabe de cada cerebro. «-» es que se pidió y vino vacía
            docs = [] if arch == "-" else leer_volcado(arch)
            for r in [r for r in base if r.startswith("indice/")]:
                del base[r]
            for o in docs:
                base[f"indice/{o['id']}"] = {"v": o["version"], "d": o["data"]}
            guardar_json("indice.json", {"traido": True})
            sal.append(f"el índice de {len(docs)} cerebros")
            continue
        if pid.startswith("adjuntos:"):
            guardar_json("adjuntos.json", leer_json("adjuntos.json") | {pid.split(":", 1)[1]: [o["data"].get("nombre", "") for o in docs]})
            continue
        if not re.fullmatch(r"[a-z0-9-]+", pid):
            raise Aviso(f"«{pid}» no es el id de un proyecto.")
        ajenas = {o["data"].get("p") for o in docs} - {pid, None}
        if ajenas:
            raise Aviso(f"BLOQUEADO: ese archivo tiene notas de {', '.join(sorted(ajenas))}, no de {pid}.")
        pre, llegan = f"proyectos/{pid}/notas/", {o["id"]: o for o in docs}
        for r in [r for r in base if r.startswith(pre) and r[len(pre):] not in llegan]:      # la borraron en la app
            f = archivo_de(pid, base[r]["d"]["ruta"])
            if f.exists() and igual(leer(f), base[r]["d"]["texto"]):
                f.unlink()
            del base[r]
        for i, o in llegan.items():
            d, viejo = o["data"], base.get(pre + i)
            f = archivo_de(pid, d["ruta"])
            if viejo:
                antes = archivo_de(pid, viejo["d"]["ruta"])
                aqui = leer(antes) if antes.exists() else None
                if aqui is not None and not igual(aqui, viejo["d"]["texto"]):
                    t, n = unir(viejo["d"]["texto"].rstrip(), d["texto"].rstrip(), aqui.rstrip())      # lo de la app va primero
                    if n:
                        choques.append(d["ruta"])
                    escribir(f, con_fecha_mayor(t))
                    if antes != f:
                        antes.unlink()
                elif aqui is not None or viejo["v"] != o["version"]:
                    if antes != f and antes.exists():
                        antes.unlink()
                    escribir(f, d["texto"])
            elif f.exists() and not igual(leer(f), d["texto"]):       # la misma nota se creó en los dos lados
                t, _ = unir("", d["texto"].rstrip(), leer(f).rstrip())
                choques.append(d["ruta"])
                escribir(f, con_fecha_mayor(t))
            else:
                escribir(f, d["texto"])
            base[pre + i] = {"v": o["version"], "d": d}
        sal.append(f"{len(docs)} notas de {ficha(pid).get('nombre', pid)}")
    guardar_json("base.json", base)
    t = "Traído: " + ", ".join(sal) + "."
    if choques:
        t += f"\nCHOQUE: {quien()} u otro chat cambió lo mismo. Quedaron las dos versiones en {', '.join(choques)}. Léelas, pregúntale cuál vale si no está claro, y borra la otra."
    return t


def llevar(sin_indice: bool = False) -> str:
    """Compara la copia con la app y deja listos los archivos para db_write_files."""
    grave, _, _ = revisar()
    if grave:
        raise Aviso("No preparé nada. Primero hay que arreglar:\n- " + "\n- ".join(grave))
    if (ficha("nucleo").get("formato") or 1) > FORMATO:
        raise Aviso("No preparé nada: los datos los guardó una versión más nueva de la app, y este programa es viejo. Pide de nuevo motor/cerebro con db_get y sácalo otra vez.")
    base, ahora = leer_base(), datetime.now(timezone.utc)
    act, sin = ahora.strftime("%Y-%m-%dT%H:%M:%S.000Z"), set(leer_json("sin_version.json", []))
    manda: list[tuple[str, dict, int | None]] = []
    borra = {r: v for r, v in leer_json("borrar.json").items()}
    aparte = set(leer_json("indice.json").get("aparte") or [])      # cerebros cuyo índice cambió en la app mientras tanto: este chat ya no lo manda
    for carpeta in sorted(d for d in RAIZ.iterdir() if d.is_dir() and not d.name.startswith(".")):
        pid = carpeta.name
        fd = ficha(pid)
        r = f"proyectos/{pid}"
        if fd and fd != base.get(r, {}).get("d"):
            manda.append((r, fd, base.get(r, {}).get("v")))
        pre = r + "/notas/"
        por_ruta = {plano(b["d"]["ruta"]): k for k, b in base.items() if k.startswith(pre)}
        ids = {k[len(pre):] for k in por_ruta.values()}
        vistas = set()
        for f in sorted(carpeta.rglob("*.md")):
            ruta = f.relative_to(carpeta).with_suffix("").as_posix()
            if any(x.startswith(".") for x in Path(ruta).parts):
                continue
            t, k = leer(f), por_ruta.get(plano(ruta))
            if k:
                vistas.add(k)
                b = base[k]
                if igual(t, b["d"]["texto"]) and ruta == b["d"]["ruta"]:
                    continue
                viejo = b["d"]
                hace = ahora - datetime.fromisoformat(viejo["act"].replace("Z", "+00:00")) if viejo.get("act") else timedelta(days=1)
                if not ruta.startswith("diario/") and f.relative_to(RAIZ).as_posix() not in sin and (viejo.get("por") != YO or hace > timedelta(minutes=15)):
                    manda.append((f"{r}/versiones/{k[len(pre):]}~{base36(int(ahora.timestamp() * 1000))}", {"nota": k[len(pre):], **{c: viejo.get(c, "") for c in ("ruta", "texto", "act", "por")}}, None))
                manda.append((k, {"p": pid, "ruta": ruta, "texto": t, "act": act, "por": YO}, b["v"]))
            else:
                i = n = ident(("diario-" if ruta.startswith("diario/") else "") + f.stem) if f.name != "MEMORY.md" else "memory"
                c = 2
                while i in ids:
                    i, c = f"{n}-{c}", c + 1
                ids.add(i)
                manda.append((pre + i, {"p": pid, "ruta": ruta, "texto": t, "act": act, "por": YO}, None))
        borra |= {k: base[k]["v"] for k in por_ruta.values() if k not in vistas}
        idx, tenia = conceptos(pid) if hay_indice() and pid not in aparte else None, base.get(f"indice/{pid}", {})
        # el cerebro grande se entera de lo que cambió. No se pisa el índice de una app más nueva, ni se manda uno que no cabe
        if idx and ((tenia.get("d") or {}).get("v") or 0) <= V_INDICE and len(idx["conceptos"].encode()) <= TOPE_DOC and not mismo_indice(tenia.get("d"), idx):
            if sin_indice:
                aparte.add(pid)             # la app lo rehace sola. Vuelve a mandarse cuando se pida de nuevo la colección «indice»
            else:
                manda.append((f"indice/{pid}", idx, tenia.get("v")))
    if sin_indice and hay_indice():
        guardar_json("indice.json", {"traido": True, "aparte": sorted(aparte)})
    if not manda and not borra:
        return "No hay nada que llevar: la app ya tiene lo mismo."
    env = RAIZ / ".app" / "envio"
    for f in env.glob("*.json") if env.exists() else []:
        f.unlink()
    ops, sigue = [], {}
    for n, (r, d, v) in enumerate(manda):
        f = env / f"{n:02d}.json"
        escribir(f, json.dumps(d, ensure_ascii=False))
        ops.append({"op": "set", "path": r, "file_path": str(f)} | ({"ifVersion": v} if v else {}))
        sigue[r] = {"v": (v or 0) + 1, "d": d}
    guardar_json("pendiente.json", {"pone": sigue, "borra": list(borra)})
    sal = []
    for i in range(0, len(ops), 45):
        sal.append("db_write_files, files:\n" + json.dumps(ops[i:i + 45], ensure_ascii=False))
    if borra:
        sal.append("db_write, ops:\n" + json.dumps([{"op": "delete", "path": r, "ifVersion": v} for r, v in borra.items()], ensure_ascii=False))
    return ("\n\n".join(sal) + "\n\nSi resulta: «llevado». Si dice que algo cambió: pide de nuevo la colección, «traer» y «llevar»."
            + (" Si lo único que cambió es indice/…, basta repetir con «llevar --sin-indice»: la app lo rehace sola." if any(r.startswith("indice/") for r, _, _ in manda) else ""))


def llevado() -> str:
    p = leer_json("pendiente.json")
    if not p:
        raise Aviso("No hay nada esperando confirmación.")
    base = leer_base() | p["pone"]
    for r in p["borra"]:
        base.pop(r, None)
    guardar_json("base.json", {r: d for r, d in base.items() if "/versiones/" not in r})
    for n in ("pendiente.json", "borrar.json", "sin_version.json"):
        (RAIZ / ".app" / n).unlink(missing_ok=True)
    return "\n".join(x for x in ("Listo: la copia y la app dicen lo mismo.", recordar_modelo()) if x)


def base36(n: int) -> str:
    out = ""
    while n:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out or "0"


# ---------------------------------------------------------------- versiones nuevas de la app

def _numero(v) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3]) or (0,)


def _bajar(rama: str, archivo: str, espera: float) -> bytes:
    """Un archivo de la app, tal como está en el proyecto."""
    if "://" not in ORIGEN:
        b = (Path(ORIGEN) / rama / "app" / archivo).read_bytes()
    elif not ORIGEN.startswith("https://"):
        raise Aviso("La app se baja solo por https.")
    else:
        with urlopen(Request(f"{ORIGEN}/{rama}/app/{quote(archivo)}", headers={"User-Agent": "cloudflow"}), timeout=espera) as r:
            b = r.read(TOPE_BAJADA + 1)
    if len(b) > TOPE_BAJADA:
        raise Aviso(f"{archivo} pesa más de lo que puede pesar un archivo de la app. No cambió nada.")
    return b


def _version_de(rama: str, espera: float) -> dict:
    m = json.loads(_bajar(rama, "version.json", espera))
    if not isinstance(m, dict) or not isinstance(m.get("archivos"), dict) or not re.fullmatch(r"\d+\.\d+\.\d+", str(m.get("version"))):
        raise ValueError("version.json no se entiende")
    return m


def ultima_version(espera: float = 15) -> dict:
    """La última que salió. «main» dice cuál es; sus archivos y sus huellas salen de su etiqueta, que ya no cambia aunque sigan llegando mejoras."""
    m = _version_de("main", espera)
    if _numero(m["version"]) <= _numero(tiene_version()):
        return m
    v = _version_de(f"v{m['version']}", espera)
    if v["version"] != m["version"]:
        raise ValueError("la versión y su etiqueta no calzan")
    return v


def tiene_version() -> str:
    return str((ficha("nucleo").get("app") or {}).get("version") or "0")


def que_tiene() -> str:
    v = tiene_version()
    return f"la {v}" if v != "0" else "una anterior a la 1.0.0"


def que_trae(m: dict, desde: str) -> list[str]:
    """Lo nuevo desde la versión que tiene, en el idioma de su app."""
    out = []
    for v in m.get("historial") or []:
        if _numero(v.get("version")) > _numero(desde):
            out += [f"- {x}" for x in v.get(lengua()) or v.get("es") or []]
    return out


def aviso_version() -> str:
    """Una línea si hay una versión nueva. Se mira una vez por chat, sin molestar si no hay internet."""
    if os.environ.get("CEREBRO_SIN_RED") or persona().get("avisos") is False or not ficha("nucleo"):
        return ""
    m = leer_json("version.json")
    if not m:
        try:
            m = ultima_version(4)
        except (OSError, ValueError):
            m = {"version": "0", "archivos": {}}
        guardar_json("version.json", m)
    if _numero(m["version"]) <= _numero(tiene_version()):
        return ""
    d = ficha("nucleo")
    if (d.get("novedad") or {}).get("version") != m["version"]:         # así también lo muestra la app
        poner_ficha("nucleo", {**d, "novedad": {"version": m["version"], "act": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")}})
    return (f"HAY UNA VERSIÓN NUEVA DE LA APP: la {m['version']}. {quien(True)} tiene {que_tiene()}. Dilo en una línea al final de tu respuesta, una sola vez en este chat. "
            "Si la quiere: «actualizar». Sus notas no se tocan.")


def actualizar(si: bool = False) -> str:
    """Pone una versión nueva de la app. Cambian solo sus archivos: las notas viven en la base, que aquí no se toca."""
    d = ficha("nucleo")
    if not d:
        raise Aviso("Falta traer los datos: pide la colección proyectos con as_file, «traer», y repite.")
    tiene, propios = tiene_version(), (d.get("app") or {}).get("cambiados") or []
    try:
        m = ultima_version()
        if _numero(m["version"]) <= _numero(tiene):
            return f"Ya tiene la última versión de la app, la {tiene}."
        rama, carpeta = f"v{m['version']}", RAIZ / ".app" / f"version-{m['version']}"
        if si:
            for a, huella in m["archivos"].items():
                if not re.fullmatch(r"[\w.-]+(?:/[\w.-]+)*", a) or ".." in a:
                    raise ValueError(f"nombre raro en version.json: {a}")
                b = _bajar(rama, a, 30)
                if hashlib.sha256(b).hexdigest() != huella:
                    raise ValueError(f"{a} no es el que dice version.json")
                f = carpeta / a
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b)
            (carpeta / "version.json").write_bytes(json.dumps(m, ensure_ascii=False, indent=1).encode() + b"\n")
    except (OSError, ValueError) as e:
        raise Aviso(f"No pude bajar la versión nueva: {e}. No cambió nada.\nSe puede hacer sin este paso, y las notas pasan igual: en su app, «Personalizar» › «Tu app» › «Descargar una copia»; "
                    f"después abre la versión nueva desde https://github.com/{REPO}, la duplica, y ahí usa «Traer una copia».")
    ojo = (f"\n\nOJO: esta app tiene cambios propios en {', '.join(propios)}, que se perderían. Díselo antes. Si los quiere conservar, lee esos archivos con read_file, compáralos con los de "
           f"https://github.com/{REPO}/tree/v{tiene}/app y vuelve a ponerlos sobre los nuevos antes de publicar." if propios else "")
    if not si:
        return (f"La última versión es la {m['version']} y tiene {que_tiene()}. Trae:\n" + ("\n".join(que_trae(m, tiene)) or "- Arreglos.") + ojo
                + f"\n\nCuéntaselo en simple y pregúntale si la pone. Sus notas no se tocan: están en la base y solo cambian los archivos de la app. Con su OK: «actualizar --si».")
    files = [{"as": a, "path": str(carpeta / a)} for a in [*m["archivos"], "version.json"]]
    pasos = ["get_artifact con el slug de su app: anota version y read.",
             "publish_files con ese slug, base_version = version, y shared_live = read si no es «owner» (con «public», también artifact_title = title). Sin mode ni title. files:\n" + json.dumps(files, ensure_ascii=False)
             + ("\nremove: " + json.dumps(m["quitar"], ensure_ascii=False) if m.get("quitar") else "")]
    if _numero(m.get("permisos_desde")) > _numero(tiene):
        pasos.insert(1, "declare_capabilities con la lista completa: " + json.dumps(m["permisos"], ensure_ascii=False) + ". Usa en el paso siguiente la version que devuelva.")
    pasos += ["No uses db_write: las notas se quedan como están.", "Dile que abra su app: ahí se termina de poner sola y le muestra qué trae."]
    return f"Lista la versión {m['version']}.{ojo}\n\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(pasos, 1))


# ---------------------------------------------------------------- órdenes

def leer_texto(a) -> str:
    if a.texto is not None:
        return a.texto
    if sys.stdin is None or sys.stdin.isatty():
        raise Aviso("Falta el texto: usa --texto o mándalo por la entrada estándar.")
    return sys.stdin.read()


def armar_ordenes() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="cerebro.py", description="Memoria compartida de Claude, por proyecto.", add_help=False)
    ap.add_argument("-h", "--ayuda", "--help", action="help", help="muestra esta ayuda")
    sub = ap.add_subparsers(dest="orden", required=True, metavar="orden")

    def orden(nombre, ayuda):
        s = sub.add_parser(nombre, help=ayuda, description=ayuda, add_help=False)
        s.add_argument("-h", "--ayuda", "--help", action="help", help="muestra esta ayuda")
        return s

    s = orden("cargar", "Abre un cerebro: muestra lo que hay que leer y deja a este chat trabajando solo con él. Sin nombre, muestra la lista.")
    s.add_argument("proyecto", nargs="?")
    s = orden("buscar", "Los pedazos de notas que responden una pregunta.")
    s.add_argument("proyecto"); s.add_argument("pregunta", nargs="+")
    s.add_argument("--historia", action="store_true", help="incluye el diario, el archivo y lo que ya no vale")
    s.add_argument("--mas", action="store_true", help="el doble de resultados")
    orden("macro", "El cerebro grande: todos los cerebros, cuál va dentro de cuál y qué conceptos tiene cada uno.")
    s = orden("donde", "En qué cerebros y en qué notas hay algo sobre un tema. Mira el índice general, sin abrir ninguno. Solo lee.")
    s.add_argument("pregunta", nargs="+")
    s = orden("mover", "Mete un cerebro dentro de otro, o lo deja suelto. Las notas no se mezclan: lo de arriba también vale adentro.")
    s.add_argument("proyecto"); s.add_argument("--dentro", metavar="CEREBRO", help="el cerebro que lo contiene; sin esto queda suelto")
    s = orden("ideas", "Lo que dicen los otros cerebros sobre algo, para empezar un proyecto con lo ya aprendido. Solo lee.")
    s.add_argument("pregunta", nargs="+")
    s.add_argument("--de", nargs="+", metavar="CEREBRO", help="solo en estos cerebros; si falta, en todos los otros")
    s = orden("guardar", "Agrega un dato a una nota, o crea la nota.")
    s.add_argument("proyecto"); s.add_argument("nota")
    s.add_argument("--texto", help="si falta, se lee de la entrada estándar")
    s.add_argument("--cambia", metavar="PEDAZO", help="pedazo del texto viejo que este dato reemplaza")
    s.add_argument("--fuente", default="Claude", help="quién lo dijo: el nombre de la persona, Claude o prueba")
    s.add_argument("--tipo", default="nota"); s.add_argument("--carpeta", default="notas")
    s.add_argument("--indice", metavar="LÍNEA", help="agrega la nota al índice del resumen, con esta descripción")
    s.add_argument("--por-confirmar", action="store_true", dest="confirmar")
    s.add_argument("--igual", action="store_true", help="guarda aunque se parezca a algo")
    s = orden("resumen", "Cambia una sección de MEMORY.md: «En qué va», «Sigue», «Reglas», «Índice».")
    s.add_argument("proyecto"); s.add_argument("seccion"); s.add_argument("--texto")
    s.add_argument("--agrega", action="store_true", help="agrega en vez de reemplazar")
    s.add_argument("--quita", metavar="PEDAZO", help="quita la línea que contiene este pedazo")
    s = orden("anotar", "Una línea en el diario de hoy.")
    s.add_argument("proyecto"); s.add_argument("texto_libre", nargs="+")
    s = orden("nuevo", "Crea un cerebro para un proyecto y lo deja abierto.")
    s.add_argument("nombre"); s.add_argument("--que-es", default="", dest="que_es")
    s.add_argument("--apodos", default="", help="separados por comas"); s.add_argument("--lugares", default="", help="carpetas o enlaces fuera del cerebro")
    s.add_argument("--otro", action="store_true", help="créalo aunque se parezca a uno que falta pasar")
    s.add_argument("--dentro", default="", metavar="CEREBRO", help="el cerebro que lo contiene, si es parte de una familia (un juego más, otro sitio)")
    s = orden("gusto", "Cómo quiere la persona que trabajes y que se vea la app. Sin nada más, muestra las opciones.")
    s.add_argument("pares", nargs="*", metavar="clave=valor")
    s.add_argument("--regla", help="algo que siempre o nunca hay que hacer, en una línea")
    s.add_argument("--cambia", metavar="PEDAZO", help="pedazo de la regla que esta reemplaza")
    s.add_argument("--quita", metavar="PEDAZO", help="quita la regla que contiene este pedazo")
    s.add_argument("--css", metavar="ARCHIVO", help="estilos a medida para la app; vacío los quita")
    s = orden("olvidar", "Borra de un proyecto todas las líneas que dicen algo.")
    s.add_argument("proyecto"); s.add_argument("frase"); s.add_argument("--seguro", action="store_true")
    s.add_argument("--viejas", nargs="+", metavar="versiones=ARCHIVO", help="busca también en versiones y papelera")
    s = orden("revisar", "Busca enlaces rotos, repetidos, claves y notas mal puestas.")
    s.add_argument("proyecto", nargs="?")
    s = orden("examen", "Toma el examen de un proyecto.")
    s.add_argument("proyecto"); s.add_argument("--detalle", action="store_true")
    s = orden("traer", "Deja en la copia lo que se pidió a la app con db_query y as_file.")
    s.add_argument("partes", nargs="*", metavar="ID=ARCHIVO", help="si faltan, usa los archivos recién pedidos")
    s = orden("llevar", "Prepara lo que cambió para escribirlo en la app.")
    s.add_argument("--sin-indice", action="store_true", dest="sin_indice", help="no manda el índice general: sirve si la app lo cambió mientras tanto")
    orden("llevado", "Confirma que db_write_files resultó.")
    s = orden("actualizar", "Mira si hay una versión nueva de la app y la prepara. No toca las notas.")
    s.add_argument("--si", action="store_true", help="la persona dijo que sí: baja los archivos y muestra los pasos")
    return ap


def main(argv: list[str] | None = None) -> int:
    for flujo in (sys.stdout, sys.stderr, sys.stdin):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")
    a = armar_ordenes().parse_args(argv)
    try:
        if a.orden == "cargar":
            print(abrir(a.proyecto) if a.proyecto else texto_cargar(None))
        elif a.orden == "buscar":
            k = 2 if a.mas else 1
            print(texto_buscar_arriba(del_activo(a.proyecto).carpeta, " ".join(a.pregunta), a.historia, MAX_TROZOS * k, TOPE_BUSQUEDA * k))
        elif a.orden == "macro":
            print(texto_macro())
        elif a.orden == "donde":
            print(texto_donde(" ".join(a.pregunta)))
        elif a.orden == "mover":
            print(poner_dentro(a.proyecto, a.dentro))
        elif a.orden == "ideas":
            print(texto_ideas(" ".join(a.pregunta), a.de))
        elif a.orden == "guardar":
            print(guardar(del_activo(a.proyecto).carpeta, a.nota, leer_texto(a), fuente=a.fuente, tipo=a.tipo, carpeta=a.carpeta,
                          cambia=a.cambia, indice=a.indice, igual=a.igual, confirmar=a.confirmar))
        elif a.orden == "resumen":
            t = a.texto if a.quita and a.texto is None else leer_texto(a)
            print(cambiar_resumen(del_activo(a.proyecto), a.seccion, t or "", a.agrega, a.quita))
        elif a.orden == "anotar":
            p = del_activo(a.proyecto)
            anotar(p, " ".join(a.texto_libre))
            print(f"Anotado en el diario de {p.nombre}.")
        elif a.orden == "nuevo":
            print(nuevo(a.nombre, a.que_es, a.apodos, a.lugares, a.otro, a.dentro))
        elif a.orden == "gusto":
            print(gusto(a.pares, a.regla, a.cambia, a.quita, a.css))
        elif a.orden == "olvidar":
            print(olvidar(del_activo(a.proyecto).carpeta, a.frase, a.seguro, a.viejas))
        elif a.orden == "revisar":
            grave, err, avi = revisar(a.proyecto)
            print("\n".join([*(f"GRAVE  {x}" for x in grave), *(f"error  {x}" for x in err),
                             *(f"aviso  {x}" for x in avi)]) or "Todo en orden.")
            return 1 if grave or err else 0
        elif a.orden == "examen":
            ok, total, t = examen(a.proyecto, a.detalle)
            print(t)
            return 0 if total and ok >= 0.9 * total else 1
        elif a.orden == "traer":
            print(traer(a.partes))
        elif a.orden == "llevar":
            print(llevar(a.sin_indice))
        elif a.orden == "llevado":
            print(llevado())
        elif a.orden == "actualizar":
            print(actualizar(a.si))
    except Aviso as e:
        print(e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
