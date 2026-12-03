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

A sessão dura **60 minutos**. Depois disso, entre de novo. Para sair, clique em **Sair ➔** no canto superior direito.

> Não existem usuários de demonstração para os perfis **Compras** e **Financeiro**. Eles precisam ser criados pela API (`POST /api/v1/auth/register`) — ver seção 6.

## 3. A tela principal

- **Menu lateral:** Visão geral · Cadastros mestres · Compras · Importações · Estoque · Comercial · Produção & Entregas · Otimizador de Carga 3D · Financeiro · RH · Relatórios & Auditoria. O número entre parênteses é a quantidade de registros.
- **Topo:** seu nome, seu perfil (selo colorido) e o botão **Sair**.
- **Assistente (botão flutuante, canto inferior):** abre o *Assistente Logístico Bamboo*.
- **Mensagens:** ao salvar, aparece um aviso verde de confirmação. Em caso de erro, uma janela explica o motivo.
- **Módulo bloqueado:** se seu perfil não tem acesso, aparece o aviso 🔒 *Acesso Restrito por Perfil (RBAC)* listando os perfis autorizados.

## 4. Módulos passo a passo

### 4.1 Visão geral

Cartões com: pedidos de compra abertos, importações em trânsito, saldo a receber previsto e colaboradores ativos. Atalhos levam ao otimizador 3D, ao cadastro de produto e à emissão de pedido de venda (conforme o perfil).

### 4.2 Cadastros mestres

Três abas: **Produtos**, **Clientes** e **Veículos & Frotas**. Escolha a aba e clique no botão **+ Novo…** do canto direito.

| Cadastro | Campos obrigatórios | Observações |
| --- | --- | --- |
| Produto | SKU, nome, comprimento, largura, altura (m), peso (kg) | Opcionais: categoria, preço, **Empilhável**, **Frágil**. O volume (m³) é calculado sozinho. |
| Cliente | Nome/razão social, CPF/CNPJ, e-mail, telefone, endereço de entrega | Opcional: limite de crédito. |
| Veículo | Placa, modelo, carga útil (kg), comprimento, largura, altura (m) | Carroceria: Baú Fechado, Sider/Cortina, Carreta Aberta ou Refrigerado. |

**Excluir:** só o Admin. Para os demais perfis o botão aparece cinza. O sistema pede confirmação antes de excluir.

### 4.3 Compras nacionais

Clique em **+ Novo Pedido de Compra** e informe fornecedor, SKU, nome do item, quantidade e preço unitário. Clique em **Emitir Pedido**. A lista mostra nº do PO, fornecedor, valor total e status.

### 4.4 Importações

Clique em **+ Nova Importação** e informe fornecedor internacional e nº do BL (obrigatórios); opcionalmente container, portos de origem/destino, ETA, total em USD e custo final em R$ (*landed cost*). Clique em **Salvar Importação**.

### 4.5 Estoque

Mostra o saldo por SKU e depósito: disponível, reservado e total físico.

Para movimentar, clique em **+ Registrar Movimentação**, escolha o tipo, informe depósito, SKU, quantidade e motivo, e clique em **Gravar Movimentação**.

| Tipo | Efeito no saldo disponível |
| --- | --- |
| Entrada | Soma a quantidade |
| Ajuste | Soma a quantidade (não serve para reduzir) |
| Saída | Subtrai — bloqueado se não houver saldo |
| Transferência | Subtrai do depósito informado — não credita outro depósito |

### 4.6 Comercial & Vendas

Clique em **+ Novo Pedido de Venda**, informe cliente, representante, SKU, quantidade e preço, e clique em **Confirmar Venda**.

### 4.7 Produção & Entregas (romaneios)

Clique em **+ Nova Entrega** e informe cliente, cidade de destino, total de volumes, placa (opcional) e status (Carga pronta, Em rota, Entregue, Pendente). Clique em **Gravar Romaneio**.

### 4.8 Otimizador de Carga 3D

1. Escolha o veículo: **Truck Baú** (8,20 × 2,45 × 2,60 m, 14 t), **Toco Urbano** (6,20 × 2,40 × 2,45 m, 8,5 t) ou **Carreta LS** (13,50 × 2,48 × 2,75 m, 28 t).
2. Clique em **✦ Calcular Melhor Plano Matemático**.
3. Leia o resultado: ocupação volumétrica (%), peso utilizado, volumes alocados e alertas (por exemplo, itens que não couberam).

