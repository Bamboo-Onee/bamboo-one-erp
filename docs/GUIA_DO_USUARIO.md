# Guia do Usuário — Bamboo One ERP

Atualizado em 03/12/2026

Sistema integrado de gestão do Grupo Bamboo: cadastros, compras, importações, estoque, vendas, entregas, otimizador de carga 3D, financeiro e RH. Este guia foi escrito a partir do código atual do projeto (versão 1.0.0).

## 1. Como iniciar o sistema

**Opção recomendada (Docker):** dê dois cliques em `scripts\start_all.bat`. Ele sobe três containers: banco PostgreSQL, API e interface web.

**Opção manual (sem Docker):**

1. Na primeira vez, rode `scripts\setup_environment.bat` (instala dependências Python e Node).
2. Rode `scripts\start_backend.bat` e depois `scripts\start_frontend.bat`.

**Endereços:**

| O quê | Endereço |
| --- | --- |
| Sistema (tela de login) | http://localhost:5173 |
| API | http://localhost:8000 |
| Documentação técnica da API | http://localhost:8000/docs |
| Verificação de saúde | http://localhost:8000/health |

> Antes de usar em produção: copie `.env.example` para `.env` e troque `SECRET_KEY` e `POSTGRES_PASSWORD`. Em produção (`ENVIRONMENT=production`) os usuários de demonstração não são criados.

## 2. Entrar no sistema

1. Abra http://localhost:5173.
2. Informe e-mail e senha e clique em **Entrar no Sistema**.
3. Ou use um dos botões de **Acesso Rápido de Demonstração**:

| Perfil | E-mail | Senha |
| --- | --- | --- |
| Admin | admin@bamboo.com | admin123 |
| Logística | logistica@bamboo.com | logistica123 |
| Vendas | vendas@bamboo.com | vendas123 |
| Compras | compras@bamboo.com | compras123 |
| Financeiro | financeiro@bamboo.com | financeiro123 |

A sessão dura **60 minutos**. Depois disso, entre de novo. Para sair, clique em **Sair ➔** no canto superior direito.

> Novos usuários só podem ser cadastrados pelo perfil **Admin** (`POST /api/v1/auth/register`).

## 3. A tela principal

- **Menu lateral:** Visão geral · Cadastros mestres · Compras · Importações · Estoque · Comercial · Produção & Entregas · Otimizador de Carga 3D · Financeiro · RH · Relatórios & Auditoria. O número entre parênteses é a quantidade de registros.
- **Busca global no topo:** digite SKU, nome, nº de documento, BL ou cliente para filtrar em tempo real produtos, clientes, compras, importações, vendas e entregas (exibe até 8 resultados; clicar leva direto ao módulo).
- **Topo:** seu nome, seu perfil (selo colorido) e o botão **Sair**.
- **Assistente (botão flutuante, canto inferior):** abre o *Assistente Logístico Bamboo*.
- **Mensagens:** ao salvar, aparece um aviso verde de confirmação. Em caso de erro, uma janela explica o motivo.
- **Módulo bloqueado:** se seu perfil não tem acesso, aparece o aviso 🔒 *Acesso Restrito por Perfil (RBAC)* listando os perfis autorizados.

## 4. Módulos passo a passo

### 4.1 Visão geral

Cartões com: pedidos de compra abertos, importações em trânsito, saldo a receber previsto e colaboradores ativos. Atalhos levam ao otimizador 3D, ao cadastro de produto e à emissão de pedido de venda (conforme o perfil). A tabela **Atenção Operacional & Cargas** exibe automaticamente as 5 operações reais mais recentes (vendas, importações e entregas) ainda em andamento.

### 4.2 Cadastros mestres

Três abas: **Produtos**, **Clientes** e **Veículos & Frotas**. Escolha a aba e clique no botão **+ Novo…** do canto direito (ex.: **+ Novo Produto** fica visível para `ADMIN`, `COMPRAS`, `LOGISTICA` e `VENDAS`).

