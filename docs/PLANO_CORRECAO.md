# Plano de Correção — Bamboo One ERP (Entrega Final 05/12)

Objetivo: cumprir o checklist da entrega final (sistema completo, IA/otimização integrada, código no GitHub, banco + instalação, documentação técnica, manual, evidências de testes, feedbacks das Sprints) **sem quebrar o que já funciona**.

---

## 0. Regras gerais (valem para TODAS as tarefas)

1. Trabalhar no branch `feat/entrega-final`. **1 commit por tarefa**, mensagem `T<n>: <resumo>`.
2. Não alterar o formato das respostas das rotas existentes — apenas **acrescentar** campos.
3. Não renomear rotas, tabelas ou colunas existentes. Colunas novas devem ter valor padrão (o banco SQLite já existe; `create_all` não altera tabelas existentes — se adicionar coluna, apagar `backend/crm_bamboo.db` e deixar o seed recriar).
4. Rodar os testes **fora do OneDrive** (o SQLite dá `disk I/O error` dentro dele): copiar `backend/` para uma pasta local (ex.: `C:\temp\be`), apagar `crm_bamboo.db` e rodar `python -m pytest -q tests/`.
5. **Definição de Pronto (DoD) comum a todas as tarefas:**
   - [ ] `python -m pytest -q tests/` → 100% passando (nenhum teste antigo removido sem justificativa no commit).
   - [ ] `cd frontend && npm run build` → sem erros de TypeScript.
   - [ ] Sistema sobe com `scripts\start_all.bat` e o login funciona.
   - [ ] Commit feito no branch.

**Estado atual (baseline, 03/12):** 21 testes passando; build do frontend OK.

---

## FASE 1 — IA e Processamento (Tópicos Avançados) · Prioridade ALTA

### T1. Assistente com Gemini real (Tool Calling)
**Problema:** o assistente só procura palavras-chave; não usa IA.
**Arquivos:**
- `backend/src/config/settings.py` → adicionar `GEMINI_API_KEY: str = ""` e `GEMINI_MODEL: str = "gemini-2.5-flash"`.
- `backend/src/modules/ai_agent/infrastructure/clients/gemini_client.py` (novo).
- `backend/src/modules/ai_agent/application/tools/agent_tools.py` (novo).
- `backend/src/modules/ai_agent/presentation/routes/ai_routes.py`.
- `.env.example`, `docker-compose.yml` → `GEMINI_MODEL`.

**Passos:**
1. Criar as ferramentas (funções Python async) que o Gemini pode chamar:
   - `calcular_carga_3d(veiculo: "toco"|"truck"|"carreta", itens: lista)` → `PackingService.calculate_packing_async`.
   - `comparar_frota(itens)` → `PackingService.calculate_fleet_parallel_async`.
   - `consultar_estoque(sku: opcional)` → lê `StockBalanceORM`.
   - `resumo_financeiro()` → mesma agregação de `/finance/summary`.
   - `listar_vendas(limite=10)` → lê `SalesOrderORM`.
2. No cliente Gemini (lib `google-genai`, já no requirements): enviar o prompt + declarações das ferramentas; executar a ferramenta pedida pelo modelo; devolver o resultado ao modelo para gerar a resposta final em português.
3. Na rota `/api/v1/ai/chat`: se `GEMINI_API_KEY` vazia **ou** exceção na chamada → usar a lógica atual (palavras-chave) como fallback.
4. Acrescentar o campo `engine: "gemini" | "regras"` na resposta. Manter `reply`, `tool_called`, `tool_parameters`, `tool_result`.
5. Ferramentas que leem dados devem respeitar o perfil do usuário (ex.: `resumo_financeiro` só para ADMIN/FINANCEIRO; caso contrário retornar "sem permissão").
6. No frontend (`App.tsx`, painel do assistente): exibir um selo "Gemini" ou "Regras" em cada resposta.

