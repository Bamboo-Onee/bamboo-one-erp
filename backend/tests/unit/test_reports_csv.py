"""Testes Unitários para Relatórios CSV (/api/v1/reports/*.csv) e Seed de Usuários (T10 / T13)."""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete

import src.core.models
from src.core.database import async_session_factory, init_db
from src.core.security import create_access_token
from src.main import app, seed_initial_data


def _token_headers(email: str, role: str) -> dict[str, str]:
    token = create_access_token({"sub": email, "name": role.title(), "role": role})
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_seed_initial_data_creates_compras_and_financeiro_even_with_existing_admin():
    """[T13] Garante que compras@bamboo.com e financeiro@bamboo.com são criados mesmo em banco já com admin."""
    await init_db()
    await seed_initial_data()

    async with async_session_factory() as session:
        await session.execute(
            delete(src.core.models.UserORM).where(
                src.core.models.UserORM.email.in_(["compras@bamboo.com", "financeiro@bamboo.com"])
            )
        )
        await session.commit()

    await seed_initial_data()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for email, pwd, expected_role in [
            ("admin@bamboo.com", "admin123", "ADMIN"),
            ("logistica@bamboo.com", "logistica123", "LOGISTICA"),
            ("vendas@bamboo.com", "vendas123", "VENDAS"),
            ("compras@bamboo.com", "compras123", "COMPRAS"),
            ("financeiro@bamboo.com", "financeiro123", "FINANCEIRO"),
        ]:
            res = await client.post("/api/v1/auth/login", json={"email": email, "password": pwd})
            assert res.status_code == 200, f"Login falhou para {email}"
            assert res.json()["user"]["role"] == expected_role


@pytest.mark.asyncio
async def test_reports_csv_authorized_and_forbidden_roles():
    """[T10] Valida 200 + BOM UTF-8 + separador ';' + cabeçalho, 401 anônimo e 403 para perfis sem permissão."""
    await init_db()
    await seed_initial_data()

    admin_headers = _token_headers("admin@bamboo.com", "ADMIN")
    logistica_headers = _token_headers("logistica@bamboo.com", "LOGISTICA")
    vendas_headers = _token_headers("vendas@bamboo.com", "VENDAS")
    compras_headers = _token_headers("compras@bamboo.com", "COMPRAS")
    financeiro_headers = _token_headers("financeiro@bamboo.com", "FINANCEIRO")

    cases = [
        (
            "/api/v1/reports/stock.csv",
            [logistica_headers, compras_headers, vendas_headers, admin_headers],
            [financeiro_headers],
            "SKU;Produto;Depósito;Disponível;Reservado",
        ),
        (
            "/api/v1/reports/finance.csv",
            [financeiro_headers, admin_headers],
            [vendas_headers, logistica_headers, compras_headers],
            "ID;Tipo;Descrição;Entidade;Categoria;Valor (R$);Vencimento;Status",
        ),
        (
            "/api/v1/reports/sales.csv",
            [vendas_headers, financeiro_headers, admin_headers],
            [logistica_headers, compras_headers],
            "Pedido;Cliente;Representante;Valor Total (R$);Status",
        ),
        (
            "/api/v1/reports/fleet.csv",
            [logistica_headers, admin_headers],
            [vendas_headers, compras_headers, financeiro_headers],
            "Veículo;Status;Viável;Ocupação Volumétrica (%);Ocupação Peso (%)",
        ),
    ]

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for url, allowed_list, forbidden_list, expected_header in cases:
            res_anon = await client.get(url)
            assert res_anon.status_code == 401, f"{url} deveria retornar 401 para anônimo"

            for headers in forbidden_list:
                res_forbidden = await client.get(url, headers=headers)
                assert res_forbidden.status_code == 403, f"{url} deveria retornar 403 para perfil não autorizado"

            for headers in allowed_list:
                res_ok = await client.get(url, headers=headers)
                assert res_ok.status_code == 200, f"{url} deveria retornar 200"
                assert "text/csv" in res_ok.headers.get("content-type", "")
                assert "attachment; filename=" in res_ok.headers.get("content-disposition", "")
                assert res_ok.content.startswith(b"\xef\xbb\xbf"), f"{url} deve iniciar com UTF-8 BOM"
                text_body = res_ok.content.decode("utf-8-sig")
                assert text_body.startswith(expected_header), f"{url} cabeçalho inesperado: {text_body[:80]}"
                lines = [ln for ln in text_body.splitlines() if ln.strip()]
                assert len(lines) >= 2, f"{url} deveria ter cabeçalho e ao menos 1 linha de dados"
