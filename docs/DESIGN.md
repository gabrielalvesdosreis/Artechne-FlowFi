# DESIGN.md — Sistema Visual Artechne Organizze

Este documento trava as decisões visuais e de ergonomia da interface para evitar improvisos, garantir consistência e eliminar padrões genéricos ("AI slop").

---

## 1. Direção Estética e Temperatura

* **Direção:** Papel Mineral Editorial (Tema Claro) alinhado à identidade visual da **Artechne**.
* **Temperatura:** estritamente **fria-neutra mineral** (compatível com o azul cobalto da marca). Nunca misturar cinzas amarelados/quentes com azul frio na mesma interface.
* **Proibições absolutas:**
  * Zero gradientes lineares, radiais ou de malha em fundos, botões, heróis ou cards.
  * Zero paletas padrão `slate-950` / `indigo-600` / `emerald-500` em fundos escuros.
  * Zero cartões com borda pesada em todo lugar: usar camadas tonais e divisórias finas (`1px` *hairline*) para agrupar conteúdo, reservando elevação real apenas onde houver agrupamento funcional.
  * Zero grades repetitivas de 3 cards idênticos lado a lado.

---

## 2. Paleta Exata (Tokens)

| Token CSS | Hex | Uso |
| :--- | :--- | :--- |
| `--bg-canvas` | `#F4F5F7` | Fundo principal do workspace (com granulação sutil `feTurbulence` em `0.045`) |
| `--bg-surface` | `#FFFFFF` | Superfícies elevadas (cards reais do dashboard, tabelas principais, modais) |
| `--bg-sidebar` | `#FAFBFD` | Barra lateral fixa |
| `--bg-subtle` | `#ECEDF1` | Campos de entrada, cabeçalhos de tabela e estados inativos |
| `--bg-hover` | `#E4E7EE` | Hover discreto de linhas e botões secundários |
| `--border-hairline` | `#DFE3EA` | Divisórias finas de `1px` entre seções |
| `--text-primary` | `#12151C` | Texto principal (nunca `#000000`) |
| `--text-secondary` | `#596070` | Subtítulos, rótulos e metadados |
| `--text-muted` | `#7B8292` | Placeholders e estados vazios |
| `--accent-primary` | `#1C3294` | **Única cor de destaque de UI** (extraída do `A` da logo Artechne) |
| `--accent-hover` | `#142573` | Hover de ação principal |
| `--accent-soft` | `rgba(28, 50, 148, 0.08)` | Fundo de item de navegação ativo e badges informativos |
| `--brand-secondary` | `#371A86` | Uso restrito ao `T` da marca vetorial `AT` (proibido em botões/cards) |

### Cores Semânticas Financeiras (somente em valores e tags discretas)
* **Receita / Entrada:** `#157A4B` (fundo sutil `rgba(21, 122, 75, 0.09)`)
* **Despesa / Saída:** `#B93131` (fundo sutil `rgba(185, 49, 49, 0.09)`)
* **Pendente / Atenção:** `#A16207` (fundo sutil `rgba(161, 98, 7, 0.10)`)
* **Transferência:** `#1C3294` (fundo sutil `rgba(28, 50, 148, 0.08)`)

---

## 3. Tipografia (100% Local via `@fontsource`)

* **Fonte de Interface e Títulos:** `Manrope` (`400`, `500`, `600`, `700`).
  * Banidas: `Inter`, `Roboto`, `Arial`, `Open Sans`, `Helvetica`.
  * Proibido itálico e pesos acima de `700` (nada de `font-extrabold` ou `font-black`).
* **Fonte de Valores, Datas e Hashes:** `Geist Mono Variable` com `font-variant-numeric: tabular-nums` obrigatório para alinhamento perfeito de colunas financeiras.

---

## 4. Geometria, Raios Concêntricos e Sombras

* **Fórmula concêntrica:** `raio externo = raio interno + distância (padding)`.
  * Cards / Modais: `16px` (`--radius-lg`) com padding `16px–20px` e botões/badges internos `8px` (`--radius-sm`).
  * Controles segmentados: caixa externa `12px` com `4px` de padding e opção interna `8px`.
  * Inputs e botões padrão: `8px`.
* **Sombras em camadas (cards elevados):** `0 1px 2px rgba(18, 21, 28, 0.04), 0 4px 12px rgba(18, 21, 28, 0.03)` em vez de bordas grossas.

---

## 5. Marca Oficial (`ArtechneLogo`)

* O monograma oficial `AT` é aplicado a partir do recorte transparente original em PNG (`frontend/src/assets/artechne-logo.png`, derivado da arte oficial da marca sem caixa opaca de fundo).
* Os favicons (`favicon-48x48.png`, `favicon-96x96.png`, `favicon-192x192.png`, `favicon.ico`, `apple-touch-icon.png`) e a imagem Open Graph (`og-artechne-organizze.png`) utilizam exatamente o mesmo recorte de origem.
* No cabeçalho e login em tema claro, a marca aparece diretamente sobre superfície mineral ou branca neutra mantendo contraste fiel com o azul `#1C3294` e roxo `#371A86`.

---

## 6. Escrita, Estados e Acessibilidade

* **Escrita direta:** sem travessões (`—`), sem exclamações artificiais, sem slogans genéricos. Use verbos diretos nos botões (`Criar conta`, `Registrar lançamento`, `Gerar backup`).
* **Estados completos:** toda tela e widget deve tratar carregamento, erro com tentativa de recarga e estado vazio acionável (botão ou caminho para a próxima ação).
* **Acessibilidade:**
  * Usar `h-dvh` / `min-h-dvh` (nunca `100vh` fixo).
  * `<header>`, `<nav>` e `<main>` como irmãos semânticos.
  * `:focus-visible` nítido de `2px` em `--accent-primary`.
  * Respeitar `@media (prefers-reduced-motion: reduce)` anulando transições/animações longas.
