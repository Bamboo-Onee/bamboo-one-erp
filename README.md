# 🎋 Bamboo One - Sistema Integrado de Gestão & Otimizador Logístico 3D
> **Plataforma Modular Corporativa desenvolvida para o Grupo Bamboo**  
> Consolidando 5 sistemas legados sob os padrões **Clean Architecture** e **Monolito Modular**, com testes automatizados (TDD), controle de acesso RBAC e motor de cubagem tridimensional de frotas.

---

## 🏛️ 1. Padrão Arquitetural

O projeto foi projetado com foco em **baixo acoplamento, alta coesão e testabilidade contínua**:

```
BambooOne-ERP/
├── backend/                       # API Modular FastAPI em Clean Architecture
│   ├── src/
│   │   ├── config/                # Central de configurações e variáveis de ambiente
│   │   ├── core/                  # Recursos transversais (Security, Async DB, ORM Base, Seed)
│   │   ├── modules/               # Bounded Contexts isolados (Monolito Modular)
│   │   │   ├── auth/              # Autenticação JWT, bcrypt e autorização RBAC
│   │   │   ├── cadastros_mestres/ # Produtos, Clientes e Veículos/Frotas
│   │   │   ├── logistics/         # Motor de Cubagem e Acomodação 3D (py3dbp)
│   │   │   ├── compras/           # Gestão de Pedidos e Fornecedores
│   │   │   ├── importacoes/       # Containers e Rastreio Portuário/Aduaneiro
│   │   │   ├── estoque/           # Balanço WMS e Movimentações com Rastreabilidade
│   │   │   ├── crm/               # Pipeline Comercial e Pedidos de Venda
│   │   │   ├── producao_expedicao/# Despacho e Rastreio de Entregas
│   │   │   ├── financeiro/        # Contas a Pagar/Receber e Fluxo de Caixa
│   │   │   ├── rh/                # Quadro Funcional e Admissões
│   │   │   └── ai_agent/          # Assistente de IA Corporativo (Tool Calling)
│   │   └── main.py                # Ponto de entrada e agregação de rotas
│   ├── tests/                     # Suíte de Testes Automatizados (TDD com Pytest)
│   │   └── unit/                  # Testes de Domínio, UseCases, Segurança e Cubagem
│   ├── Dockerfile                 # Contêiner Docker para o Backend
│   ├── requirements.txt           # Dependências Python estritas
│   └── pyproject.toml             # Configurações do projeto e do Pytest
│
├── frontend/                      # Single Page Application (SPA) React Moderna
│   ├── src/
│   │   ├── components/            # Componentes reutilizáveis
│   │   ├── App.tsx                # Dashboard integrado com 10 modais CRUD e Auth
│   │   ├── main.tsx               # Ponto de montagem React DOM
│   │   └── index.css              # Estilos utilitários Tailwind CSS
│   ├── Dockerfile                 # Contêiner Docker multi-stage Nginx
│   ├── package.json               # Dependências Node.js
│   ├── tailwind.config.js         # Configurações de tema visual
│   ├── tsconfig.json              # Configurações do TypeScript
│   └── vite.config.ts             # Configurações do Vite Dev Server
│
├── docs/                          # Documentação de Engenharia e Arquitetura
│   ├── ARCHITECTURE.md            # Especificação profunda C4 e Clean Architecture
│   ├── API_SPECIFICATION.md       # Dicionário de endpoints e schemas da API REST
│   ├── SECURITY_RBAC.md           # Política de segurança e matriz de permissões
│   ├── CARGO_3D_OPTIMIZER.md      # Formulação matemática do algoritmo de cubagem 3D
│   ├── GUIA_DO_USUARIO.md         # Manual completo de operação por perfil
│   ├── RELATORIO_TESTES.md        # Evidências de testes, cobertura e benchmark
│   ├── FEEDBACKS_SPRINTS.md       # Rastreabilidade dos feedbacks das Sprints
│   ├── plano_arquitetural_grupo_bamboo.pdf # Blueprint arquitetural oficial (PDF)
│   └── relatorio_requisitos_arquitetura_grupo_bamboo.pdf # Relatório de requisitos (PDF)
│
├── scripts/                       # Utilitários de Automação para Windows
│   ├── start_all.bat              # Constrói e sobe a stack Docker Compose (Postgres, Backend, Frontend)
│   ├── start_backend.bat          # Inicia apenas a API FastAPI local (Porta 8000)
│   ├── start_frontend.bat         # Inicia apenas o Frontend React local (Porta 5173)
│   ├── run_tests.bat              # Executa os testes automatizados do Pytest
│   └── setup_environment.bat      # Instala dependências Python e Node em nova máquina
│
├── .env.example                   # Modelo de variáveis de ambiente
├── docker-compose.yml             # Orquestrador de contêineres para Produção/Dev
├── .gitignore                     # Filtros para versionamento seguro no Git
└── README.md                      # Este manual de instruções
```

---

## ⚡ 2. Como Executar o Sistema

### Configuração Inicial (.env e Gemini IA)
1. Copie `.env.example` para `.env` na raiz do projeto:
   ```bash
   cp .env.example .env
   ```
2. **(Opcional) Assistente com Google Gemini:** preencha `GEMINI_API_KEY` no `.env` (mantenha `GEMINI_MODEL=gemini-2.5-flash`). Nunca versione sua chave real. Caso a chave fique vazia, o assistente opera automaticamente em modo **fallback determinístico por regras** (`engine="regras"`).

