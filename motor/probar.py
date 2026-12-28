#!/usr/bin/env python3
# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
"""Pruebas del motor. Trabajan en carpetas temporales: no tocan tus notas.

    python motor/probar.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ["CEREBRO_HOY"] = "2026-12-26"
os.environ["CEREBRO_SIN_RED"] = "1"          # las pruebas no salen a internet
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cerebro as c  # noqa: E402

MOTOR = Path(__file__).resolve().parent / "cerebro.py"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.antes = c.RAIZ
        c.RAIZ = self.tmp / "cerebro"
        c._LENGUA = None
        c.poner_ficha("nucleo", {"nombre": "Núcleo", "color": "grafito", "orden": 0, "apodos": [], "persona": {"nombre": "Ana", "nota": "Ana"}})
        c.escribir(c.RAIZ / "nucleo" / "Ana.md", "# Ana\n- Siempre en español.")
        c.nuevo("Canal Uno", "Canal de prueba.", "videos, el canal", "`C:\\Videos`")
        c.nuevo("Juego Dos", "Juego de prueba.", "roblox")

    def tearDown(self):
        c.RAIZ = self.antes
        shutil.rmtree(self.tmp, ignore_errors=True)

    def nota(self, proy, nombre):
        return c.leer(c.ubicar_nota(c.buscar_proyecto(proy), nombre))

    def falla(self, texto, fn, *a, **k):
        with self.assertRaises(c.Aviso) as e:
            fn(*a, **k)
        self.assertIn(texto, str(e.exception))


class Buscar(Base):
    def test_sin_tildes_plurales_y_titulo(self):
        c.guardar("videos", "Cámara", "Siempre en movimiento entre paneles.", fuente="Ana")
        c.guardar("videos", "Portadas", "Se hacen con cuadro0.py.", fuente="Claude")
        self.assertIn("cuadro0.py", c.texto_buscar("videos", "¿con qué se hace la portada?"))
        self.assertIn("movimiento", c.texto_buscar("videos", "camaras"))

    def test_fechas_escritas_distinto(self):
        filas = [f"| {d} dic | tema{d} largo para que la tabla no quepa completa en la respuesta |" for d in range(1, 32)]
        c.guardar("videos", "Calendario", "| Día | 20:00 |\n|---|---|\n" + "\n".join(filas))
        for q in ("¿qué sale el 31-12 a las 20:00?", "31 de diciembre", "2026-12-31", "31/12"):
            r = c.texto_buscar("videos", q)
            self.assertIn("tema31 ", r, q)
            self.assertNotIn("tema14 ", r, q)

    def test_verbos_y_pronombres(self):
        c.guardar("videos", "Límites", "La subida por Chrome acepta 3,8 MB por archivo.")
        c.guardar("videos", "Música", "La música de fondo va baja.")
        for q in ("¿cuánto puede pesar para subirlo por Chrome?", "cómo se suben los archivos"):
            self.assertIn("3,8 MB", c.texto_buscar("videos", q), q)

    def test_lo_cambiado_no_sale_salvo_en_historia(self):
        c.guardar("videos", "Cuenta", "La cuenta de TikTok es @vieja.", fuente="Ana")
        c.guardar("videos", "Cuenta", "La cuenta de TikTok es @nueva.", fuente="Ana", cambia="@vieja")
        r = c.texto_buscar("videos", "cuenta de TikTok")
        self.assertIn("@nueva", r)
        self.assertNotIn("@vieja", r)
        self.assertIn("@vieja", c.texto_buscar("videos", "cuenta de TikTok", historia=True))
        self.assertIn("## Antes\n\n- Hasta 2026-12-26: La cuenta de TikTok es @vieja.", self.nota("videos", "Cuenta"))

    def test_no_cruza_proyectos_ni_pasa_el_tope(self):
        c.guardar("roblox", "Suerte", "La fórmula de suerte usa logaritmo.")
        self.assertIn("todavía no tiene notas", c.texto_buscar("videos", "fórmula de suerte"))
        for i in range(30):
            c.guardar("videos", f"Tema {i}", f"El motor {i} usa pantalla completa " + f"detalle{i} " * 60, igual=True)
        self.assertLessEqual(len(c.texto_buscar("videos", "motor pantalla completa")), c.TOPE_BUSQUEDA + 200)

    def test_examen_no_se_busca(self):
        c.escribir(c.RAIZ / "canal-uno/examen.md", "| Pregunta | Respuesta |\n|---|---|\n| ¿voz? | em_alex / mezcla |")
        self.assertNotIn("em_alex", c.texto_buscar("videos", "voz mezcla"))
        self.assertEqual(c.examen("videos")[:2], (0, 1))
        c.guardar("videos", "Voz", "La voz es la mezcla em_santa + em_alex.")
        self.assertEqual(c.examen("videos")[:2], (1, 1))


class Guardar(Base):
    def test_firma_diario_e_indice(self):
        c.guardar("videos", "Ritmo", "Dos videos al día.", fuente="Ana", indice="cuántos y a qué hora")
        t = self.nota("videos", "Ritmo")
        self.assertIn("- Dos videos al día. (Ana, 2026-12-26)", t)
        self.assertIn("fuente: Ana", t)
        self.assertIn("[[Ritmo]]: cuántos y a qué hora", c.texto_cargar("videos"))
        self.assertIn("**Ritmo**", c.leer(c.RAIZ / "canal-uno/diario/2026-12-26.md"))

    def test_indice_sin_enlace_doble(self):
        for i, l in enumerate(["de qué va", "[[Nota 1]]: de qué va", "- [[Nota 2]]: de qué va"]):
            c.guardar("videos", f"Nota {i}", f"Dato número {i} sobre cosa{i} distinta.", indice=l)
        m = c.leer(c.RAIZ / "canal-uno/MEMORY.md")
        for i in range(3):
            self.assertIn(f"\n- [[Nota {i}]]: de qué va", m)
        c.nuevo("Cocina", "Recetas de la casa")
        self.assertIn("\nRecetas de la casa.\n", c.leer(c.RAIZ / "cocina/MEMORY.md"))

    def test_no_repite(self):
        c.guardar("videos", "Ritmo", "Publicar dos videos al día, a las 13:00 y 20:00.")
        self.falla("Ya está guardado", c.guardar, "videos", "Horario", "Publicar dos videos al día a las 13:00 y a las 20:00")
        c.guardar("videos", "Horario", "Publicar dos videos al día a las 13:00 y a las 20:00", igual=True)

    def test_frontera(self):
        for titulo, carpeta in (("x", "../juego-dos/notas"), ("x", "../nucleo"), ("x", "/tmp")):
            self.falla("BLOQUEADO", c.guardar, "videos", titulo, "nota colada", carpeta=carpeta)
        c.guardar("videos", "../../juego-dos/x", "queda en su bóveda")
        self.assertEqual(list((c.RAIZ / "juego-dos").rglob("*juego*")), [])

    def test_secretos(self):
        for t in ("clave: hunter2secreto", "ghp_" + "a1B2" * 9, "sk-ant-api03-" + "x9" * 20, "mi password es Perro1234x",
                  "4111 1111 1111 1111", "shpat_" + "0a" * 16):
            self.falla("BLOQUEADO", c.guardar, "videos", "Llaves", t)
        for t in ("El ID de YouTube es UC8eYQL69T_mR3K9V8GeTUyw", "La palabra clave del título va al inicio",
                  "Carpeta 1XD6luSUcu16cPU9cBasVDXJGZzaoi5PB en Drive", "Usa 1080×1920 a 30 fps"):
            c.guardar("videos", "Datos", t)

    def test_cambia_fila_de_tabla(self):
        c.guardar("videos", "Tanda", "| Día | Estado |\n|---|---|\n| 10 ene | falta |\n| 17 ene | hecho |")
        self.falla("fila de tabla", c.guardar, "videos", "Tanda", "ya está", cambia="10 ene")
        c.guardar("videos", "Tanda", "| 10 ene | hecho |", cambia="10 ene")
        t = self.nota("videos", "Tanda")
        self.assertIn("|---|---|\n| 10 ene | hecho |\n| 17 ene | hecho |", t)
        self.assertNotIn("falta", c.texto_buscar("videos", "tanda 10 ene"))

    def test_cambia_pide_un_solo_lugar(self):
        c.guardar("videos", "Reglas", "- Usar dos voces.\n- Usar tres voces.")
        self.falla("aparece en 2 líneas", c.guardar, "videos", "Reglas", "Usar una voz.", cambia="voces")
        self.falla("No encontré", c.guardar, "videos", "Reglas", "Usar una voz.", cambia="cuatro voces")
        self.falla("No existe la nota", c.guardar, "videos", "Otra", "x", cambia="y")

    def test_sirve_en_windows_y_con_archivos_de_windows(self):
        c.guardar("videos", "¿Qué pasa? A/B: «prueba»", "Texto.")
        self.assertTrue((c.RAIZ / "canal-uno/notas/Qué pasa A B «prueba».md").exists())
        (c.RAIZ / "canal-uno/notas/Win.md").write_bytes("\ufeff---\r\nestado: vigente\r\n---\r\n# Win\r\n- Dato uno.\r\n".encode())
        c.guardar("videos", "Win", "Dato nuevo y distinto.")
        crudo = (c.RAIZ / "canal-uno/notas/Win.md").read_bytes()
        self.assertNotIn(b"\r", crudo)
        self.assertIn(b"estado: vigente\nactualizado: 2026-12-26", crudo)


class Resumen(Base):
    def test_cambia_agrega_y_quita(self):
        p = c.buscar_proyecto("videos")
        c.cambiar_resumen(p, "sigue", "- Hacer el video A.\n- Hacer el video B.")
        c.cambiar_resumen(p, "Sigue", "- Hacer el video C.", agrega=True)
        c.cambiar_resumen(p, "Sigue", "", quita="video A")
        t = c.texto_cargar("videos")
        self.assertNotIn("video A", t)
        self.assertNotIn("Por definir", t)
        self.assertIn("- Hacer el video B.\n- Hacer el video C.\n\n## Reglas", t)
        self.falla("no tiene la sección", c.cambiar_resumen, p, "Chistes", "x")

    def test_tope(self):
        self.falla("el tope es", c.cambiar_resumen, c.buscar_proyecto("videos"), "Sigue", "palabra " * 1200)
        self.assertLess(len(c.texto_cargar("videos")), c.TOPE_ARRANQUE)

    def test_avisa_mantencion(self):
        p = c.buscar_proyecto("videos")
        for i in range(c.CAMBIOS_MANTENCION):
            os.environ["CEREBRO_HOY"] = "2026-12-27"
            c.anotar(p, f"cambio {i}")
        os.environ["CEREBRO_HOY"] = "2026-12-26"
        self.assertIn("TOCA MANTENCIÓN: 30 cambios", c.texto_cargar("videos"))


class Proyectos(Base):
    def test_apodos(self):
        for q in ("Canal Uno", "canal-uno", "VIDEOS", "sigamos con los videos"):
            self.assertEqual(c.buscar_proyecto(q).carpeta, "canal-uno")
        self.falla("No hay un proyecto", c.buscar_proyecto, "cocina")
        c.nuevo("Juego Tres")
        self.falla("más de un proyecto", c.buscar_proyecto, "juego")
        self.falla("Ya existe", c.nuevo, "canal uno")
        self.falla("Ya existe", c.nuevo, "Videos")
        self.assertIn("**Juego Tres**", c.texto_cargar(None))

    def test_los_que_siguen_en_otra_parte(self):
        c.poner_ficha("bot-tres", {"nombre": "Bot Tres", "apodos": ["el agente"], "pendiente": "el PC, `Documents\\Bot`"})
        for q in ("Bot Tres", "sigamos con el bot tres", "el agente"):
            self.falla("Documents\\Bot", c.buscar_proyecto, q)
        self.falla("no lo crees aquí", c.nuevo, "Bot Tres")
        self.assertIn("en otra parte: Bot Tres.", c.texto_cargar(None))
        self.assertEqual(c.buscar_proyecto("videos").carpeta, "canal-uno")

    def test_nombre_parecido_a_uno_que_falta_pasar(self):
        c.poner_ficha("bot-tres", {"nombre": "Bot Tres", "apodos": ["Cerebro del Bot"], "pendiente": "el PC"})
        self.falla("--otro", c.nuevo, "Cerebro")
        self.falla("no lo crees aquí", c.nuevo, "Cerebro del Bot", otro=True)
        self.assertIn("creado", c.nuevo("Cerebro", otro=True))
        self.assertEqual(c.buscar_proyecto("cerebro").carpeta, "cerebro")
        self.falla("todavía no está pasado", c.buscar_proyecto, "Cerebro del Bot")

    def test_olvidar(self):
        c.guardar("videos", "Ideas", "Hacer un video del vecino Tito.")
        self.assertIn("Se borrarían", c.olvidar("videos", "vecino Tito"))
        self.assertIn("vecino", self.nota("videos", "Ideas"))
        c.olvidar("videos", "vecino Tito", seguro=True)
        self.assertNotIn("vecino", c.texto_buscar("videos", "vecino Tito", historia=True).replace("Nada en", ""))

    def test_revisar(self):
        d = c.RAIZ / "canal-uno"
        self.assertEqual(c.revisar()[:2], ([], []))
        c.guardar("roblox", "Suerte", "Fórmula de suerte.")
        c.escribir(d / "notas/Mala.md", "# Mala\n[[Suerte]] y [[No existe|algo]]\n<<<<<<< HEAD\nclave = abc12345678")
        c.escribir(d / "notas/R1.md", "- La portada del video es siempre el primer cuadro con el título grande.")
        c.escribir(d / "notas/R2.md", "- La portada del video es siempre el primer cuadro, con el título muy grande.")
        grave, err, avi = c.revisar()
        g, e, a = "\n".join(grave), "\n".join(err), "\n".join(avi)
        self.assertIn("contraseña", g); self.assertIn("marcas de choque", g); self.assertEqual(e, "")
        self.assertIn("enlace roto [[Suerte]]", a); self.assertIn("[[No existe]]", a); self.assertIn("repetido en", a)


class AppFalsa:
    """Lo mínimo de la base de la app: documentos con versión, y rechazo si la versión no calza."""
    def __init__(self, tmp):
        self.docs, self.tmp, self.n = {}, tmp, 0

    def volcar(self, col):
        self.n += 1
        f = self.tmp / f"v{self.n}.txt"
        f.write_text("\n".join(json.dumps({"notice": "…", "data": d, "id": r.rsplit("/", 1)[1], "version": v}, ensure_ascii=False)
                               for r, (v, d) in self.docs.items() if r.rsplit("/", 1)[0] == col), encoding="utf-8")
        return str(f)

    def escribir(self, salida):
        ops = [o for l in salida.splitlines() if l.startswith("[") for o in json.loads(l)]
        for o in ops:
            if self.docs.get(o["path"], (None,))[0] != o.get("ifVersion"):
                raise ValueError("cambió " + o["path"])
        for o in ops:
            if o["op"] == "delete":
                del self.docs[o["path"]]
            else:
                self.docs[o["path"]] = ((o.get("ifVersion") or 0) + 1, json.loads(Path(o["file_path"]).read_text(encoding="utf-8")))
        return len(ops)

    def a_mano(self, r, **d):
        v, a = self.docs.get(r, (0, {}))
        self.docs[r] = (v + 1, {**a, "act": "2026-12-26T15:00:00.000Z", "por": "Ana", **d})


class LaApp(Base):
    N = "proyectos/canal-uno/notas/"

    def setUp(self):
        super().setUp()
        self.app = AppFalsa(self.tmp)
        c.guardar("videos", "Cuenta", "La cuenta es @vieja.")
        self.manda()

    def manda(self):
        n = self.app.escribir(c.llevar())
        c.llevado()
        return n

    def trae(self, *ids):
        return c.traer(["proyectos=" + self.app.volcar("proyectos"), *(f"{i}=" + self.app.volcar(f"proyectos/{i}/notas") for i in ids or ["canal-uno", "juego-dos", "nucleo"])])

    def otra_copia(self):
        c.RAIZ = self.tmp / f"copia{len(list(self.tmp.glob('copia*')))}"
        self.trae()

    def test_ida_y_vuelta(self):
        self.assertEqual(self.app.docs[self.N + "cuenta"][1]["ruta"], "notas/Cuenta")
        self.assertEqual(self.app.docs[self.N + "memory"][1]["ruta"], "MEMORY")
        self.assertIn(self.N + "diario-2026-12-26", self.app.docs)
        self.assertEqual(self.app.docs["proyectos/canal-uno"][1]["nombre"], "Canal Uno")
        self.assertIn("No hay nada", c.llevar())
        self.otra_copia()
        self.assertIn("No hay nada", c.llevar())
        self.assertIn("Canal de prueba", c.texto_cargar("videos")); self.assertIn("español", c.texto_cargar("videos"))
        self.assertIn("@vieja", c.texto_buscar("videos", "cuenta"))

    def test_solo_lleva_lo_que_cambio(self):
        c.guardar("videos", "Voz", "Una voz por personaje.")
        c.guardar("videos", "Cuenta", "La cuenta es @nueva.", cambia="@vieja")
        self.assertEqual(self.manda(), 3)      # las dos notas y el diario; versión no, porque la de antes es de Claude y recién escrita
        self.assertEqual(self.app.docs[self.N + "cuenta"][0], 2)

    def test_guarda_la_version_de_la_persona(self):
        t = self.app.docs[self.N + "cuenta"][1]["texto"]
        self.app.a_mano(self.N + "cuenta", texto=t + "\n- Dato de Ana.\n")
        self.trae()
        self.assertIn("Ana cambió en la app: Cuenta (2026-12-26)", c.texto_cargar("videos"))
        c.guardar("videos", "Cuenta", "La cuenta es @nueva.", cambia="@vieja")
        self.manda()
        v = [d for r, (_, d) in self.app.docs.items() if "/versiones/cuenta~" in r]
        self.assertEqual(len(v), 1); self.assertIn("Dato de Ana", v[0]["texto"]); self.assertEqual(v[0]["por"], "Ana")

    def test_los_dos_a_la_vez(self):
        t = self.app.docs[self.N + "cuenta"][1]["texto"]
        self.app.a_mano(self.N + "cuenta", texto=t.replace("# Cuenta\n", "# Cuenta\n\nDato de Ana.\n"), ruta="Cuentas/Cuenta")
        c.guardar("videos", "Cuenta", "La cuenta es @nueva.", cambia="@vieja")
        with self.assertRaises(ValueError):
            self.app.escribir(c.llevar())
        self.assertNotIn("CHOQUE", self.trae())
        t = self.nota("videos", "Cuenta")
        self.assertIn("@nueva", t.split("## Antes")[0]); self.assertIn("Dato de Ana", t); self.assertEqual(t.count("actualizado:"), 1)
        self.manda()
        d = self.app.docs[self.N + "cuenta"][1]
        self.assertEqual(d["ruta"], "Cuentas/Cuenta"); self.assertIn("Dato de Ana", d["texto"]); self.assertIn("@nueva", d["texto"])

    def test_choque_deja_las_dos_y_avisa(self):
        t = self.app.docs[self.N + "cuenta"][1]["texto"]
        self.app.a_mano(self.N + "cuenta", texto=t.replace("@vieja", "@ana"))
        c.guardar("videos", "Cuenta", "La cuenta es @claude.", cambia="@vieja")
        self.assertIn("CHOQUE", self.trae())
        t = self.nota("videos", "Cuenta")
        self.assertIn("@ana", t); self.assertIn("@claude", t)
        self.assertEqual(self.manda() > 0, True)

    def test_lo_de_la_persona_no_cae_en_lo_viejo(self):
        t = self.app.docs[self.N + "cuenta"][1]["texto"]
        self.app.a_mano(self.N + "cuenta", texto=t.rstrip() + "\n- Dato de Ana.\n")
        c.guardar("videos", "Cuenta", "La cuenta es @nueva.", cambia="@vieja")
        self.assertNotIn("CHOQUE", self.trae())
        a, b = self.nota("videos", "Cuenta").split("## Antes")
        self.assertIn("Dato de Ana", a); self.assertIn("@nueva", a); self.assertNotIn("@vieja", a); self.assertIn("@vieja", b)

    def test_borrar_en_un_lado(self):
        c.guardar("videos", "Voz", "Una voz por personaje."); self.manda()
        del self.app.docs[self.N + "cuenta"]
        self.trae()
        self.assertIsNone(c.ubicar_nota(c.buscar_proyecto("videos"), "Cuenta"))
        c.ubicar_nota(c.buscar_proyecto("videos"), "Voz").unlink()
        self.manda()
        self.assertNotIn(self.N + "voz", self.app.docs)

    def test_dudas_y_respuestas(self):
        c.guardar("videos", "Cierre", "¿El cierre va o no va?", confirmar=True); self.manda()
        self.assertIn("## Falta que Ana responda\n\n- [[Cierre]]: ¿El cierre va o no va?", c.texto_cargar("videos"))
        t = self.app.docs[self.N + "cierre"][1]["texto"]
        self.app.a_mano(self.N + "cierre", texto=t.replace(", por confirmar)", ") **Respuesta:** No va. (Ana, 2026-12-26)"))
        self.trae()
        r = c.texto_cargar("videos")
        self.assertIn("## Ana ya respondió", r); self.assertIn("No va.", r); self.assertNotIn("Falta que Ana", r)

    def test_olvidar_tambien_versiones(self):
        t = self.app.docs[self.N + "cuenta"][1]["texto"]
        self.app.a_mano(self.N + "cuenta", texto=t + "\n- El vecino Tito ayuda.\n"); self.trae()
        c.guardar("videos", "Cuenta", "Otro dato distinto."); self.manda()
        c.olvidar("videos", "vecino Tito", seguro=True, viejas=["versiones=" + self.app.volcar("proyectos/canal-uno/versiones")])
        self.manda()
        self.assertNotIn("Tito", json.dumps(self.app.docs, ensure_ascii=False))

    def test_lo_grave_no_se_lleva(self):
        c.escribir(c.RAIZ / "canal-uno/notas/Mala.md", "token: abcd1234efgh")
        self.falla("No preparé nada", c.llevar)

    def test_archivos_que_no_son(self):
        f = self.tmp / "x.txt"; f.write_text("hola")
        self.falla("No pude leer", c.traer, [f"canal-uno={f}"]); self.falla("Se escribe así", c.traer, ["canal-uno"])
        self.app.docs[self.N + "mala"] = (1, {"ruta": "../juego-dos/x", "texto": "y"})
        self.falla("ruta rara", self.trae)

    def test_encuentra_solo_los_archivos(self):
        os.environ["CEREBRO_RESULTADOS"] = str(self.tmp / "res"); (self.tmp / "res").mkdir()
        self.falla("No encontré", c.traer, [])
        for i, col in enumerate(["proyectos", "proyectos/canal-uno/notas", "proyectos/nucleo/notas"]):
            shutil.copy(self.app.volcar(col), self.tmp / "res" / f"{i}.txt")
        (self.tmp / "res" / "otro.txt").write_text("hola")
        self.app.a_mano(self.N + "cuenta", texto="# Cuenta\n\n- Nuevo.\n")
        shutil.copy(self.app.volcar("proyectos/canal-uno/notas"), self.tmp / "res" / "z.txt"); os.utime(self.tmp / "res" / "z.txt", (2e9, 2e9))
        self.assertIn("3 proyectos", c.traer([])); self.assertIn("Nuevo", self.nota("videos", "Cuenta"))
        del os.environ["CEREBRO_RESULTADOS"]

    def test_no_mezcla_bovedas(self):
        self.falla("BLOQUEADO: ese archivo tiene notas de canal-uno", c.traer, ["juego-dos=" + self.app.volcar("proyectos/canal-uno/notas")])

    def test_unir(self):
        B = "a\nb\nc\nd\ne"
        for m, s_, r in (("a\nB\nc\nd\ne", "a\nb\nc\nd\nE", ("a\nB\nc\nd\nE", 0)), ("a\nX\nc\nd\ne", "a\nY\nc\nd\ne", ("a\nX\nY\nc\nd\ne", 1)),
                         ("a\nc\nd\ne", B, ("a\nc\nd\ne", 0)), ("a\nc\nd\ne", B + "\nf", ("a\nc\nd\ne\nf", 0)), (B + "\nf", B + "\ng", (B + "\nf\ng", 0)), ("a\nb\n- mío".replace("a\nb", B), B + "\n\n## Antes\n\n- x", (B + "\n- mío\n\n## Antes\n\n- x", 0))):
            self.assertEqual(c.unir(B, m, s_), r)


class Consola(Base):
    def correr(self, *a, entrada=None, **env):
        return subprocess.run([sys.executable, str(MOTOR), *a], input=entrada, capture_output=True,
                              env={**os.environ, "CEREBRO_RAIZ": str(c.RAIZ), **env})

    def bien(self, *a, **k):
        r = self.correr(*a, **k)
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        return r.stdout.decode("utf-8")

    def mal(self, texto, *a, **k):
        r = self.correr(*a, **k)
        self.assertEqual(r.returncode, 2, r.stdout.decode())
        self.assertIn(texto, r.stderr.decode())

    def test_un_cerebro_a_la_vez(self):
        c.guardar("videos", "Voz", "La voz del canal es Santa.")
        c.guardar("roblox", "Arte", "El arte es de piezas simples.")
        c.guardar("nucleo", "Trucos", "En Windows se usa py.")
        r = self.bien("cargar", "videos")
        self.assertTrue(r.startswith("# Cerebro activo: Canal Uno\n"), r[:80])
        self.assertNotIn("Antes estaba abierto Canal", r)
        self.assertIn("Santa", self.bien("buscar", "videos", "voz"))
        self.assertIn("py", self.bien("buscar", "nucleo", "windows"))       # lo de todos se lee desde cualquiera
        for orden in (["buscar", "roblox", "arte"], ["guardar", "roblox", "Arte", "--texto", "x"], ["resumen", "roblox", "Sigue", "--texto", "x"],
                      ["anotar", "roblox", "x"], ["olvidar", "roblox", "piezas simples", "--seguro"]):
            self.mal("ábrelo primero: cargar juego-dos", *orden)
        self.assertEqual(self.nota("roblox", "Arte").count("- "), 1)
        self.assertIn("Antes estaba abierto Canal Uno", self.bien("cargar", "roblox"))
        self.assertIn("piezas", self.bien("buscar", "roblox", "arte"))
        self.mal("Este chat está con el cerebro Juego Dos", "guardar", "videos", "Voz", "--texto", "otra")

    def test_sin_cerebro_abierto(self):
        (c.RAIZ / ".app" / "activo.json").unlink()
        r = self.bien("cargar")
        self.assertIn("- **Canal Uno** (canal-uno): Canal de prueba.", r)
        self.assertIn("Pregúntale a Ana", r)
        self.assertIsNone(c.activo())                                  # mirar la lista no abre ninguno
        self.mal("Los que hay", "cargar", "cocina")
        self.assertIsNone(c.activo())
        self.bien("anotar", "videos", "algo")                          # el primero que se usa queda abierto
        self.mal("No se mezclan", "anotar", "roblox", "algo")
        self.assertIn("Es el de este chat", self.bien("nuevo", "Cocina"))
        self.bien("anotar", "cocina", "algo")
        shutil.rmtree(c.RAIZ / "cocina")                               # si lo borran en la app, no deja trabado al chat
        self.bien("anotar", "videos", "algo")

    def test_el_que_abrio_en_la_app(self):
        def pon(**d):
            for k, v in d.items():
                c.poner_ficha(k.replace("_", "-"), c.ficha(k.replace("_", "-")) | {"abierto": v})
        iso = lambda horas: (datetime.now(timezone.utc) - timedelta(hours=horas)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.assertIsNone(c.abierto_en_la_app())
        pon(canal_uno=iso(5), juego_dos=iso(.1))
        r = self.bien("cargar")
        self.assertIn("Ana abrió **Juego Dos** en la app hace 6 minutos", r)
        self.assertIn("«cargar juego-dos»", r)
        pon(canal_uno=iso(0))
        self.assertIn("Ana abrió **Canal Uno** en la app recién", self.bien("cargar"))
        pon(canal_uno=iso(30), juego_dos=iso(40))                      # de hace días: mejor preguntar
        self.assertIn("Pregúntale a Ana con cuál", self.bien("cargar"))

    def test_ideas_de_los_otros_cerebros(self):
        c.guardar("videos", "Portada", "La portada lleva el título grande y amarillo: se lee mejor en el teléfono.")
        c.nuevo("Tienda Tres", "Tienda de prueba.", "tienda")
        c.guardar("tienda", "Página", "La portada de la tienda carga en un segundo porque las fotos van en WebP.")
        c.guardar("roblox", "Tienda del juego", "El botón de comprar va abajo a la derecha.")
        (c.RAIZ / "activo.json").unlink(missing_ok=True)
        self.bien("cargar", "roblox")
        antes = {f: f.read_bytes() for f in c.RAIZ.rglob("*") if f.is_file()}
        r = self.bien("ideas", "cómo hacer la portada")
        self.assertIn("## De Canal Uno (canal-uno)", r); self.assertIn("amarillo", r)
        self.assertIn("## De Tienda Tres (tienda-tres)", r); self.assertIn("WebP", r)
        self.assertNotIn("Juego Dos (juego-dos)", r)                    # el de este chat se busca con «buscar»
        self.assertIn("dile de cuál cerebro sale cada una", r); self.assertIn("se guarda en Juego Dos", r)
        self.assertEqual(antes, {f: f.read_bytes() for f in c.RAIZ.rglob("*") if f.is_file()})      # solo lee
        self.assertEqual(c.activo().carpeta, "juego-dos")              # y no cambia de cerebro
        self.mal("No se mezclan", "guardar", "tienda", "Página", "--texto", "algo")
        r = self.bien("ideas", "portada", "--de", "tienda")
        self.assertIn("WebP", r); self.assertNotIn("amarillo", r)
        self.assertIn("Nada sobre eso", self.bien("ideas", "submarinos nucleares"))
        (c.RAIZ / "canal-uno" / "MEMORY.md").unlink()                   # un cerebro del que no se han pedido las notas
        r = self.bien("ideas", "portada")
        self.assertIn("Sin sus notas aquí: Canal Uno (proyectos/canal-uno/notas)", r); self.assertIn("WebP", r)

    def test_borrado_en_la_app(self):
        self.bien("cargar", "videos")
        c.poner_ficha("canal-uno", c.ficha("canal-uno") | {"borrado": "2026-12-26T10:00:00.000Z"})
        self.assertNotIn("Canal Uno", self.bien("cargar"))
        self.mal("Los que hay: Juego Dos", "buscar", "videos", "algo")
        self.bien("anotar", "roblox", "algo")                          # y el chat no queda pegado al borrado
        c.poner_ficha("canal-uno", c.ficha("canal-uno") | {"borrado": None})
        self.assertIn("Canal Uno", self.bien("cargar"))

    def test_tildes_en_consola_de_windows(self):
        self.bien("cargar", "videos")
        r = self.correr("guardar", "videos", "Niños", "--fuente", "Ana", entrada="El niño dice «mamá» → fin.".encode(), PYTHONIOENCODING="cp1252")
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        r = self.correr("buscar", "videos", "niño", PYTHONIOENCODING="cp1252")
        self.assertIn("«mamá» → fin.", r.stdout.decode("utf-8"))

    def test_errores_claros(self):
        r = self.correr("cargar", "cocina")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Canal Uno", r.stderr.decode())
        self.assertNotIn("Traceback", r.stderr.decode())


class ParaCadaPersona(Base):
    """El motor no trae a nadie escrito: el nombre y los gustos salen de lo que cada uno eligió."""

    def persona(self, **d):
        c.poner_ficha("nucleo", {**c.ficha("nucleo"), "persona": d})

    def test_otra_persona(self):
        self.persona(nombre="José Luis (papá)", nota="Sobre mí")
        c.escribir(c.RAIZ / "nucleo" / "Sobre mí.md", "# Cómo trabajar con José Luis\n\n- Le gusta el fútbol.")
        c.guardar("videos", "Voz", "Una voz por personaje, sin eco.", fuente="José Luis (papá)", confirmar=True)
        t = c.texto_cargar("videos")
        self.assertIn("Le gusta el fútbol", t); self.assertIn("## Falta que José Luis papá responda", t); self.assertNotIn("Ana", t); self.assertIn("(José Luis papá, 2026-12-26, por confirmar)", self.nota("videos", "Voz"))
        self.falla("Ya está guardado", c.guardar, "videos", "Otra", "Una voz por personaje, sin eco.")
        self.assertIn("más lo de José Luis papá que vale para todos", c.abrir("videos"))
        c.escribir(c.RAIZ / "nucleo" / "MEMORY.md", "# Núcleo\n\n## Índice\n\n- [[Sobre mí]]: cómo trabajar con él\n- [[Nada]]: no existe\n")
        self.assertEqual([x for x in c.revisar("nucleo")[2] if "enlace roto" in x], ["Núcleo: enlace roto [[Nada]] en MEMORY.md."])

    def test_sin_persona_todavia(self):
        c.poner_ficha("nucleo", {"nombre": "Núcleo", "orden": 0})
        self.assertIn("Pregúntale a la persona con cuál", c.texto_cargar(None))
        self.assertIn("más lo de la persona que vale", c.abrir("videos"))
        c.guardar("videos", "Voz", "¿Va con eco?", confirmar=True)
        self.assertIn("## Falta que la persona responda", c.texto_cargar("videos"))
        self.assertEqual(c.texto_nucleo(), "")
        shutil.rmtree(c.RAIZ / "nucleo")
        self.assertIn("Canal de prueba", c.texto_cargar("videos"))

    def test_firmas(self):
        self.persona(nombre="Ana C. (yo)")
        self.assertEqual(c.quien(), "Ana C. yo")
        for x in ("Dato (Ana C. yo, 2026-12-26)", "Dato (Ana C. yo, 20 dic)", "Dato (Claude, 2026-12-26, por confirmar)", "Dato (prueba del 3 dic)", "Dato (Otro Nombre, 2026-01-02)", "Dato (dato, 20 dic)"):
            self.assertEqual(c.sin_firma(x), "Dato", x)
        self.assertEqual(c.sin_firma("Mide 3 m (con la base)"), "Mide 3 m (con la base)")
        self.assertEqual(c.sin_firma("Son dos (rojo, azul)"), "Son dos (rojo, azul)")

    def test_estilo(self):
        self.assertEqual(c.estilo(), "")
        self.persona(nombre="Ana", nota="Ana", idioma="es", trato="usted", tono="directo", largo="corto")
        self.assertEqual(c.estilo(), "Háblale en español, de usted, directo y sin rodeos. Respuestas cortas.")
        self.assertIn("# Ana\n\n- Háblale en español, de usted, directo y sin rodeos. Respuestas cortas.\n- Siempre en español.", c.texto_cargar("videos"))
        self.persona(nombre="Ana", idioma="en", trato="usted")
        self.assertEqual(c.estilo(), "Háblale en inglés.")               # en inglés no hay tú ni usted
        self.assertTrue(c.texto_cargar("videos").startswith("# Cómo trabajar con Ana\n\n- Háblale en inglés."))
        self.persona(nombre="Ana", idioma="mapudungun", largo="largo")
        self.assertEqual(c.estilo(), "Háblale en mapudungun. Respuestas con detalle.")
        self.persona(nombre="Ana", largo="medio"); self.assertEqual(c.estilo(), "")

    def test_al_abrir_dice_como_cambiar_los_gustos(self):
        """La skill que alguien guardó puede ser vieja: el motor le avisa igual que existe «gusto»."""
        self.assertIn("«gusto»", c.texto_cargar(None)); self.assertIn("«gusto»", c.abrir("videos"))

    def test_gusto_cambia_lo_elegido(self):
        r = c.gusto(["tono=Directo", "largo=corto", "modo=oscuro", "tam_tel=1,2", "color=#7A1FA2", "mueve=no", "titulo=Mi  cabeza"])
        self.assertIn("Al gusto de Ana: tono: directo", r)
        d = c.ficha("nucleo")
        self.assertEqual(d["persona"], {"nombre": "Ana", "nota": "Ana", "tono": "directo", "largo": "corto"})
        self.assertEqual(d["aspecto"], {"modo": "oscuro", "tamTel": 1.2, "mueve": False, "titulo": "Mi cabeza"})
        self.assertEqual((d["color"], d["orden"]), ("#7a1fa2", 0))
        c.gusto(["tono=", "mueve=si", "tam_tel=9"])
        self.assertEqual(c.ficha("nucleo")["persona"]["tono"], ""); self.assertIs(c.ficha("nucleo")["aspecto"]["mueve"], True); self.assertEqual(c.ficha("nucleo")["aspecto"]["tamTel"], 1.5)
        self.falla("puede ser: clara", c.gusto, ["letra=comic"]); self.falla("no se entiende", c.gusto, ["sabor=dulce"]); self.falla("no se entiende", c.gusto, ["tono"])
        self.falla("uno de estos", c.gusto, ["color=rosado"]); self.falla("un número", c.gusto, ["tam_pc=grande"]); self.falla("no puede quedar vacío", c.gusto, ["nombre= "])
        t = c.gusto([])
        self.assertIn("- modo = oscuro  (auto, claro, oscuro)", t); self.assertIn("- Siempre en español.", t); self.assertIn("- mueve = si", t)
        self.assertIn("- grande = cerebro  (red, cerebro, capas, cortes, malla, nube, neurona, arbol, circulo, arcos)", t); self.assertIn("- grande_lineas = curvas  (rectas, curvas, fibras, circuito, punteadas)", t)

    def test_el_modelo_que_basta(self):
        """Al abrir un cerebro se dice qué modelo va para cada peso, con lo que la persona eligió."""
        t = c.abrir("videos"); self.assertIn("# El modelo que basta", t); self.assertIn("- Liviano: Haiku, esfuerzo bajo.", t); self.assertIn("- Pesado: Opus, esfuerzo alto.", t); self.assertIn("pásala a un ayudante", t); self.assertLess(len(c.texto_modelos()), 3000)
        c.gusto(["modelo_pesado=Fable", "modelo=avisa"]); p = c.ficha("nucleo")["persona"]; self.assertEqual((p["modeloPesado"], p["modelo"]), ("fable", "avisa"))
        t = c.abrir("videos"); self.assertIn("- Pesado: Fable, esfuerzo alto.", t); self.assertIn("No lances ayudantes", t); self.assertNotIn("pásala a un ayudante", t)
        self.assertIn("Vale en todo el chat, no solo al empezar", t); self.assertIn("Al terminar una etapa", t); self.assertIn("liviano Haiku, medio Sonnet, pesado Fable", c.recordar_modelo())
        c.guardar_json("pendiente.json", {"pone": {}, "borra": []}); self.assertIn("qué modelo basta", c.llevado())        # se acuerda cada vez que guarda, no solo al abrir
        c.gusto(["modelo=no"]); self.assertNotIn("El modelo que basta", c.abrir("videos")); c.guardar_json("pendiente.json", {"pone": {}, "borra": []}); self.assertEqual(c.llevado(), "Listo: la copia y la app dicen lo mismo."); self.assertIn("- modelo = no", c.gusto([])); self.assertIn("- modelo_medio = sonnet", c.gusto([]))
        self.falla("puede ser: haiku", c.gusto, ["modelo_medio=gpt"]); self.falla("puede ser: auto", c.gusto, ["modelo=siempre"])
        self.persona(nombre="Ana", modeloMedio="inventado"); self.assertEqual(c.modelo_de("medio"), "sonnet")

    def test_gusto_cambia_la_forma_del_cerebro_grande(self):
        """La forma y las líneas del cerebro grande van con el aspecto: se cambian igual que en la app, y lo demás queda como estaba."""
        c.gusto(["modo=oscuro"]); r = c.gusto(["grande=Árbol"])
        self.assertIn("grande: arbol", r); a = c.ficha("nucleo")["aspecto"]
        self.assertEqual((a["grande"], a["grandeLineas"], a["modo"]), ("arbol", "curvas", "oscuro"))
        c.gusto(["grande_lineas=Circuito"]); a = c.ficha("nucleo")["aspecto"]; self.assertEqual((a["grande"], a["grandeLineas"]), ("arbol", "circuito"))
        c.gusto(["grande=círculo"]); a = c.ficha("nucleo")["aspecto"]; self.assertEqual((a["grande"], a["grandeLineas"]), ("circulo", "fibras"), "al cambiar de forma vuelven sus líneas de siempre")
        for pares in (["grande=malla", "grande_lineas=punteadas"], ["grande_lineas=punteadas", "grande=malla"]):
            c.gusto(["grande=cerebro"]); c.gusto(pares); a = c.ficha("nucleo")["aspecto"]; self.assertEqual((a["grande"], a["grandeLineas"]), ("malla", "punteadas"), "si se piden las dos cosas, valen las dos")
        t = c.gusto([]); self.assertIn("- grande = malla", t); self.assertIn("- grande_lineas = punteadas", t)
        self.falla("puede ser: red, cerebro", c.gusto, ["grande=estrella"]); self.falla("puede ser: rectas", c.gusto, ["grande_lineas=gruesas"])
        c.gusto(["grande="]); a = c.ficha("nucleo")["aspecto"]; self.assertEqual((a["grande"], a["grandeLineas"]), ("", "")); self.assertIn("- grande = cerebro", c.gusto([]))
        self.assertEqual(list(c.FORMAS), c.OPCIONES["grande"][1]); self.assertTrue(set(c.FORMAS.values()) <= set(c.LINEAS))

    def test_reglas(self):
        c.gusto([], regla="No usar emojis")
        self.assertIn("- Siempre en español.\n- No usar emojis", c.texto_cargar("videos"))
        self.falla("regla parecida", c.gusto, [], regla="no usar emojis nunca")
        c.gusto([], regla="Emojis solo en los videos.", cambia="emojis")
        self.assertIn("- Emojis solo en los videos.", c.texto_nucleo()); self.assertNotIn("No usar", c.texto_nucleo())
        c.gusto([], quita="solo en los videos")
        self.assertNotIn("mojis", c.texto_nucleo())
        self.falla("aparece en 0", c.gusto, [], quita="emojis"); self.falla("contraseña", c.gusto, [], regla="mi clave es abcd12345")
        antes = c.texto_nucleo(); self.falla("Junta o quita", c.gusto, [], regla="palabra " * 300); self.assertEqual(c.texto_nucleo(), antes)
        (c.RAIZ / "nucleo" / "Ana.md").unlink(); c.gusto([], regla="De a un paso"); self.assertIn("# Cómo trabajar con Ana\n\n- De a un paso", c.texto_nucleo())
        self.assertFalse(c.notas(c.NUCLEO))                                     # no crea otra nota con el mismo nombre

    def test_estilos_a_medida(self):
        c.gusto([], css=".cer{border-radius:0}"); self.assertEqual(c.ficha("nucleo")["aspecto"]["css"], ".cer{border-radius:0}")
        f = self.tmp / "x.css"; f.write_text("#lado{background:#000}\n", encoding="utf-8"); c.gusto([], css=str(f)); self.assertEqual(c.ficha("nucleo")["aspecto"]["css"], "#lado{background:#000}")
        for malo in ("@import 'x';", "a{background:url(https://x.cl/a.png)}", "a{color:red", "</style><b>"):
            self.falla("no sirven", c.gusto, [], css=malo)
        self.falla("el tope es", c.gusto, [], css="a{color:red}" * 900)
        c.gusto([], css=""); self.assertEqual(c.ficha("nucleo")["aspecto"]["css"], "")

    def test_zona_de_la_persona(self):
        viejo = os.environ.pop("CEREBRO_HOY")
        try:
            dias = set()
            for z in ("Pacific/Kiritimati", "Pacific/Pago_Pago"):         # 25 horas de diferencia: nunca es el mismo día
                self.persona(nombre="Ana", zona=z); dias.add(c.hoy())
            self.assertEqual(len(dias), 2)
            self.persona(nombre="Ana", zona="No/Existe"); self.assertRegex(c.hoy(), r"^\d{4}-\d\d-\d\d$")
        finally:
            os.environ["CEREBRO_HOY"] = viejo


class GustoEnLaApp(LaApp):
    """Lo que se elige en la app y lo que se cambia desde un chat no se pisan."""

    def test_cambian_las_dos_partes(self):
        n = "proyectos/nucleo"
        c.gusto(["tono=cercano"])
        v, d = self.app.docs[n]
        self.app.docs[n] = (v + 1, {**d, "color": "vino", "persona": {**d["persona"], "largo": "corto"}, "aspecto": {"letra": "libro"}})
        self.trae(); self.manda()
        d = self.app.docs[n][1]
        self.assertEqual(d["persona"], {"nombre": "Ana", "nota": "Ana", "largo": "corto", "tono": "cercano"}); self.assertEqual((d["color"], d["aspecto"]), ("vino", {"letra": "libro"}))
        self.assertIn("No hay nada", c.llevar())

    def test_lo_que_cambia_solo_la_app(self):
        n = "proyectos/canal-uno"; v, d = self.app.docs[n]
        self.app.docs[n] = (v + 1, {**d, "forma": "malla", "apodos": ["otro"]}); self.trae()
        self.assertEqual((c.ficha("canal-uno")["forma"], c.ficha("canal-uno")["apodos"]), ("malla", ["otro"])); self.assertIn("No hay nada", c.llevar())


class EnOtrosIdiomas(Base):
    """Lo que queda en las notas va en el idioma de la app, y se entiende aunque la nota esté escrita en otro."""

    def poner(self, lengua, **persona):
        c.poner_ficha("nucleo", {**c.ficha("nucleo"), "lengua": lengua, "persona": {"nombre": "Ann", **persona}})

    def test_ingles(self):
        self.poner("en")
        c.nuevo("Plant shop", "Selling house plants online")
        t = c.texto_cargar("plant shop")
        self.assertIn("Háblale en inglés.", t)
        for x in ("# How to work with Ann", "Selling house plants online.", "## Where it stands\n\n- Brain just created (2026-12-26).", "## Next\n\n- To be decided.", "- This brain is only about Plant shop.", "## Index"):
            self.assertIn(x, t)
        c.guardar("plant-shop", "Shipping", "Orders ship on Tuesdays.", fuente="Ann", indice="when orders go out")
        c.guardar("plant-shop", "Shipping", "Does the tall box fit ferns?", confirmar=True)
        c.guardar("plant-shop", "Shipping", "Orders ship on Tuesdays and Thursdays.", fuente="Ann", cambia="ship on Tuesdays")
        n = self.nota("plant-shop", "Shipping")
        self.assertIn("(Claude, 2026-12-26, to confirm)", n)
        self.assertIn("## Earlier\n\n- Until 2026-12-26: Orders ship on Tuesdays. (Ann, 2026-12-26)", n)
        t = c.texto_cargar("plant-shop")
        self.assertIn("## Falta que Ann responda", t); self.assertIn("tall box", t); self.assertIn("- [[Shipping]]: when orders go out", t)
        self.assertNotIn("Until", c.texto_buscar("plant-shop", "when do orders ship"))
        d = c.leer(c.RAIZ / "plant-shop" / "diario" / "2026-12-26.md")
        self.assertIn("**Shipping** (new): Orders ship on Tuesdays.", d); self.assertIn("(before: Orders ship on Tuesdays.)", d)

    def test_busca_en_ingles(self):
        self.poner("en")
        c.nuevo("Plant shop", "Plants")
        c.guardar("plant-shop", "Shipping", "The tall box protects ferns while shipping. Trial on Dec 14.")
        c.guardar("plant-shop", "Prices", "A small succulent is sold at 3,500.")
        for q in ("which boxes protect a fern?", "shipped ferns", "what happened on December 14th?", "12/14"):
            self.assertIn("tall box", c.texto_buscar("plant-shop", q), q)
        self.assertIn("3,500", c.texto_buscar("plant-shop", "price of succulents"))

    def test_portugues(self):
        self.poner("pt")
        c.nuevo("Loja de plantas", "Vender plantas pela internet")
        t = c.texto_cargar("loja")
        for x in ("Háblale en portugués.", "# Como trabalhar com Ann", "## Como está", "## Próximo\n\n- A definir.", "## Regras que sempre valem", "- Cérebro recém-criado (2026-12-26)."):
            self.assertIn(x, t)
        c.guardar("loja", "Envio", "Os pedidos saem às terças. Teste em 14 dez.", confirmar=True)
        self.assertIn("a confirmar)", self.nota("loja", "Envio"))
        c.guardar("loja", "Envio", "Os pedidos saem às terças e quintas.", cambia="saem às terças")
        self.assertIn("## Antes\n\n- Até 2026-12-26: Os pedidos saem", self.nota("loja", "Envio"))
        c.guardar("loja", "Publicações", "As publicações com vídeo vendem mais.")
        self.assertIn("vídeo vendem", c.texto_buscar("loja", "publicação com vídeos"))

    def test_una_nota_en_otro_idioma_sirve_igual(self):
        c.guardar("videos", "Voz", "Una voz sin eco.", fuente="Ana")
        c.guardar("videos", "Voz", "Dos voces sin eco.", fuente="Ana", cambia="Una voz")
        c.guardar("videos", "Voz", "¿Con música?", confirmar=True)
        self.poner("en")
        t = c.texto_cargar("videos")
        self.assertIn("¿Con música?", t); self.assertIn("Falta que Ann responda", t)
        c.guardar("videos", "Voz", "Three voices, no echo.", fuente="Ann", cambia="Dos voces")
        n = self.nota("videos", "Voz")
        self.assertEqual(n.count("## "), 1); self.assertIn("## Antes\n\n- Until 2026-12-26: Dos voces", n)
        self.assertNotIn("Una voz", c.texto_buscar("videos", "voz eco"))
        p = c.buscar_proyecto("videos")
        for como in ("Next", "Sigue", "próximo"):
            c.cambiar_resumen(p, como, f"- Paso {como}")
            self.assertIn(f"## Sigue\n\n- Paso {como}", c.leer(p.dir / "MEMORY.md"))
        c.cambiar_resumen(p, "where it stands", "- Going well"); self.assertIn("## En qué va\n\n- Going well", c.leer(p.dir / "MEMORY.md"))

    def test_unir_no_deja_nada_en_lo_viejo(self):
        base = "# Voz\n\n- Uno.\n\n## Earlier\n\n- Until 2026-12-01: Cero."
        t, n = c.unir(base, base.replace("- Uno.", "- Uno.\n- Dos."), base.replace("- Until", "- Until 2026-12-02: Medio.\n- Until"))
        self.assertEqual(n, 0); self.assertLess(t.index("- Dos."), t.index("## Earlier"))

    def test_las_palabras_estan_completas(self):
        for l in ("en", "pt"):
            self.assertEqual(set(c.PALABRAS["es"]), set(c.PALABRAS[l]))
            for k, v in c.PALABRAS["es"].items():
                self.assertEqual(sorted(c.re.findall(r"\{\d\}", v)), sorted(c.re.findall(r"\{\d\}", c.PALABRAS[l][k])), k)
            for k in c.TITULOS:
                self.poner(l); self.assertTrue(c.es_titulo(c.palabra(k), k), (l, k))


class VersionesNuevas(Base):
    """Actualizar cambia los archivos de la app y nada más."""

    def setUp(self):
        super().setUp()
        os.environ.pop("CEREBRO_SIN_RED")
        self.origen, c.ORIGEN = c.ORIGEN, str(self.tmp / "github")
        self.publicar("1.1.0", {"index.html": "<title>Cloudflow</title>", "app.js": "let a = 2;", "idiomas/en.js": "// en"})
        c.poner_ficha("nucleo", {**c.ficha("nucleo"), "app": {"version": "1.0.0"}})

    def tearDown(self):
        os.environ["CEREBRO_SIN_RED"] = "1"
        c.ORIGEN = self.origen
        super().tearDown()

    def publicar(self, version, archivos, **mas):
        m = {"version": version, "formato": 1, "motor": c.VERSION, "archivos": {a: c.hashlib.sha256(x.encode()).hexdigest() for a, x in archivos.items()}, "permisos": {"db": {}}, "permisos_desde": "1.0.0",
             "historial": [{"version": version, "es": ["Más temas."], "en": ["More themes."]}, {"version": "1.0.0", "es": ["Primera versión."]}], **mas}
        for rama in ("main", "v" + version):
            for a, x in {**archivos, "version.json": json.dumps(m)}.items():
                f = self.tmp / "github" / rama / "app" / a
                f.parent.mkdir(parents=True, exist_ok=True); f.write_text(x, encoding="utf-8")

    def copia(self):
        return {f.relative_to(c.RAIZ).as_posix(): f.read_text(encoding="utf-8") for f in c.RAIZ.rglob("*.md")}

    def test_avisa_una_vez_y_lo_deja_en_la_app(self):
        t = c.abrir("videos")
        self.assertIn("HAY UNA VERSIÓN NUEVA DE LA APP: la 1.1.0. Ana tiene la 1.0.0", t)
        self.assertEqual(c.ficha("nucleo")["novedad"]["version"], "1.1.0")
        c.poner_ficha("nucleo", {**c.ficha("nucleo"), "app": {"version": "1.1.0"}}); self.assertNotIn("VERSIÓN NUEVA", c.abrir("videos"))
        c.gusto(["avisos=no"]); c.poner_ficha("nucleo", {**c.ficha("nucleo"), "app": {"version": "1.0.0"}}); self.assertNotIn("VERSIÓN NUEVA", c.abrir("videos"))

    def test_app_de_antes_sin_numero(self):
        d = c.ficha("nucleo"); d.pop("app"); c.poner_ficha("nucleo", d)
        self.assertIn("tiene una anterior a la 1.0.0", c.actualizar()); self.assertIn("tiene una anterior", c.abrir("videos"))

    def test_sin_internet_no_molesta(self):
        c.ORIGEN = str(self.tmp / "nada")
        self.assertNotIn("VERSIÓN", c.abrir("videos"))
        self.falla("No cambió nada", c.actualizar); self.falla("Traer una copia", c.actualizar)

    def test_actualizar(self):
        antes = self.copia()
        t = c.actualizar()
        self.assertIn("La última versión es la 1.1.0 y tiene la 1.0.0. Trae:\n- Más temas.\n\n", t); self.assertNotIn("Primera versión", t); self.assertNotIn("publish_files", t)
        t = c.actualizar(si=True)
        files = json.loads(t.split("files:\n")[1].split("\n")[0])
        self.assertEqual([x["as"] for x in files], ["index.html", "app.js", "idiomas/en.js", "version.json"])
        for x in files:
            self.assertTrue(Path(x["path"]).is_file(), x)
        self.assertEqual(Path(files[1]["path"]).read_text(), "let a = 2;")
        self.assertIn("No uses db_write", t); self.assertNotIn("declare_capabilities", t); self.assertNotIn("remove", t)
        self.assertEqual(antes, self.copia())

    def test_en_su_idioma_y_con_permisos_nuevos(self):
        self.publicar("1.2.0", {"app.js": "let a = 3;"}, permisos_desde="1.2.0", quitar=["viejo.js"])
        c.poner_ficha("nucleo", {**c.ficha("nucleo"), "lengua": "en"})
        self.assertIn("- More themes.", c.actualizar())
        t = c.actualizar(si=True)
        self.assertLess(t.index("declare_capabilities"), t.index("publish_files")); self.assertIn('remove: ["viejo.js"]', t)

    def test_no_pisa_en_silencio_los_cambios_propios(self):
        c.poner_ficha("nucleo", {**c.ficha("nucleo"), "app": {"version": "1.0.0", "cambiados": ["app.css"]}})
        for si in (False, True):
            self.assertIn("OJO: esta app tiene cambios propios en app.css", c.actualizar(si))

    def test_archivos_que_no_calzan(self):
        (self.tmp / "github" / "v1.1.0" / "app" / "app.js").write_text("otra cosa")
        self.falla("app.js no es el que dice version.json", c.actualizar, True)
        self.publicar("1.3.0", {"../../fuera.txt": "x"}); self.falla("nombre raro", c.actualizar, True)

    def test_lo_que_sigue_llegando_a_main_no_estorba(self):
        g = self.tmp / "github"
        m = json.loads((g / "main" / "app" / "version.json").read_text()); m["archivos"]["app.js"] = "0" * 64
        (g / "main" / "app" / "version.json").write_text(json.dumps(m)); (g / "main" / "app" / "app.js").write_text("let a = 'a medias';")
        self.assertIn("Lista la versión 1.1.0", c.actualizar(si=True))

    def test_version_que_aun_no_tiene_etiqueta(self):
        shutil.rmtree(self.tmp / "github" / "v1.1.0")
        self.assertEqual(c.aviso_version(), ""); self.falla("No cambió nada", c.actualizar)

    def test_un_archivo_demasiado_grande_no_se_baja(self):
        (self.tmp / "github" / "v1.1.0" / "app" / "app.js").write_bytes(b"x" * (c.TOPE_BAJADA + 1))
        self.falla("pesa más de lo que puede pesar", c.actualizar, True)

    def test_ya_esta_al_dia(self):
        c.poner_ficha("nucleo", {**c.ficha("nucleo"), "app": {"version": "1.10.0"}})
        self.assertEqual(c.actualizar(), "Ya tiene la última versión de la app, la 1.10.0.")

    def test_un_programa_viejo_no_escribe_datos_nuevos(self):
        c.poner_ficha("nucleo", {**c.ficha("nucleo"), "formato": c.FORMATO + 1})
        self.falla("versión más nueva de la app", c.llevar)


class CerebroGrande(Base):
    """El macro cerebro: cerebros dentro de cerebros, el índice general y la búsqueda en todos."""
    N = LaApp.N

    def setUp(self):
        super().setUp()
        self.app = AppFalsa(self.tmp)
        c.guardar("videos", "Cuenta", "La cuenta es @vieja.")
        self.manda()

    manda, trae, otra_copia = LaApp.manda, LaApp.trae, LaApp.otra_copia

    def indice(self):
        return c.traer(["@indice=" + self.app.volcar("indice")])

    def test_indice_de_conceptos(self):
        c.guardar("videos", "Portadas", "Las portadas llevan el título grande y amarillo.", indice="cómo se hacen las miniaturas")
        c.guardar("videos", "Portadas", "Las portadas se exportan en WebP para que pesen poco.")
        f = c.ubicar_nota(c.buscar_proyecto("videos"), "Portadas")
        c.escribir(f, c.con_propiedad(c.leer(f), "aliases", "miniaturas, carátulas") + "\n## Medidas\n\n- Las portadas miden 1280 por 720.\n\n## Antes\n\n- Las portadas eran verdes y fosforescentes.\n")
        d = c.conceptos("canal-uno")
        self.assertEqual(d["v"], c.V_INDICE)
        lista = {x[0]: x for x in json.loads(d["conceptos"])}
        self.assertEqual(d["n"], len(lista)); self.assertEqual(set(lista), {"notas/Cuenta", "notas/Portadas"})      # ni el resumen ni el diario
        ruta, apodos, para, secciones, claves, datos = lista["notas/Portadas"]
        self.assertEqual((apodos, para, secciones, datos), ("miniaturas, carátulas", "cómo se hacen las miniaturas", ["Medidas"], 3))
        self.assertIn("amarill", claves); self.assertIn("webp", claves)
        self.assertNotIn("portad", claves)                              # lo que ya dice el título no se repite
        self.assertFalse({"verd", "verde", "fosforescent"} & set(claves))       # lo de «Antes» ya no vale
        self.assertIsNone(c.conceptos("no-existe"))
        self.assertTrue(c.mismo_indice(d, {"v": 1, "n": 2, "conceptos": json.dumps(json.loads(d["conceptos"]), indent=1)}))     # se compara lo que dice, no cómo está escrito
        self.assertFalse(c.mismo_indice(d, {"v": 1, "n": 2, "conceptos": "[]"})); self.assertFalse(c.mismo_indice(d, None))
        self.assertFalse(c.mismo_indice(d, d | {"n": 3})); self.assertFalse(c.mismo_indice(d, d | {"v": 2}))

    def test_un_cerebro_enorme_pasa_los_que_mas_dicen(self):
        carpeta = c.RAIZ / "canal-uno" / "notas"
        for i in range(c.MAX_CONCEPTOS + 20):
            c.escribir(carpeta / f"N{i:03d}.md", f"# N{i}\n\n" + "".join(f"- Dato {k} del faro {i}.\n" for k in range(1 + i % 4)))
        m = c.RAIZ / "canal-uno" / "MEMORY.md"
        c.escribir(m, c.leer(m) + "\n- [[N000]]: la primera de todas\n")          # tiene un solo dato, pero el resumen la explica: pasa igual
        d = c.conceptos("canal-uno"); lista = json.loads(d["conceptos"])
        self.assertEqual(d["n"], c.MAX_CONCEPTOS + 21); self.assertEqual(len(lista), c.MAX_CONCEPTOS)        # dice cuántos son, aunque no pasen todos
        self.assertEqual([x[0] for x in lista], sorted(x[0] for x in lista)); self.assertIn("notas/N000", [x[0] for x in lista])
        self.assertGreaterEqual(min(x[5] for x in lista if x[0] != "notas/N000"), 1); self.assertEqual(sum(1 for x in lista if x[5] == 4), sum(1 for i in range(c.MAX_CONCEPTOS + 20) if i % 4 == 3))

    def test_un_cerebro_dentro_de_otro(self):
        self.assertIn("Va dentro de Juego Dos", c.nuevo("Juego Tres", "Otro juego.", "tres", dentro_de="roblox"))
        tres, dos = c.buscar_proyecto("tres"), c.buscar_proyecto("roblox")
        self.assertEqual([x.carpeta for x in c.padres(tres)], ["juego-dos"]); self.assertEqual([x.carpeta for x in c.hijos(dos)], ["juego-tres"])
        self.assertEqual(c.linaje(tres), "Juego Dos › Juego Tres")
        self.falla("no pueden quedar uno dentro del otro", c.poner_dentro, "roblox", "tres")
        self.falla("no pueden quedar uno dentro del otro", c.poner_dentro, "tres", "tres")
        self.falla("Nada va dentro del Núcleo", c.poner_dentro, "tres", "nucleo"); self.falla("no va dentro de otro", c.poner_dentro, "nucleo", "tres")
        self.falla("Nada va dentro del Núcleo", c.nuevo, "Juego Cuatro", "x", "", "", False, "nucleo")
        self.manda()
        self.assertEqual(self.app.docs["proyectos/juego-tres"][1]["dentro"], "juego-dos")
        self.assertIn("quedó suelto", c.poner_dentro("tres", None)); self.assertEqual(c.padres(tres), []); self.assertIn("ya está suelto", c.poner_dentro("tres", ""))
        self.manda()
        self.assertNotIn("dentro", self.app.docs["proyectos/juego-tres"][1])
        c.poner_dentro("videos", "roblox"); c.poner_dentro("tres", "videos")
        self.assertEqual(c.linaje(tres), "Juego Dos › Canal Uno › Juego Tres")
        c.poner_ficha("juego-dos", c.ficha("juego-dos") | {"dentro": "juego-tres"})          # un círculo que quedó mal guardado no cuelga nada
        self.assertEqual(len(c.padres(tres)), 2); self.assertIn("Juego Tres", c.texto_macro()); self.assertIn("Juego Tres", c.texto_cargar(None))
        c.poner_ficha("juego-tres", c.ficha("juego-tres") | {"dentro": "ya-no-existe"})
        self.assertEqual(c.padres(tres), [])

    def test_lo_de_arriba_baja(self):
        c.cambiar_resumen(c.buscar_proyecto("roblox"), "Reglas", "- Todo juego se prueba con tres amigos antes de publicarlo.", agrega=True)
        c.guardar("roblox", "Pases", "Los pases de juego cuestan 99 Robux.")
        c.nuevo("Juego Tres", "Otro juego.", "tres", dentro_de="roblox")
        c.guardar("tres", "Mapa", "El mapa es una isla con tres pases de montaña.")
        t = c.abrir("tres")
        self.assertIn("## Va dentro de Juego Dos", t); self.assertIn("tres amigos antes de publicarlo", t); self.assertIn("Tiene: Pases", t)
        self.assertNotIn("solo de Juego Dos", t.split("## Va dentro de")[1])        # esa regla es del de arriba: en el de adentro confundiría
        r = c.texto_buscar_arriba("juego-tres", "cuánto cuestan los pases")
        self.assertIn("isla", r); self.assertIn("## De Juego Dos, que va arriba de Juego Tres", r); self.assertIn("99 Robux", r)
        self.assertNotIn("99 Robux", c.texto_buscar("juego-tres", "cuánto cuestan los pases"))         # sin «arriba», cada uno lo suyo
        self.assertEqual(c.del_activo("roblox").carpeta, "juego-dos")       # lo de toda la familia se puede guardar arriba
        self.falla("No se mezclan", c.del_activo, "videos")                 # pero no en un cerebro que no es de la familia
        self.assertIn("## Adentro van", c.abrir("roblox")); self.assertIn("**Juego Tres** (juego-tres)", c.abrir("roblox"))
        self.falla("No se mezclan", c.del_activo, "tres")                   # desde arriba no se escribe en los de adentro
        self.assertLess(len(c.texto_cargar("tres")), c.TOPE_ARRANQUE)       # lo que baja no cuenta contra el tope del resumen
        (c.RAIZ / "juego-dos" / "MEMORY.md").unlink()                       # sin las notas del de arriba, lo dice y cómo pedirlas
        t = c.abrir("tres")
        self.assertIn("pide proyectos/juego-dos/notas", t); self.assertIn("faltan sus notas", c.texto_buscar_arriba("juego-tres", "pases"))
        self.falla("Falta traer las notas de Juego Dos", c.del_activo, "roblox")          # y no deja escribir arriba a ciegas: se pisaría lo que ya tiene

    def test_llevar_manda_el_indice(self):
        c.guardar("videos", "Voz", "Una voz por personaje.")
        self.assertIn("pide la colección «indice»", c.abrir("videos"))
        self.manda()
        self.assertFalse([r for r in self.app.docs if r.startswith("indice/")])        # sin haberla pedido no se sabe su versión: no se escribe
        self.assertIn("el índice de 0 cerebros", c.traer(["@indice=-"]))
        self.assertNotIn("pide la colección «indice»", c.abrir("videos"))
        self.assertGreaterEqual(self.manda(), 3)                                         # canal-uno, juego-dos y nucleo
        self.assertEqual(json.loads(self.app.docs["indice/canal-uno"][1]["conceptos"])[0][0], "notas/Cuenta")
        self.assertIn("No hay nada", c.llevar())
        c.guardar("videos", "Voz", "La voz del narrador es grave.")
        self.assertEqual(self.manda(), 3)                                                # la nota, el diario y el índice, que ahora dice «narrador»
        self.assertEqual(self.app.docs["indice/canal-uno"][0], 2)
        c.anotar(c.buscar_proyecto("videos"), "Se probó el micrófono.")
        self.assertEqual(self.manda(), 1)                                                # el diario no es un concepto: el índice no cambia
        self.app.docs["indice/canal-uno"] = (9, self.app.docs["indice/canal-uno"][1])    # la app lo rehízo mientras tanto
        c.guardar("videos", "Luz", "La luz viene de la izquierda.")
        with self.assertRaises(ValueError):
            self.app.escribir(c.llevar())
        self.assertIn("llevar --sin-indice", c.llevar())
        self.assertEqual(self.app.escribir(c.llevar(sin_indice=True)), 2); c.llevado()
        c.guardar("videos", "Luz", "La luz de relleno viene de la derecha.")                # desde ahí este chat no manda más ese índice: no vuelve a chocar
        self.assertNotIn("indice/", c.llevar()); self.manda(); self.assertEqual(self.app.docs["indice/canal-uno"][0], 9)
        c.guardar("roblox", "Mapa", "El mapa tiene tres islas."); self.assertIn("indice/juego-dos", c.llevar()); self.manda()      # los otros cerebros siguen mandando el suyo
        self.assertIn("el índice de 3 cerebros", self.indice())
        self.assertEqual(self.manda(), 1); self.assertEqual(self.app.docs["indice/canal-uno"][0], 10)      # y cuando lo pide de nuevo, queda al día
        self.otra_copia(); self.indice()
        self.assertIn("No hay nada", c.llevar())
        v, d = self.app.docs["indice/canal-uno"]                                         # el de una app más nueva no se pisa
        self.app.docs["indice/canal-uno"] = (v + 1, d | {"v": c.V_INDICE + 1, "conceptos": "[]"}); self.indice()
        c.guardar("videos", "Ritmo", "Un corte cada dos segundos.")
        self.manda(); self.assertEqual(self.app.docs["indice/canal-uno"][1]["v"], c.V_INDICE + 1)
        self.assertEqual(c.indice_de("juego-dos"), json.loads(self.app.docs["indice/juego-dos"][1]["conceptos"]))

    def test_donde_y_macro(self):
        c.guardar("videos", "Portadas", "Las portadas llevan el título grande y amarillo.", indice="cómo se hacen las miniaturas")
        c.nuevo("Tienda Tres", "Tienda de plantas.", "tienda")
        c.guardar("tienda", "Despacho", "Los helechos se despachan martes y jueves en caja alta.")
        c.nuevo("Vivero", "Donde crecen las plantas.", "", dentro_de="tienda")
        c.guardar("vivero", "Riego", "Los helechos se riegan cada tres días.")
        c.traer(["@indice=-"]); self.manda()
        c.RAIZ = self.tmp / "otro-chat"
        c.traer(["proyectos=" + self.app.volcar("proyectos"), "@indice=" + self.app.volcar("indice")])        # solo la lista y el índice: ninguna nota
        m = c.texto_macro()
        self.assertIn("# Cerebro grande: 4 cerebros y el Núcleo", m); self.assertIn("  - **Vivero** (vivero)", m); self.assertIn("Conceptos: Despacho", m)
        self.assertLess(m.index("**Tienda Tres**"), m.index("**Vivero**"))
        r = c.texto_donde("¿cada cuánto se riegan los helechos?")
        self.assertIn("## Tienda Tres › Vivero (vivero)", r); self.assertIn("- notas/Riego", r); self.assertIn("pide proyectos/vivero/notas", r)
        self.assertLess(r.index("(vivero)"), r.index("(tienda-tres)") if "(tienda-tres)" in r else len(r))      # «riegan» solo está en Vivero
        self.assertIn("- notas/Portadas: cómo se hacen las miniaturas", c.texto_donde("miniaturas"))             # también por para qué sirve
        self.assertIn("(tienda-tres)", c.texto_donde("plantas"))                                                 # y por lo que es el cerebro
        self.assertIn("Nada sobre eso en el índice", c.texto_donde("submarinos nucleares"))
        c.traer(["juego-dos=" + self.app.volcar("proyectos/juego-dos/notas")]); c.abrir("roblox")
        r = c.texto_ideas("helechos")
        self.assertIn("hay algo, según el índice", r); self.assertIn("pide proyectos/tienda-tres/notas", r); self.assertNotIn("Sin sus notas aquí", r)
        c.traer(["vivero=" + self.app.volcar("proyectos/vivero/notas")])
        self.assertIn("cada tres días", c.texto_donde("riego de helechos"))                                      # con las notas aquí, salen los datos
        self.assertIn("cada tres días", c.texto_ideas("riego de helechos"))


class ConsolaGrande(Base):
    correr, bien, mal = Consola.correr, Consola.bien, Consola.mal

    def test_ordenes_del_cerebro_grande(self):
        self.bien("nuevo", "Juego Tres", "--que-es", "Otro juego.", "--dentro", "roblox")
        self.assertIn("  - **Juego Tres** (juego-tres)", self.bien("macro")); self.assertIn("  - **Juego Tres**", self.bien("cargar"))
        c.guardar("roblox", "Pases", "Los pases de juego cuestan 99 Robux.")
        self.assertIn("99 Robux", self.bien("buscar", "juego-tres", "pases")); self.assertIn("- notas/Pases", self.bien("donde", "pases"))
        self.assertIn("99 Robux", self.bien("guardar", "roblox", "Pases", "--texto", "Los pases de juego cuestan 99 Robux.", "--igual") + self.bien("buscar", "roblox", "pases"))
        self.assertIn("quedó suelto", self.bien("mover", "juego-tres")); self.assertIn("ahora va dentro de Canal Uno", self.bien("mover", "juego-tres", "--dentro", "videos"))
        self.mal("no pueden quedar uno dentro del otro", "mover", "videos", "--dentro", "juego-tres")
        os.environ["CEREBRO_RESULTADOS"] = str(self.tmp / "res"); (self.tmp / "res").mkdir()
        try:
            (self.tmp / "res" / "i.txt").write_text(json.dumps({"id": "canal-uno", "version": 4, "data": c.conceptos("canal-uno")}), encoding="utf-8")
            self.assertEqual(c.recientes(), ["@indice=" + str(self.tmp / "res" / "i.txt")])
            self.assertIn("el índice de 1 cerebros", self.bien("traer", CEREBRO_RESULTADOS=str(self.tmp / "res")))
        finally:
            del os.environ["CEREBRO_RESULTADOS"]
        self.assertEqual(c.leer_base()["indice/canal-uno"]["v"], 4)


if __name__ == "__main__":
    unittest.main(verbosity=1)