**Critérios de conclusão:**
- [ ] Com `GEMINI_API_KEY` preenchida, a pergunta "Quantas caixas cabem na carreta?" retorna `engine="gemini"` e `tool_called="calcular_carga_3d"`.
- [ ] Com a chave vazia, a mesma pergunta retorna `engine="regras"` e a resposta antiga (sistema não quebra).
- [ ] Usuário VENDAS perguntando o resumo financeiro recebe resposta de "sem permissão".
- [ ] Teste novo `tests/unit/test_ai_gemini.py` com o cliente Gemini **mockado** (sem internet) cobrindo: chamada de ferramenta, fallback sem chave, fallback com exceção, bloqueio por perfil.
- [ ] A chave **não** aparece em nenhum arquivo versionado.
- [ ] DoD comum.

---

### T2. Comparar frota + benchmark do paralelismo
**Problema:** o paralelismo existe só na API; não aparece na tela nem há números medidos.
**Arquivos:** `logistics/presentation/routes/logistics_routes.py`, `logistics/domain/services/packing_service.py`, `App.tsx`.

**Passos:**
1. Criar `POST /api/v1/logistics/benchmark` (perfil LOGISTICA/ADMIN), corpo `{items, repeticoes: int = 2 (1..10)}`:
   - executa as simulações da frota em sequência (`calculate_packing` direto) e mede o tempo;
   - executa as mesmas em paralelo (`asyncio.gather` + `calculate_packing_async`) e mede;
   - retorna `{sequential_s, parallel_s, speedup, workers, cpu_count, simulations, engine}`.
2. Na tela do Otimizador: botão **"Comparar frota (paralelo)"** que chama `/pack-fleet-parallel` e `/benchmark` e mostra:
   - tabela com os 3 veículos (ocupação %, peso, volumes alocados, viável sim/não);
   - destaque no veículo recomendado;
   - card "Sequencial X s · Paralelo Y s · Ganho Z×".

**Critérios de conclusão:**
- [ ] `/benchmark` retorna os 7 campos; `speedup > 0`; `simulations = 3 × repeticoes`.
- [ ] `repeticoes = 50` → erro 422 (proteção contra abuso).
- [ ] VENDAS chamando `/benchmark` → 403.
- [ ] Na tela, o botão mostra os 3 veículos e o ganho.
- [ ] Teste novo cobrindo 200 / 403 / 422.
- [ ] DoD comum.

---

### T3. Otimizador 3D editável
**Problema:** a carga do otimizador é fixa (24/8/12).
**Arquivo:** `App.tsx` (seção `activePage === 'optimizer'` e `handleCalculatePacking`).

**Passos:**
1. Listar os produtos cadastrados (`products`) com campo de quantidade (0 = não incluir).
2. Converter cada produto selecionado em item `{name, quantity, length_m, width_m, height_m, weight_kg}`.
3. Enviar a lista para `/pack-simulation` e também para "Comparar frota" (T2).
4. Botão "Usar carga de exemplo" que preenche os 3 itens atuais.
5. Se nenhum item for selecionado, desabilitar o botão de calcular com aviso.

**Critérios de conclusão:**
- [ ] Cadastrar um produto novo → ele aparece no otimizador → calcular inclui o produto no resultado.
- [ ] Sem itens selecionados, o botão fica desabilitado.
- [ ] "Usar carga de exemplo" reproduz o resultado de hoje.
- [ ] DoD comum.

---

### T4. GPU (CUDA) — OPCIONAL
**Fazer apenas se alguém da equipe tiver placa NVIDIA.**
**Arquivos:** `logistics/domain/services/accelerator.py` (novo), `packing_service.py`, `requirements.txt` (CuPy como opcional, comentado).

