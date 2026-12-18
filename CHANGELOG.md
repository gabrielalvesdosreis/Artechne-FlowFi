# Histórico de Versões (Changelog)

Todas as mudanças relevantes deste projeto são documentadas neste arquivo em português, seguindo Versionamento Semântico (SemVer).

---

## [0.4.1] - 2026-12-18

### Proteção contra Perda de Preenchimento em Modais
- Atualizado `BaseModal.vue` (`persistent = true` por padrão) para não fechar formulários ao clicar fora da janela ou pressionar `Escape` acidentalmente.
- Adicionadas animações em `style.css` respeitando `prefers-reduced-motion`: leve vibração da caixa (`.modal-nudge`) e destaque pulsante em vermelho no botão `Cancelar` (`.modal-cancel-blink`) sinalizando explicitamente como sair sem perder dados digitados.

---

## [0.4.0] - 2026-12-18

### Cartões de Crédito, Parcelamentos e Gráfico Estilo Nubank (Fase 7)
- Adicionada migração Alembic `0004` (`credit_cards`, `card_entries`, `card_statement_payments` e vínculo opcional `credit_card_id` em `monthly_commitments`).
- Implementado módulo `backend/app/modules/cards/` com CRUD de cartões (limite, fechamento, vencimento, conta padrão de débito e cor personalizada), cálculo automático do ciclo por dia de fechamento e lançamento de compras à vista ou parceladas (`1x` a `48x`) por **Valor Total** ou **Valor da Parcela** sem perda de centavos.
- Integrado o `PlanningService` às faturas reais dos cartões e compromissos vinculados sem dupla contagem na reserva ao receber o salário nem na previsão de 6 meses.
- Registradas 2 novas métricas no `MetricRegistry`: `credit_card_statement_timeline` e `credit_card_limit_usage` (totalizando 16 métricas).
- Adicionada aba `Cartões & Faturas` no workspace em página única com barra segmentada de limite, gráfico interativo de evolução de faturas estilo Nubank (clicável por mês, com linha de limite), seletor de modo Total/Parcela ao lançar compras e quitação/estorno de fatura vinculada à conta corrente.
- Otimizado carregamento inicial da página única eliminando chamada duplicada de metadados, separando chunks de `echarts`/`gridstack` no Vite e preservando abas com `KeepAlive`.

---

## [0.3.0] - 2026-12-17

### Workspace em Página Única e Planejamento Financeiro (Fase 6)
- Substituída a barra lateral esquerda por cabeçalho horizontal compacto com abas em página única (`Visão Geral`, `Salário, Gastos & Previsão`, `Lançamentos`) e gavetas deslizantes (`BaseDrawer`) para `Contas`, `Categorias` e `Backups`.
- Adicionada migração Alembic `0003` (`salary_profiles`, `external_revenues`, `monthly_commitments` e vínculo opcional `commitment_id`/`billing_month` em `transactions`).
- Implementado módulo `backend/app/modules/planning/` com cadastro de salário e regra de recebimento (dia fixo, N-ésimo dia útil ou manual em aberto), faturamentos externos, gastos mensais (valor, dia do desconto, fixo/variável, boleto/débito vs. cartão de crédito) e cálculo de reserva ao receber o salário sem dupla contagem.
- Criada paleta completa de 18 cores nomeadas + seletor livre (`ColorPalettePicker.vue`) reutilizada em gastos mensais, contas e categorias, preservando cores distintas por gasto e cartão nos gráficos.
- Registradas 4 novas métricas no `MetricRegistry`: `salary_allocation_kpi`, `salary_allocation_breakdown`, `commitments_by_group` e `investment_forecast_series`.

---

## [0.2.1] - 2026-12-16

