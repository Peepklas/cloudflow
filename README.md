<p align="center"><img src="docs/imagenes/logo.svg" alt="Cloudflow logo: a C made of three flowing lines" width="150" height="150"></p>

<h1 align="center">Cloudflow</h1>

<p align="center"><b>English</b> · <a href="README.es.md">Español</a> · <a href="README.pt.md">Português</a></p>

<p align="center">A brain of notes for each project, which is also Claude's memory.</p>

![The brains of a plant shop, a thesis, a trip and a podcast, each with its own color](docs/imagenes/en-cerebros.jpg)

Open a brain and Claude knows where you left off: what was decided, what is missing and what shouldn't be repeated. The notes are Markdown text with links, like in Obsidian. You can read them, change them and download them whenever you want.

- **One brain per project.** Claude reads only the one you choose, so nothing gets mixed up.
- **A map that moves.** Ten shapes and five types of line to see how your notes connect.
- **Your way.** Themes, fonts, colors and how you want Claude to talk to you.
- **Yours.** The notes stay in your Claude account. The people who make Cloudflow can't see them. If you share your copy, others see a sample.
- **In English, Spanish and Portuguese.** The app starts in the language of your device.

![The app on a phone: the brains, the home of one of them and its map](docs/imagenes/en-telefono.jpg)

## Get your own

1. Open [Cloudflow](https://claude.ai/artifact/XhJDwkNusGJ28dX1mhbXo2) with your Claude account.
2. Tap “Duplicate” and confirm. You get a private copy in your account, with no notes.
3. Open it, write your name and connect Claude with the button that appears.

Already have notes in Obsidian? Compress the vault into a .zip and choose it in “Bring in a copy”.

You can also start from the code: ask Claude to create an artifact with the files in this project's `app` folder and the permissions in `permisos.json`.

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