**Passos:**
1. `accelerator.py`: tenta `import cupy as xp`; se falhar, `import numpy as xp`. Expõe `BACKEND = "gpu"|"cpu"`.
2. Função `pre_filtro_frota(itens, veiculos)`: calcula em lote (vetorizado) volume e peso totais e descarta veículos que não comportam a carga, antes da cubagem.
3. Usar o pré-filtro em `calculate_fleet_parallel_async`; o `/benchmark` passa a informar `engine` (`gpu`/`cpu`).

**Critérios de conclusão:**
- [ ] Sem CuPy instalado, tudo funciona e `engine="cpu"`.
- [ ] Com CuPy + NVIDIA, `engine="gpu"` e o tempo é registrado no relatório (T15).
- [ ] Teste do pré-filtro com NumPy (descarta veículo pequeno demais).
- [ ] **Se não houver GPU:** seção no README "Por que paralelismo em CPU" explicando a escolha (cubagem py3dbp é sequencial por natureza; paralelismo por veículo em múltiplos processos).
- [ ] DoD comum.

---

## FASE 2 — Funcionalidades prometidas · Prioridade ALTA/MÉDIA

### T5. Venda integrada ao estoque e financeiro (ALTA)
**Arquivo:** `backend/src/modules/crm/presentation/routes/sales_routes.py`.

**Passos:**
1. Ao criar a venda, na **mesma transação**:
   - para cada item: localizar `StockBalanceORM` pelo SKU; exigir `quantity_available >= quantidade`; mover de `available` para `reserved` (usar o mesmo `_stock_lock`/`with_for_update` do módulo de estoque);
   - criar `FinancialEntryORM(entry_type="RECEBER", description="Venda <nº>", entity_name=cliente, category="Vendas", amount=total, status="Pendente")`.
2. Saldo insuficiente → HTTP 400 "Saldo insuficiente para o SKU X" e **nada** é gravado.
3. Antes de implementar: verificar se algum teste atual cria venda de SKU sem saldo; se sim, criar saldo no teste antes.

**Critérios de conclusão:**
- [ ] Venda de 5 un. do BAM-0082 → disponível cai 5, reservado sobe 5, aparece 1 título RECEBER com o valor da venda.
- [ ] Venda acima do saldo → 400 e nenhum registro novo (venda, estoque e financeiro inalterados).
- [ ] Testes novos para os dois casos.
- [ ] DoD comum.

### T6. Compra integrada (ALTA)
**Arquivo:** `compras/presentation/routes/compras_routes.py`.

**Passos:**
1. Ao criar a compra: gerar `FinancialEntryORM(entry_type="PAGAR", category="Compras", amount=total, status="Pendente")`.
2. Criar `PATCH /api/v1/purchases/{id}/status` (COMPRAS/ADMIN) com status válidos: `Aberto`, `Aprovado`, `Recebido`, `Cancelado`.
3. Ao mudar para `Recebido` (uma única vez): dar **Entrada** no estoque de cada item no depósito "CD Principal" e registrar `StockMovementORM`.
4. Não permitir sair de `Recebido` ou `Cancelado` (400).

**Critérios de conclusão:**
- [ ] Criar compra → 1 título PAGAR gerado.
- [ ] Mudar para `Recebido` → saldo do SKU aumenta pela quantidade da compra; repetir a chamada → 400 (sem entrada duplicada).
- [ ] Status inválido → 422; perfil VENDAS → 403.
- [ ] Testes novos.
- [ ] DoD comum.

### T7. Mudança de status nos módulos (MÉDIA)
**Arquivos:** rotas de `importacoes`, `producao_expedicao`, `crm` (vendas), `financeiro`; `App.tsx`.

| Rota nova | Perfis | Status válidos |
| --- | --- | --- |
| `PATCH /imports/{id}/status` | COMPRAS, LOGISTICA | Em trânsito, No porto, Desembaraçado, Recebido |
| `PATCH /deliveries/{id}/status` | LOGISTICA | Pendente, Carga pronta, Em rota, Entregue |
| `PATCH /sales/{id}/status` | VENDAS | Em separação, Expedido, Entregue, Cancelado |
| `PATCH /finance/{id}/status` | FINANCEIRO | Pendente, Pago, Recebido, Cancelado |

