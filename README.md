# Artechne Organizze

Aplicação web modular para gestão financeira pessoal com **SQLite local**, **dashboards personalizáveis** (`GridStack.js` + `Apache ECharts`), **backup/restauração integrados** e suporte a dois modos de execução a partir do mesmo código-fonte:

1. **Execução local no Windows (1 clique):** ideal para uso privativo direto na sua máquina após baixar do GitHub, sem login obrigatório.
2. **Implantação privada em VPS via Docker/Coolify + Cloudflare:** com autenticação obrigatória por cookie `HttpOnly`, volume persistente e worker único para integridade do SQLite WAL.

---

## Funcionalidades Disponíveis (v0.4.0)

- **Workspace em Página Única:** navegação superior horizontal sem barra lateral esquerda, alternando entre *Visão Geral*, *Salário, Gastos & Previsão*, *Cartões & Faturas* e *Lançamentos* com preservação de estado entre abas (`KeepAlive`) e gavetas deslizantes (`Contas`, `Categorias`, `Backups`).
- **Cartões de Crédito, Parcelamentos e Faturas estilo Nubank:** cadastro de cartões com cor personalizada, limite, dia de fechamento e vencimento; barra segmentada de limite; lançamento de compras à vista ou parceladas (`Nx`) informando **Valor Total** ou **Valor da Parcela**; gráfico interativo de evolução de faturas (pagas, atual aberta, fechada e parcelas futuras) e quitação de fatura debitando a conta uma única vez sem dupla contagem.
- **Salário, Faturamentos e Previsão de Investimentos:** cadastro e edição de salário (com dia fixo, N-ésimo dia útil ou em aberto para preencher quando cair), lançamentos de faturamentos externos, gastos mensais (valor, dia do desconto, natureza fixa/variável e boleto/débito vs. cartão de crédito) com seletor completo de 18 cores nomeadas + seletor livre, cálculo automático de quanto guardar ao receber o salário (integrado às faturas reais em aberto) e projeção de gastos e investimentos em 6 meses.
- **Dashboards Personalizáveis:** múltiplos painéis, Modo Travado por padrão e Modo Edição para arrastar/redimensionar cards com GridStack.js, editor visual com pré-visualização ao vivo, filtros globais do painel e filtros rápidos por widget.
- **Indicadores e Gráficos (`MetricRegistry`):** 16 métricas registradas, incluindo Saldo Total, Resumo de Receitas e Despesas, Taxa de Poupança (%), Comparação com Período Anterior, Reserva do Próximo Salário, Destino do Salário por Cor, Previsão Fixos vs Cartão vs Investimento, Previsão de 6 Meses, Faturas de Cartão por Ciclo e Limite Utilizado por Cartão.
- **Núcleo Financeiro:** Contas (corrente, carteira, poupança e investimentos), Categorias e Subcategorias (2 níveis), Lançamentos e Transferências atômicas entre contas em centavos inteiros (`INTEGER`).
- **Backups e Restauração SQLite:** criação de snapshots consistentes a quente (`WAL`), hash SHA-256, download `.db`, restauração via arquivo ou upload com verificação `PRAGMA integrity_check` e snapshot automático `pre_restore`.
- **Segurança em Produção:** autenticação via `PBKDF2-HMAC-SHA256` e cookie `HttpOnly` assinado, proteção contra força bruta no login e bloqueio de inicialização (*fail-closed*) em `ORGANIZZE_ENV=production`.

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
- Configure `ORGANIZZE_ENV=production`, `ORGANIZZE_SECRET_KEY`, `ORGANIZZE_ADMIN_USERNAME`, `ORGANIZZE_ADMIN_PASSWORD_HASH` (ou `ORGANIZZE_ADMIN_PASSWORD`) e `ORGANIZZE_CORS_ORIGINS` com base em [.env.example](./.env.example).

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