| Cadastro | Campos obrigatórios | Observações |
| --- | --- | --- |
| Produto | SKU, nome, comprimento, largura, altura (m), peso (kg) | Opcionais: categoria, preço, **Empilhável**, **Frágil**. O volume (m³) é calculado sozinho. |
| Cliente | Nome/razão social, CPF/CNPJ, e-mail, telefone, endereço de entrega | Opcional: limite de crédito. |
| Veículo | Placa, modelo, carga útil (kg), comprimento, largura, altura (m) | Carroceria: Baú Fechado, Sider/Cortina, Carreta Aberta ou Refrigerado. |

**Excluir:** só o Admin. Para os demais perfis o botão aparece cinza. O sistema pede confirmação antes de excluir.

### 4.3 Compras nacionais

Clique em **+ Novo Pedido de Compra** e informe fornecedor, SKU, nome do item, quantidade e preço unitário. Clique em **Emitir Pedido**. Ao criar a compra, o sistema gera automaticamente um título **Contas a Pagar** no módulo Financeiro. Perfis autorizados (`COMPRAS`, `ADMIN`) podem alterar o status pela própria tabela (`Aberto`, `Aprovado`, `Recebido`, `Cancelado`); ao marcar como **Recebido**, o estoque do SKU é creditado automaticamente no depósito `CD Principal`.

### 4.4 Importações

Clique em **+ Nova Importação** (`COMPRAS`, `LOGISTICA`, `ADMIN`) e informe fornecedor internacional e nº do BL (obrigatórios); opcionalmente container, portos de origem/destino, ETA, total em USD e custo final em R$ (*landed cost*). Clique em **Salvar Importação**. O status (`Em trânsito`, `No porto`, `Desembaraçado`, `Recebido`) pode ser atualizado diretamente na tabela pelos perfis autorizados.

### 4.5 Estoque

Mostra o saldo por SKU e depósito: disponível, reservado e total físico.

Para movimentar (`LOGISTICA`, `ADMIN`), clique em **+ Registrar Movimentação**, escolha o tipo, informe depósito, SKU, quantidade e motivo, e clique em **Gravar Movimentação**.

| Tipo | Efeito no saldo disponível |
| --- | --- |
| Entrada | Soma a quantidade |
| Ajuste | Soma ou subtrai a quantidade (aceita valores negativos, bloqueado se deixar saldo `< 0`) |
| Saída | Subtrai — bloqueado se não houver saldo |
| Transferência | Debita do depósito de origem e credita no **Depósito destino** na mesma transação |

### 4.6 Comercial & Vendas

Clique em **+ Novo Pedido de Venda**, informe cliente, representante, SKU, quantidade e preço, e clique em **Confirmar Venda**. A venda valida e reserva o estoque disponível do SKU e gera automaticamente o título **Contas a Receber** no Financeiro. O status (`Em separação`, `Expedido`, `Entregue`, `Cancelado`) pode ser alterado na tabela por `VENDAS`/`ADMIN` — cancelar uma venda estorna a reserva de estoque e cancela o título financeiro.

### 4.7 Produção & Entregas (romaneios)

Clique em **+ Nova Entrega** e informe cliente, cidade de destino, total de volumes, placa (opcional) e status (`Pendente`, `Carga pronta`, `Em rota`, `Entregue`). Clique em **Gravar Romaneio**. O status pode ser atualizado diretamente na tabela por `LOGISTICA`/`ADMIN`.

### 4.8 Otimizador de Carga 3D

1. Escolha o veículo: **Truck Baú** (8,20 × 2,45 × 2,60 m, 14 t), **Toco Urbano** (6,20 × 2,40 × 2,45 m, 8,5 t) ou **Carreta LS** (13,50 × 2,48 × 2,75 m, 28 t).
2. Monte a carga selecionando as quantidades dos **produtos cadastrados** (ou clique em **Usar carga de exemplo**). Se nenhum item tiver quantidade `> 0`, o cálculo fica desabilitado.
3. Clique em **✦ Calcular Melhor Plano Matemático** para simular o veículo selecionado, ou em **Comparar frota (paralelo)** para rodar todos os veículos em paralelo + benchmark.
4. Leia o resultado: ocupação volumétrica (%), peso utilizado, volumes alocados, alertas, recomendação do melhor veículo e o card **Sequencial × Paralelo × Ganho**.

### 4.9 Financeiro

Cartões: **Total a Pagar**, **Total a Receber** e **Saldo Projetado** (calculado apenas sobre títulos em aberto). Abaixo, a lista de títulos, com seletor de status (`Pendente`, `Pago`, `Recebido`, `Cancelado`) para `FINANCEIRO`/`ADMIN`.