- Venda `Cancelado` → devolve o reservado para disponível e cancela o título RECEBER.
- Na tela: o selo de status vira um `<select>` para quem tem permissão; para os outros continua só leitura.

**Critérios de conclusão:**
- [ ] As 4 rotas aceitam status válido (200), rejeitam inválido (422) e perfil errado (403).
- [ ] Título marcado como `Pago`/`Recebido` sai do total em aberto do `/finance/summary`.
- [ ] Cancelar venda devolve o estoque reservado.
- [ ] Na tela, mudar o status atualiza a tabela sem recarregar a página.
- [ ] Testes novos.
- [ ] DoD comum.

### T8. Correções do estoque (MÉDIA)
**Arquivos:** `estoque/presentation/routes/estoque_routes.py`, modal de movimentação em `App.tsx`.

**Passos:**
1. `Ajuste`: aceitar quantidade negativa (ex.: -3); demais tipos continuam exigindo > 0. Ajuste negativo não pode deixar saldo < 0 (400).
2. `Transferência`: campo novo `destination_warehouse` (obrigatório nesse tipo, diferente da origem); debita a origem e credita o destino na mesma transação.
3. No modal: mostrar o campo "Depósito destino" só quando o tipo for Transferência; permitir negativo só em Ajuste.

**Critérios de conclusão:**
- [ ] Ajuste -3 → saldo cai 3; ajuste que deixaria negativo → 400.
- [ ] Transferência de 10 do "CD Principal" para "CD Recife" → origem -10, destino +10.
- [ ] Transferência sem destino ou com destino = origem → 422/400.
- [ ] Teste de concorrência existente continua passando.
- [ ] Testes novos.
- [ ] DoD comum.

### T9. Busca e Visão geral com dados reais (MÉDIA)
**Arquivo:** `App.tsx`.

**Passos:**
1. Busca do topo: estado `searchTerm`; filtrar (sem chamar a API) produtos, clientes, compras, importações, vendas e entregas já carregados, por SKU, nome, nº de documento, BL ou cliente. Mostrar até 8 resultados numa lista; clicar leva ao módulo correspondente.
2. Tabela "Atenção Operacional": trocar as 3 linhas fixas pelas 5 operações mais recentes reais (vendas, importações, entregas) com status diferente de concluído.

**Critérios de conclusão:**
- [ ] Digitar "BAM-0082" mostra o produto e o saldo; digitar "Atlântico" mostra a venda e a entrega.
- [ ] Busca vazia não mostra a lista; sem resultado mostra "Nenhum resultado".
- [ ] Criar uma venda nova → ela aparece na Visão geral.
- [ ] Nenhum texto fixo de documento (`VEN-2026-0081` etc.) sobra no código da Visão geral.
- [ ] DoD comum.

### T10. Relatórios reais (MÉDIA)
**Arquivos:** `backend/src/modules/reports/presentation/routes/reports_routes.py` (novo), registrar em `main.py`; `App.tsx` (página Relatórios).

**Passos:**
1. Rotas que retornam CSV (`text/csv`, `Content-Disposition: attachment`):
   - `GET /api/v1/reports/stock.csv` (LOGISTICA, COMPRAS, VENDAS)
   - `GET /api/v1/reports/finance.csv` (FINANCEIRO)
   - `GET /api/v1/reports/sales.csv` (VENDAS, FINANCEIRO)
   - `GET /api/v1/reports/fleet.csv` (LOGISTICA) — ocupação de cada veículo para a carga de exemplo.
2. Página Relatórios: botão de download para cada relatório que o perfil pode ver + card com o último benchmark (T2).

