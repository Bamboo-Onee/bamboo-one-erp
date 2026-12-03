# Relatório de Testes, Cobertura, Benchmark e Validação E2E — Bamboo One ERP

---

## 1. Ambiente e Data

| Item | Especificação |
| :--- | :--- |
| **Data da Execução** | `03/12/2026` |
| **Processador (CPU)** | `Intel(R) Core(TM) i7-4790 CPU @ 3.60GHz` (4 núcleos físicos, 8 threads/lógicos) |
| **Acelerador (GPU)** | Sem GPU NVIDIA/CUDA (`accelerator.py` em fallback automático `CPU / NumPy`, `engine: "cpu"`) |
| **Python** | `3.13.9` |
| **Node.js** | `v24.18.0` |
| **Frontend Build** | `tsc && vite build` — **OK** (`3.42s`, 0 erros TypeScript) |

---

## 2. Saída Completa do Pytest com Cobertura

Execução em ambiente local isolado (`C:\temp\be_c3`) com `python -m pytest -v --cov=src --cov-report=term-missing tests/`:

```text
============================= test session starts =============================
platform win32 -- Python 3.13.9, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\temp\be_c3
configfile: pyproject.toml
plugins: anyio-4.16.0, asyncio-1.5.0, cov-7.1.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collected 43 items

tests\unit\test_ai_gemini.py .....                                       [ 11%]
tests\unit\test_auth_rbac.py ...                                         [ 18%]
tests\unit\test_cadastros_api.py ..                                      [ 23%]
tests\unit\test_erp_integrations.py .....                                [ 34%]
tests\unit\test_full_modules.py ....                                     [ 44%]
tests\unit\test_health.py .                                              [ 46%]
tests\unit\test_logistics_benchmark.py .....                             [ 58%]
tests\unit\test_packing_service.py ..                                    [ 62%]
tests\unit\test_product_domain.py ....                                   [ 72%]
tests\unit\test_reports_csv.py ..                                        [ 76%]
tests\unit\test_security_and_parallelism.py .....                        [ 88%]
tests\unit\test_t14_coverage.py .....                                    [100%]

=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.13.9-final-0 _______________

Name                                                                            Stmts   Miss  Cover   Missing
-------------------------------------------------------------------------------------------------------------
src\__init__.py                                                                     0      0   100%
src\config\__init__.py                                                              0      0   100%
src\config\settings.py                                                             31      1    97%   53
src\core\__init__.py                                                                0      0   100%
src\core\database.py                                                               34      5    85%   29-34
src\core\models.py                                                                117      0   100%
src\core\security.py                                                               31      3    90%   16, 34-35
src\main.py                                                                        90     19    79%   103-104, 110-127
src\modules\__init__.py                                                             0      0   100%
src\modules\ai_agent\__init__.py                                                    0      0   100%
src\modules\ai_agent\application\__init__.py                                        0      0   100%
src\modules\ai_agent\application\tools\__init__.py                                  0      0   100%
src\modules\ai_agent\application\tools\agent_tools.py                              65      8    88%   48-51, 61, 83, 105, 164
src\modules\ai_agent\application\use_cases\__init__.py                              0      0   100%
src\modules\ai_agent\domain\__init__.py                                             0      0   100%
src\modules\ai_agent\infrastructure\__init__.py                                     0      0   100%
src\modules\ai_agent\infrastructure\clients\__init__.py                             0      0   100%
src\modules\ai_agent\infrastructure\clients\gemini_client.py                       42      7    83%   110, 112, 115-117, 148, 168
src\modules\ai_agent\presentation\__init__.py                                       0      0   100%
src\modules\ai_agent\presentation\routes\__init__.py                                0      0   100%
src\modules\ai_agent\presentation\routes\ai_routes.py                              66      1    98%   60
src\modules\ai_agent\presentation\schemas\__init__.py                               0      0   100%
src\modules\auth\presentation\routes\auth_routes.py                                98     24    76%   85-100, 129-149, 186-204, 235-236
src\modules\cadastros_mestres\__init__.py                                           0      0   100%
src\modules\cadastros_mestres\application\__init__.py                               0      0   100%
src\modules\cadastros_mestres\application\dtos\__init__.py                          0      0   100%
src\modules\cadastros_mestres\application\dtos\product_dto.py                      42      0   100%
src\modules\cadastros_mestres\application\facades\__init__.py                       0      0   100%
src\modules\cadastros_mestres\application\use_cases\__init__.py                     0      0   100%
src\modules\cadastros_mestres\application\use_cases\cadastros_use_cases.py         67     35    48%   25-53, 74, 106-125, 137-138, 162-182, 196-197
src\modules\cadastros_mestres\domain\__init__.py                                    0      0   100%
src\modules\cadastros_mestres\domain\entities\__init__.py                           0      0   100%
src\modules\cadastros_mestres\domain\entities\customer.py                          19      3    84%   20, 22, 24
src\modules\cadastros_mestres\domain\entities\product.py                           40      3    92%   48, 50, 52
src\modules\cadastros_mestres\domain\entities\vehicle.py                           23      3    87%   21, 23, 25
src\modules\cadastros_mestres\domain\repositories\__init__.py                       0      0   100%
src\modules\cadastros_mestres\domain\repositories\interfaces.py                     7      0   100%
src\modules\cadastros_mestres\domain\value_objects\__init__.py                      0      0   100%
src\modules\cadastros_mestres\infrastructure\__init__.py                            0      0   100%
src\modules\cadastros_mestres\infrastructure\models\__init__.py                     0      0   100%
src\modules\cadastros_mestres\infrastructure\models\orm_models.py                  40      0   100%
src\modules\cadastros_mestres\infrastructure\repositories\__init__.py               0      0   100%
src\modules\cadastros_mestres\infrastructure\repositories\sqlalchemy_repos.py      80     22    72%   62-63, 68-69, 74, 79, 110-111, 116-117, 120-122, 127, 160-161, 166-167, 170-172, 177
src\modules\cadastros_mestres\presentation\__init__.py                              0      0   100%
src\modules\cadastros_mestres\presentation\routes\__init__.py                       0      0   100%
src\modules\cadastros_mestres\presentation\routes\cadastros_routes.py              61     16    74%   37-38, 58-59, 74-75, 83-84, 95-96, 111-112, 120-121, 132-133
src\modules\cadastros_mestres\presentation\schemas\__init__.py                      0      0   100%
src\modules\compras\presentation\routes\compras_routes.py                          82     37    55%   58, 73-97, 116-171, 187-189
src\modules\crm\__init__.py                                                         0      0   100%
src\modules\crm\application\__init__.py                                             0      0   100%
src\modules\crm\application\dtos\__init__.py                                        0      0   100%
src\modules\crm\application\facades\__init__.py                                     0      0   100%
src\modules\crm\application\use_cases\__init__.py                                   0      0   100%
src\modules\crm\domain\__init__.py                                                  0      0   100%
src\modules\crm\domain\entities\__init__.py                                         0      0   100%
src\modules\crm\domain\repositories\__init__.py                                     0      0   100%
src\modules\crm\domain\value_objects\__init__.py                                    0      0   100%
src\modules\crm\infrastructure\__init__.py                                          0      0   100%
src\modules\crm\infrastructure\models\__init__.py                                   0      0   100%
src\modules\crm\infrastructure\repositories\__init__.py                             0      0   100%
src\modules\crm\presentation\__init__.py                                            0      0   100%
src\modules\crm\presentation\routes\__init__.py                                     0      0   100%
src\modules\crm\presentation\routes\sales_routes.py                               107     58    46%   54, 70-116, 136-173, 190-209
src\modules\crm\presentation\schemas\__init__.py                                    0      0   100%
src\modules\estoque\presentation\routes\estoque_routes.py                          97     41    58%   58, 96-170, 184-206
src\modules\financeiro\presentation\routes\finance_routes.py                       80     29    64%   67-68, 88-110, 139-146, 169-173
src\modules\importacoes\presentation\routes\importacoes_routes.py                  51     12    76%   57-58, 87-94, 115-117
src\modules\logistics\__init__.py                                                   0      0   100%
src\modules\logistics\application\__init__.py                                       0      0   100%
src\modules\logistics\application\dtos\__init__.py                                  0      0   100%
src\modules\logistics\application\facades\__init__.py                               0      0   100%
src\modules\logistics\application\use_cases\__init__.py                             0      0   100%
src\modules\logistics\domain\__init__.py                                            0      0   100%
src\modules\logistics\domain\entities\__init__.py                                   0      0   100%
src\modules\logistics\domain\repositories\__init__.py                               0      0   100%
src\modules\logistics\domain\services\__init__.py                                   0      0   100%
src\modules\logistics\domain\services\accelerator.py                               27      3    89%   10, 26, 29
src\modules\logistics\domain\services\packing_service.py                          104      9    91%   44-46, 145-146, 186-188, 263
src\modules\logistics\infrastructure\__init__.py                                    0      0   100%
src\modules\logistics\infrastructure\adapters\__init__.py                           0      0   100%
src\modules\logistics\infrastructure\models\__init__.py                             0      0   100%
src\modules\logistics\infrastructure\repositories\__init__.py                       0      0   100%
src\modules\logistics\presentation\__init__.py                                      0      0   100%
src\modules\logistics\presentation\routes\__init__.py                               0      0   100%
src\modules\logistics\presentation\routes\logistics_routes.py                      59      0   100%
src\modules\logistics\presentation\schemas\__init__.py                              0      0   100%
src\modules\producao_expedicao\presentation\routes\deliveries_routes.py            60     24    60%   50-51, 76-83, 100-119
src\modules\reports\__init__.py                                                     0      0   100%
src\modules\reports\presentation\__init__.py                                        0      0   100%
src\modules\reports\presentation\routes\__init__.py                                 0      0   100%
src\modules\reports\presentation\routes\reports_routes.py                          47      9    81%   48-60, 75-90, 105-117
src\modules\rh\presentation\routes\rh_routes.py                                    48     18    62%   49-56, 75-93
-------------------------------------------------------------------------------------------------------------
TOTAL                                                                            1715    390    77%
====================== 43 passed, 90 warnings in 16.69s =======================
```

