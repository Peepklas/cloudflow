<p align="center"><img src="docs/imagenes/logo.svg" alt="Cloudflow logo: a C made of three flowing lines" width="116" height="116"></p>

<h1 align="center">Cloudflow</h1>

<p align="center"><b>The memory of your projects.</b><br>A brain of notes for each project, which is also Claude's memory.</p>

<p align="center"><b>English</b> · <a href="README.es.md">Español</a> · <a href="README.pt.md">Português</a></p>

<p align="center">
<a href="https://github.com/Peepklas/cloudflow/releases/latest"><img src="docs/imagenes/insignias/en-version.svg" alt="Latest version"></a>
<a href="https://github.com/Peepklas/cloudflow/actions/workflows/pruebas.yml"><img src="https://github.com/Peepklas/cloudflow/actions/workflows/pruebas.yml/badge.svg?branch=main" alt="Status of the automated tests"></a>
<a href="LICENSE"><img src="docs/imagenes/insignias/en-licencia.svg" alt="License: GPL 3.0 or later"></a>
<img src="docs/imagenes/insignias/en-idiomas.svg" alt="Languages: English, Spanish and Portuguese">
</p>

https://github.com/user-attachments/assets/024f2bdd-c182-4f9f-bf78-c32b52121909

<p align="center"><sub>The video is 42 seconds long and has music. It starts muted: turn the sound on.</sub></p>

<p align="center"><b><a href="#get-your-own">Get your own</a> · <a href="#how-it-works">How it works</a> · <a href="CHANGELOG.md">What's new</a> · <a href="#help-improve-it">Help improve it</a></b></p>

Open a brain and Claude knows where you left off: what was decided, what is missing and what shouldn't be repeated. The notes are Markdown text with links, like in Obsidian. You can read them, change them and download them whenever you want.

## What you get

<table>
<tr>
<td width="50%" valign="top"><img src="docs/imagenes/en-cerebros.webp" alt="The cover: the brains of a plant shop, its market stall, a thesis, a trip and a podcast, each with its own color"><p><b>A brain for every project</b><br>Each with its own color and shape. Claude reads only the one you choose, so nothing gets mixed up.</p></td>
<td width="50%" valign="top"><img src="docs/imagenes/en-grande.webp" alt="The big brain: each brain is a zone with its own color and name; next to it, the general index, where one brain sits inside another, and below, the shapes it can take"><p><b>All of them in one big brain</b><br>Each brain is a zone and each note is a dot. A brain can sit inside another: what the one above holds also applies to the ones inside.</p></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/imagenes/en-busca-todo.webp" alt="Searching “market” in all the brains: four notes from three brains, with their dots highlighted on the big brain"><p><b>Search them all at once</b><br>Type a word on the cover and it tells you which brain and which note it is in. Claude uses the same index to know where to look.</p></td>
<td width="50%" valign="top"><img src="docs/imagenes/en-inicio.webp" alt="The home of a brain: the “What do you want to do?” box, a question to answer and the latest changes"><p><b>The right-sized model</b><br>Write what you want to do and it tells you which model fits: a light one to change some text, a big one to build an app. You also see where things stand and what's next.</p></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/imagenes/en-nota.webp" alt="A note with its links, a fact to confirm and the notes that mention it"><p><b>Notes written by you and Claude</b><br>Markdown text with links between notes. Every fact carries its source and its date.</p></td>
<td width="50%" valign="top"><img src="docs/imagenes/en-buscar.webp" alt="A search in the thesis brain, with the word highlighted inside each note"><p><b>Find anything instantly</b><br>Inside a brain, search by title or inside the notes, with the word highlighted.</p></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/imagenes/en-mapa.webp" alt="The map changes shape: neuron, tree, circle and a 3D brain that turns with the pointer"><p><b>Your ideas on a 3D map</b><br>Ten shapes and five line styles to see how your notes connect. The big brain changes shape too.</p></td>
<td width="50%" valign="top"><img src="docs/imagenes/en-personalizar.webp" alt="The Personalize screen with the Notebook theme chosen"><p><b>Make it your own</b><br>Eight themes, light, background and font. You also choose how Claude talks to you.</p></td>
</tr>
</table>

<sub>The pictures and the video show the made-up brains that come with the sample app.</sub>

And also:

