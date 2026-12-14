# Console BRM View (view.brmbrasil.com)

Imagem `brmview-console:1.24.0`, construída em cima de `ghcr.io/marcpope/cortendesk:1.24.0` com a marca BRM View (logos, favicon, cor e textos). O entrypoint, o nginx, o supervisord e os volumes `/data` e `/data/rustdesk` são os da imagem original: o hbbs e o hbbr continuam dentro do mesmo container.

## Deploy no Portainer via repositório

1. No VPS: `mkdir -p /opt/brmview/data`. As chaves já geradas (`id_ed25519`, `id_ed25519.pub`) ficam nessa pasta e são reaproveitadas.
2. Se a stack antiga (`brmview-hbbs` / `brmview-hbbr`) ainda estiver no ar, pare-a antes: as portas 21115–21117 não podem ficar com dois processos.
3. A rede Docker `traefik` precisa existir (externa).
4. Portainer > Stacks > Add stack > **Repository**:
   - Name: `brmview`
   - Repository URL: `https://github.com/RODRIKETU/brmview`
   - Repository reference: `refs/heads/main`
   - Compose path: `server/docker-compose.yml`
   - Authentication: desligado (o repositório é público).
   - **Environment variables**: `ADMIN_PASSWORD` = senha do usuário `admin` da console. O Compose recusa o deploy se ela estiver ausente ou vazia: a imagem grava essa senha só na primeira criação do admin, o login não aceita senha vazia, e reiniciar com a variável preenchida depois não corrige a conta.
   - Opcional: **GitOps updates** para o Portainer reconstruir a stack quando este arquivo mudar.
5. Deploy the stack. O Portainer constrói `server/Dockerfile` (contexto na raiz do repositório).

Traefik publica `https://view.brmbrasil.com` (entrypoint `web` redireciona para `websecure`, certresolver `myresolver`, porta interna 8080). As portas 21118 e 21119 não são publicadas: o nginx do container já faz a ponte `/ws/id` e `/ws/relay`.

## Downloads

`/download.html` é copiado para a imagem pelo `brand.py`, junto com as outras páginas públicas. Os instaladores não entram na imagem: a página e o painel “Baixar BRM View” do login apontam para os arquivos `BRMView-*` nas releases `desktop` e `mobile`, com versão, tamanho e SHA-256 na página. “Todas as versões” aponta para `/download.html`. Não há volume nem variável de ambiente novos.

Depois que a página mudar em `main`, atualize a stack `brmview` no Portainer para reconstruir `brmview-console:1.24.0`. Reiniciar o container, ou publicar de novo sem rebuild, continua servindo a imagem antiga. O tag da imagem é local; “re-pull” não traz este HTML.

## Firewall

TCP 21115, 21116, 21117 e UDP 21116. O HTTPS da console entra pelo Traefik (443).

## Relays adicionais

`CORTENDESK_RELAY_SERVER` na stack lista o hbbr local e mais três relays (`relay1`–`relay3.brmbrasil.com:21117`). O hbbs desta imagem aceita a lista separada por vírgula e reparte as sessões em rodízio. O cliente web continua em `wss://view.brmbrasil.com/ws/relay`. DNS, firewall, a chave privada e o deploy no Portainer: [deploy/relay/README.md](../deploy/relay/README.md).

## Chave pública

`cat /opt/brmview/data/id_ed25519.pub`, ou nos logs do container `brmview-console`. A chave dos clientes de desktop continua no segredo `RS_PUB_KEY` (ver `res/brm/README.md`).
