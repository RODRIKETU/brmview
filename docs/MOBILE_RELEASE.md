# Release mobile do BRM View

O workflow [Mobile release](../.github/workflows/mobile-release.yml) gera o Android App Bundle assinado (`arm64-v8a`, `armeabi-v7a` e `x86_64`, pacote `com.digmidia.brmview`) e o IPA de iOS. O AAB vai para a faixa interna do Google Play e para o GitHub Release chamado `mobile`. O IPA segue a mesma assinatura e o mesmo envio ao TestFlight do job de iOS que já existe no build de desktop.

O `versionCode` do Android e o build number do iOS saem de `flutter/pubspec.yaml`. O workflow não passa `--build-name` nem `--build-number`.

O job iOS roda em `macos-26-intel`. O `macos-15-intel` deixou de adquirir runner. Os DMGs 1.5.5 saíram nesse rótulo (x86_64) e em `macos-26` (arm64); o Intel pegou a máquina primeiro. A imagem abre no Xcode 26.6 (SDK iOS 26.5). O workflow seleciona o Xcode 26 mais novo instalado, então o 26.4 ou mais novo entra quando estiver na imagem. O cache do vcpkg desse job leva `xcode26` na chave e não reaproveita objetos compilados com o Xcode 16.4.

O Flutter desse job é o 3.44.9. O 3.24.5 não tem suporte ao Xcode 26. O 3.44.9 já é a linha do macOS arm64 neste repositório, com os mesmos patches e a mesma bridge, e o `Flutter.framework` dessa versão foi gerado com o SDK iOS 26. Android e desktop seguem no 3.24.5. A assinatura e o envio ao TestFlight não mudam.

O app iOS não usa `UIScene`. O job desliga a migração automática (`flutter config --no-enable-uiscene-migration`). No Flutter 3.44 o `Main.storyboard` sobe o engine antes de `didFinishLaunching`, então os plugins se registram em `didInitializeImplicitFlutterEngine`. Sem isso o Dart espera um canal nativo e a tela de abertura não sai. O Xcode 27, com o SDK iOS 27, passa a exigir `UIScene` para o processo abrir; isso fica para quando o engine pintar com `FlutterSceneDelegate`.

## Como publicar

1. Em `flutter/pubspec.yaml`, suba a versão. O formato é `nome+build`, por exemplo `1.5.5+76`. O nome (`1.5.5`) vira `versionName` e `CFBundleShortVersionString`. O número depois do `+` (`76`) vira `versionCode` e `CFBundleVersion`.
2. A Play recusa um `versionCode` que já foi enviado. O número depois do `+` precisa ser maior que o da última versão enviada.
3. Faça commit e push dessa alteração.
4. Crie e envie uma tag `mobile-v*`. A tag só dispara o workflow. O que entra no binário é a linha `version:` do pubspec, não o texto da tag.

```bash
git tag mobile-v1.5.6
git push origin mobile-v1.5.6
```

Use o prefixo `mobile-v`. Uma tag `v1.5.6` dispara o workflow de tag do desktop, não este.

O workflow também pode ser disparado em Actions → Mobile release → Run workflow:

| Input | Efeito |
| --- | --- |
| `android` | Gera o AAB assinado. |
| `ios` | Gera o IPA e, com `upload` ligado e os segredos da Apple presentes, envia ao TestFlight. |
| `upload` | Envia o AAB para a faixa interna e para o release `mobile`, e o IPA para o TestFlight e para o mesmo release. |

Os três inputs começam ligados. Uma execução nova no mesmo ref cancela a que ainda estiver em andamento.

O GitHub Release se chama `mobile` (a tag também é `mobile`). Cada publicação substitui o AAB de mesmo nome. Se o release ainda não existir, o workflow cria um pré-release.

## Segredos que o build já usa

Não crie material de assinatura novo. O job Android usa os mesmos segredos do job Android atual:

