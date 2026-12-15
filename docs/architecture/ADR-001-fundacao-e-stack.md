# ADR-001 — Fundação Arquitetural e Stack Tecnológica

- **Status:** Aprovado
- **Data:** 2026-12-07

## 1. Contexto

O objetivo é construir um sistema web financeiro pessoal, local (Windows), modular, leve e expansível, capaz de substituir e expandir planilhas/dashboards do Notion com forte foco em **dashboards altamente personalizáveis** e **facilidade de uso para qualquer pessoa que baixe o projeto pelo GitHub**.

Restrições iniciais do projeto:
- Execução local no Windows, sem VPS e sem Docker inicialmente.
- Dados armazenados localmente em SQLite, sem envio automático de informações financeiras para serviços externos.
- Arquitetura de monólito modular com entrega incremental por fases.

---

## 2. Decisões Arquiteturais

### 2.1. Estrutura de Monólito Modular
Separar claramente:
- `backend/`: API REST, regras de negócio, acesso a dados, migrações e backup.
- `frontend/`: SPA em Vue 3 + TypeScript, interface de gestão financeira e motor visual de dashboards.
- `data/`: armazenamento local do SQLite e backups (ignorado pelo Git).
- `docs/`: ADRs e roadmap vivo dos módulos futuros.

### 2.2. Stack Tecnológica
- **Backend:** Python 3.12+ (gerenciado via `uv`), FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic e Pytest.
- **Banco de dados:** SQLite com `PRAGMA journal_mode=WAL`, `PRAGMA foreign_keys=ON` e `PRAGMA busy_timeout=5000`.
- **Frontend:** Vue 3, TypeScript, Vite, Pinia e Tailwind CSS.
- **Visualização e Dashboards:** Apache ECharts + GridStack.js.

### 2.3. Precisão Monetária (Centavos Inteiros)
Todos os valores monetários são armazenados como **inteiros em centavos (`INTEGER`)** (ex.: `R$ 100,50` = `10050`), sempre positivos na coluna `amount_cents`, sendo o efeito contábil determinado pelo `type` (`income`, `expense`, `transfer`). Isso evita erros clássicos de ponto flutuante em agregações SQL.

### 2.4. Separação entre Dados Financeiros e Configurações Visuais
As tabelas financeiras (`accounts`, `categories`, `transactions`) formam a fonte única da verdade e nunca armazenam estado visual de cards. As configurações visuais vivem isoladas em `dashboards` e `dashboard_widgets` (layouts JSON do GridStack + configuração de métrica/filtros + estilo visual do ECharts).

### 2.5. Motor Analítico Clean Code (`MetricRegistry`)
Em vez de um endpoint genérico aceitando queries SQL/JSON livres ou múltiplos endpoints duplicados por gráfico:
- O backend implementa um **Padrão Strategy/Registry tipado (`MetricRegistry`)**, onde cada métrica é uma unidade isolada, testável e registrada sob um identificador tipado.
- Um único esquema `AnalyticsFilter` (Pydantic) centraliza os filtros reutilizáveis (período, contas, categorias, status).
- Dois endpoints consomem o mesmo registro:
  - `POST /api/dashboards/widgets/{id}/data`: lê a configuração persistida do widget e aplica eventuais filtros temporários da tela.
  - `POST /api/analytics/preview`: valida e executa a pré-visualização durante a criação/edição de um widget antes de salvar.

### 2.6. UX de Dashboards (Modo Travado vs. Modo Edição)
O `GridStack.js` inicia **travado por padrão** no uso diário (evitando arrastes acidentais ao interagir com gráficos) e habilita arrastar/redimensionar/adicionar/remover widgets ao ativar o **Modo Edição**.

### 2.7. Execução Zero-Config para Usuários do GitHub
Para garantir que quem baixar o repositório não precise configurar variáveis de ambiente nem gerenciar dois servidores manualmente:
- O sistema funciona sem arquivo `.env` obrigatório, assumindo padrões locais seguros (`data/finance.db`, `127.0.0.1:8000`).
- Em modo de uso final (via futuro `iniciar.bat`), o script verifica pré-requisitos, solicita autorização explícita antes de baixar/instalar dependências ausentes, aplica migrações Alembic automaticamente e o **FastAPI serve tanto a API (`/api/*`) quanto o build estático (`frontend/dist`) em uma única porta**, abrindo o navegador automaticamente.
- Em desenvolvimento ativo, utiliza-se Vite dev server com hot reload + proxy `/api` para o Uvicorn.

---

## 3. Consequências e Compromissos

- **Positivas:** zero custo de infraestrutura, privacidade total dos dados, backup simples por arquivo único (`sqlite3.Connection.backup()`), alta extensibilidade de métricas e widgets sem quebrar código existente.
- **Atenções necessárias:** manter `GridStack.js` sincronizado com o estado reativo do Pinia (delegando ao GridStack apenas coordenadas de grade e usando `ResizeObserver` com debounce para `chart.resize()` do ECharts) e evoluir o schema financeiro apenas via migrações Alembic aditivas.
