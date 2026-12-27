<p align="center"><img src="docs/imagenes/logo.svg" alt="Logo de Cloudflow: una C hecha de tres corrientes" width="150" height="150"></p>

<h1 align="center">Cloudflow</h1>

<p align="center"><a href="README.md">English</a> · <b>Español</b> · <a href="README.pt.md">Português</a></p>

<p align="center">Un cerebro de notas para cada proyecto, que también es la memoria de Claude.</p>

![Los cerebros de una tienda de plantas, una tesis, un viaje y un pódcast, cada uno con su color](docs/imagenes/es-cerebros.jpg)

Abres un cerebro y Claude sabe en qué iban: qué se decidió, qué falta y qué no hay que repetir. Las notas son texto en Markdown con enlaces, como en Obsidian. Las lees, las cambias y las bajas cuando quieras.

- **Un cerebro por proyecto.** Claude lee solo el que eliges, así no mezcla cosas.
- **Un mapa que se mueve.** Diez formas y cinco tipos de línea para ver cómo se conectan tus notas.
- **A tu manera.** Temas, letras, colores y cómo quieres que Claude te hable.
- **Tuyo.** Las notas quedan en tu cuenta de Claude. Quienes hacen Cloudflow no las ven. Si compartes tu copia, los demás ven una muestra.
- **En inglés, español y portugués.** La app parte en el idioma de tu aparato.

![La app en el teléfono: los cerebros, la portada de uno y su mapa](docs/imagenes/es-telefono.jpg)

## Cómo tener el tuyo

1. Abre [Cloudflow](https://claude.ai/artifact/XhJDwkNusGJ28dX1mhbXo2) con tu cuenta de Claude.
2. Toca «Duplicar» y confirma. Queda una copia privada en tu cuenta, sin notas.
3. Ábrela, escribe tu nombre y conecta a Claude con el botón que aparece.

¿Ya tienes notas en Obsidian? Comprime la bóveda en un .zip y elígela en «Traer una copia».

También puedes partir del código: pídele a Claude que cree un *artifact* con los archivos de la carpeta `app` de este proyecto y los permisos de `permisos.json`.

## Actualizar sin perder tus notas

Tu copia no cambia sola. Cuando sale una versión nueva, Claude te avisa al abrir un cerebro y la app lo muestra en la portada. Si la quieres, toca «Actualizar» y envía el mensaje que ya viene escrito.

Cambian solo los archivos de la app. Tus notas, tus reglas y tus colores viven en tu base privada, que es otra parte, y se quedan como están.

También se puede a mano: en «Personalizar» › «Tu app» toca «Descargar una copia», duplica la versión nueva y ahí elige «Traer una copia».

## Ayuda a mejorarla

- [Propón una mejora](https://github.com/Peepklas/cloudflow/issues/new?template=idea.es.yml)
- [Avisa de un error](https://github.com/Peepklas/cloudflow/issues/new?template=error.es.yml)
- [Mira lo que pidieron otros](https://github.com/Peepklas/cloudflow/issues?q=is%3Aissue+is%3Aopen+label%3Aenhancement+sort%3Areactions-%2B1-desc) y vota con 👍 lo que tú también quieres
- ¿Quieres traducirla o programar? Parte por [CONTRIBUTING.md](CONTRIBUTING.md)

No pongas notas tuyas ni datos personales en GitHub: ahí lo ve todo el mundo.

## Qué hay en cada carpeta

| Carpeta | Qué tiene |
| --- | --- |
| `app/` | La app: HTML, CSS y JavaScript, sin dependencias. Es justo lo que recibe cada copia |
| `motor/` | El programa con que Claude lee, busca y guarda (Python, sin dependencias) y sus pruebas |
| `pruebas/` | Pruebas de la app en un navegador de verdad, con datos inventados |
| `herramientas/` | Traducciones, versiones, el logo y el cálculo de los cerebros en 3D |
| `docs/` | [Cómo está hecha](docs/como-esta-hecha.md), [cómo traducirla](docs/traducir.md) y [cómo sale una versión](docs/publicar.md) |

Para verla en tu computador: `python3 -m http.server -d app 8000` y abre `http://localhost:8000`. Fuera de Claude muestra los cerebros inventados.

## Licencia

Copyright © 2026 Peepklas.

Cloudflow es software libre. Puedes usarlo, copiarlo, cambiarlo y compartirlo según la [Licencia Pública General de GNU](LICENSE) (GPL), versión 3 o cualquiera posterior. Si lo repartes, con cambios o sin ellos, tienes que mantener esta licencia y el aviso de autoría, entregar también el código y decir qué cambiaste. Se entrega sin ninguna garantía.

Tus notas son tuyas: la licencia es del programa, no de lo que escribes en él. Los cerebros en 3D salen de fsaverage5, de FreeSurfer, y tienen [su propia licencia](app/licencia-freesurfer.txt).

Cloudflow es un proyecto independiente. No es de Anthropic ni de Obsidian.
