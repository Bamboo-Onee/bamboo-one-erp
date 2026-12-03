# Feedbacks das Sprints e Rastreabilidade — Bamboo One ERP

Este documento registra os feedbacks das Sprints e os apontamentos da auditoria técnica pré-entrega (`docs/PLANO_CORRECAO.md` e `docs/PLANO_CORRECAO_2.md`), detalhando a ação executada e o respectivo commit ou status no branch `feat/entrega-final`.

---

## 1. Feedbacks das Sprints (professores)

| Sprint | Data | Feedback recebido | Ação tomada | Commit / Arquivo |
| :--- | :--- | :--- | :--- | :--- |
| **Sprints 1–N** | — | *Nenhum texto literal de feedback dos professores foi fornecido nesta sessão (pendente preenchimento pela equipe antes da entrega final, sem citação inventada).* | Estrutura da tabela preparada para registro literal pela equipe. | [`docs/FEEDBACKS_SPRINTS.md`](FEEDBACKS_SPRINTS.md) |

---

## 2. Auditoria técnica pré-entrega

| ID | Feedback / Ponto Levantado | O que foi feito | Commit / Status |
| :--- | :--- | :--- | :--- |
| **T1** | Assistente de IA usava apenas palavras-chave fixas | Implementado cliente Gemini (`google-genai`) com 5 ferramentas assíncronas (`calcular_carga_3d`, `comparar_frota`, `consultar_estoque`, `resumo_financeiro`, `listar_vendas`), validação RBAC, campo `engine` (`"gemini"` \| `"regras"`), fallback determinístico e selo visual na UI | `98f839d` (Backend) + Concluído (C5) |
| **T2** | Paralelismo existia só na API, sem métricas medidas | Criado `POST /api/v1/logistics/benchmark` (aquecido com `25ad5e1`, `repeticoes=5`, `warmup=True`, `speedup` 2,58×–3,61×) + botão "Comparar frota (paralelo)" na UI | `fab0cfe`, `25ad5e1` (Backend) + Concluído (C5) |
| **T3** | Otimizador 3D usava carga fixa (24/8/12) | Adicionada seleção editável de produtos cadastrados com quantidade e botão "Usar carga de exemplo" em `App.tsx` | Concluído (C5) |
| **T4** | Explicar paralelismo em CPU e pré-filtro vetorial | Criado `accelerator.py` com pré-filtro vetorial `pre_filtro_frota` (NumPy CPU com fallback automático para CuPy/GPU) e seção "Por que paralelismo em CPU" no `README.md` | `edd1a17` + Concluído (C5) |
| **T5** | Venda não reservava estoque nem gerava Contas a Receber | `POST /api/v1/sales` reserva saldo (`available` → `reserved`) com lock transacional e cria `FinancialEntryORM(RECEBER)` na mesma transação | `9a79974` |
| **T6** | Compra não gerava Contas a Pagar nem alimentava estoque | `POST /api/v1/purchases` gera `FinancialEntryORM(PAGAR)` e `PATCH /api/v1/purchases/{id}/status` credita o estoque no `CD Principal` ao mudar para `Recebido` (sem duplicidade) | `75d6bf2` |
| **T7** | Status de pedidos, importações, entregas e títulos não mudavam | Criados endpoints `PATCH /{id}/status` em `purchases`, `imports`, `deliveries`, `sales` (com estorno ao cancelar) e `finance`, além de `<select>` inline na UI | `7fd4e25` (Backend) + Concluído (C5) |
| **T8** | Estoque: Ajuste não aceitava negativo e Transferência não creditava destino | `POST /api/v1/stock/movements` aceita ajuste negativo (validando saldo `>= 0`) e `destination_warehouse` obrigatório em `Transferência`, com campos condicionais no modal | `722412e` (Backend) + Concluído (C5) |
| **T9** | Busca global e Visão Geral com dados estáticos | Busca do topo filtrando em memória (até 8 resultados) e tabela "Atenção Operacional" alimentada por dados reais | Concluído (C5) |
| **T10** | Página de Relatórios era apenas informativa | Criados `GET /api/v1/reports/{stock,finance,sales,fleet}.csv` (UTF-8 BOM, `;`) e botões de download por perfil na UI | `f11fb04` (Backend) + Concluído (C5) |
| **T11** | `POST /api/v1/auth/register` aceitava cadastro aberto sem login | Restringido `POST /api/v1/auth/register` exclusivamente para `ADMIN` (`require_roles(["ADMIN"])`) | `d8b207b` |
| **T12** | Botões desalinhados com permissões da API | Alinhada visibilidade de `+ Registrar Movimentação` (`LOGISTICA`), `+ Nova Importação` (`COMPRAS`, `LOGISTICA`) e `+ Novo Produto` (`COMPRAS`, `LOGISTICA`, `VENDAS`) | Concluído (C5) |
| **T13** | Faltavam usuários de demonstração Compras e Financeiro | Seed atualizado com checagem individual por e-mail para os 5 perfis + 5 botões de acesso rápido no login | `df27f4c` (Backend) + Concluído (C5) |
| **T14** | Ampliar cobertura de testes para `>= 40` testes e `>= 70%` | Adicionados testes para T1, T2, T4–T11, T13 e `test_t14_coverage.py` (**43 passed**, **77% de cobertura**) | Concluído (C5) |
| **T15** | Relatório final de testes e evidências visuais | Criado `docs/RELATORIO_TESTES.md`, atualizado `docs/RELATORIO_AUDITORIA_LIVRO.md` e salvos 5 prints em `docs/evidencias/` | Concluído (C5) |
| **T16** | Documentação divergente do código e do Docker | Atualizados `README.md`, `.env.example`, `docker-compose.yml`, `API_SPECIFICATION.md`, `ARCHITECTURE.md`, `SECURITY_RBAC.md` e `GUIA_DO_USUARIO.md` (normalização CRLF/LF via `.gitattributes` em `432943d`) | `432943d` + Concluído (C5) |
| **T17** | Registrar tabela de feedbacks das Sprints | Criado `docs/FEEDBACKS_SPRINTS.md` com seções separadas para feedbacks de professores e auditoria técnica | Concluído (C5) |
