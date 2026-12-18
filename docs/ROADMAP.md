# Roadmap — Sistema Financeiro Pessoal (Artechne-Organizze)

Este documento mantém o histórico vivo do que já foi construído e da lista completa de módulos planejados para que nenhuma funcionalidade futura seja esquecida entre as fases.

---

## Fases de Construção

### Fase 0 — Preparação do Ambiente e Base do Projeto *(Concluída)*
- [x] Definição das regras arquiteturais em [arquitetura-sistema-financeiro.md](../../.agents/rules/arquitetura-sistema-financeiro.md)
- [x] Configuração inicial do repositório (`.gitignore`, `.gitattributes`, `README.md`)
- [x] Documentação de decisões arquiteturais ([ADR-001](./architecture/ADR-001-fundacao-e-stack.md))
- [x] Ambiente local validado (Python 3.12.16 via `uv` + Node.js LTS v26.14.0 / npm 11.21.3)

### Fase 1 — Fundação Backend, SQLite, Migrações e Backup *(Concluída)*
- [x] Estrutura modular `backend/` (FastAPI + SQLAlchemy + Pydantic v2 + Alembic)
- [x] SQLite configurado com `PRAGMA journal_mode=WAL`, `foreign_keys=ON` e `busy_timeout`
- [x] Migração inicial com separação estrita:
  - Camada financeira (`accounts`, `categories`, `transactions`)
  - Camada visual (`dashboards`, `dashboard_widgets`)
- [x] Módulo `backups` (backup consistente via `sqlite3.Connection.backup()`, restauração com snapshot prévio + `PRAGMA integrity_check`)
- [x] Suíte de testes (`pytest`) cobrindo integridade e backup/restore (10/10 testes passando)

### Fase 2 — Núcleo Financeiro (API + Interface Básica) *(Concluída)*
- [x] Backend: migração `0002_transaction_direction.py` + CRUDs e regras de negócio para Contas, Categorias/Subcategorias e Transações (Receita, Despesa, Transferência atômica)
- [x] Valores financeiros armazenados e calculados em centavos inteiros (`INTEGER`)
- [x] Frontend: base Vue 3 + TypeScript + Vite + Pinia + Tailwind CSS
- [x] Telas funcionais de Contas, Categorias e Lançamentos (com filtros, status rápido e modal de transferências)
- [x] Testes de integração no backend (`pytest`: 13/13) e utilitários monetários no frontend (`vitest`: 3/3) + build (`vue-tsc` + `vite build`)

### Fase 3 — Motor Analítico Clean Code e Dashboards Personalizáveis (MVP) *(Concluída)*
- [x] Backend: `MetricRegistry` tipado (Padrão Strategy/Registry com 8 métricas iniciais e DTOs semânticos agnósticos de gráfico)
  - `POST /api/dashboards/widgets/{id}/data` (execução individual com suporte a override de filtro)
  - `POST /api/analytics/preview` (pré-visualização tipada durante edição)
- [x] CRUD de `dashboards` (incluindo múltiplos painéis, duplicar, definir padrão e seed inicial) e `dashboard_widgets` + persistência de layout
- [x] Frontend:
  - `GridStackCanvas` com **Modo Travado** (padrão) e **Modo Edição** (arrastar/redimensionar)
  - `WidgetShell` com estado, filtro rápido individual e atualização independente por card
  - `WidgetRegistry` + mappers `echartsMapper` (KPI Card, ECharts para linha/barra/área/pizza/rosca e Lançamentos recentes)
  - Construtor visual (`WidgetEditorModal`) com pré-visualização ao vivo para adicionar e configurar widgets sem alterar código

### Fase 4 — Dashboards Avançados, Backup na UI e Experiência Zero-Config (GitHub) *(Concluída)*
- [x] Múltiplos dashboards (troca rápida, duplicar, definir padrão) e filtros globais com sobrescrita individual
- [x] Indicadores compostos (`savings_rate` em `%` e `period_comparison` comparando com período anterior)
- [x] Tela de Backup e Restauração na interface (`/backups`)
- [x] Code-splitting / otimização do bundle (rotas lazy + tree-shaking `echarts/core`) e testes Vitest (`5/5`)
- [x] **Launcher One-Click (`iniciar.bat`) para quem baixar do GitHub:**
  - Detecta/instala pré-requisitos ausentes com confirmação explícita (`Permitir download e instalacao automatica das dependencias ausentes? [S/N]`)
  - Sincroniza `.venv` (`uv sync`), instala/compila frontend (`npm ci` + `npm run build`), aplica migrações (`alembic upgrade head`) e sobe o sistema em `http://127.0.0.1:8000` (FastAPI servindo API + build estático), abrindo o navegador automaticamente sem exigir `.env` manual
