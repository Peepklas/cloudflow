# Helping with Cloudflow

**English** · [Español](#ayudar-con-cloudflow) · [Português](#ajudar-com-cloudflow)

## Without writing code

- **An idea:** [tell us here](https://github.com/Peepklas/cloudflow/issues/new?template=idea.en.yml). First check whether someone has already asked for it, and vote with 👍.
- **An error:** [report it here](https://github.com/Peepklas/cloudflow/issues/new?template=error.en.yml). It helps a lot to know what you did, what you expected and what happened.
- **A better translation:** they are in `app/idiomas/`. With GitHub's pencil you can fix a sentence and propose the change. To add a language, follow [docs/traducir.md](docs/traducir.md).

Don't post your own notes, names or anyone's details. If you send a screenshot, use the sample brains.

## Writing code

1. Fork the project and make a branch.
2. Change what you need. The app lives in `app/` and has no build step. [Here is how it is made](docs/como-esta-hecha.md) (in Spanish, like the code and its comments).
3. Run the tests:

   ```
   npm install                      # once
   npm run textos                   # no translation is missing
   python3 motor/probar.py          # the program Claude uses
   node pruebas/iguales.js          # the app and that program think alike
   node pruebas/segura.js           # nothing sends the notes anywhere else
   node pruebas/red.js              # the “Network” shape keeps every folder in its own area
   pip install playwright && playwright install chromium      # once
   python3 herramientas/armar.py    # brings the app up to date with your change
   python3 pruebas/probar_app.py    # the app, in a real browser
   ```

   `app/version.json` and `app/motor/cerebro.txt` are built by themselves when a version comes out. You don't need to include them in your change.

4. Open a pull request and say what it is for, in any of the three languages. GitHub runs the same tests.

Three rules that don't change:

- **People's notes are never lost.** If you change how data is stored, read that part of [docs/como-esta-hecha.md](docs/como-esta-hecha.md#cuando-cambia-cómo-se-guardan-los-datos) first.
- **Nothing leaves the person's account.** The app doesn't collect usage data or call other sites, except to download the fonts.
- **All three languages.** A new text goes in Spanish inside `T('…')`, and its translation in `app/idiomas/`. If you don't speak Spanish, write it in your language and say so: we will help.

By proposing a change you agree to release it under the project's license, the [GPL](LICENSE) version 3 or later.

---

# Ayudar con Cloudflow

## Sin programar

- **Una idea:** [cuéntala aquí](https://github.com/Peepklas/cloudflow/issues/new?template=idea.es.yml). Antes mira si alguien ya la pidió, y vota con 👍.
- **Un error:** [avísalo aquí](https://github.com/Peepklas/cloudflow/issues/new?template=error.es.yml). Sirve mucho saber qué hiciste, qué esperabas y qué pasó.
- **Una traducción mejor:** están en `app/idiomas/`. Con el lápiz de GitHub puedes corregir una frase y proponer el cambio. Para sumar un idioma, sigue [docs/traducir.md](docs/traducir.md).

No pongas notas tuyas, nombres ni datos de nadie. Si mandas una foto de la pantalla, que sea con los cerebros de muestra.

## Programando

Haz un *fork* y una rama, corre las pruebas de arriba y abre un *pull request* en cualquiera de los tres idiomas. La app vive en `app/` y no tiene pasos de compilación. [Aquí está cómo está hecha](docs/como-esta-hecha.md).

`app/version.json` y `app/motor/cerebro.txt` se arman solos al sacar una versión. No hace falta incluirlos en tu cambio.

Tres reglas que no se negocian:

- **Las notas de la gente no se pierden.** Si cambias cómo se guardan los datos, lee antes esa parte en [docs/como-esta-hecha.md](docs/como-esta-hecha.md#cuando-cambia-cómo-se-guardan-los-datos).
- **Nada sale de la cuenta de la persona.** La app no junta datos de uso ni llama a otros sitios, salvo para bajar las letras.
- **Los tres idiomas.** Un texto nuevo va en español dentro de `T('…')`, y su traducción en `app/idiomas/`.

Al proponer un cambio aceptas que quede con la licencia del proyecto, la [GPL](LICENSE) versión 3 o posterior.

---

# Ajudar com Cloudflow

## Sem programar

- **Uma ideia:** [conte aqui](https://github.com/Peepklas/cloudflow/issues/new?template=idea.pt.yml). Antes veja se alguém já pediu, e vote com 👍.
- **Um erro:** [avise aqui](https://github.com/Peepklas/cloudflow/issues/new?template=error.pt.yml). Ajuda muito saber o que você fez, o que esperava e o que aconteceu.
- **Uma tradução melhor:** elas estão em `app/idiomas/`. Com o lápis do GitHub você pode corrigir uma frase e propor a mudança. Para somar um idioma, siga [docs/traducir.md](docs/traducir.md).

Não coloque notas suas, nomes nem dados de ninguém. Se mandar uma foto da tela, use os cérebros da amostra.

## Programando

Faça um *fork*, crie um ramo, rode os testes de cima e abra um *pull request* em qualquer um dos três idiomas. O app fica em `app/` e não precisa ser compilado.

Três regras que não mudam:

- **As notas das pessoas não se perdem.** Se você mudar como os dados são guardados, leia antes essa parte em [docs/como-esta-hecha.md](docs/como-esta-hecha.md#cuando-cambia-cómo-se-guardan-los-datos).
- **Nada sai da conta da pessoa.** O app não junta dados de uso nem chama outros sites, a não ser para baixar as letras.
- **Os três idiomas.** Um texto novo vai em espanhol dentro de `T('…')`, e a tradução em `app/idiomas/`. Se você não fala espanhol, escreva no seu idioma e avise: a gente ajuda.

Ao propor uma mudança, você aceita que ela fique com a licença do projeto, a [GPL](LICENSE) versão 3 ou posterior.