**Critérios de conclusão:**
- [ ] Cada CSV abre no Excel com cabeçalho e uma linha por registro (separador `;`, UTF-8 com BOM para acentos).
- [ ] Perfil sem permissão → 403 e o botão não aparece.
- [ ] Testes novos (200 + conteúdo começa pelo cabeçalho / 403).
- [ ] DoD comum.

---

## FASE 3 — Segurança e Permissões · Prioridade ALTA

### T11. Cadastro de usuários só por Admin
**Arquivo:** `auth/presentation/routes/auth_routes.py` (`register`).

**Passos:**
1. Exigir `require_roles(["ADMIN"])` para qualquer perfil.
2. Ajustar testes que registram usuário sem login (`test_auth_rbac.py`, `test_security_and_parallelism.py`) para usar token de Admin — **mantendo** o teste de que anônimo é bloqueado.

**Critérios de conclusão:**
- [ ] Sem token → 401; token VENDAS → 403; token ADMIN → 201.
- [ ] DoD comum.

### T12. Botões alinhados às permissões da API
**Arquivo:** `App.tsx` (+ rotas se optar por liberar).

| Tela | Hoje | Ajuste |
| --- | --- | --- |
| Estoque → "+ Registrar Movimentação" | aparece para COMPRAS, API recusa | mostrar só para LOGISTICA (`hasRole('LOGISTICA')`) |
| Importações → "+ Nova Importação" | some para LOGISTICA, API permite | `hasRole('COMPRAS','LOGISTICA')` |
| Produtos → "+ Novo Produto" | some para VENDAS, API permite | `hasRole('COMPRAS','LOGISTICA','VENDAS')` |

**Critérios de conclusão:**
- [ ] Para cada perfil (5), todo botão visível executa a ação com sucesso (nenhum 403 ao clicar).
- [ ] Tabela acima conferida manualmente e registrada no relatório de testes (T15).
- [ ] DoD comum.

### T13. Usuários de demonstração Compras e Financeiro
**Arquivos:** `backend/src/main.py` (`seed_initial_data`), tela de login em `App.tsx`.

**Passos:**
1. Seed: `compras@bamboo.com` / `compras123` (COMPRAS) e `financeiro@bamboo.com` / `financeiro123` (FINANCEIRO). O seed deve checar cada e-mail individualmente (hoje só checa o admin).
2. Tela de login: 5 botões de acesso rápido.

**Critérios de conclusão:**
- [ ] Banco novo → login funciona com os 5 perfis.
- [ ] Banco antigo (que já tinha admin) → os 2 usuários novos são criados no próximo start.
- [ ] DoD comum.

---

## FASE 4 — Evidências e Documentação · Prioridade ALTA

### T14. Testes novos
Garantir que existam testes para T1, T2, T5–T11 e T13, cada um com caso positivo e negativo (401/403/400/422).

**Critérios de conclusão:**
- [ ] Total de testes ≥ 40, todos passando.
- [ ] Cobertura (`pytest --cov=src`) ≥ 70%.

### T15. Relatório de testes — `docs/RELATORIO_TESTES.md`
**Conteúdo obrigatório:**
1. Data, máquina (CPU, núcleos, GPU se houver), versões de Python/Node.
2. Saída completa de `python -m pytest -v --cov=src --cov-report=term-missing`.
3. Tabela: arquivo de teste · o que valida · tipo (positivo/negativo/concorrência/segurança) · resultado.
4. Benchmark: sequencial × paralelo (× GPU) com tempos e ganho.
5. Checklist manual da T12 (botões × perfis) e teste E2E da Fase 5.
6. Prints das telas principais em `docs/evidencias/` (login, otimizador, comparar frota, assistente Gemini, relatório CSV).

Atualizar ou remover `docs/RELATORIO_AUDITORIA_LIVRO.md` (cita 15 testes).

**Critérios de conclusão:**
- [ ] Arquivo existe com as 6 seções; números batem com a última execução real.
- [ ] Pelo menos 5 prints em `docs/evidencias/`.

