# Política de Segurança e Controle de Acesso Baseado em Papéis (RBAC)

## 1. Princípios de Segurança da Informação
A segurança do **Bamboo One** é estruturada seguindo as melhores práticas recomendadas pela **OWASP Top 10** e o padrão de maturidade **ASVS (Application Security Verification Standard)**:
1. **Defesa em Profundidade**: Validação tanto na camada de apresentação (interface React) quanto na camada de serviços do backend (FastAPI dependency injection).
2. **Princípio do Menor Privilégio**: Usuários têm acesso estritamente aos módulos pertinentes às suas atribuições operacionais.
3. **Criptografia Forte e Segura**: Nenhuma credencial em texto plano transita ou é armazenada desprotegida.

---

## 2. Autenticação JWT (RFC 7519)
- **Algoritmo**: `HMAC-SHA256` (`HS256`).
- **Assinatura**: Chave secreta criptográfica configurável via variável de ambiente `JWT_SECRET_KEY`.
- **Validade do Token**: 60 minutos por padrão (`ACCESS_TOKEN_EXPIRE_MINUTES=60`).
- **Estrutura dos Claims do Payload**:
  ```json
  {
    "sub": "admin@bamboo.com",
    "role": "ADMIN",
    "name": "Administrador Master",
    "exp": 1788447800,
    "iat": 1788444200
  }
  ```

---

## 3. Matriz de Permissões (RBAC)

| Módulo / Funcionalidade | ADMIN | LOGISTICA | VENDAS | COMPRAS | FINANCEIRO |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Painel Geral (Dashboard)** | ✅ Total | ✅ Total | ✅ Total | ✅ Total | ✅ Total |
| **Cadastros Mestres (Produtos/Clientes/Frotas)** | ✅ Total | 👁️ Visualizar | 👁️ Visualizar | 👁️ Visualizar | 👁️ Visualizar |
| **Exclusão de Cadastros Mestres** | ✅ Total | ❌ Negado | ❌ Negado | ❌ Negado | ❌ Negado |
| **Otimizador Logístico 3D** | ✅ Total | ✅ Total | ❌ Negado | ❌ Negado | ❌ Negado |
| **Expedição e Rastreio de Entregas** | ✅ Total | ✅ Total | 👁️ Rastrear | ❌ Negado | ❌ Negado |
| **WMS / Movimentações de Estoque** | ✅ Total | ✅ Total | 👁️ Consultar | 👁️ Consultar | ❌ Negado |
| **Pipeline Comercial & Vendas (CRM)** | ✅ Total | ❌ Negado | ✅ Total | ❌ Negado | 👁️ Faturamento |
| **Compras & Suprimentos** | ✅ Total | ❌ Negado | ❌ Negado | ✅ Total | 👁️ Contas a Pagar |
| **Importações de Containers** | ✅ Total | ✅ Total | ❌ Negado | ✅ Total | 👁️ Custos Aduana |
| **Fluxo Financeiro & Contas** | ✅ Total | ❌ Negado | ❌ Negado | ❌ Negado | ✅ Total |
| **Recursos Humanos & Colaboradores** | ✅ Total | ❌ Negado | ❌ Negado | ❌ Negado | ❌ Negado |
| **Gestão de Usuários (`POST /auth/register`, `GET /auth/users`)** | ✅ Total | ❌ Negado | ❌ Negado | ❌ Negado | ❌ Negado |
| **Relatórios CSV (`/reports/stock.csv`)** | ✅ Total | ✅ Exportar | ✅ Exportar | ✅ Exportar | ❌ Negado |
| **Relatórios CSV (`/reports/finance.csv`)** | ✅ Total | ❌ Negado | ❌ Negado | ❌ Negado | ✅ Exportar |
| **Relatórios CSV (`/reports/sales.csv`)** | ✅ Total | ❌ Negado | ✅ Exportar | ❌ Negado | ✅ Exportar |
| **Relatórios CSV (`/reports/fleet.csv`)** | ✅ Total | ✅ Exportar | ❌ Negado | ❌ Negado | ❌ Negado |
| **Assistente IA (`POST /ai/chat`)** | ✅ Total | ✅ Ferramentas | ✅ Sem Fin. | ✅ Sem Fin. | ✅ Com Fin. |

> **Nota de Segurança (`POST /api/v1/auth/register`):** O cadastro de novos usuários é restrito exclusivamente ao perfil `ADMIN`. Requisições sem token retornam `401 Unauthorized` e requisições com perfis não-administrativos retornam `403 Forbidden`.

---

## 4. Contas Padrão de Demonstração (Seed)

Em ambiente de desenvolvimento (`ENVIRONMENT=development`), o sistema inicializa individualmente cinco contas corporativas pré-configuradas (uma para cada perfil):

| Papel | E-mail | Senha Padrão | Escopo de Demonstração |
| :--- | :--- | :--- | :--- |
| 🛡️ **Administrador** | `admin@bamboo.com` | `admin123` | Acesso irrestrito a todos os 11 módulos, RH, usuários e exclusões. |
| 🚚 **Logística** | `logistica@bamboo.com` | `logistica123` | Focado em Frotas, Cubagem 3D, Benchmark, Estoque, Importações e Expedição. |
| 💼 **Vendas** | `vendas@bamboo.com` | `vendas123` | Focado em CRM Comercial, Catálogo de Produtos, Clientes e Relatórios de Vendas. |
| 🛒 **Compras** | `compras@bamboo.com` | `compras123` | Focado em Pedidos de Compra, Importações, Produtos e Estoque. |
| 💰 **Financeiro** | `financeiro@bamboo.com` | `financeiro123` | Focado em Contas a Pagar/Receber, Resumo Financeiro e Relatórios. |
