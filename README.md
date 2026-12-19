# Artechne FlowFi

Aplicação web modular para gestão financeira pessoal com **SQLite local**, **dashboards personalizáveis** (`GridStack.js` + `Apache ECharts`), **backup/restauração integrados** e suporte a dois modos de execução a partir do mesmo código-fonte:

1. **Execução local no Windows (1 clique):** ideal para uso privativo direto na sua máquina após baixar do GitHub, sem login obrigatório.
2. **Implantação privada em VPS via Docker/Coolify + Cloudflare:** com autenticação obrigatória por cookie `HttpOnly`, volume persistente e worker único para integridade do SQLite WAL.

---

## Funcionalidades Disponíveis (v0.5.0)

- **Workspace em Página Única Responsivo:** navegação superior horizontal sem barra lateral esquerda, com aproveitamento amplo em monitores desktop (até `1840px`), grade de 6 colunas em tablets e layout mobile em cards (`360px+`) alternando entre *Visão Geral*, *Salário, Gastos & Previsão*, *Cartões & Faturas* e *Lançamentos* com preservação de estado (`KeepAlive`), notificações toast, transições suaves e gavetas ampliadas (`Contas`, `Categorias`, `Backups`).
- **Identidade Oficial e UX Refinada:** marca oficial transparente Artechne no cabeçalho, login e favicons, seletores customizados de data (`DD/MM/AAAA`) e competência (`MM/AAAA`) em português, botões e títulos não selecionáveis com cópia preservada para valores numéricos, e atalhos únicos sem duplicidade em estados vazios.
- **Classificação PF / PJ e Categorias Obrigatórias:** marcação explícita de **Pessoa Física (`PF`)** ou **Pessoa Jurídica (`PJ`)** em contas e cartões com filtros próprios, categoria obrigatória em lançamentos, compromissos, faturamentos e compras no cartão, além de criação instantânea (`+ Nova categoria`) sem sair do formulário atual.
- **Cartões de Crédito, Parcelamentos e Faturas estilo Nubank:** cadastro de cartões (`PF`/`PJ`) com cor personalizada, limite, dia de fechamento e vencimento; barra segmentada de limite; lançamento de compras à vista ou parceladas (`Nx`) informando **Valor Total** ou **Valor da Parcela**; gráfico interativo de evolução de faturas e quitação sem dupla contagem.
- **Salário, Faturamentos e Previsão de Investimentos:** cadastro e edição de salário (com dia fixo, N-ésimo dia útil ou em aberto para preencher quando cair), lançamentos de faturamentos externos, gastos mensais com seletor de cores, cálculo automático de quanto guardar ao receber e projeção de 6 meses.
- **Dashboards Personalizáveis e Otimizados:** múltiplos painéis, Modo Travado por padrão e Modo Edição com GridStack.js (12 cols desktop / 6 cols tablet / 1 col mobile), 16 métricas no `MetricRegistry`, consultas SQL em lote, `GZip` e cache imutável de assets.
- **Backups e Restauração SQLite com Guia Integrado:** tutorial em linguagem simples na interface, snapshots consistentes a quente (`WAL`), hash SHA-256, download `.db`, restauração com `PRAGMA integrity_check` e cópia automática `pre_restore`.
- **Segurança em Produção:** autenticação via `PBKDF2-HMAC-SHA256` e cookie `HttpOnly` assinado, proteção contra força bruta no login e bloqueio de inicialização (*fail-closed*) em `FLOWFI_ENV=production` (com fallback para variáveis `ORGANIZZE_*`).

---

## Como Usar Localmente no Windows (1 Clique)

1. Baixe o repositório (`Code > Download ZIP` e extraia, ou execute `git clone`).
2. Execute `iniciar.bat` com um duplo clique.
3. Na primeira execução, se `uv` ou `Node.js LTS` não estiverem instalados, o script solicitará confirmação:
   `Permitir download e instalacao automatica das dependencias ausentes? [S/N]` -> digite `S` e pressione Enter.
4. O inicializador sincroniza as dependências isoladas, aplica as migrações Alembic em `data/finance.db`, compila o frontend se necessário e abre o sistema automaticamente em `http://127.0.0.1:8000`.

---

## Implantação em Produção (VPS Oracle + Coolify + Cloudflare)

Para publicar com segurança em domínio próprio:
- Utilize o `Dockerfile` na raiz do repositório com **Build Pack = Dockerfile** e porta exposta **`8000`**.
- Monte obrigatoriamente um volume persistente em **`/app/data`**.
- Configure `FLOWFI_ENV=production`, `FLOWFI_SECRET_KEY`, `FLOWFI_ADMIN_USERNAME`, `FLOWFI_ADMIN_PASSWORD_HASH` (ou `FLOWFI_ADMIN_PASSWORD`) e `FLOWFI_CORS_ORIGINS` com base em [.env.example](./.env.example). Variáveis legadas `ORGANIZZE_*` também são aceitas automaticamente.

Passo a passo completo: [docs/DEPLOY-COOLIFY-CLOUDFLARE.md](./docs/DEPLOY-COOLIFY-CLOUDFLARE.md).

---

## Modo Desenvolvimento e Testes

- **Subir ambiente dev (FastAPI com `--reload` na porta `8000` + Vite HMR na porta `5173`):** execute `dev.bat`.
- **Backend (lint e testes):**
  ```powershell
  cd backend
  uv run ruff check .
  uv run pytest -v
  ```
- **Frontend (testes unitários, checagem TypeScript e build):**
  ```powershell
  cd frontend
  npm run test
  npm run build
  ```
- **Gerar hash de senha para produção:**
  ```powershell
  cd backend
  uv run python -m app.modules.auth.security
  ```

---

## Documentação e Versionamento

- Histórico de versões: [CHANGELOG.md](./CHANGELOG.md)
- Roadmap vivo e próximos módulos: [docs/ROADMAP.md](./docs/ROADMAP.md)
- Sistema de Design (Papel Mineral Editorial): [docs/DESIGN.md](./docs/DESIGN.md)
- Decisões arquiteturais: [ADR-001](./docs/architecture/ADR-001-fundacao-e-stack.md) e [ADR-002](./docs/architecture/ADR-002-deploy-coolify-e-autenticacao.md)
- Regras arquiteturais do projeto: [.agents/rules/arquitetura-sistema-financeiro.md](./.agents/rules/arquitetura-sistema-financeiro.md)
