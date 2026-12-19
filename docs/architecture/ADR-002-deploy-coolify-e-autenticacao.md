# ADR-002 — Preparação para Produção em VPS (Coolify + Cloudflare) e Autenticação

- **Status:** Aprovado
- **Data:** 2026-12-15
- **Relacionado a:** [ADR-001](./ADR-001-fundacao-e-stack.md)

## 1. Contexto

Após validar a base local em Windows (Fases 0 a 4 e identidade visual editorial), decidiu-se publicar a aplicação para uso pessoal contínuo na **VPS Oracle** administrada via **Coolify** atrás de **DNS/Proxy Cloudflare** (domínio `netclouddev.net`), mantendo preservada a execução local em 1 clique no Windows para quem baixar o projeto do GitHub.

Expor uma ferramenta financeira pessoal com API REST e download/restauração de snapshots SQLite em domínio público sem controle de acesso criaria risco crítico de vazamento de dados.

---

## 2. Decisões Arquiteturais

### 2.1. Separação explícita de modos (`local` vs. `production`)
- `ORGANIZZE_ENV=local` (padrão): preserva a operação zero-config pelo `iniciar.bat`, com autenticação desabilitada por padrão (`ORGANIZZE_AUTH_ENABLED=false`) e cookies sem exigência de HTTPS.
- `ORGANIZZE_ENV=production`: ativa autenticação obrigatória por padrão (*fail-closed* — a aplicação recusa iniciar caso `ORGANIZZE_SECRET_KEY` forte ou credenciais administrativas não estejam configuradas no ambiente).

### 2.2. Autenticação Stateless com Cookie Assinado e PBKDF2-HMAC-SHA256
- Implementada utilizando apenas biblioteca padrão do Python (`hashlib.pbkdf2_hmac`, `hmac`, `secrets`), evitando dependências nativas externas ou serviços de terceiros.
- Verificação de senha aceita tanto hash pré-gerado (`ORGANIZZE_ADMIN_PASSWORD_HASH`) quanto senha via segredo gerenciado no painel do Coolify (`ORGANIZZE_ADMIN_PASSWORD`, convertida em hash em memória na inicialização para comparação em tempo constante).
- Sessão armazenada em cookie `HttpOnly`, `SameSite=Lax` (e `Secure=True` em produção atrás de HTTPS), protegendo inclusive downloads diretos de arquivos `/api/backups/{filename}/download` contra XSS.
- Limitador de tentativas em memória por IP (`X-Forwarded-For` / remoto) no endpoint `POST /api/auth/login`.
- Todas as rotas de negócio e backup (`/api/accounts`, `/api/categories`, `/api/transactions`, `/api/analytics`, `/api/dashboards`, `/api/backups`) exigem `require_authenticated`. Permanecem públicas apenas `/api/health` (para healthcheck do Coolify) e `/api/auth/*`.

### 2.3. Empacotamento Docker e Persistência SQLite no Coolify
- Container único multi-stage: Stage Node compila `frontend/dist/` e Stage Python `3.12-slim` (com `uv`) serve a API e o SPA na porta `8000`.
- Uvicorn executado com `--workers 1 --proxy-headers --forwarded-allow-ips='*'`:
  - `--workers 1` evita disputa de locks de escrita no SQLite WAL entre múltiplos processos;
  - `--proxy-headers` preserva esquema e IP do cliente atrás de Traefik/Caddy (Coolify) e Cloudflare.
- Volume persistente obrigatório montado em `/app/data` (`ORGANIZZE_DATABASE_PATH=/app/data/finance.db` e `ORGANIZZE_BACKUP_DIR=/app/data/backups`) para manter dados e backups entre redeploys.

---

## 3. Consequências

- **Positivas:** o mesmo repositório atende usuários locais no Windows com 1 clique e roda com segurança na VPS Oracle em um container leve de baixo consumo de memória.
- **Limitações aceitas:** para múltiplos usuários simultâneos no futuro ou escala horizontal com vários workers, será necessário migrar o banco de SQLite para PostgreSQL; para uso pessoal/monousuário na VPS Oracle, SQLite WAL em volume persistente com `--workers 1` e backups integrados é simples, rápido e confiável.
- **Nota de atualização (v0.5.1):** após a adoção da marca **Artechne FlowFi** (`flowfi.netclouddev.net`), a aplicação passou a priorizar o prefixo `FLOWFI_*` mantendo fallback automático para variáveis legadas `ORGANIZZE_*` em produção.