---

## 3. Cobertura por Arquivo de Teste (43 Testes)

| Arquivo de Teste | Qtd. | O que valida | Tipo | Resultado |
| :--- | :---: | :--- | :--- | :---: |
| `tests/unit/test_ai_gemini.py` | 5 | Tool Calling Gemini mockado, fallback sem chave/exceção (`engine="regras"`) e bloqueio RBAC financeiro | Positivo / Negativo / Segurança | ✅ 5/5 |
| `tests/unit/test_auth_rbac.py` | 3 | Login JWT, criação de usuário restrita a `ADMIN`, bloqueio de anônimo/não-admin e seed dos 5 perfis | Positivo / Negativo / Segurança | ✅ 3/3 |
| `tests/unit/test_cadastros_api.py` | 2 | CRUD de produtos e regras de acesso em cadastros mestres | Positivo / Negativo | ✅ 2/2 |
| `tests/unit/test_erp_integrations.py` | 5 | Venda com reserva de estoque + `RECEBER` (e rollback), Compra com `PAGAR` + entrada em estoque única, `PATCH` status, ajuste negativo e transferência | Positivo / Negativo / Integração | ✅ 5/5 |
| `tests/unit/test_full_modules.py` | 4 | Fluxos completos de Compras, Estoque, Vendas, Financeiro, Importações, Entregas e RH com RBAC | Positivo / Segurança | ✅ 4/4 |
| `tests/unit/test_health.py` | 1 | Healthcheck da aplicação (`/health`) | Positivo | ✅ 1/1 |
| `tests/unit/test_logistics_benchmark.py` | 5 | `POST /api/v1/logistics/benchmark` (200 OK com `warmup=True`, 422 para `repeticoes=50`, 403 para `VENDAS`, `parallel_s < sequential_s` após warmup) e `pre_filtro_frota` (NumPy CPU) | Positivo / Negativo / Segurança | ✅ 5/5 |
| `tests/unit/test_packing_service.py` | 2 | Motor matemático `py3dbp` (`calculate_packing`) e simulação de carga | Positivo | ✅ 2/2 |
| `tests/unit/test_product_domain.py` | 4 | Invariantes de domínio da entidade `Product` (dimensões e peso positivos) | Positivo / Negativo | ✅ 4/4 |
| `tests/unit/test_reports_csv.py` | 2 | Exportação CSV (`stock.csv`, `finance.csv`, `sales.csv`, `fleet.csv`) com cabeçalho e bloqueio 403 por perfil | Positivo / Segurança | ✅ 2/2 |
| `tests/unit/test_security_and_parallelism.py` | 5 | Concorrência transacional em estoque, `ProcessPoolExecutor` paralelo na frota e hardening RBAC | Concorrência / Segurança | ✅ 5/5 |
| `tests/unit/test_t14_coverage.py` | 5 | RH (201/403/422), delete 404 em Cadastros, branches de fallback da IA, edge cases de token/usuário inativo e `/` | Positivo / Negativo / Segurança | ✅ 5/5 |