- [x] Testes automatizados no frontend (`Vitest`) e backend (`Pytest` 16/16 + `Ruff`)
- [x] **Design System Editorial Mineral e Identidade Visual ([DESIGN.md](./DESIGN.md)):**
  - Tema claro mineral sem gradientes, tipografia local `Manrope` + `Geist Mono Variable`, marca vetorial `AT` refatorada (`#1C3294`), textura sutil opcional (`canvas-grain`) e auditoria visual das telas principais

### Fase 5 — Segurança, Deploy em VPS (Coolify + Cloudflare) e Versionamento (`v0.2.0`) *(Concluída)*
- [x] Atualização de regras ([arquitetura-sistema-financeiro.md](../../.agents/rules/arquitetura-sistema-financeiro.md)) e registro do [ADR-002](./architecture/ADR-002-deploy-coolify-e-autenticacao.md)
- [x] Autenticação condicional para produção (`PBKDF2-HMAC-SHA256`, cookies `HttpOnly` assinados, rate limiting, modo fail-closed e tela de login)
- [x] Empacotamento Docker (`Dockerfile`, `.dockerignore`, `docker_entrypoint.py`, `.env.example`) e guia [DEPLOY-COOLIFY-CLOUDFLARE.md](./DEPLOY-COOLIFY-CLOUDFLARE.md)
- [x] Versionamento documentado em português no [CHANGELOG.md](../CHANGELOG.md) e atualização do [README.md](../README.md) sem emojis

---

### Fase 6 — Workspace em Página Única, Salário, Faturamentos e Previsão de Investimentos (`v0.3.0`) *(Concluída)*
- [x] Unificação da interface em **página única sem barra lateral esquerda** (cabeçalho compacto horizontal, faixas de resumo, abas de foco e gavetas deslizantes para cadastros secundários e backups)
- [x] Cadastro e edição de **Salário e dia de recebimento** (fixo, dia útil ou em aberto) + regra de reserva automática
- [x] Lançamentos de **Faturamentos externos** (previsto / faturado / recebido com baixa no caixa)
- [x] Cadastro de **Gastos mensais e compromissos** (aluguel, luz, água, alimentação, valor, dia do desconto, classificação fixo/variável, boleto vs. cartão de crédito e **paleta completa de cores por gasto**)
- [x] Motor de cálculo de **quanto guardar ao receber o salário**, gráficos coloridos por gasto e **relatórios de previsão de investimentos (6 meses)**

---

## Próximas Fases Planejadas (Aprovadas em Alinhamento)

> Cada etapa abaixo será executada de forma incremental após validação e testes.

### Fase 7 — Cartões de Crédito, Faturas, Parcelamentos e Gráfico Estilo Nubank (`v0.4.0`) *(Concluída)*
- [x] Cadastro de cartões de crédito (limite total, fechamento, vencimento, conta de débito e paleta de cores)
- [x] Lançamentos no cartão à vista e **parcelados em Nx** (por valor total ou valor da parcela) com geração automática nos ciclos futuros e quitação de fatura sem duplicar despesa
- [x] Aba `Cartões & Faturas` com **gráfico de faturas por ciclo mensal estilo Nubank** (pagas, aberta atual, fechadas e futuras de parcelamentos + barra de limite) e integração no `MetricRegistry` e na reserva do salário

### Fase 8 — Identidade Visual Oficial, Responsividade Completa, PF/PJ e Otimizações (`v0.5.0`) *(Concluída)*
- [x] Marca oficial `Artechne` em recorte PNG transparente (cabeçalho, login, favicons e Open Graph)
- [x] Responsividade completa para desktop amplo (`1840px`), tablet (6 colunas no GridStack) e mobile (`360px` a `767px`) sem tabelas comprimidas ou cortes
- [x] Classificação `PF / PJ` em Contas e Cartões de Crédito (migração `0005`, badges, filtros e toggle)
- [x] Categoria obrigatória em todos os lançamentos e compromissos, criação instantânea `+ Nova categoria` dentro dos modais e seletores editoriais de data/mês em português
- [x] Otimizações de desempenho (`GZipMiddleware`, cache de assets, remoção de N+1 no módulo de cartões, prefetch de abas e invalidação granular) e guia integrado de backups

### Módulos Opcionais Futuros (Sob Demanda)
- [ ] **Importação Manual de Arquivos:** importador CSV / OFX e migração de planilhas/exports
- [ ] **Metas Financeiras e Patrimônio:** objetivos com valor-alvo, prazo e evolução líquida consolidada
- [ ] **Relatórios e Exportação:** comparativos anuais e exportação CSV/PDF
