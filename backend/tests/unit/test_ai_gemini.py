"""Testes unitários do Assistente Gemini com Tool Calling (cliente mockado, sem internet)."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import pytest
from httpx import ASGITransport, AsyncClient

from src.config.settings import settings
from src.core.database import init_db
from src.core.security import create_access_token
from src.main import app, seed_initial_data
from src.modules.ai_agent.application.tools.agent_tools import (
    comparar_frota,
    consultar_estoque,
    listar_vendas,
    resumo_financeiro,
)


def _auth_header(email: str, role: str) -> dict[str, str]:
    token = create_access_token({"sub": email, "name": role.title(), "role": role})
    return {"Authorization": f"Bearer {token}"}


def _make_fake_genai_client(first_response, second_response=None):
    """Cria um mock compatível com genai.Client().aio.models.generate_content."""
    side_effects = [first_response] if second_response is None else [first_response, second_response]
    generate_mock = AsyncMock(side_effect=side_effects)
    return SimpleNamespace(
        aio=SimpleNamespace(
            models=SimpleNamespace(generate_content=generate_mock)
        )
    )


@pytest.mark.asyncio
async def test_gemini_tool_calling_calcular_carga_3d(monkeypatch):
    """Com GEMINI_API_KEY preenchida, Gemini chama calcular_carga_3d e retorna engine='gemini'."""
    await init_db()
    await seed_initial_data()

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-gemini-key-for-test")

    first_resp = SimpleNamespace(
        function_calls=[SimpleNamespace(name="calcular_carga_3d", args={"veiculo": "carreta"})],
        candidates=[],
        text=None,
    )
    second_resp = SimpleNamespace(
        function_calls=[],
        candidates=[],
        text="Na Carreta LS todos os 44 volumes cabem com segurança.",
    )
    fake_client = _make_fake_genai_client(first_resp, second_resp)

    logistica_headers = _auth_header("logistica@bamboo.com", "LOGISTICA")
    transport = ASGITransport(app=app)

    with patch("src.modules.ai_agent.infrastructure.clients.gemini_client.genai.Client", return_value=fake_client):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post(
                "/api/v1/ai/chat",
                headers=logistica_headers,
                json={"prompt": "Quantas caixas cabem na carreta?"},
            )

    assert res.status_code == 200
    data = res.json()
    assert data["engine"] == "gemini"
    assert data["tool_called"] == "calcular_carga_3d"
    assert data["tool_parameters"] == {"veiculo": "carreta"}
    assert data["tool_result"]["truck_name"] == "Carreta LS"
    assert "volumetric_efficiency_pct" in data["tool_result"]
    assert "Carreta LS" in data["reply"]


@pytest.mark.asyncio
async def test_gemini_fallback_when_api_key_empty(monkeypatch):
    """Sem GEMINI_API_KEY, a rota usa o motor de regras e retorna engine='regras'."""
    await init_db()
    await seed_initial_data()

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    logistica_headers = _auth_header("logistica@bamboo.com", "LOGISTICA")
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/v1/ai/chat",
            headers=logistica_headers,
            json={"prompt": "Quantas caixas cabem na carreta?"},
        )

    assert res.status_code == 200
    data = res.json()
    assert data["engine"] == "regras"
    assert data["tool_called"] == "calculate_truck_packing"
    assert data["tool_result"]["truck_name"] == "Carreta LS"


@pytest.mark.asyncio
async def test_gemini_fallback_on_exception(monkeypatch):
    """Se o cliente Gemini lançar exceção, a rota cai graciosamente para engine='regras'."""
    await init_db()
    await seed_initial_data()

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-gemini-key-for-test")

    failing_client = SimpleNamespace(
        aio=SimpleNamespace(
            models=SimpleNamespace(
                generate_content=AsyncMock(side_effect=RuntimeError("API indisponível"))
            )
        )
    )

    logistica_headers = _auth_header("logistica@bamboo.com", "LOGISTICA")
    transport = ASGITransport(app=app)

    with patch("src.modules.ai_agent.infrastructure.clients.gemini_client.genai.Client", return_value=failing_client):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post(
                "/api/v1/ai/chat",
                headers=logistica_headers,
                json={"prompt": "Quantas caixas cabem no truck?"},
            )

    assert res.status_code == 200
    data = res.json()
    assert data["engine"] == "regras"
    assert data["tool_called"] == "calculate_truck_packing"


@pytest.mark.asyncio
async def test_gemini_rbac_blocks_vendas_from_financial_summary(monkeypatch):
    """Usuário VENDAS pedindo resumo financeiro recebe bloqueio de permissão (em Gemini e regras)."""
    await init_db()
    await seed_initial_data()

    vendas_headers = _auth_header("vendas@bamboo.com", "VENDAS")
    transport = ASGITransport(app=app)

    # 1. Via Gemini mockado chamando resumo_financeiro
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-gemini-key-for-test")
    first_resp = SimpleNamespace(
        function_calls=[SimpleNamespace(name="resumo_financeiro", args={})],
        candidates=[],
        text=None,
    )
    second_resp = SimpleNamespace(
        function_calls=[],
        candidates=[],
        text="Você não possui permissão para acessar o resumo financeiro.",
    )
    fake_client = _make_fake_genai_client(first_resp, second_resp)

    with patch("src.modules.ai_agent.infrastructure.clients.gemini_client.genai.Client", return_value=fake_client):
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res_gemini = await client.post(
                "/api/v1/ai/chat",
                headers=vendas_headers,
                json={"prompt": "Qual o resumo financeiro da empresa?"},
            )

    assert res_gemini.status_code == 200
    data_gemini = res_gemini.json()
    assert data_gemini["engine"] == "gemini"
    assert data_gemini["tool_called"] == "resumo_financeiro"
    assert "sem permissão" in data_gemini["tool_result"]["error"].lower()
    assert "permissão" in data_gemini["reply"].lower()

    # 2. Via fallback de regras (sem chave)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res_rules = await client.post(
            "/api/v1/ai/chat",
            headers=vendas_headers,
            json={"prompt": "Qual o resumo financeiro da empresa?"},
        )

    assert res_rules.status_code == 200
    data_rules = res_rules.json()
    assert data_rules["engine"] == "regras"
    assert "sem permissão" in data_rules["tool_result"]["error"].lower()
    assert "permissão" in data_rules["reply"].lower()


@pytest.mark.asyncio
async def test_agent_tools_direct_execution():
    """Valida execução direta das ferramentas comparar_frota, consultar_estoque, listar_vendas e resumo_financeiro."""
    await init_db()
    await seed_initial_data()

    fleet = await comparar_frota()
    assert "recommended_vehicle" in fleet
    assert len(fleet["fleet_simulations"]) == 3

    stock = await consultar_estoque()
    assert "items" in stock

    sales = await listar_vendas(limite=5)
    assert "orders" in sales

    fin_denied = await resumo_financeiro(user_role="VENDAS")
    assert fin_denied == {"error": "sem permissão para acessar resumo financeiro"}

    fin_allowed = await resumo_financeiro(user_role="FINANCEIRO")
    assert "total_payable" in fin_allowed
    assert "total_receivable" in fin_allowed
    assert "projected_balance" in fin_allowed