- `ANDROID_SIGNING_KEY` (keystore em base64)
- `ANDROID_ALIAS`
- `ANDROID_KEY_STORE_PASSWORD`
- `ANDROID_KEY_PASSWORD`

Sem esses quatro, o job Android falha: este pipeline só publica o AAB assinado.

O job iOS usa os mesmos segredos do job que já envia o IPA ao TestFlight:

- `IOS_P12_BASE64`
- `IOS_P12_PASSWORD`
- `IOS_PROVISIONING_PROFILE_BASE64`
- `APP_STORE_CONNECT_API_KEY_ID`
- `APP_STORE_CONNECT_ISSUER_ID`
- `APP_STORE_CONNECT_API_KEY_BASE64`

Se o certificado ou o perfil não estiverem configurados, o job iOS ainda gera o IPA sem assinatura, como hoje. O envio ao TestFlight só roda quando os três segredos da App Store Connect também existem.

## Conta de serviço do Google Play

O envio para a faixa interna usa o segredo `PLAY_SERVICE_ACCOUNT_JSON` (o JSON da chave, em texto, sem base64). Se o segredo não existir, o AAB continua sendo gerado e anexado ao release `mobile`, e o log do job mostra um aviso de que a Play foi pulada.

O app `com.digmidia.brmview` já precisa existir na Play Console. A primeira versão de um app novo ainda é enviada uma vez manualmente.

### 1. Projeto no Google Cloud

1. Abra o [Google Cloud Console](https://console.cloud.google.com/).
2. No seletor de projetos, crie um projeto ou escolha um que você já use para este app.
3. Confirme que o projeto certo está selecionado no topo da página.

### 2. Ativar a Google Play Android Developer API

1. Abra a [Google Play Android Developer API](https://console.cloud.google.com/apis/library/androidpublisher.googleapis.com) com esse projeto selecionado.
2. Clique em **Ativar**.

Não dê papéis de IAM do Google Cloud para a conta de serviço. O acesso à Play é concedido no passo 4.

### 3. Conta de serviço e chave JSON

1. No mesmo projeto, abra **IAM e administrador** → **Contas de serviço**.
2. Clique em **Criar conta de serviço**. Escolha um nome (por exemplo `play-internal`). Não atribua papéis. Conclua.
3. Abra a conta criada. Na aba **Chaves**, clique em **Adicionar chave** → **Criar nova chave** → **JSON** → **Criar**.
4. O navegador baixa um arquivo `.json`. Guarde esse arquivo fora do repositório. Não faça commit dele.
5. Copie o valor de `client_email` (termina em `.iam.gserviceaccount.com`). Esse é o endereço que a Play Console vai convidar.

### 4. Convidar na Play Console com direito de lançamento

1. Abra a [Play Console](https://play.google.com/console/) → **Usuários e permissões**.
2. Clique em **Convidar novos usuários**.
3. No e-mail, cole o `client_email` da conta de serviço.
4. Na aba de permissões do app, adicione `com.digmidia.brmview`.
5. Marque os direitos de lançamento desse app, incluindo o lançamento nas faixas de teste. A faixa interna entra nesse direito. Não é obrigatório dar administração da conta.
6. Envie o convite. Uma conta de serviço não aceita o e-mail: o acesso passa a valer quando o convite é enviado.
7. A API pode levar alguns minutos para reconhecer o usuário novo.

### 5. Salvar o segredo no repositório

1. No GitHub, abra o repositório → **Settings** → **Secrets and variables** → **Actions**.
2. Clique em **New repository secret**.
3. Nome: `PLAY_SERVICE_ACCOUNT_JSON`.
4. Valor: o conteúdo completo do arquivo JSON (começa com `{` e inclui `private_key`). Não converta para base64.
5. Salve. Rode o workflow de novo com `upload` ligado. O AAB dessa execução segue para a faixa interna com status `completed`.
