# Histórico de Versões (Changelog)

Todas as mudanças relevantes deste projeto são documentadas neste arquivo em português, seguindo Versionamento Semântico (SemVer).

---

## [0.5.1] - 2026-12-19

### Mudança de Marca para Artechne FlowFi e Domínio `flowfi.netclouddev.net`

- Adoção oficial do nome **Artechne FlowFi** na interface web (`AppShell`, `LoginView`), cabeçalhos HTML, metadados SEO/Schema.org, manifesto PWA (`site.webmanifest`), pacotes (`artechne-flowfi-backend`, `artechne-flowfi-frontend`), scripts Windows (`iniciar.bat`, `scripts/bootstrap.ps1`) e documentação.
- Atualização de URL canônica, `robots.txt`, `sitemap.xml`, `.env.example` e guia de implantação para `https://flowfi.netclouddev.net/`.
- Geração da nova imagem de compartilhamento Open Graph (`og-artechne-flowfi.png`, `1200x630`) com a logo oficial `AT` e remoção de `og-artechne-organizze.png`.
- Suporte prioritário a variáveis de ambiente `FLOWFI_*` em `Settings` e `docker_entrypoint.py` mantendo fallback automático para o prefixo legado `ORGANIZZE_*` para evitar quebra em implantações existentes.

---

## [0.5.0] - 2026-12-18

### Identidade Visual Oficial, Responsividade Completa, PF/PJ e Otimizações

#### Identidade Visual e Ergonomia
- Substituição da marca provisória pelo recorte transparente oficial da logo Artechne (`artechne-logo.png`) no cabeçalho, tela de login, favicons (`48x48`, `96x96`, `192x192`, `favicon.ico`, `apple-touch-icon.png`) e imagem Open Graph.
- Transições suaves entre abas, modais, gavetas laterais, popovers e sistema global de notificações toast (`ToastHost`) para feedback imediato em ações de criação, edição, exclusão e pagamento.
- Seleção de texto bloqueada em rótulos, títulos e botões da interface (`user-select: none`), mantendo cópia liberada em valores numéricos (`.font-mono-num`), campos editáveis e assinaturas/códigos.
- Eliminação de botões duplicados em estados vazios e abertura direta do modal de primeira conta a partir de qualquer atalho `Criar primeira conta`.
- Tutorial passo a passo em linguagem direta integrado à tela de `Backups e restauração`.

#### Responsividade Completa (Desktop Amplo, Tablet e Mobile)
- Ampliação da área útil em monitores desktop (container até `1840px` e gavetas até `1440px`), evitando desperdício de espaço lateral.
- Suporte responsivo no GridStack (12 colunas no desktop, 6 colunas no tablet e 1 coluna no mobile) com proteção contra sobrescrita do layout de 12 colunas ao alternar resoluções.
- Layout mobile dedicado (`360px` a `767px`) com navegação superior 2x2 sem corte de texto, gráficos com tooltips confinados e listas em cards substituindo tabelas estreitas em Lançamentos, Faturas, Contas e Backups.

#### Regras Financeiras, PF/PJ e Formulários
- Classificação `PF` (Pessoa Física) e `PJ` (Pessoa Jurídica) em **Contas** e **Cartões de Crédito**, com migração `0005` (`ownership_type`), alternador nos formulários, badges visuais e filtros por perfil.
- Categoria obrigatória no backend e frontend para Lançamentos, Compromissos Mensais, Faturamentos Externos e Compras no Cartão, com criação rápida `+ Nova categoria` dentro do próprio seletor (`CategorySelectField`) e preenchimento seguro de registros legados nulos para `Outros` na migração `0005`.
- Substituição de todos os seletores nativos do navegador pelos componentes editoriais em português `DatePickerField` (`DD/MM/AAAA`) e `MonthPickerField` (`MM/AAAA`), integrados à trava anti-fechamento acidental dos modais.

#### Desempenho e Infraestrutura
- Eliminação de consultas N+1 na listagem de cartões e na métrica de evolução de faturas via agregação SQL em lote.
- Deduplicação de chamadas de metadados (`ensureMetadataLoaded`), invalidação granular por seção (`sectionVersions`) em vez de recarga global em cascata, pré-carregamento assíncrono de abas e remoção de `backdrop-blur`.
- Ativação de `GZipMiddleware` e cache HTTP imutável de 1 ano para `/assets` estáticos compilados, preservando `Cache-Control: no-cache` no `index.html`.
- Suporte seguro na engine SQLite do Alembic (`enforce_foreign_keys=False` durante recriação batch de tabelas + validação `PRAGMA foreign_key_check` pós-migração).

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
