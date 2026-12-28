# Cómo está hecha

Cloudflow es un *artifact* de Claude: una página con archivos propios y una base de datos privada. Cada persona tiene su copia, con su base. No hay servidor, ni cuentas, ni datos de uso.

Son dos partes que leen y escriben las mismas notas:

- **La app** (`app/`), que ve la persona.
- **El motor** (`motor/cerebro.py`), que corre Claude en su propio espacio cuando trabaja en un chat. La app lo guarda en la base, y Claude lo saca de ahí.

## Los archivos de la app

| Archivo | Para qué |
| --- | --- |
| `index.html`, `app.css` | La página y su estilo. `--p` y `--a` son el color y el acento del cerebro abierto |
| `idioma.js`, `idiomas/` | Los tres idiomas. El texto de origen es el español, dentro de `T('…')` |
| `gusto.js` | Colores, temas, letras y cómo quiere cada persona que le hablen |
| `texto.js` | Todo lo que se hace con texto: buscar, comparar versiones, unir cambios, partir notas |
| `md.js` | Pinta Markdown, sin dejar pasar HTML |
| `mapa.js`, `formas.js`, `cerebros.js` | El mapa: el dibujo, las diez formas y las figuras en 3D |
| `copias.js` | Versiones, actualizaciones y copias .zip |
| `modelo.js` | El modelo que basta: pesa un trabajo y dice qué modelo conviene |
| `personal.js` | «Personalizar», la bienvenida y la versión para compartir |
| `app.js` | Lo demás: las pantallas, las notas, preguntar y guardar |
| `icono.js` | El ícono de la app instalada, dibujado por `herramientas/cromo.py` |
| `muestra.js`, `muestras/` | Los cerebros inventados que ve quien mira la app de otro |
| `motor/` | Copia del motor y las instrucciones para Claude, en cada idioma. `cerebro.txt` se arma solo |
| `licencia.txt`, `licencia-freesurfer.txt` | Las licencias. Viajan con cada copia y se ven al final de «Personalizar» |
| `version.json` | La versión, la huella de cada archivo y las novedades. Se arma solo |

No hay pasos de compilación ni bibliotecas. Los archivos que se arman salen de `python3 herramientas/armar.py`, que también dibuja las insignias de la página de GitHub (`docs/imagenes/insignias/`).

## Los datos

| Documento | Qué guarda |
| --- | --- |
| `proyectos/<p>` | Un cerebro: nombre, de qué se trata, color, forma, orden y, si va dentro de otro, cuál (`dentro`) |
| `proyectos/nucleo` | Además, lo de la persona: nombre, idioma, reglas, cómo se ve la app, su versión y el formato de los datos |
| `proyectos/<p>/notas/<n>` | Una nota: `ruta`, `texto` en Markdown, `act` (cuándo) y `por` (quién) |
| `proyectos/<p>/versiones/<v>` | Lo que decía una nota antes de cambiar |
| `proyectos/<p>/papelera/<n>` | Notas borradas |
| `proyectos/<p>/adjuntos/<a>` | Imágenes |
| `motor/cerebro`, `motor/skill` | El motor y las instrucciones para Claude. La app los renueva sola |
| `vistas/<p>` | Lo que muestra la galería sin abrir el cerebro. Se rehace solo |
| `indice/<p>` | Lo que el cerebro grande sabe de cada cerebro: sus conceptos, sin los datos. Se rehace solo |

`MEMORY` es la nota que Claude lee al partir: en qué va, qué sigue, las reglas y el índice. Lo demás lo busca. Las carpetas `notas`, `diario` y `archivo` se llaman igual por dentro en todos los idiomas, y la app las muestra traducidas.

Las reglas de la base dejan leer y escribir solo a quien administra la copia. Si alguien más abre la página, la app muestra los cerebros inventados.

## El cerebro grande

Todos los cerebros juntos forman uno grande. Tiene tres piezas:

- **Un cerebro dentro de otro.** `dentro` dice cuál lo contiene. Las notas no se mueven ni se mezclan: el de adentro hereda lo que dice el de arriba, y lo que vale para toda la familia se guarda arriba.
- **El índice general.** Cada cerebro le pasa al grande la lista de sus conceptos, uno por nota: su ruta, sus otros nombres, para qué sirve, sus secciones, sus palabras más repetidas y cuántos datos tiene. No lleva los datos. Con eso se sabe en qué cerebro y en qué nota está cada cosa leyendo un solo documento por cerebro.
- **La búsqueda en todos.** En la app es el buscador de la portada. En el motor son `donde` y `macro`.

El índice lo escriben los dos: la app cuando cambia una nota o cuando ve que a un cerebro le falta, y el motor cuando Claude guarda. Por eso `conceptos` y `donde` están escritos dos veces, en `texto.js` y en `cerebro.py`, y `pruebas/iguales.js` comprueba que den lo mismo. Si no dieran lo mismo, cada uno pisaría el índice del otro.

El índice pasa hasta 300 conceptos por cerebro: los que el resumen explica y los que tienen más datos. Si una versión futura cambia su forma, sube `V_INDICE` en los dos archivos: nadie pisa un índice de versión más nueva que la suya.

Al cerebro grande se le cambia la forma igual que al mapa de un cerebro: las mismas diez formas y cinco tipos de línea. Lo elegido se guarda en `aspecto.grande` y `aspecto.grandeLineas` del núcleo, así que vale en todos los aparatos de la persona, y también se cambia desde un chat con `gusto grande=arbol`. Por eso el motor lleva la misma lista de formas que `formas.js`. En la portada no se puede acercar el dibujo, así que el árbol reparte las notas en varias columnas cuando no caben en una.

