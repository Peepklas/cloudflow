<p align="center"><img src="docs/imagenes/logo.svg" alt="Logo do Cloudflow: um C feito de três correntes" width="150" height="150"></p>

<h1 align="center">Cloudflow</h1>

<p align="center"><a href="README.md">English</a> · <a href="README.es.md">Español</a> · <b>Português</b></p>

<p align="center">Um cérebro de notas para cada projeto, que também é a memória do Claude.</p>

![Os cérebros de uma loja de plantas, uma tese, uma viagem e um podcast, cada um com a sua cor](docs/imagenes/pt-cerebros.jpg)

Você abre um cérebro e Claude sabe onde vocês pararam: o que foi decidido, o que falta e o que não se deve repetir. As notas são texto em Markdown com links, como no Obsidian. Você lê, muda e baixa quando quiser.

- **Um cérebro por projeto.** Claude lê só o que você escolhe, assim não mistura as coisas.
- **Um mapa que se move.** Dez formas e cinco tipos de linha para ver como as suas notas se conectam.
- **Do seu jeito.** Temas, letras, cores e como você quer que Claude fale com você.
- **Seu.** As notas ficam na sua conta do Claude. Quem faz o Cloudflow não vê. Se você compartilhar a sua cópia, os outros veem uma amostra.
- **Em inglês, espanhol e português.** O app começa no idioma do seu aparelho.

![O app no celular: os cérebros, a capa de um deles e o seu mapa](docs/imagenes/pt-telefono.jpg)

## Como ter o seu

1. Abra o [Cloudflow](https://claude.ai/artifact/XhJDwkNusGJ28dX1mhbXo2) com a sua conta do Claude.
2. Toque em “Duplicar” e confirme. Fica uma cópia privada na sua conta, sem notas.
3. Abra, escreva o seu nome e conecte o Claude com o botão que aparece.

Já tem notas no Obsidian? Compacte o cofre em um .zip e escolha em “Trazer uma cópia”.

Você também pode partir do código: peça ao Claude para criar um *artifact* com os arquivos da pasta `app` deste projeto e as permissões de `permisos.json`.

## Atualizar sem perder as suas notas

A sua cópia não muda sozinha. Quando sai uma versão nova, Claude avisa ao abrir um cérebro e o app mostra na capa. Se você quiser, toque em “Atualizar” e envie a mensagem, que já vem escrita.

Só mudam os arquivos do app. Suas notas, suas regras e suas cores vivem na sua base privada, que é outro lugar, e ficam como estão.

Também dá para fazer à mão: em “Personalizar” › “Seu app” toque em “Baixar uma cópia”, duplique a versão nova e ali escolha “Trazer uma cópia”.

## Ajude a melhorar

- [Proponha uma melhoria](https://github.com/Peepklas/cloudflow/issues/new?template=idea.pt.yml)
- [Avise de um erro](https://github.com/Peepklas/cloudflow/issues/new?template=error.pt.yml)
- [Veja o que outros pediram](https://github.com/Peepklas/cloudflow/issues?q=is%3Aissue+is%3Aopen+label%3Aenhancement+sort%3Areactions-%2B1-desc) e vote com 👍 no que você também quer
- Quer traduzir ou programar? Comece por [CONTRIBUTING.md](CONTRIBUTING.md)

Não coloque notas suas nem dados pessoais no GitHub: ali todo mundo vê.

## O que há em cada pasta

O código, os comentários e a documentação estão em espanhol. Ideias e mudanças são bem-vindas em qualquer um dos três idiomas.

| Pasta | O que tem |
| --- | --- |
| `app/` | O app: HTML, CSS e JavaScript, sem dependências. É exatamente o que cada cópia recebe |
| `motor/` | O programa com que Claude lê, busca e salva (Python, sem dependências) e os seus testes |
| `pruebas/` | Testes do app em um navegador de verdade, com dados inventados |
| `herramientas/` | Traduções, versões, o logo e o cálculo dos cérebros em 3D |
| `docs/` | [Como é feito](docs/como-esta-hecha.md), [como traduzir](docs/traducir.md) e [como sai uma versão](docs/publicar.md) |

Para ver no seu computador: `python3 -m http.server -d app 8000` e abra `http://localhost:8000`. Fora do Claude ele mostra os cérebros inventados.

## Licença

Copyright © 2026 Peepklas.

Cloudflow é software livre. Você pode usar, copiar, mudar e compartilhar segundo a [Licença Pública Geral GNU](LICENSE) (GPL), versão 3 ou qualquer posterior. Se distribuir, com mudanças ou sem elas, precisa manter esta licença e o aviso de autoria, entregar também o código e dizer o que mudou. É entregue sem nenhuma garantia.

As suas notas são suas: a licença é do programa, não do que você escreve nele. Os cérebros em 3D vêm de fsaverage5, do FreeSurfer, e têm [a sua própria licença](app/licencia-freesurfer.txt).

Cloudflow é um projeto independente. Não é da Anthropic nem do Obsidian.
