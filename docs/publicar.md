# Cómo sale una versión

Los cambios que se aceptan se van juntando en `main`. Nadie los recibe hasta que sale una versión.

## Antes de aceptar un cambio

Lo que entra a `main` llega a la app de todos en la próxima versión, y esa app tiene sus notas. Por eso:

- No aceptes un cambio con las pruebas en rojo.
- Léelo completo, o pídele a Claude que lo lea y te cuente qué hace cada parte. Que se fije en lo que toca `copias.js`, `motor/`, `.github/` y `pruebas/segura.js`.
- Desconfía de un cambio que hace más de lo que dice, o que trae código que no se puede leer.
- Si tienes una duda, pregunta ahí mismo. No hay apuro.

## Sacar una versión

1. **Escribe qué trae**, arriba de todo en `novedades.json`, en los tres idiomas. Lo lee la gente: di qué puede hacer ahora, no qué archivo cambió.
2. **Ponle número:** `python3 herramientas/armar.py --version 1.1.0`. Si cambió el motor, sube antes `VERSION` en `motor/cerebro.py` y `MOTOR` en `app/app.js`. Si la app necesita un permiso nuevo, va en `permisos.json`, con la versión desde la que hace falta.
3. **Corre las pruebas** y sube el cambio a `main`.
4. GitHub las corre de nuevo, crea la etiqueta `v1.1.0` y la deja en *Releases*. Desde ese momento, a cada persona su Claude le avisa.
5. **Actualiza los dos originales.** Tu app: pídele a Claude «actualiza mi app Cloudflow». La versión vacía para compartir: pídele que ponga ahí los archivos de `app/` de esa etiqueta, tal cual. No tiene datos que cuidar.
6. En la versión para compartir, abre el menú de compartir y elige que se vea la última. Quien la duplica recibe la que se está mostrando.

| Número | Cuándo |
| --- | --- |
| 1.0.**1** | Arreglos |
| 1.**1**.0 | Algo nuevo |
| **2**.0.0 | Cambia algo que la gente ya usaba, o cómo se guardan los datos |

Una etiqueta no se mueve ni se borra: hay copias que la usan. Si una versión salió mal, saca otra.