Para lançar, clique em **+ Novo Lançamento**, escolha *Conta a Pagar* ou *Conta a Receber*, informe descrição, entidade, valor, categoria e vencimento (dd/mm/aaaa). Clique em **Salvar Título**.

### 4.10 RH

Só Admin. Clique em **+ Novo Funcionário**, informe nome, CPF, cargo, departamento e salário, e clique em **Admitir Colaborador**.

### 4.11 Relatórios & Auditoria

Permite baixar relatórios reais em **CSV** (formatados em UTF-8 com BOM e separador `;` para abertura direta no Excel), exibindo apenas os botões permitidos ao seu perfil:
- **Estoque** (`/reports/stock.csv` — `LOGISTICA`, `COMPRAS`, `VENDAS`, `ADMIN`)
- **Financeiro** (`/reports/finance.csv` — `FINANCEIRO`, `ADMIN`)
- **Vendas** (`/reports/sales.csv` — `VENDAS`, `FINANCEIRO`, `ADMIN`)
- **Frota** (`/reports/fleet.csv` — `LOGISTICA`, `ADMIN`)

Também exibe o cartão com o resultado do último benchmark executado no Otimizador 3D.

### 4.12 Assistente Logístico (Gemini + Fallback)

Abra pelo botão flutuante e digite sua pergunta (ex.: *"Quantas caixas cabem na carreta?"*, *"Compare a frota"*, *"Como está o estoque?"*, *"Qual o resumo financeiro?"*). Quando `GEMINI_API_KEY` está configurada, o assistente utiliza o **Google Gemini** com *Tool Calling* real e exibe o selo **Gemini**; caso contrário (ou em falha de rede), ativa o fallback determinístico por regras com selo **Regras**. Consultas financeiras respeitam o perfil do usuário (restrito a `ADMIN` e `FINANCEIRO`).

## 5. O que cada perfil pode fazer

O Admin pode tudo. Para os demais (✅ cria · 👁️ só consulta · — sem acesso):

| Módulo | Logística | Vendas | Compras | Financeiro |
| --- | --- | --- | --- | --- |
| Produtos | ✅ | ✅ | ✅ | 👁️ |
| Clientes | 👁️ | ✅ | 👁️ | ✅ |
| Veículos | ✅ | 👁️ | 👁️ | 👁️ |
| Compras | 👁️ | — | ✅ | 👁️ |
| Importações | ✅ | — | ✅ | 👁️ |
| Estoque | ✅ | 👁️ | 👁️ | — |
| Vendas | 👁️ | ✅ | — | 👁️ |
| Entregas | ✅ | 👁️ | — | — |
| Otimizador 3D | ✅ | — | — | — |
| Financeiro | — | — | — | ✅ |
| RH | — | — | — | — |
| Relatórios CSV | Estoque, Frota | Estoque, Vendas | Estoque | Financeiro, Vendas |
| Excluir cadastros | — | — | — | — |

## 6. Problemas comuns

| Sintoma | Causa e solução |
| --- | --- |
| "E-mail ou senha incorretos" | Confira os dados; use os botões de acesso rápido. |
| Voltou para a tela de login sozinho | A sessão de 60 min expirou. Entre de novo. |
| "Acesso negado. Esta operação requer…" | Seu perfil não pode fazer isso (ver seção 5). |
| "Saldo insuficiente" ao dar Saída | Não há quantidade disponível no depósito informado. |
| "Falha na comunicação com o servidor" | A API não está rodando. Abra http://localhost:8000/health; se não responder, reinicie pelo `start_all.bat`. |
| Erro de Docker ao montar imagens | O projeto está no OneDrive; o `start_all.bat` já desliga o BuildKit para contornar isso. Se persistir, mova a pasta para fora do OneDrive. |

## 7. Recomendações para Produção

1. **Senhas e chaves padrão:** troque `SECRET_KEY`, `POSTGRES_PASSWORD` e configure `ENVIRONMENT=production` no `.env` antes de qualquer deploy em produção (em produção, os usuários de demonstração não são criados). Nunca versione `GEMINI_API_KEY` no repositório.
