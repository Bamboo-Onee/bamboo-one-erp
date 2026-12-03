# Plano de Correção 2 — Pós-auditoria (Bamboo One ERP)

Auditoria de 03/12 sobre o branch `feat/entrega-final`: **42 testes passando, 78% de cobertura, build OK.** Restam os itens abaixo.

## 0. Regras gerais

1. Continuar no branch `feat/entrega-final`. 1 commit por tarefa, mensagem `C<n>: <resumo>`.
2. Não alterar comportamento já aprovado na auditoria (T1, T3–T16).
3. Rodar testes fora do OneDrive (copiar `backend/` para `C:\temp\be`, apagar `crm_bamboo.db*`, `python -m pytest -q tests/`).
4. **DoD comum:** testes 100% passando (≥ 42) · `npm run build` sem erros · commit feito.

**Ordem obrigatória:** C1 → C2 → C3 → C4 → C5 → C6 (C1 precisa vir antes de qualquer commit novo).

---

## C1. Normalizar quebras de linha (CRLF/LF)
**Problema:** arquivos foram regravados com outra quebra de linha; o diff mostra ~3.400 linhas alteradas quando a mudança real é ~880.

**Passos:**
1. Criar `.gitattributes` na raiz:
   ```
   * text=auto eol=lf
   *.bat text eol=crlf
   *.png binary
   *.pdf binary
   *.db binary
   ```
2. `git add --renormalize .`
3. Conferir: `git diff --cached --stat` vs `git diff --cached --ignore-cr-at-eol --stat`.

**Critérios de conclusão:**
- [ ] `.gitattributes` versionado.
- [ ] Os dois comandos de stat do passo 3 mostram números iguais (ou diferença só em `.bat`).
- [ ] `scripts\start_all.bat` continua executando no Windows.
- [ ] DoD comum.

---

## C2. Corrigir o benchmark (paralelo mais lento que sequencial)
**Problema:** `/api/v1/logistics/benchmark` mede o tempo de criação do pool de processos junto com o cálculo → `speedup = 0.65×`.

**Arquivo:** `backend/src/modules/logistics/presentation/routes/logistics_routes.py` (função do benchmark).

**Passos:**
1. **Aquecer o pool antes de medir** (fora da cronometragem):
   ```python
   pool = PackingService.get_process_pool()
   workers = getattr(pool, "_max_workers", min(os.cpu_count() or 2, 4))
   await asyncio.gather(*(PackingService.calculate_packing_async(*a) for a in tasks_args[:workers]))
   ```
2. Mudar o padrão de `repeticoes` de 2 para **5** (limite 1..10 mantido).
3. Executar a parte sequencial com `await asyncio.to_thread(...)` (um único thread, em série) para não travar o event loop durante a medição.
4. Acrescentar ao retorno o campo `warmup: true` (somente acréscimo).
5. Teste novo em `test_logistics_benchmark.py`: chamar `/benchmark` 2× seguidas; a 2ª deve retornar `parallel_s < sequential_s` **quando `cpu_count >= 2`** (usar `pytest.skip` se a máquina tiver 1 núcleo).

**Critérios de conclusão:**
- [ ] Na máquina da equipe (≥ 4 núcleos), `speedup ≥ 1.3×` em 3 execuções seguidas.
- [ ] Testes antigos do benchmark (403 VENDAS, 422 repeticoes=50) continuam passando.
- [ ] Card na tela "Comparar frota" mostra ganho > 1×.
- [ ] DoD comum.

---

## C3. Atualizar evidências do benchmark
**Depende de:** C2.

**Arquivos:** `docs/RELATORIO_TESTES.md` (seção 4 e linha da seção 5), `docs/evidencias/comparar_frota.png`, `README.md` (seção "Por que paralelismo em CPU", se citar números).

**Passos:**
1. Rodar o benchmark 3× (repeticoes=5) e registrar tabela: execução · sequencial (s) · paralelo (s) · ganho · núcleos · workers.
2. Explicar em 2–3 linhas: por que a 1ª chamada é mais lenta (criação do pool) e por que o aquecimento é feito.
3. Nova captura de tela `comparar_frota.png` com ganho > 1×.
4. Rodar de novo `python -m pytest -v --cov=src` e atualizar a seção 2/3 do relatório (total de testes e cobertura reais).

**Critérios de conclusão:**
- [ ] Nenhuma ocorrência de `0.6492` em `docs/` ou `README.md` (`git grep 0.6492` vazio).
- [ ] Tabela com 3 execuções e ganho > 1×.
- [ ] Print novo no lugar do antigo.
- [ ] Números de testes/cobertura iguais à última execução real.

---

