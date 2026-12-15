# Contribuir com o BRM View

O BRM View é o acesso remoto e o suporte da Bessa Sistema LTDA. O código é um fork do [RustDesk (AGPL-3.0)](https://github.com/rustdesk/rustdesk). Contribuições neste repositório seguem a mesma licença, no arquivo [`LICENCE`](LICENCE).

## Pull requests

Abra o pull request neste repositório (`RODRIKETU/brmview`). Comente na issue antes de começar, para não haver dois trabalhos iguais ao mesmo tempo.

- Crie o branch a partir de `main` e atualize-o se `main` tiver andado.
- Cada commit precisa continuar compilando sozinho.
- Descreva o problema e a mudança no texto do pull request. O modelo está em [`.github/pull_request_template.md`](.github/pull_request_template.md).
- Mudança de interface: inclua captura ou vídeo do que a pessoa vê.
- Correção: diga como reproduzir o problema e como conferiu o resultado.

Dúvida de produto ou de acesso: [contato@digmidia.com](mailto:contato@digmidia.com). A console é [https://view.brmbrasil.com](https://view.brmbrasil.com).

## O que este repositório não altera à toa

O nome da crate (`rustdesk`) e o esquema `rustdesk://` permanecem. A marca visível está em `res/brm/`. Traduções da interface ficam em `src/lang/`. O arquivo `src/lang/template.rs` é a lista mestre das chaves: não edite traduções lá.

## Segurança

Falha de segurança vai por e-mail para [contato@digmidia.com](mailto:contato@digmidia.com), não por issue pública. Veja [`SECURITY.md`](SECURITY.md).