### T16. Documentação atualizada
| Arquivo | O que atualizar |
| --- | --- |
| `README.md` | O que `start_all.bat` faz hoje (Docker); porta 5434 do Postgres; configurar `GEMINI_API_KEY`; 5 usuários de demonstração; nº de testes; link para o relatório de testes e o guia |
| `.env.example` | `GEMINI_MODEL`; corrigir porta da `DATABASE_URL` (comentário explicando 5432 no container × 5434 no host) |
| `docs/API_SPECIFICATION.md` | Todas as rotas novas (benchmark, PATCH status, reports) |
| `docs/ARCHITECTURE.md` | Módulo de IA (Gemini + ferramentas + fallback); seção **"Integração Fábrica de Software × Tópicos Avançados"** |
| `docs/SECURITY_RBAC.md` | Matriz atualizada (register só Admin; perfis Compras/Financeiro com usuários) |
| `docs/GUIA_DO_USUARIO.md` | Perfis novos, mudança de status, comparar frota, otimizador editável, busca, relatórios, assistente Gemini; remover da seção 7 o que foi corrigido |

**Critérios de conclusão:**
- [ ] Nenhuma informação dos docs contradiz o código (conferir rotas com `/docs` do FastAPI).
- [ ] Seguindo só o README, uma pessoa nova consegue subir o sistema.

### T17. Feedbacks das Sprints
**Passos:** listar cada feedback recebido numa tabela em `docs/RELATORIO_TESTES.md` (ou `docs/FEEDBACKS_SPRINTS.md`): feedback · o que foi feito · commit.

**Critérios de conclusão:**
- [ ] Todo feedback tem ação e commit correspondente (ou justificativa).

---

## FASE 5 — Validação final (sábado 05/12)

1. `docker compose down -v && docker compose up --build` (banco zerado).
2. Roteiro E2E manual, registrando no relatório:
   - [ ] Login com os 5 perfis.
   - [ ] Admin: criar produto, cliente, veículo; excluir um deles.
   - [ ] Compras: criar compra → título PAGAR → marcar Recebido → estoque sobe.
   - [ ] Vendas: criar venda → estoque reservado + título RECEBER.
   - [ ] Logística: movimentar estoque (Ajuste negativo, Transferência), criar entrega, mudar status, otimizador com produto novo, comparar frota.
   - [ ] Financeiro: marcar título como Pago e conferir o resumo.
   - [ ] Assistente: pergunta respondida com selo "Gemini".
   - [ ] Relatórios: baixar os CSVs.
3. Testes + build + cobertura.
4. Merge `feat/entrega-final` → `main`, tag `v1.0-final`, `git push --tags`.

**Critérios de conclusão da entrega:**
- [ ] Todos os itens acima marcados.
- [ ] GitHub com a tag `v1.0-final` e README atualizado.
- [ ] Repositório sem chaves/senhas reais.

---

## Ordem e prioridade

| Ordem | Tarefas | Quando |
| --- | --- | --- |
| 1 | T1, T2, T11, T13 | Quinta |
| 2 | T5, T6, T12, T3 | Sexta manhã |
| 3 | T7, T8, T9, T10 | Sexta tarde |
| 4 | T14, T15, T16, T17 | Sexta noite |
| 5 | Fase 5 | Sábado |
| — | T4 (GPU) | Só se houver NVIDIA e sobrar tempo |

**Mínimo obrigatório se o tempo apertar:** T1, T2, T5, T11, T13, T15, T16.

## Como pedir ao Gemini
Uma tarefa por vez, no formato:
> "Implemente a tarefa T<n> do arquivo `docs/PLANO_CORRECAO.md`. Siga as Regras gerais (seção 0). Arquivos envolvidos: <colar os arquivos>. Ao terminar, mostre como cada critério de conclusão foi atendido."

Não peça várias tarefas juntas — o `App.tsx` tem 126 KB e edições grandes tendem a quebrá-lo.