### Opção A: Execução em 1-Clique com Docker (Recomendado para Windows)
Na pasta do projeto, execute:
```cmd
scripts\start_all.bat
```
O script desativa temporariamente o BuildKit (para compatibilidade com pastas no OneDrive), constrói as imagens e sobe os 3 contêineres via `docker compose up -d`:
- **PostgreSQL 16**: `localhost:5434` no host (porta interna `5432` no container `crm_logistico_postgres`)
- **Backend API**: `http://localhost:8000` (Swagger UI: `http://localhost:8000/docs`)
- **Frontend Web**: `http://localhost:5173`

---

### Opção B: Execução Manual

#### 1. Iniciar o Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload
```

#### 2. Iniciar o Frontend
```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

---

### Opção C: Execução com Docker Compose
Caso prefira rodar em contêineres isolados:
```bash
docker compose up --build
```

---

## 🔐 3. Credenciais Padrão de Demonstração (Seed)

Em ambiente de desenvolvimento (`ENVIRONMENT=development`), o sistema cria automaticamente os 5 usuários de demonstração (checagem individual por e-mail):

| Perfil | E-mail | Senha | Acesso |
| :--- | :--- | :--- | :--- |
| 🛡️ **Administrador** | `admin@bamboo.com` | `admin123` | Acesso pleno a todos os 11 módulos, RH, cadastro de usuários e exclusões |
| 🚚 **Logística** | `logistica@bamboo.com` | `logistica123` | Frotas, Cubagem 3D, Benchmark, WMS/Estoque, Importações e Expedição |
| 💼 **Vendas** | `vendas@bamboo.com` | `vendas123` | CRM Comercial, Pedidos de Venda, Produtos e Clientes |
| 🛒 **Compras** | `compras@bamboo.com` | `compras123` | Pedidos de Compra, Importações, Produtos e Consulta de Estoque |
| 💰 **Financeiro** | `financeiro@bamboo.com` | `financeiro123` | Contas a Pagar/Receber, Resumo Financeiro e Relatórios |

*(Na tela de login, há 5 botões de acesso rápido para preenchimento imediato das credenciais).*

---

## ⚙️ 4. Por que paralelismo em CPU (Otimizador 3D)

O algoritmo de cubagem tridimensional (`py3dbp`, heurística *Best-Fit Decreasing* com 6 rotações espaciais e verificação sequencial de pontos de apoio) é **sequencial por natureza** para um único baú: a posição de cada caixa depende das coordenadas já ocupadas pelas anteriores.

Por isso, em vez de tentar paralelizar a inserção de uma única caixa em GPU, o Bamboo One adota **paralelismo em CPU por veículo em múltiplos processos** (`ProcessPoolExecutor` + `asyncio.gather`) combinado com um **pré-filtro vetorizado**:
1. **Pré-filtro vetorial (`accelerator.py`):** calcula em lote o volume total e o peso total da carga usando `NumPy` na CPU (ou `CuPy` quando uma GPU NVIDIA/CUDA está disponível, expondo `BACKEND="gpu"` ou `"cpu"`), descartando imediatamente veículos incapazes antes da cubagem.
2. **Cubagem paralela por veículo (`PackingService.calculate_fleet_parallel_async`):** distribui a simulação de cada veículo viável da frota (`Toco Urbano`, `Truck Baú`, `Carreta LS`) entre processos worker distintos, contornando o GIL do Python.
3. **Benchmark medido (`POST /api/v1/logistics/benchmark`):** compara a execução sequencial contra a paralela em tempo real, reportando `sequential_s`, `parallel_s`, `speedup`, `workers`, `cpu_count` e `engine`.

---

## 🧪 5. Testes Automatizados (TDD)

A suíte conta com **40+ testes automatizados** (unitários, integração, RBAC, concorrência e fallback de IA). Para executar localmente:
```bash
cd backend
python -m pytest -v --cov=src tests/
```
Ou dê dois cliques em `scripts/run_tests.bat`.

---

## 📚 6. Documentação Complementar
- 📖 **[Livro Oficial: Engenharia de Software e Arquitetura do Bamboo One](docs/LIVRO_ARQUITETURA_BAMBOO_ONE.md)** *(Manual Completo em Formato de Livro com Sumário, Teoria, Matemática e Código)*
- [Guia do Usuário](docs/GUIA_DO_USUARIO.md)
- [Relatório de Testes e Evidências](docs/RELATORIO_TESTES.md)
- [Feedbacks das Sprints e Rastreabilidade](docs/FEEDBACKS_SPRINTS.md)
- [Especificação de Arquitetura e C4](docs/ARCHITECTURE.md)
- [Contratos da API RESTful](docs/API_SPECIFICATION.md)
- [Matriz de Permissões e Segurança RBAC](docs/SECURITY_RBAC.md)
- [Algoritmo Matemático de Cubagem 3D](docs/CARGO_3D_OPTIMIZER.md)
- [Blueprint Arquitetural em PDF](docs/plano_arquitetural_grupo_bamboo.pdf)
- [Relatório Detalhado de Requisitos em PDF](docs/relatorio_requisitos_arquitetura_grupo_bamboo.pdf)