## C4. Corrigir `FEEDBACKS_SPRINTS.md`
**Problema:** o arquivo apresenta as tarefas do plano de correção como se fossem feedbacks das Sprints e tem itens "Em curso".

**Passos:**
1. Separar em 2 seções:
   - **"1. Feedbacks das Sprints (professores)"** — tabela: Sprint · data · feedback recebido (texto do professor) · ação tomada · commit/arquivo. **Preencher com os feedbacks reais** (fornecidos pela equipe).
   - **"2. Auditoria técnica pré-entrega"** — a tabela atual T1–T17, com o status final real.
2. Trocar todo "Em curso" pelo hash do commit final ou "Concluído".
3. Se algum feedback não foi atendido, registrar justificativa.

**Critérios de conclusão:**
- [ ] Seção 1 contém **somente** feedbacks reais dos professores (nenhum T1–T17 nela).
- [ ] `grep -i "em curso" docs/FEEDBACKS_SPRINTS.md` vazio.
- [ ] Todo item tem commit/arquivo ou justificativa.

---

## C5. Commitar o trabalho pendente
**Problema:** frontend (T3, T9, T12, selos/botões), `test_t14_coverage.py` e toda a documentação nova estão sem commit.

**Passos (commits separados, nesta ordem):**
1. `C5: frontend - otimizador editavel, busca, dashboard real, status, RBAC, relatorios` → `frontend/src/App.tsx`
2. `C5: testes de cobertura` → `backend/tests/unit/test_t14_coverage.py`
3. `C5: documentacao e evidencias` → `README.md`, `.env.example`, `docker-compose.yml`, `docs/*.md`, `docs/evidencias/`
4. Confirmar que `PLANO_CORRECAO.md` e este `PLANO_CORRECAO_2.md` entram no commit de docs (são evidência de processo).

**Critérios de conclusão:**
- [ ] `git status` limpo (exceto `crm_bamboo.db` se alterado localmente — **não** commitar banco modificado por testes).
- [ ] Nenhum `.env` real ou chave em commit (`git grep -nE "AIza[0-9A-Za-z_-]{20,}"` vazio).
- [ ] DoD comum.

---

## C6. Validação final E2E e publicação
**Depende de:** C1–C5.

**Passos:**
1. Liberar a porta 8000: `docker ps` → parar o container `agente_sof_api` (`docker stop agente_sof_api`) **ou** subir com `BACKEND_PORT=8001` no `.env`.
2. `docker compose down -v && docker compose up --build` (banco zerado).
3. Executar o roteiro E2E da Fase 5 do `PLANO_CORRECAO.md`:
   - [ ] Login com os 5 perfis.
   - [ ] Admin: criar produto, cliente, veículo; excluir um.
   - [ ] Compras: criar compra → título PAGAR → status Recebido → estoque sobe.
   - [ ] Vendas: criar venda → estoque reservado + título RECEBER; cancelar → estoque volta.
   - [ ] Logística: Ajuste negativo, Transferência, entrega + status, otimizador com produto novo, comparar frota (ganho > 1×).
   - [ ] Financeiro: marcar título Pago → resumo atualiza.
   - [ ] Assistente: resposta com selo **Gemini** (com `GEMINI_API_KEY` no `.env` local, não versionado).
   - [ ] Relatórios: baixar os 4 CSVs e abrir no Excel.
4. Registrar o resultado do roteiro (data, OK/falha por item) na seção 5 do `RELATORIO_TESTES.md` e commitar.
5. Publicar:
   ```bash
   git checkout main
   git merge --no-ff feat/entrega-final -m "Entrega final"
   git tag -a v1.0-final -m "Entrega final 05/12"
   git push origin main --tags
   ```

**Critérios de conclusão:**
- [ ] Todos os itens do roteiro marcados OK no relatório.
- [ ] GitHub: branch `main` atualizado e tag `v1.0-final` visível.
- [ ] Clone novo do repositório sobe seguindo só o README.

---

## Resumo

| Tarefa | Prioridade | Tempo estimado |
| --- | --- | --- |
| C1 Quebras de linha | Alta | 10 min |
| C2 Benchmark | **Crítica** | 30 min |
| C3 Evidências | Alta | 20 min |
| C4 Feedbacks reais | Alta (depende da equipe) | 20 min |
| C5 Commits | Alta | 10 min |
| C6 E2E + publicação | **Crítica** | 1 h |

**Como pedir ao Gemini:** "Implemente a tarefa C<n> do `docs/PLANO_CORRECAO_2.md`, seguindo a seção 0, e mostre como cada critério de conclusão foi atendido." Para C4, envie junto o texto dos feedbacks dos professores.