## La forma «Red»

En la forma «Red» cada carpeta es una isla con su zona de color y su título. `formas.js` la arma en tres pasos:

1. Cada isla se acomoda sola: sus notas se repelen, sus enlaces las juntan y todas vuelven hacia el centro, hasta que la isla se queda quieta.
2. Las islas se reparten sin pisarse, como monedas sobre una mesa. A cada una se le guarda el sitio que ocupa su título en pantalla, y se prueba un reparto más ancho y otro más alto para quedarse con el que se ve más grande en ese lienzo.
3. Cada isla gira entera hacia las islas con las que tiene enlaces.

Con las mismas notas el dibujo sale siempre igual. Al arrastrar una nota se mueve solo su isla. Si el lienzo cambia mucho de proporción, las islas se reparten de nuevo. En el cerebro grande las islas son los cerebros.

## El zoom

Hay dos, y no se mezclan:

- **Del mapa.** `Mapa` cuenta desde el dibujo entero (`s` es 1). Se acerca con la rueda, con dos dedos, con los botones o con `+`, `−` y `0`. En la portada (`junto`) no se aleja más que eso ni se puede sacar del lienzo (`sujetar`), y la rueda le devuelve la página a quien ya ve todo (`rueda`). De cerca aparecen los nombres de las notas y el cerebro deja de girar solo.
- **De la app entera.** `Gusto.zoom` pone `--zoom`, y `app.css` lo aplica con `zoom` en `body`. Va con Ctrl y `+`, `−` o `0`, con Ctrl y la rueda, o en «Personalizar». Se guarda en cada aparato, no con las notas. Lo que se mide en la pantalla hay que dividirlo por `Gusto.escala()`: así lo hacen `sitio` y `Mapa.donde`. Los topes en `vh` se dividen por `--zoom`.

## El modelo que basta

Hay tres pesos (liviano, medio y pesado) y cada uno tiene su modelo. Se usan en tres lugares:

- En los chats: al abrir un cerebro, el motor muestra cómo pesar un trabajo y cuándo pasarle una parte a un modelo más liviano (`texto_modelos`). Va en el motor y no en la skill, así vale para quien guardó una skill anterior. Vale durante todo el proyecto: como en un chat largo lo leído al abrir queda lejos, `llevado` lo recuerda en una línea cada vez que se guarda (`recordar_modelo`).
- En el inicio de un cerebro: la persona escribe qué quiere hacer y lo clasifica el modelo más chico. Si Claude no está, se pesa por las palabras (`porPalabras`).
- En «Preguntar»: `honda` decide si la pregunta va al modelo más capaz.

La app no puede cambiar el modelo de un chat: solo lo dice, y la persona lo elige en el selector. Lo elegido se guarda en `persona.modelo` y en `persona.modeloLiviano`, `modeloMedio` y `modeloPesado`. Los modelos van por su nombre, sin número de versión.

## Cómo se actualiza una copia

Una copia es independiente de la original y no recibe cambios sola. Eso protege las notas, y también obliga a que cada persona decida.

1. Al abrir un cerebro, el motor lee `app/version.json` de `main` en GitHub. Si hay una versión más nueva y ya tiene su etiqueta, Claude lo dice en una línea y lo anota en `proyectos/nucleo.novedad`, para que la app también lo muestre.
2. Si la persona la quiere, Claude corre `actualizar`: baja los archivos de la etiqueta `v<versión>`, comprueba la huella de cada uno y los pone en el *artifact* de esa persona.
3. Al abrir la app, ella renueva el motor y anota la versión nueva.

Los archivos y la base son cosas aparte. `actualizar` no usa ninguna orden que escriba en la base, y las pruebas lo comprueban. Si la persona cambió archivos de su app por su cuenta, se le avisa antes de reemplazarlos. Lo que se cambia desde «Personalizar», o pidiéndole a Claude un estilo propio, vive en la base y no se pierde.

## Cuando cambia cómo se guardan los datos

`FORMATO` (en `copias.js` y en `cerebro.py`) dice cómo están guardados. Cambiarlo es lo más delicado del proyecto:

- Primero, trata de no hacerlo: un campo nuevo que puede faltar no necesita un formato nuevo.
- Si hace falta, sube `FORMATO` en los dos archivos y agrega un paso a `PASOS`, en `copias.js`. El paso convierte del formato anterior al nuevo, se puede repetir sin dañar nada y nunca borra.
- `poner` guarda cada documento, tal como estaba, en `respaldos/<formato>/docs` antes de cambiarlo.
- Si se corta a la mitad, la próxima vez parte de nuevo desde ese paso.
- Una app o un motor viejos, frente a datos más nuevos, los muestran y no escriben.
- Agrega la prueba a `versiones`, en `pruebas/probar_app.py`, con datos del formato anterior.

## Copias .zip

«Descargar una copia» deja un .zip con una carpeta por cerebro. Cada una se abre en Obsidian como una bóveda. `Cloudflow/cloudflow.json` lleva lo que el Markdown no tiene: colores, formas, fechas y quién escribió cada nota. Las copias de cuando la app se llamaba Cerebro traen `Cerebro/cerebro.json`, y se leen igual.

«Traer una copia» acepta ese .zip o el de una bóveda de Obsidian. Nunca pisa: si una nota ya existe y es distinta, queda la más nueva y la otra pasa a sus versiones.

## La versión para compartir

En `personal.js`, `VACIA` es el *artifact* sin datos que se comparte: quien lo abre ve los cerebros inventados y lo duplica para tener el suyo. Si haces tu propia versión del proyecto, cambia ese enlace, `REPO` en `copias.js` y `REPO` en `cerebro.py`.
