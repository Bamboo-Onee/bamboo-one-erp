"""Testes adicionais de cobertura (T14): RH, Cadastros Mestres (CRUD/404), AI fallback por regras, Auth edge cases e Health."""

import uuid
import pytest
from httpx import ASGITransport, AsyncClient

import src.core.models
from src.core.database import async_session_factory, init_db
from src.core.security import create_access_token, hash_password
from src.main import app, seed_initial_data


def _token_headers(email: str, role: str) -> dict[str, str]:
    token = create_access_token({"sub": email, "name": role.title(), "role": role})
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_t14_rh_create_list_and_validation():
    """Valida criação e listagem de funcionários no módulo RH (ADMIN 201, LOGISTICA 403, salário inválido 422)."""
    await init_db()
    await seed_initial_data()

    admin_headers = _token_headers("admin@bamboo.com", "ADMIN")
    logistica_headers = _token_headers("logistica@bamboo.com", "LOGISTICA")
    unique_cpf = f"{uuid.uuid4().int % 900 + 100}.{uuid.uuid4().int % 900 + 100}.{uuid.uuid4().int % 900 + 100}-99"

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res_forbidden = await client.post(
            "/api/v1/employees",
            headers=logistica_headers,
            json={
                "name": "Sem Permissão",
                "cpf": unique_cpf,
                "role": "Auxiliar",
                "department": "Logística",
                "salary": 3000.0,
            },
        )
        assert res_forbidden.status_code == 403

        res_invalid = await client.post(
            "/api/v1/employees",
            headers=admin_headers,
            json={
                "name": "Salário Zero",
                "cpf": unique_cpf,
                "role": "Auxiliar",
                "department": "Logística",
                "salary": 0.0,
            },
        )
        assert res_invalid.status_code == 422

        res_create = await client.post(
            "/api/v1/employees",
            headers=admin_headers,
            json={
                "name": "Colaborador T14",
                "cpf": unique_cpf,
                "role": "Engenheiro de Dados",
                "department": "Tecnologia",
                "salary": 9500.0,
            },
        )
        assert res_create.status_code == 201
        created = res_create.json()
        assert created["cpf"] == unique_cpf

        res_list = await client.get("/api/v1/employees", headers=admin_headers)
        assert res_list.status_code == 200
        assert any(e["cpf"] == unique_cpf for e in res_list.json())


@pytest.mark.asyncio
async def test_t14_cadastros_customers_and_vehicles_create_delete_404():
    """Valida criação, exclusão (204) e erro 404 para clientes, veículos e produto inexistente."""
    await init_db()
    await seed_initial_data()

    admin_headers = _token_headers("admin@bamboo.com", "ADMIN")
    vendas_headers = _token_headers("vendas@bamboo.com", "VENDAS")
    logistica_headers = _token_headers("logistica@bamboo.com", "LOGISTICA")
    uid = uuid.uuid4().hex[:6]

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Cliente: criar (VENDAS -> 201), excluir (ADMIN -> 204), excluir novamente (-> 404)
        res_cust = await client.post(
            "/api/v1/customers",
            headers=vendas_headers,
            json={
                "name": f"Empresa T14 {uid}",
                "document": f"12.345.{uid[:3]}/0001-99",
                "email": f"contato_{uid}@empresa.com",
                "phone": "(81) 99999-0000",
                "delivery_address": "Av. Boa Viagem, 100 - Recife/PE",
                "credit_limit": 50000.0,
            },
        )
        assert res_cust.status_code == 201
        cust_id = res_cust.json()["id"]

        res_del_cust = await client.delete(f"/api/v1/customers/{cust_id}", headers=admin_headers)
        assert res_del_cust.status_code == 204

        res_del_cust_404 = await client.delete(f"/api/v1/customers/{cust_id}", headers=admin_headers)
        assert res_del_cust_404.status_code == 404

        # Veículo: criar (LOGISTICA -> 201), excluir (ADMIN -> 204), excluir novamente (-> 404)
        res_veh = await client.post(
            "/api/v1/vehicles",
            headers=logistica_headers,
            json={
                "plate": f"T14-{uid[:4].upper()}",
                "model": f"VUC T14 {uid}",
                "body_type": "Baú",
                "length_m": 4.5,
                "width_m": 2.1,
                "height_m": 2.2,
                "max_payload_kg": 3500.0,
            },
        )
        assert res_veh.status_code == 201
        veh_id = res_veh.json()["id"]

        res_del_veh = await client.delete(f"/api/v1/vehicles/{veh_id}", headers=admin_headers)
        assert res_del_veh.status_code == 204

        res_del_veh_404 = await client.delete(f"/api/v1/vehicles/{veh_id}", headers=admin_headers)
        assert res_del_veh_404.status_code == 404

        # Produto inexistente -> 404
        res_del_prod_404 = await client.delete("/api/v1/products/999999", headers=admin_headers)
        assert res_del_prod_404.status_code == 404


