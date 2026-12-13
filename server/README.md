# Servidor BRM View (view.brmbrasil.com)

`docker-compose.yml` sobe o hbbs (IDs) e o hbbr (relay) do RustDesk Server OSS, sem modificações.
Dados e chaves ficam em `/opt/brmview/data` no VPS.

## Deploy no Portainer via repositório
1. No VPS: `mkdir -p /opt/brmview/data`.
2. Portainer > Stacks > Add stack > **Repository**:
   - Name: `brmview`
   - Repository URL: `https://github.com/RODRIKETU/brmview`
   - Repository reference: `refs/heads/master`
   - Compose path: `server/docker-compose.yml`
   - Authentication: ligado, usuário `RODRIKETU` e um token do GitHub (fine-grained, só leitura de *Contents* deste repositório), porque o repositório é privado.
   - Opcional: **GitOps updates** para o Portainer reaplicar a stack quando este arquivo mudar.
3. Deploy the stack.

## Firewall (hPanel > VPS > Segurança > Firewall)
TCP 21115, 21116, 21117 e UDP 21116. TCP 21118 e 21119 só para cliente web.

## Chave pública
Portainer > Containers > `brmview-hbbs` > Logs, linha `Key: ...`, ou `cat /opt/brmview/data/id_ed25519.pub`.
Guarde `id_ed25519` e `id_ed25519.pub` fora do VPS. Coloque a chave pública no segredo `RS_PUB_KEY` deste repositório (Settings > Secrets and variables > Actions).

## Teste
`nc -vz view.brmbrasil.com 21116` e `nc -vz view.brmbrasil.com 21117` devem responder.
