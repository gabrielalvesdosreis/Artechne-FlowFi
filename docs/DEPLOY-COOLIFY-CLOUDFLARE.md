# Guia de Implantação — Oracle VPS + Coolify + Cloudflare DNS

Este guia descreve como publicar o **Artechne Organizze** em produção privada usando o mesmo servidor Docker administrado pelo **Coolify** na Oracle Cloud e DNS gerenciado pelo **Cloudflare**.

> Por segurança em repositórios públicos, utilize o IP público da sua VPS apenas nos painéis da Oracle, Cloudflare e Coolify; nunca versione senhas, chaves ou IPs reais no Git.

---

## 1. Pré-requisitos de Rede (Oracle Cloud e Cloudflare)

### 1.1. Oracle Cloud (VCN / Firewall)
Garanta que a Security List / NSG da sua instância e o firewall do sistema operacional aceitem tráfego de entrada nas portas:
- `80/TCP` (HTTP para validação ACME e redirecionamento)
- `443/TCP` (HTTPS servido pelo proxy reverso do Coolify)

### 1.2. DNS no Cloudflare (`netclouddev.net`)
No painel DNS do domínio desejado (por exemplo `netclouddev.net`), crie o registro do subdomínio da aplicação:
- **Tipo:** `A`
- **Nome:** `organizze` (ou o subdomínio de sua preferência, resultando em `organizze.netclouddev.net`)
- **Conteúdo:** `<IP_PUBLICO_DA_VPS_ORACLE>`
- **Status do Proxy:** durante a primeira emissão do certificado SSL pelo Coolify, deixe em **DNS only** se o certificado ainda não estiver emitido; após o certificado ficar ativo, ative **Proxied** (nuvem laranja) com **SSL/TLS Mode = Full (Strict)** no Cloudflare.

---

## 2. Configuração da Aplicação no Coolify

1. Crie um novo recurso **Application** conectado ao repositório Git (`gabrielalvesdosreis/Artechne-Organizze`), branch `main`.
2. **Build Pack:** selecione **Dockerfile**.
3. **Network / Portas:**
   - **Ports Exposes:** `8000`
   - **Domain:** `https://organizze.netclouddev.net`
4. **Health Check:**
   - **Path:** `/api/health`
   - **Port:** `8000`
   - **Expected Status Code:** `200`
5. **Persistent Storage (Obrigatório):**
   Sem um volume persistente, os dados do SQLite seriam perdidos a cada redeploy. Adicione um **Volume Mount**:
   - **Destination Path:** `/app/data`
   - (O entrypoint ajusta automaticamente as permissões desse volume antes de iniciar o servidor com usuário não-root.)

---

## 3. Variáveis de Ambiente no Coolify

Adicione as variáveis abaixo na aba **Environment Variables** (marque os segredos como sensíveis):

| Variável | Obrigatória em Produção | Exemplo / Valor recomendado |
| --- | --- | --- |
| `ORGANIZZE_ENV` | Sim | `production` |
| `ORGANIZZE_SECRET_KEY` | Sim (mín. 32 caracteres) | Resultado de `python -c "import secrets; print(secrets.token_hex(32))"` |
| `ORGANIZZE_ADMIN_USERNAME` | Sim | Seu usuário de acesso (ex.: `gabriel`) |
| `ORGANIZZE_ADMIN_PASSWORD_HASH` | Recomendado (ou use `ORGANIZZE_ADMIN_PASSWORD`) | Hash `pbkdf2_sha256$...` gerado via `uv run python -m app.modules.auth.security` |
| `ORGANIZZE_ADMIN_PASSWORD` | Opcional se usar hash | Senha forte (se não informar `ORGANIZZE_ADMIN_PASSWORD_HASH`) |
| `ORGANIZZE_CORS_ORIGINS` | Sim | `https://organizze.netclouddev.net` |
| `ORGANIZZE_DATABASE_PATH` | Padrão no Dockerfile | `/app/data/finance.db` |
| `ORGANIZZE_BACKUP_DIR` | Padrão no Dockerfile | `/app/data/backups` |
| `ORGANIZZE_AUTO_MIGRATE` | Padrão (`true`) | `true` |

> **Comportamento fail-closed:** se `ORGANIZZE_ENV=production` subir sem `ORGANIZZE_SECRET_KEY` válida ou sem senha/hash configurados, o servidor se recusa a iniciar para evitar expor dados financeiros sem login.

---

## 4. Verificação Pós-Deploy

1. Confirme nos logs do Coolify que as migrações Alembic rodaram e o healthcheck retornou `HTTP 200` em `/api/health`.
2. Acesse `https://organizze.netclouddev.net` e valide que a tela de login **Artechne Organizze** é exibida e nenhuma rota `/api/accounts` ou `/api/backups` responde sem autenticação (`HTTP 401`).
3. Após entrar, crie um backup de teste na aba **Backups** e execute um **Redeploy** no Coolify para validar que os dados e snapshots permanecem intactos no volume `/app/data`.

---

## 5. Opcional — Indexação no Google Search

Se desejar que a página pública de apresentação/login apareça ao pesquisar `"Artechne Organizze"` no Google (mantendo todas as rotas `/api/*` bloqueadas por login):
1. No Coolify, em **Domains**, mude **Search engine indexing** de `Noindex` para **`Indexable`** (remove o cabeçalho `X-Robots-Tag: noindex`).
2. Acesse o **Google Search Console**, adicione a propriedade do domínio (`netclouddev.net` via registro TXT no Cloudflare, ou `https://organizze.netclouddev.net`).
3. Envie o sitemap `https://organizze.netclouddev.net/sitemap.xml` e utilize **Inspeção de URL -> Solicitar indexação** na URL principal.
