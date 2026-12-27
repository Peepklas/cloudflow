# Cómo traducirla

## Corregir una frase

Las traducciones están en `app/idiomas/en.js` y `app/idiomas/pt.js`. Arriba va el texto en español y abajo su traducción:

```js
"Trabajar con Claude":
  "Work with Claude",
```

Cambia solo la de abajo. `{0}` y `{1}` se reemplazan por un nombre o un número, y tienen que quedar.

## Sumar un idioma

Con el francés de ejemplo (`fr`):

1. `npm install` y `node herramientas/textos.js --nuevo fr` crean `app/idiomas/fr.js` con todos los textos, listos para traducir.
2. En `app/idioma.js`, agrega `fr` a `NOMBRES` y a `REGION`.
3. En `app/texto.js` y en `motor/cerebro.py`, agrega `fr` a `PALABRAS`, a los meses y a las palabras que el buscador se salta. Las dos tablas dicen lo mismo: `node pruebas/iguales.js` lo comprueba.
4. En `app/gusto.js`, agrega cómo se le pide a Claude que hable francés, y los ejemplos.
5. Copia `app/muestras/en.js` a `fr.js` y tradúcelo. Las rutas `diario/` se quedan como están.
6. Copia `app/motor/skill.en.txt` a `skill.fr.txt` y tradúcelo. Los comandos se quedan en español.
7. Agrega el idioma a `novedades.json`, a `IDIOMAS` y a `INSIGNIAS` en `herramientas/armar.py` y a las listas de `pruebas/`.
8. Copia los formularios `idea` y `error` de `.github/ISSUE_TEMPLATE/`.
9. Copia `README.md` a `README.fr.md`, tradúcelo y agrega el enlace en la línea de idiomas de todos. Las fotos de `docs/imagenes/` pueden ser las del inglés mientras no haya propias. El video se sube arrastrándolo al editor de GitHub, que entrega su dirección. Las insignias del principio las dibuja `python3 herramientas/armar.py` en `docs/imagenes/insignias/`: en el README nuevo, cambia `en-` por `fr-` en sus tres direcciones.

Con esto se ve si falta algo:

```
node herramientas/textos.js
node pruebas/iguales.js
python3 pruebas/probar_app.py idiomas nueva medidas --fotos
```

## Cómo escribir

- Frases cortas y palabras de todos los días. La app le habla a alguien que no programa.
- Di qué pasó y qué se puede hacer. Sin signos de exclamación.
- «Cloudflow» es el nombre de la app y no se traduce. *Un cerebro* sí: *a brain*, *um cérebro*.
- Usa las comillas del idioma: «es», “en”, “pt”.
- Mira las fotos de `medidas`: el texto tiene que caber en un teléfono con letra grande.