### Identidade Visual, Favicons e SEO
- Atualizado `favicon.svg` quadrado com selo mineral claro (`#FFFFFF`) para legibilidade em abas escuras e resultados do Google Search.
- Gerados ícones multi-resolução (`favicon-48x48.png`, `favicon-96x96.png`, `favicon-192x192.png`, `apple-touch-icon.png`, `favicon.ico`) e imagem de compartilhamento Open Graph (`og-artechne-organizze.png`, `1200x630`).
- Adicionados `site.webmanifest`, `robots.txt`, `sitemap.xml`, meta tags Open Graph/Twitter, link canônico, JSON-LD (`WebSite` e `SoftwareApplication`) em `frontend/index.html` e resumo institucional semântico na tela de login (`LoginView.vue`).

---

## [0.2.0] - 2026-12-15

### Segurança e Autenticação
- Adicionado módulo de autenticação stateless (`backend/app/modules/auth/`) baseado na biblioteca padrão do Python (`PBKDF2-HMAC-SHA256`, cookies `HttpOnly` assinados com HMAC-SHA256 e proteção contra força bruta por janela deslizante).
- Criado mecanismo *fail-closed* para produção (`ORGANIZZE_ENV=production`): a aplicação impede inicialização caso `ORGANIZZE_SECRET_KEY` ou as credenciais administrativas estejam ausentes ou fracas.
- Protegidas todas as rotas de negócio e backups (`/api/accounts`, `/api/categories`, `/api/transactions`, `/api/analytics`, `/api/dashboards`, `/api/backups`) mantendo públicas apenas `/api/health` e `/api/auth/*`.
- Adicionada tela de login no frontend (`LoginView.vue`), controle de sessão no `authStore.ts`, tratamento automático de expiração (`401`) no cliente HTTP e ação de encerrar sessão no shell.

### Implantação e Infraestrutura
- Criado `Dockerfile` multi-stage (build Node do frontend + runtime Python 3.12 com `uv`), `.dockerignore`, `.env.example` e `scripts/docker_entrypoint.py` com ajuste automático de permissões do volume `/app/data` e worker único (`--workers 1`) para consistência do SQLite WAL.
- Atualizado `Settings` para aceitar `ORGANIZZE_CORS_ORIGINS` como texto separado por vírgula ou array JSON.
- Documentado [ADR-002](./docs/architecture/ADR-002-deploy-coolify-e-autenticacao.md), guia [DEPLOY-COOLIFY-CLOUDFLARE.md](./docs/DEPLOY-COOLIFY-CLOUDFLARE.md) e atualizadas as regras em [.agents/rules/arquitetura-sistema-financeiro.md](./.agents/rules/arquitetura-sistema-financeiro.md).

---

## [0.1.0] - 2026-12-14

### Fundação, Backend e Banco Local
- Criada arquitetura em monólito modular com FastAPI, SQLAlchemy 2.0, Pydantic v2 e Alembic sobre SQLite em modo WAL (`PRAGMA foreign_keys=ON`).
- Implementados módulos de **Contas**, **Categorias/Subcategorias**, **Lançamentos**, **Transferências atômicas** e **Backups a quente** com validação `PRAGMA integrity_check`, SHA-256 e snapshot preventivo `pre_restore`.
- Criado motor analítico extensível (`MetricRegistry`) com 10 métricas e endpoints de execução individual por widget e pré-visualização ao vivo.
- Implementados testes de integração e integridade no backend (`pytest` + `ruff`).

### Frontend e Experiência Zero-Config
- Criada interface em Vue 3, TypeScript, Pinia, Tailwind CSS, Apache ECharts e GridStack.js com múltiplos dashboards, Modo Travado/Edição, filtros globais e individuais, e construtor visual de widgets.
- Aplicada identidade visual clara **Papel Mineral Editorial** ([DESIGN.md](./docs/DESIGN.md)) com tipografia local (`Manrope` e `Geist Mono Variable`), logo vetorial `AT` (`ArtechneLogo.vue`) e textura granulada sutil.
- Criado inicializador Windows de 1 clique (`iniciar.bat` + `scripts/bootstrap.ps1`) e modo de desenvolvimento (`dev.bat`).
