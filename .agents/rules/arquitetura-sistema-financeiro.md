---
trigger: always_on
description: "Arquitetura, stack tecnológica, dashboards, banco de dados, ambiente local e processo de desenvolvimento do Sistema Financeiro Pessoal."
---

# Sistema Financeiro Pessoal — Regras do Projeto

## 1. Objetivo
Desenvolver uma aplicação web financeira pessoal, local, modular, leve e expansível.

## 2. Stack tecnológica pretendida

Frontend:
- Vue 3
- TypeScript
- Vite
- Pinia
- Tailwind CSS

Backend:
- Python
- FastAPI
- SQLAlchemy
- Pydantic

Banco de dados:
- SQLite

Visualização:
- Apache ECharts

Dashboards:
- GridStack.js ou alternativa compatível com Vue 3.

As tecnologias são preferências iniciais e devem ser avaliadas antes da implementação definitiva.

## 3. Arquitetura
- Priorizar monólito modular.
- Separar frontend, backend, banco e regras de negócio.
- Manter componentes independentes e reutilizáveis.
- Evitar dependências desnecessárias.
- Evitar microserviços.
- Evitar duplicação de lógica.

## 4. Dashboards e widgets
Os dashboards são uma das funcionalidades mais importantes.

O sistema deverá permitir:
- Criar múltiplos dashboards.
- Adicionar e remover widgets.
- Arrastar e redimensionar componentes.
- Configurar gráficos e indicadores.
- Aplicar filtros individuais.
- Salvar layouts e configurações.
- Atualizar widgets individualmente.
- Personalizar dashboards sem modificar código.

A arquitetura deverá permitir adicionar novos widgets sem reconstruir o sistema.

## 5. Desempenho
- Evitar carregamentos desnecessários.
- Utilizar consultas eficientes.
- Implementar carregamento sob demanda.
- Evitar renderizações desnecessárias.
- Processar dados no backend quando apropriado.
- Manter a interface responsiva.

## 6. Banco de dados
- Priorizar integridade dos dados.
- Organizar corretamente relacionamentos.
- Separar dados financeiros de configurações visuais.
- Preparar mecanismos de backup e restauração.
- Utilizar migrações para alterações estruturais.

## 7. Ambiente e Implantação
- Suporte a dois modos oficiais a partir do mesmo código-fonte:
  1. **Execução local no Windows (`FLOWFI_ENV=local`):** zero-config via `iniciar.bat`, dados em `data/`, sem login obrigatório.
  2. **Implantação privada em VPS Oracle via Docker/Coolify + Cloudflare DNS (`FLOWFI_ENV=production`):** autenticação obrigatória (*fail-closed*), cookies `HttpOnly` sobre HTTPS, volume persistente para banco SQLite e backups, e worker único (`--workers 1`) para consistência WAL. (Variáveis legadas `ORGANIZZE_*` permanecem aceitas como fallback.)
- Sem envio automático de informações financeiras para serviços externos ou agregadores bancários.
- Nunca utilizar emojis em documentação, commits, README ou textos da interface.

## 8. Processo de desenvolvimento
- Desenvolver uma etapa por vez.
- Preservar funcionalidades existentes.
- Documentar decisões arquiteturais.
- Testar alterações.
- Solicitar aprovação antes de mudanças estruturais importantes.
- Não implementar funcionalidades que não foram discutidas.