> Nesta versão a lista de volumes é fixa (24 Caixa Master A, 8 Pallet B, 12 Volume Frágil). Ainda não dá para escolher outros produtos ou quantidades pela tela.

### 4.9 Financeiro

Cartões: **Total a Pagar**, **Total a Receber** e **Saldo Projetado**. Abaixo, a lista de títulos.

Para lançar, clique em **+ Novo Lançamento**, escolha *Conta a Pagar* ou *Conta a Receber*, informe descrição, entidade, valor, categoria e vencimento (dd/mm/aaaa). Clique em **Salvar Título**.

### 4.10 RH

Só Admin. Clique em **+ Novo Funcionário**, informe nome, CPF, cargo, departamento e salário, e clique em **Admitir Colaborador**.

### 4.11 Relatórios & Auditoria

Por enquanto é uma página informativa (DRE consolidado, acuracidade de inventário, ocupação de frota). Ainda não gera relatórios.

### 4.12 Assistente Logístico

Abra pelo botão flutuante, digite a pergunta ou use as sugestões (*"Quantas caixas padrão cabem no baú do Truck?"*, *"Simular carga no Toco Urbano"*). Perguntas com palavras como *caixa, cabe, caminhão, baú, toco, carreta, otimizar* disparam o cálculo de carga 3D. Ainda não usa um modelo de IA de verdade: as respostas seguem regras fixas.

## 5. O que cada perfil pode fazer

O Admin pode tudo. Para os demais (✅ cria · 👁️ só consulta · — sem acesso):

| Módulo | Logística | Vendas | Compras | Financeiro |
| --- | --- | --- | --- | --- |
| Produtos | ✅ | 👁️ | ✅ | 👁️ |
| Clientes | 👁️ | ✅ | 👁️ | ✅ |
| Veículos | ✅ | 👁️ | 👁️ | 👁️ |
| Compras | 👁️ | — | ✅ | 👁️ |
| Importações | ✅ (pela API) | — | ✅ | 👁️ |
| Estoque | ✅ | 👁️ | 👁️ | — |
| Vendas | 👁️ | ✅ | — | 👁️ |
| Entregas | ✅ | 👁️ | — | — |
| Otimizador 3D | ✅ | — | — | — |
| Financeiro | — | — | — | ✅ |
| RH | — | — | — | — |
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

**Criar usuário Compras ou Financeiro:** em http://localhost:8000/docs, abra `POST /api/v1/auth/register`, clique em *Try it out* e envie nome, e-mail, senha e `role` (`COMPRAS` ou `FINANCEIRO`).

## 7. Pontos encontrados na verificação

Itens observados no código que afetam o uso (para a equipe de desenvolvimento):

1. **Cadastro aberto de usuários:** `POST /auth/register` aceita qualquer pessoa sem login para os perfis não-Admin — qualquer um pode se criar como FINANCEIRO. Recomendo exigir Admin.
2. **Botão sem permissão real:** em Estoque, o perfil Compras vê **+ Registrar Movimentação**, mas a API recusa (só Logística). Em Importações, Logística pode criar pela API mas o botão não aparece. Em Produtos, Vendas pode criar pela API mas o botão não aparece.
3. **Integrações prometidas e ausentes:** as telas dizem que vendas reservam estoque e geram contas a receber, e que compras alimentam estoque/financeiro, mas as rotas de vendas e compras não fazem isso. Os números não se conversam sozinhos.
4. **Sem edição:** nenhum registro pode ser alterado (só criar e, nos cadastros, excluir). Status de PO, importação e entrega não mudam pela tela.
5. **Telas estáticas:** a busca do topo não funciona; a tabela *Atenção Operacional* da Visão geral é fixa; Relatórios não gera nada; o Otimizador usa carga fixa.
6. **Estoque:** *Ajuste* só soma e *Transferência* não credita o depósito de destino.
7. **Senhas e chave padrão** estão no `.env.example`/`docker-compose.yml` e no README — trocar antes de qualquer uso real.
8. **Documentação divergente:** o README diz que `start_all.bat` abre duas janelas (backend/frontend locais), mas o script hoje sobe Docker; e o `.env.example` usa porta 5432 na `DATABASE_URL` enquanto o Postgres do compose fica na 5434 no host.
