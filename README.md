<p align="center">
  <img src="res/brm/logo-brm.png" alt="BRM View" width="120">
</p>

# BRM View

O BRM View é o acesso remoto e o suporte da **Bessa Sistema LTDA**, CNPJ **48.214.136/0001-20**.

A console fica em [https://view.brmbrasil.com](https://view.brmbrasil.com).

Baseado no [RustDesk (AGPL-3.0)](https://github.com/rustdesk/rustdesk). O código deste repositório deriva desse projeto, mantido pelos autores originais sob a mesma licença. O texto integral está em [`LICENCE`](LICENCE).

## Downloads

A página de download da console aponta para os pacotes `BRMView-*` das GitHub Releases deste repositório:

- [Release `desktop`](https://github.com/RODRIKETU/brmview/releases/tag/desktop): Windows, macOS e Linux.
- [Release `mobile`](https://github.com/RODRIKETU/brmview/releases/tag/mobile): Android (AAB) e iOS (IPA).

A versão publicada está em `flutter/pubspec.yaml` (`version:`), no formato `nome+build`.

## Plataformas

O cliente Flutter publicado cobre:

- Windows (x64 e arm64)
- macOS (arm64 e x64)
- Linux (x64 e arm64)
- Android (`arm64-v8a` e `armeabi-v7a` no release mobile; o identificador do pacote é `com.digmidia.brmview`)
- iOS

O cliente web abre na própria console, em [https://view.brmbrasil.com](https://view.brmbrasil.com).

## Arquitetura

- **Cliente.** Interface Flutter em `flutter/` e cliente Rust em `src/`. A crate do executável continua com o nome `rustdesk`.
- **Servidor.** `hbbs` e `hbbr` sobem na imagem da console. O compose e o deploy estão em [`server/`](server/README.md).
- **Relays.** Além do `hbbr` da console, há três relays (`relay1.brmbrasil.com`, `relay2.brmbrasil.com` e `relay3.brmbrasil.com`). O `hbbs` anuncia os quatro endereços e reparte as sessões em rodízio. O procedimento está em [`deploy/relay/README.md`](deploy/relay/README.md).
- **Console.** [https://view.brmbrasil.com](https://view.brmbrasil.com).

A marca (logos e a chave pública `RS_PUB_KEY`) está descrita em [`res/brm/README.md`](res/brm/README.md).

## Como compilar

O cliente publicado é o app em `flutter/`, ligado ao Rust por `flutter_rust_bridge`. Os arquivos gerados da ponte não entram no git.

```sh
git clone --recurse-submodules https://github.com/RODRIKETU/brmview
cd brmview
```

As versões que os pacotes publicados usam estão fixadas nos workflows:

| Ferramenta | Onde está fixada |
| --- | --- |
| Rust 1.75 (macOS arm64 usa `MAC_RUST_VERSION`, 1.81) | `.github/workflows/flutter-build.yml` |
| Flutter 3.24.5 (Windows arm64 e macOS arm64 usam 3.44.9) | `.github/workflows/flutter-build.yml` |
| vcpkg, baseline `9e593bb18ea69cc5095e012465dcd675a822ed0d` | `vcpkg.json` |
| `flutter_rust_bridge_codegen` 1.80.1 | `.github/workflows/bridge.yml` |

1. Faça o bootstrap do vcpkg nesse baseline e exporte `VCPKG_ROOT`. As portas saem de `vcpkg.json` (`vcpkg install` com o triplet da plataforma).
2. No Android, exporte `ANDROID_NDK_HOME` e rode `flutter/build_android_deps.sh` com `arm64-v8a` ou `armeabi-v7a`.
3. Gere a ponte como o job em `.github/workflows/bridge.yml` (`flutter_rust_bridge_codegen` sobre `src/flutter_ffi.rs`).
4. Em `flutter/`, rode `flutter pub get` e o `flutter build` da plataforma.
5. Para o binário conectar no servidor da console, exporte `RS_PUB_KEY` com o conteúdo de `id_ed25519.pub`. O detalhe está em [`res/brm/README.md`](res/brm/README.md).

O `Dockerfile` na raiz prepara um ambiente com a interface Sciter de `src/ui/`. Essa interface está obsoleta. Os pacotes Flutter publicados saem dos workflows de Actions.

## Como lançar uma versão

**Desktop.** Em Actions, dispare o workflow [Desktop client build](.github/workflows/flutter-desktop.yml). Windows, macOS e Linux começam ligados. Android e iOS começam desligados. O input `release-tag` (padrão `desktop`) é o nome da GitHub Release que recebe os pacotes.

**Mobile.** O passo a passo (versão em `flutter/pubspec.yaml`, tag `mobile-v*` e conta de serviço da Play) está em [`docs/MOBILE_RELEASE.md`](docs/MOBILE_RELEASE.md).

## Estrutura do repositório

- `src/`: cliente Rust. `src/server/` é áudio, área de transferência, entrada, vídeo e rede. `src/platform/` é o código por sistema. `src/ui/` é a interface Sciter obsoleta. `src/rendezvous_mediator.rs` fala com o `hbbs`.
- `flutter/`: interface atual (desktop, mobile e o código compartilhado).
- `libs/hbb_common/`: submódulo compartilhado com o servidor (protocolo de rendezvous, sockets, config).
- `libs/base/`: opções, protobuf e transferência de arquivos do cliente.
- `libs/scrap/`: captura de tela.
- `libs/enigo/`: controle de teclado e mouse.
- `libs/clipboard/`: área de transferência.
- `server/`: console, com `hbbs` e `hbbr`.
- `deploy/relay/`: os três relays.
- `res/brm/`: logos e geração dos ícones.
- `docs/MOBILE_RELEASE.md`: publicação mobile.

## Segurança e contato

Vulnerabilidade: envie um e-mail para [contato@digmidia.com](mailto:contato@digmidia.com). Não abra uma issue pública com o detalhe. A política está em [`SECURITY.md`](SECURITY.md).

Contribuições: [`CONTRIBUTING.md`](CONTRIBUTING.md). Conduta: [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

## Licença

[AGPL-3.0](LICENCE). O arquivo `LICENCE` é o texto da licença e permanece como está.

Baseado no [RustDesk (AGPL-3.0)](https://github.com/rustdesk/rustdesk).

---

Rodriketu Overcome
