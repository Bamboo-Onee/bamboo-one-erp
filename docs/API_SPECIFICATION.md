# Especificação da API RESTful: Bamboo One ERP

**Base URL**: `http://localhost:8000/api/v1`  
**Swagger UI interativo**: `http://localhost:8000/docs`  
**ReDoc**: `http://localhost:8000/redoc`  
**Autenticação**: Header padrão HTTP `Authorization: Bearer <TOKEN_JWT>`

---

## 1. Módulo de Autenticação & Usuários (`/auth`)

### 1.1. Login
- **Endpoint**: `POST /api/v1/auth/login`
- **Acesso**: Público
- **Payload de Requisição**:
  ```json
  {
    "email": "admin@bamboo.com",
    "password": "admin123"
  }
  ```
- **Resposta de Sucesso (200 OK)**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsIn...",
    "token_type": "bearer",
    "user": {
      "id": 1,
      "name": "Administrador Master",
      "email": "admin@bamboo.com",
      "role": "ADMIN"
    }
  }
  ```

### 1.2. Usuário Autenticado Atual
- **Endpoint**: `GET /api/v1/auth/me`
- **Acesso**: Qualquer usuário autenticado

### 1.3. Cadastro e Listagem de Usuários
- **Cadastrar**: `POST /api/v1/auth/register` — **Restrito a `ADMIN`** (sem token → 401; perfil diferente de `ADMIN` → 403)
- **Listar**: `GET /api/v1/auth/users` — **Restrito a `ADMIN`**

---

## 2. Cadastros Mestres (`/products`, `/customers`, `/vehicles`)

### 2.1. Produtos
- **Listar**: `GET /api/v1/products` (Qualquer perfil)
- **Criar**: `POST /api/v1/products` (Qualquer perfil / Admin)
  ```json
  {
    "name": "Bambu Tratado Premium 3m",
    "sku": "BMB-3M-TRAT",
    "width": 0.15,
    "height": 0.15,
    "depth": 3.0,
    "weight": 5.2,
    "category": "Materia-Prima"
  }
  ```
- **Excluir**: `DELETE /api/v1/products/{id}` (Restrito a `ADMIN`)

### 2.2. Clientes
- **Listar**: `GET /api/v1/customers`
- **Criar**: `POST /api/v1/customers`
  ```json
  {
    "name": "EcoConstrucoes Sustentaveis Ltda",
    "document": "12.345.678/0001-90",
    "email": "compras@ecoconstrucoes.com.br",
    "phone": "(11) 98765-4321",
    "city": "Sao Paulo"
  }
  ```

### 2.3. Veículos / Frotas
- **Listar**: `GET /api/v1/vehicles`
- **Criar**: `POST /api/v1/vehicles`
  ```json
  {
    "plate": "BMB-2026",
    "model": "Carreta Scania R450",
    "max_weight": 25000.0,
    "max_volume": 90.0
  }
  ```

---

## 3. Otimizador de Carga 3D & Benchmark (`/logistics`)

### 3.1. Simulação de Cubagem 3D
- **Endpoint**: `POST /api/v1/logistics/pack-simulation`
- **Acesso**: `ADMIN`, `LOGISTICA`
- **Payload de Requisição**:
  ```json
  {
    "truck_name": "Truck Baú",
    "truck_length": 8.2,
    "truck_width": 2.45,
    "truck_height": 2.6,
    "truck_max_weight_kg": 14000.0,
    "items": [
      {
        "name": "Caixa Master A",
        "quantity": 10,
        "length_m": 1.2,
        "width_m": 0.8,
        "height_m": 0.7,
        "weight_kg": 185.0
      }
    ]
  }
  ```
- **Resposta de Sucesso (200 OK)**: retorna `truck_name`, `status`, `is_viable`, `volumetric_efficiency_pct`, `weight_efficiency_pct`, `fitted_weight_kg`, `max_payload_kg`, `total_items_allocated`, `unfitted_items_count`, `fitted_items`, `unfitted_items` e `alert_message`.

### 3.2. Comparação Paralela da Frota
- **Endpoint**: `POST /api/v1/logistics/pack-fleet-parallel`
- **Acesso**: `ADMIN`, `LOGISTICA`
- **Descrição**: Aplica pré-filtro vetorial (`pre_filtro_frota`) e executa a cubagem 3D em paralelo nos veículos viáveis (`Toco Urbano`, `Truck Baú`, `Carreta LS`), recomendando o veículo de melhor eficiência.

### 3.3. Benchmark Sequencial vs. Paralelo
- **Endpoint**: `POST /api/v1/logistics/benchmark`
- **Acesso**: `ADMIN`, `LOGISTICA`
- **Payload de Requisição**:
  ```json
  {
    "items": [
      { "name": "Caixa Master A", "quantity": 8, "length_m": 1.2, "width_m": 0.8, "height_m": 0.7, "weight_kg": 120.0 }
    ],
    "repeticoes": 2
  }
  ```
  *(Nota: `repeticoes` aceita valores de `1` a `10`; valores fora dessa faixa retornam `422 Unprocessable Entity`.)*
- **Resposta de Sucesso (200 OK)**:
  ```json
  {
    "sequential_s": 0.4821,
    "parallel_s": 0.1945,
    "speedup": 2.4787,
    "workers": 4,
    "cpu_count": 8,
    "simulations": 6,
    "engine": "cpu"
  }
  ```

---

## 4. Módulos Operacionais Adicionais

| Módulo | Endpoint Base | Operações Disponíveis |
| :--- | :--- | :--- |
| **Compras** | `/api/v1/purchases` | `GET` (Listar), `POST` (Novo Pedido — gera título `PAGAR`), `PATCH /{id}/status` (`Aberto`, `Aprovado`, `Recebido`, `Cancelado` — `COMPRAS`, `ADMIN`; `Recebido` credita estoque) |
| **Importações** | `/api/v1/imports` | `GET` (Listar), `POST` (Registrar Container), `PATCH /{id}/status` (`Em trânsito`, `No porto`, `Desembaraçado`, `Recebido` — `COMPRAS`, `LOGISTICA`, `ADMIN`) |
| **Estoque** | `/api/v1/stock` | `GET /balances`, `POST /movements` (`Entrada`, `Saída`, `Ajuste` aceitando negativo sem deixar saldo `< 0`, `Transferência` com `destination_warehouse`) |
| **Vendas (CRM)** | `/api/v1/sales` | `GET` (Listar), `POST` (Emitir Pedido — reserva estoque e gera título `RECEBER`), `PATCH /{id}/status` (`Em separação`, `Expedido`, `Entregue`, `Cancelado` — `VENDAS`, `ADMIN`; `Cancelado` estorna reserva e cancela título) |
| **Expedição** | `/api/v1/deliveries` | `GET` (Rastreio), `POST` (Despachar Carga), `PATCH /{id}/status` (`Pendente`, `Carga pronta`, `Em rota`, `Entregue` — `LOGISTICA`, `ADMIN`) |
| **Financeiro** | `/api/v1/finance` | `GET` (Extrato), `GET /summary`, `POST` (Novo Lançamento), `PATCH /{id}/status` (`Pendente`, `Pago`, `Recebido`, `Cancelado` — `FINANCEIRO`, `ADMIN`) |
| **RH** | `/api/v1/employees` | `GET` (Quadro Funcional), `POST` (Admissão — `ADMIN`) |

---

## 5. Relatórios CSV (`/reports`)

Todos os endpoints abaixo retornam `text/csv; charset=utf-8` com BOM (`\ufeff`), separador `;` e cabeçalho `Content-Disposition: attachment`:

| Endpoint | Perfis Autorizados | Conteúdo |
| :--- | :--- | :--- |
| `GET /api/v1/reports/stock.csv` | `LOGISTICA`, `COMPRAS`, `VENDAS`, `ADMIN` | Saldos por SKU e depósito (`estoque_bamboo.csv`) |
| `GET /api/v1/reports/finance.csv` | `FINANCEIRO`, `ADMIN` | Títulos a Pagar e Receber (`financeiro_bamboo.csv`) |
| `GET /api/v1/reports/sales.csv` | `VENDAS`, `FINANCEIRO`, `ADMIN` | Pedidos de venda e totais (`vendas_bamboo.csv`) |
| `GET /api/v1/reports/fleet.csv` | `LOGISTICA`, `ADMIN` | Ocupação comparativa da frota (`frota_ocupacao_bamboo.csv`) |

---

## 6. Assistente de IA Corporativa (`/ai`)

### 6.1. Chat com Tool Calling
- **Endpoint**: `POST /api/v1/ai/chat`
- **Acesso**: Qualquer usuário autenticado (as ferramentas internas validam o perfil do usuário).
- **Payload de Requisição**:
  ```json
  {
    "prompt": "Quantas caixas cabem na carreta?",
    "truck_name": "Truck Baú",
    "cargo_quantity": 44
  }
  ```
- **Resposta de Sucesso (200 OK)**:
  ```json
  {
    "reply": "Na Carreta LS todas as caixas couberam...",
    "tool_called": "calcular_carga_3d",
    "tool_parameters": { "veiculo": "carreta" },
    "tool_result": { "truck_name": "Carreta LS", "status": "TOTAL_FIT" },
    "engine": "gemini"
  }
  ```
  - `engine`: `"gemini"` quando processado via `google-genai` com `GEMINI_API_KEY` configurada, ou `"regras"` quando acionado o fallback determinístico por palavras-chave (chave ausente ou falha na chamada externa).