---

## 4. Benchmark de Paralelismo (Sequencial × Paralelo)

Execuções reais medidas com `POST /api/v1/logistics/benchmark` (`repeticoes=5`, 15 simulações por execução, 4 núcleos físicos / 8 lógicos, 4 workers no `ProcessPoolExecutor`, `engine: "cpu"`, `warmup: true`):

| Execução | Sequencial (`sequential_s`) | Paralelo (`parallel_s`) | Ganho (`speedup`) |
| :--- | :---: | :---: | :---: |
| **Execução 1 (API)** | `2.111 s` | `0.5847 s` | **`3.6103×`** |
| **Execução 2 (API)** | `1.4618 s` | `0.5595 s` | **`2.6127×`** |
| **Execução 3 (API)** | `1.3828 s` | `0.5027 s` | **`2.7505×`** |
| **Interface Web (`comparar_frota.png`)** | `1.2126 s` | `0.4706 s` | **`2.5769×`** |

> **Análise técnica:** Na primeira versão sem aquecimento prévio, o tempo paralelo incluía o custo único de inicialização (*spawn*) dos processos do `ProcessPoolExecutor` no Windows e o `import py3dbp` em cada worker. Com o aquecimento prévio do pool executado fora da janela de cronometragem (`warmup=true`), esse overhead é eliminado e o paralelismo multi-processo entrega ganhos consistentes entre **2,58× e 3,61×** sobre os 4 núcleos físicos.

