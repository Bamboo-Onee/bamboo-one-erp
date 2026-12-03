"""Testes unitários e de API para o benchmark de paralelismo (T2) e pré-filtro vetorial (T4)."""

import os
import pytest
from httpx import ASGITransport, AsyncClient

from src.core.database import init_db
from src.core.security import create_access_token
from src.main import app, seed_initial_data
from src.modules.logistics.domain.services.accelerator import BACKEND, pre_filtro_frota


def _token_headers(email: str, role: str) -> dict[str, str]:
    token = create_access_token({"sub": email, "name": role.title(), "role": role})
    return {"Authorization": f"Bearer {token}"}


def test_pre_filtro_frota_discards_undersized_vehicle():
    """Valida que pre_filtro_frota descarta veículos que não comportam volume ou peso da carga."""
    itens = [
        {"name": "Pallet Grande", "quantity": 10, "length_m": 1.2, "width_m": 1.0, "height_m": 1.5, "weight_kg": 900.0}
    ]
    # Volume total = 10 * 1.8 = 18.0 m3 | Peso total = 9000.0 kg
    veiculos = [
        {"truck_name": "Toco Urbano", "truck_length": 6.2, "truck_width": 2.4, "truck_height": 2.45, "truck_max_weight_kg": 8500.0},
        {"truck_name": "Mini Van", "truck_length": 2.0, "truck_width": 1.5, "truck_height": 1.5, "truck_max_weight_kg": 2000.0},
        {"truck_name": "Truck Baú", "truck_length": 8.2, "truck_width": 2.45, "truck_height": 2.6, "truck_max_weight_kg": 14000.0},
        {"truck_name": "Carreta LS", "truck_length": 13.5, "truck_width": 2.48, "truck_height": 2.75, "truck_max_weight_kg": 28000.0},
    ]

    filtrados = pre_filtro_frota(itens, veiculos)
    nomes = [v["truck_name"] for v in filtrados]

    assert "Toco Urbano" not in nomes
    assert "Mini Van" not in nomes
    assert nomes == ["Truck Baú", "Carreta LS"]


@pytest.mark.asyncio
async def test_benchmark_endpoint_returns_metrics_200():
    """[PASSA 200] Executa benchmark sequencial vs paralelo e valida os 7 campos de retorno."""
    await init_db()
    await seed_initial_data()

    logistica_headers = _token_headers("logistica@bamboo.com", "LOGISTICA")
    repeticoes = 2
    payload = {
        "repeticoes": repeticoes,
        "items": [
            {"name": "Caixa A", "quantity": 2, "length_m": 1.0, "width_m": 0.8, "height_m": 0.5, "weight_kg": 50.0}
        ],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post("/api/v1/logistics/benchmark", headers=logistica_headers, json=payload)

    assert res.status_code == 200
    data = res.json()
    expected_keys = {"sequential_s", "parallel_s", "speedup", "workers", "cpu_count", "simulations", "engine", "warmup"}
    assert expected_keys.issubset(data.keys())
    assert data["speedup"] > 0
    assert data["simulations"] == 3 * repeticoes
    assert data["engine"] == BACKEND
    assert data["engine"] == "cpu"
    assert data["warmup"] is True


@pytest.mark.asyncio
async def test_benchmark_endpoint_rejects_excessive_repeticoes_422():
    """[BLOQUEADO 422] Rejeita repeticoes acima do limite permitido (50 > 10)."""
    await init_db()
    await seed_initial_data()

    admin_headers = _token_headers("admin@bamboo.com", "ADMIN")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/v1/logistics/benchmark",
            headers=admin_headers,
            json={"repeticoes": 50},
        )

    assert res.status_code == 422


@pytest.mark.asyncio
async def test_benchmark_endpoint_blocks_vendas_role_403():
    """[BLOQUEADO 403] Perfil VENDAS não pode acessar o benchmark de logística."""
    await init_db()
    await seed_initial_data()

    vendas_headers = _token_headers("vendas@bamboo.com", "VENDAS")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/v1/logistics/benchmark",
            headers=vendas_headers,
            json={"repeticoes": 1},
        )

    assert res.status_code == 403


@pytest.mark.asyncio
async def test_benchmark_endpoint_parallel_faster_than_sequential_after_warmup():
    """[PASSA 200] Chama /benchmark 2x seguidas e valida que na 2a chamada parallel_s < sequential_s."""
    if (os.cpu_count() or 1) < 2:
        pytest.skip("Requer >= 2 núcleos de CPU para validar paralelismo multi-core.")

    await init_db()
    await seed_initial_data()

    logistica_headers = _token_headers("logistica@bamboo.com", "LOGISTICA")
    payload = {
        "repeticoes": 5,
        "items": [
            {"name": "Caixa Master A", "quantity": 24, "length_m": 1.2, "width_m": 0.8, "height_m": 0.7, "weight_kg": 185.0},
            {"name": "Pallet B", "quantity": 8, "length_m": 1.0, "width_m": 1.0, "height_m": 1.45, "weight_kg": 410.0},
            {"name": "Volume Frágil", "quantity": 12, "length_m": 0.7, "width_m": 0.55, "height_m": 0.6, "weight_kg": 76.0},
        ],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res1 = await client.post("/api/v1/logistics/benchmark", headers=logistica_headers, json=payload)
        res2 = await client.post("/api/v1/logistics/benchmark", headers=logistica_headers, json=payload)

    assert res1.status_code == 200
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["warmup"] is True
    assert data2["simulations"] == 15
    assert data2["parallel_s"] < data2["sequential_s"]