@pytest.mark.asyncio
async def test_t14_ai_rules_fallback_branches(monkeypatch):
    """Valida ramos do fallback por regras do AI Agent (saudação, toco e resumo financeiro ADMIN)."""
    from src.config.settings import settings

    await init_db()
    await seed_initial_data()
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    admin_headers = _token_headers("admin@bamboo.com", "ADMIN")
    logistica_headers = _token_headers("logistica@bamboo.com", "LOGISTICA")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res_none = await client.post(
            "/api/v1/ai/chat",
            headers=logistica_headers,
            json={"prompt": "Olá, o que você faz?"},
        )
        assert res_none.status_code == 200
        assert res_none.json()["engine"] == "regras"
        assert res_none.json()["tool_called"] == "none"

        res_toco = await client.post(
            "/api/v1/ai/chat",
            headers=logistica_headers,
            json={"prompt": "Quantas caixas cabem no toco?"},
        )
        assert res_toco.status_code == 200
        data_toco = res_toco.json()
        assert data_toco["engine"] == "regras"
        assert data_toco["tool_called"] == "calculate_truck_packing"
        assert data_toco["tool_result"]["truck_name"] == "Toco Urbano"

        res_fin = await client.post(
            "/api/v1/ai/chat",
            headers=admin_headers,
            json={"prompt": "Me mostre o resumo financeiro"},
        )
        assert res_fin.status_code == 200
        data_fin = res_fin.json()
        assert data_fin["engine"] == "regras"
        assert data_fin["tool_called"] == "resumo_financeiro"
        assert "total_payable" in data_fin["tool_result"]


@pytest.mark.asyncio
async def test_t14_auth_invalid_token_and_inactive_user_edge_cases():
    """Valida rejeição de token inválido (401), usuário inexistente no login (401) e usuário inativo (403)."""
    await init_db()
    await seed_initial_data()

    inactive_email = f"inativo_{uuid.uuid4().hex[:6]}@bamboo.com"
    async with async_session_factory() as session:
        session.add(
            src.core.models.UserORM(
                name="Usuário Inativo",
                email=inactive_email,
                password_hash=hash_password("senha123"),
                role="VENDAS",
                is_active=False,
            )
        )
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res_bad_token = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer token.invalido.aqui"},
        )
        assert res_bad_token.status_code == 401

        res_unknown_user = await client.post(
            "/api/v1/auth/login",
            json={"email": "naoexiste@bamboo.com", "password": "123"},
        )
        assert res_unknown_user.status_code == 401

        res_inactive_login = await client.post(
            "/api/v1/auth/login",
            json={"email": inactive_email, "password": "senha123"},
        )
        assert res_inactive_login.status_code == 403

        inactive_headers = _token_headers(inactive_email, "VENDAS")
        res_inactive_me = await client.get("/api/v1/auth/me", headers=inactive_headers)
        assert res_inactive_me.status_code == 403


@pytest.mark.asyncio
async def test_t14_root_and_health_endpoints():
    """Valida respostas da raiz '/' e '/health'."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res_root = await client.get("/")
        assert res_root.status_code == 200
        assert res_root.json()["docs"] == "/docs"

        res_health = await client.get("/health")
        assert res_health.status_code == 200
        assert res_health.json()["status"] == "healthy"