---

## 5. Checklist Manual T12 (Botões × Perfis) e Validação E2E

### 5.1 Matriz de Botões Visíveis × Permissões da API (T12)

Conferida entre `frontend/src/App.tsx` e os decorators `require_roles(...)` do backend:

| Ação / Botão na Tela | `ADMIN` | `LOGISTICA` | `VENDAS` | `COMPRAS` | `FINANCEIRO` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Estoque → `+ Registrar Movimentação`** | ✅ | ✅ | — | — | — |
| **Importações → `+ Nova Importação`** | ✅ | ✅ | — | ✅ | — |
| **Produtos → `+ Novo Produto`** | ✅ | ✅ | ✅ | ✅ | — |
| **Clientes → `+ Novo Cliente`** | ✅ | — | ✅ | — | ✅ |
| **Veículos → `+ Novo Veículo`** | ✅ | ✅ | — | — | — |
| **Cadastros → `Excluir`** | ✅ | — | — | — | — |
| **Compras → `+ Novo Pedido de Compra`** | ✅ | — | — | ✅ | — |
| **Vendas → `+ Novo Pedido de Venda`** | ✅ | — | ✅ | — | — |
| **Entregas → `+ Nova Entrega`** | ✅ | ✅ | — | — | — |
| **Financeiro → `+ Novo Lançamento`** | ✅ | — | — | — | ✅ |
| **RH → `+ Novo Funcionário`** | ✅ | — | — | — | — |

