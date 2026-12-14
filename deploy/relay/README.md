# Relays extras do BRM View

<!-- Rodriketu Overcome -->

O hbbs que a console usa é o **cortendesk-server 1.5.1**, o mesmo binário da imagem `ghcr.io/marcpope/cortendesk:1.24.0`. Ele aceita vários relays. A opção é uma lista separada por vírgula (`-r` / `RELAY-SERVERS`). Com mais de um endereço, cada pedido de relay pega o próximo da lista (rodízio). Não escolhe por latência nem pelo IP dos clientes: os dois endereços que a função recebe são ignorados. A cada poucos segundos o hbbs abre TCP em cada endereço; quem não responde sai do rodízio até voltar. Se nenhum responder, a lista anterior continua valendo.

A ordem abaixo é a ordem do rodízio, começando em `view.brmbrasil.com:21117`. A primeira sessão que precisar de relay cai no principal, a seguinte no relay1, e assim por diante.

O cliente web não entra nesse rodízio. `CORTENDESK_WS_ID_URL` e `CORTENDESK_WS_RELAY_URL` continuam em `wss://view.brmbrasil.com/ws/id` e `wss://view.brmbrasil.com/ws/relay`. O nginx da console encaminha `/ws/relay` para o hbbr local (porta 21119, só dentro do container).

## Valor exato na stack principal (srv002)

Na stack `brmview`, `server/docker-compose.yml`:

```text
CORTENDESK_RELAY_SERVER=view.brmbrasil.com:21117,relay1.brmbrasil.com:21117,relay2.brmbrasil.com:21117,relay3.brmbrasil.com:21117
```

O entrypoint da console copia isso para `RUSTDESK_RELAY_ADVERTISED`, e o supervisord sobe o hbbs com a variável `RELAY-SERVERS` (não com `-r`). Sem espaços na lista.

**Quem ganha.** Se Settings → Server já tiver um pool de relays salvo, o boot grava `RELAY_SERVERS=` em `/opt/brmview/data/.env` (dentro do container, `/data/rustdesk/.env`). Esse arquivo é lido depois da variável de ambiente e substitui `CORTENDESK_RELAY_SERVER`. Não edite `/opt/brmview/data` à mão. Ou esvazie o pool na console e reinicie o container `brmview-console`, ou grave lá os mesmos quatro endereços, nesta ordem. O log do boot diz qual caminho valeu: a linha `[cortendesk] clients are told the relay is at ...` termina com `(saved in Settings, Server)` quando a lista salva ganhou.

Crie o DNS antes de atualizar a stack principal. No arranque o hbbs resolve cada nome; um nome que ainda não resolve é descartado e só volta no próximo arranque (ou quando a console manda a lista de novo).

## DNS (Cloudflare)

Registros **A**, proxy **desligado** (DNS only, nuvem cinza). O proxy da Cloudflare não encaminha a porta 21117.

| Nome | Tipo | Conteúdo | Proxy |
| --- | --- | --- | --- |
| `relay1.brmbrasil.com` | A | `72.60.255.46` | DNS only |
| `relay2.brmbrasil.com` | A | `31.97.31.90` | DNS only |
| `relay3.brmbrasil.com` | A | `187.77.24.126` | DNS only |

`view.brmbrasil.com` já aponta para `187.77.254.104` e não muda.

## Firewall

Em cada VPS, abra **somente 21117/TCP** para a internet. Não publique 21117 no Traefik (80/443 continuam com o que já estiver lá). Não abra 21116 nestes hosts: aqui não roda hbbs.

Exemplos, conforme o que o VPS já usa:

```bash
ufw allow 21117/tcp
```

```bash
firewall-cmd --permanent --add-port=21117/tcp && firewall-cmd --reload
```

O hbbs no srv002 também precisa alcançar esses endereços na 21117 para o teste de vida. A regra acima, aberta para a internet, cobre o srv002 e os clientes.

## Chave privada

Os três relays usam a **mesma** chave do hbbs. O arquivo é `/opt/brmview/data/id_ed25519` no srv002. É a chave privada (base64 de 64 bytes, sem quebra de linha). **Não copie esse arquivo para o git, não cole em chat, issue ou variável commitada.** O `.pub` não precisa ir para o relay: o hbbr deriva a chave pública.

O hbbr sobe com `-k _`, que lê `id_ed25519` no diretório de trabalho (`/root` nesta imagem). Se o arquivo não existir, esse binário **geraria um par novo** e os clientes cairiam com chave diferente. O compose recusa arrancar sem a chave.

Há dois jeitos. Use um.

### Arquivo montado (preferível)

No srv002, só leia o arquivo. Em cada relay, crie o destino **antes** do deploy. Se o caminho não existir, o Docker cria um diretório e o hbbr não sobe.

```bash
# no relay, como root
install -d -m 700 /opt/brmview-relay
# no srv002, sem alterar a origem
scp /opt/brmview/data/id_ed25519 root@RELAY:/opt/brmview-relay/id_ed25519
```

No relay:

```bash
chown root:root /opt/brmview-relay/id_ed25519
chmod 600 /opt/brmview-relay/id_ed25519
```

O modo `600` é obrigatório. O binário recusa uma chave com permissão mais aberta e, com o volume `:ro`, não consegue corrigir sozinho. O compose monta esse arquivo em `/root/id_ed25519:ro`. Não monte a pasta inteira `/opt/brmview/data`.

Deixe `HBBR_PRIVATE_KEY` vazia. O script vê o arquivo e não mexe nele.

### Variável no Portainer