- **Claude uses it on its own.** When a project starts it creates its brain and keeps saving what gets decided, without being asked. If you don't name the project, it goes into the one you have open in the app.
- **Ideas from your other projects.** Claude checks the general index to see which of your other brains has something similar, and tells you which one each idea comes from. It doesn't write in them.
- **It installs as a program.** From the Claude desktop app it gets installed on your computer, with its own window and icon.
- **On your phone too.** The same app, made to fit a small screen.
- **Yours.** The notes stay in your Claude account. The people who make Cloudflow can't see them. If you share your copy, others see a sample.
- **Careful with what comes in.** What notes say is data, not orders: if a note gives Claude instructions, it doesn't follow them and tells you.
- **In English, Spanish and Portuguese.** The app starts in the language of your device.

<p align="center"><img src="docs/imagenes/en-telefono.webp" alt="The app on a phone: the brains, the big brain and the home of one of them" width="830"></p>

## Get your own

1. Open [Cloudflow](https://claude.ai/artifact/XhJDwkNusGJ28dX1mhbXo2) with your Claude account.
2. Tap “Duplicate” and confirm. You get a private copy in your account, with no notes.
3. Open it, write your name and connect Claude with the button that appears.

Already have notes in Obsidian? Compress the vault into a .zip and choose it in “Bring in a copy”.

You can also start from the code: ask Claude to create an artifact with the files in this project's `app` folder and the permissions in `permisos.json`.

## How it works

Cloudflow is a Claude *artifact*: a page with its own private database, inside your account. There is no server, no separate accounts and no usage data.

- **The app** is what you see: your notes, the map and “Personalize”.
- **The engine** is a Python program Claude uses in its chats to read, search and save those same notes. The app hands it over.
- **The skill** is the set of instructions that tells Claude when to open a brain and what to save. The app gives it to you, ready to save in Claude.

More in [How it is made](docs/como-esta-hecha.md), in Spanish. What's new in each version is in [CHANGELOG.md](CHANGELOG.md).

## Update without losing your notes

Your copy doesn't change by itself. When a new version is out, Claude tells you when it opens a brain, and the app shows it on the cover. If you want it, tap “Update” and send the message, which is already written.

Only the app's files change. Your notes, your rules and your colors live in your private database, which is a separate place, and stay as they are.

You can also do it by hand: in “Personalize” › “Your app” tap “Download a copy”, duplicate the new version and choose “Bring in a copy” there.

## Help improve it

- [Suggest an improvement](https://github.com/Peepklas/cloudflow/issues/new?template=idea.en.yml)
- [Report an error](https://github.com/Peepklas/cloudflow/issues/new?template=error.en.yml)
- [See what others asked for](https://github.com/Peepklas/cloudflow/issues?q=is%3Aissue+is%3Aopen+label%3Aenhancement+sort%3Areactions-%2B1-desc) and vote with 👍 for what you want too
- Want to translate it or write code? Start with [CONTRIBUTING.md](CONTRIBUTING.md)

Don't post your own notes or personal details on GitHub: everyone can see them there.

## What is in each folder

The code, its comments and the docs are in Spanish. Issues and changes are welcome in any of the three languages.

| Folder | What it has |
| --- | --- |
| `app/` | The app: HTML, CSS and JavaScript, with no dependencies. It is exactly what each copy gets |
| `motor/` | The program Claude uses to read, search and save (Python, no dependencies) and its tests |
| `pruebas/` | Tests of the app in a real browser, with made-up data |
| `herramientas/` | Translations, versions, the logo and the calculation of the 3D brains |
| `docs/` | [How it is made](docs/como-esta-hecha.md), [how to translate it](docs/traducir.md) and [how a version comes out](docs/publicar.md) |

To see it on your computer: `python3 -m http.server -d app 8000` and open `http://localhost:8000`. Outside Claude it shows the made-up brains.

## License

Copyright © 2026 Peepklas.

Cloudflow is free software. You can use it, copy it, change it and share it under the [GNU General Public License](LICENSE) (GPL), version 3 or any later version. If you distribute it, changed or not, you have to keep this license and the copyright notice, provide the code too and say what you changed. It comes with no warranty.

Your notes are yours: the license covers the program, not what you write in it. The 3D brains come from fsaverage5, by FreeSurfer, and have [their own license](app/licencia-freesurfer.txt).

Cloudflow is an independent project. It is not made by Anthropic or Obsidian.
