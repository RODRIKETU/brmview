# Marca BRM View

Este repositório é um fork do [RustDesk](https://github.com/rustdesk/rustdesk) (AGPL-3.0) com a marca BRM View.

## O que é da marca
- `res/brm/logo-brm.png` e `logo-brm-light.png`: logos do site brmbrasil.com (fonte de todos os ícones).
- `res/brm/gen_brand.py`: gera ícones de Windows, macOS, Linux, Android e iOS e os logos do app.
  Rode na raiz do repositório: `python3 res/brm/gen_brand.py`.
- `libs/hbb_common` aponta para o fork RODRIKETU/hbb_common: nome interno `BRMView`,
  organização `br.com.brmbrasil` e servidor `view.brmbrasil.com`.

## Chave do servidor
A chave pública do servidor (`id_ed25519.pub`, gerada pelo hbbs no primeiro start) entra no build
pela variável `RS_PUB_KEY`. No GitHub: Settings > Secrets and variables > Actions > `RS_PUB_KEY`.
Build local: `RS_PUB_KEY="$(cat id_ed25519.pub)" cargo build --features flutter`.
Sem a chave, o app não consegue conectar a um servidor iniciado com `-k _`.

## Ainda com o nome RustDesk (próximas etapas)
- Nome do executável e do pacote (`rustdesk.exe`, `rustdesk.deb`, nome do serviço) e scripts de instalação.
- Textos de tradução que citam "RustDesk" e links de ajuda.
- Logo vetorial em alta resolução: o símbolo do site tem 212 px e foi ampliado para 1024 px.