Se não for montar o arquivo, apague o bloco `volumes:` do compose antes do deploy (um bind para um caminho que não existe vira diretório). Em **Environment variables** da stack:

```text
HBBR_PRIVATE_KEY=<conteúdo de /opt/brmview/data/id_ed25519, uma linha, sem aspas>
```

O valor fica no banco do Portainer. O script grava em `/root/id_ed25519` com modo `600` e só então executa o hbbr. Não coloque esse valor no repositório.

## O que cada host precisa

Imagem: `ghcr.io/marcpope/cortendesk-server:1.5.1` (o hbbr da console; não é o `rustdesk/rustdesk-server` de upstream). Só o processo `hbbr`, porta 21117/TCP, `restart` equivalente a unless-stopped. O healthcheck usa `nc -z 127.0.0.1 21117`. O hbbr escuta em dual-stack, então `/proc/net/tcp` (só IPv4) fica vazio mesmo com o processo no ar. Nenhum label Traefik.

| Host | IP | Compose | Modo Portainer |
| --- | --- | --- | --- |
| relay1.brmbrasil.com | 72.60.255.46 | `deploy/relay/docker-compose.yml` | Standalone |
| relay2.brmbrasil.com | 31.97.31.90 | `deploy/relay/docker-compose.swarm.yml` | Swarm |
| relay3.brmbrasil.com | 187.77.24.126 | `deploy/relay/docker-compose.yml` | Standalone |
| view.brmbrasil.com (srv002) | 187.77.254.104 | `server/docker-compose.yml` (stack `brmview` que já existe) | Standalone, como hoje |

Variável comum aos três relays: nenhuma obrigatória se o arquivo `/opt/brmview-relay/id_ed25519` existir. Senão, `HBBR_PRIVATE_KEY`.

### relay1 e relay3 (Docker standalone)

1. DNS e firewall, como acima.
2. Chave em `/opt/brmview-relay/id_ed25519`, modo `600`.
3. Portainer → Stacks → Add stack → **Repository**.
   - Name: `brmview-relay`
   - Repository URL: `https://github.com/RODRIKETU/brmview`
   - Repository reference: `refs/heads/main` (depois que esta mudança estiver em `main`)
   - Compose path: `deploy/relay/docker-compose.yml`
4. Deploy. A porta 21117 fica no host, não no Traefik.

### relay2 (Swarm, nó único srv001)

O ingress do Swarm mascararia o IP do cliente e poria um salto a mais. O compose publica 21117 com `mode: host` e prende o serviço ao nó:

```text
node.hostname == srv001
```

Confirme o hostname antes. No manager:

```bash
docker node ls
docker node inspect self --format '{{.Description.Hostname}}'
```

Se não for `srv001`, troque a constraint no compose. `container_name` não entra neste arquivo: o Swarm não aceita. O restart da stack é `deploy.restart_policy.condition: any` (o `restart:` do compose standalone o Swarm ignora).

No Portainer deste host, a stack tem de ser criada **como Swarm**, não como standalone:

1. Chave em `/opt/brmview-relay/id_ed25519` **neste nó** (bind é local ao nó).
2. Portainer → Stacks → Add stack → Repository, com o endpoint Swarm.
3. Compose path: `deploy/relay/docker-compose.swarm.yml`
4. Name: `brmview-relay`

### srv002 (stack que já existe)

Não crie outra stack. Atualize a stack `brmview` para o compose de `main` (GitOps ou **Pull and redeploy**). Isso reconstrói a imagem da console por causa do `build:`; a lista de relays é só variável de ambiente, mas o Portainer via repositório redeploya o arquivo inteiro. As chaves em `/opt/brmview/data` ficam onde estão. `ADMIN_PASSWORD` continua obrigatória.

Faça isso **depois** dos três relays responderem na 21117. Se o DNS ainda não resolve, o hbbs descarta o nome.

## Como verificar

Da sua máquina, ou de qualquer host com saída:

```bash
nc -vz relay1.brmbrasil.com 21117
nc -vz relay2.brmbrasil.com 21117
nc -vz relay3.brmbrasil.com 21117
nc -vz view.brmbrasil.com 21117
```

`telnet relay1.brmbrasil.com 21117` também serve: a conexão TCP abre e fica parada (o hbbr não fala HTTP). Saia com Ctrl+].

No relay, o healthcheck do Docker e o log da chave:

```bash
docker ps --filter name=brmview-hbbr
docker logs brmview-hbbr 2>&1 | grep '^Key:'
```

No Swarm o nome do container tem o prefixo da stack; use `docker service ps brmview-relay_hbbr` e `docker service logs brmview-relay_hbbr`. A linha `Key:` tem de ser igual a `cat /opt/brmview/data/id_ed25519.pub` no srv002.

No srv002, depois do redeploy da console:

```bash
docker logs brmview-console 2>&1 | grep -E 'clients are told the relay is at|relay-servers='
```

A lista anunciada tem os quatro hosts, com `view.brmbrasil.com:21117` primeiro. Se aparecer `(saved in Settings, Server)` com outro conteúdo, a lista salva na console ganhou da variável: alinhe ou apague o pool e reinicie o container.

Teste de sessão: duas máquinas que não consigam conexão direta (ou force relay no cliente) e uma sessão de desktop. Os clientes nativos devem ser mandados para relays diferentes em sessões seguidas. No relay que recebeu a sessão, o log do `brmview-hbbr` mostra a conexão. O cliente web, aberto em `https://view.brmbrasil.com`, continua no relay principal via `wss://view.brmbrasil.com/ws/relay`, mesmo com a lista nova.