### 5.2 Registro da Validação E2E

Validado em `http://127.0.0.1:5173` conectado ao backend FastAPI (`http://127.0.0.1:8000`) e **PostgreSQL 16**:
- **Login:** acesso validado com os 5 botões de acesso rápido (`Admin`, `Logística`, `Vendas`, `Compras`, `Financeiro`).
- **Otimizador 3D:** simulação com carga de exemplo resultando em **Truck Baú 58.4% viável**.
- **Comparar frota (paralelo):** exibição comparativa dos 3 veículos (`Toco Urbano`, `Truck Baú`, `Carreta LS`) com destaque do recomendado e card de benchmark (`1.2126 s` seq / `0.4706 s` par / `2.5769×` com 15 simulações, 4 workers, `engine: cpu`).
- **Assistente IA:** respostas exibindo selo **Regras** (ou **Gemini** quando `GEMINI_API_KEY` configurada) respeitando o perfil autenticado.
- **Relatórios CSV:** download autenticado dos arquivos `.csv` conforme as permissões do perfil.

#### Roteiro E2E Docker Compose Completo (03/12/2026 — `docker compose down -v && docker compose up -d`)

| Item do Roteiro (C6) | Resultado | Observação |
| :--- | :---: | :--- |
| 1. Login com os 5 perfis (`ADMIN`, `LOGISTICA`, `VENDAS`, `COMPRAS`, `FINANCEIRO`) | ✅ OK | Tokens JWT emitidos via `POST /api/v1/auth/login` |
| 2. Admin: criar produto, cliente, veículo e excluir veículo | ✅ OK | CRUD completo + `DELETE` 204 |
| 3. Compras: criar compra → título `PAGAR` → status `Recebido` → estoque sobe | ✅ OK | Saldo em `CD Principal` atualizado para `10` |
| 4. Vendas: criar venda → reserva estoque + `RECEBER` → `Cancelado` estorna | ✅ OK | `available: 6 / reserved: 4` → estorno `10 / 0` |
| 5. Logística: Ajuste `-2`, Transferência `CD Recife`, entrega, Otimizador 3D e Comparar frota | ✅ OK | Benchmark Docker: `0.9156 s` seq / `0.3084 s` par / `2.9685×` (`15` simulações) |
| 6. Financeiro: marcar título `Pago` e atualizar `/finance/summary` | ✅ OK | Total pendente atualizado |
| 7. Assistente IA (`POST /api/v1/ai/chat`) | ✅ OK | Resposta com campo `engine` (`regras` sem chave externa no container; `gemini` validado em testes) |
| 8. Relatórios: baixar os 4 CSVs (`stock`, `finance`, `sales`, `fleet`) | ✅ OK | Todos retornaram HTTP 200 com BOM UTF-8 e separador `;` |

---

## 6. Evidências Visuais (`docs/evidencias/`)

- [Tela de Login com 5 perfis de acesso rápido](evidencias/login.png)
- [Otimizador de Carga 3D editável](evidencias/otimizador.png)
- [Comparação paralela da frota e benchmark](evidencias/comparar_frota.png)
- [Assistente de IA com selo de engine](evidencias/assistente_ia.png)
- [Página de Relatórios CSV e último benchmark](evidencias/relatorios_csv.png)
