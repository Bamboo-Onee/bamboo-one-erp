"""Testes de integração para as tarefas T5, T6, T7 e T8 do Bamboo One ERP."""

import uuid
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app, seed_initial_data
from src.core.database import async_session_factory, init_db
from src.core.models import FinancialEntryORM, SalesOrderORM, StockBalanceORM, StockMovementORM
from src.core.security import create_access_token


def _auth_header(email: str, role: str) -> dict[str, str]:
    token = create_access_token({"sub": email, "name": role.title(), "role": role})
    return {"Authorization": f"Bearer {token}"}


async def _seed_stock(sku: str, name: str, warehouse: str, available: int, reserved: int = 0) -> None:
    async with async_session_factory() as session:
        session.add(
            StockBalanceORM(
                product_sku=sku,
                product_name=name,
                warehouse_name=warehouse,
                quantity_available=available,
                quantity_reserved=reserved,
            )
        )
        await session.commit()


# ==============================================================================
# T5 — VENDA INTEGRADA AO ESTOQUE E FINANCEIRO
# ==============================================================================
@pytest.mark.asyncio
async def test_t5_sales_reserves_stock_and_creates_receivable():
    await init_db()
    await seed_initial_data()

    sku = f"SKU-T5-{uuid.uuid4().hex[:6].upper()}"
    await _seed_stock(sku, "Produto T5", "CD Principal", available=20, reserved=0)

    vendas_headers = _auth_header("vendas@bamboo.com", "VENDAS")
    finance_headers = _auth_header("admin@bamboo.com", "ADMIN")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/v1/sales",
            headers=vendas_headers,
            json={
                "customer_name": "Cliente T5",
                "items": [
                    {"product_sku": sku, "product_name": "Produto T5", "quantity": 5, "unit_price": 120.0}
                ],
            },
        )
        assert res.status_code == 201
        order_data = res.json()
        assert order_data["total_amount"] == 600.0

        # Estoque: disponível caiu 5 (20->15), reservado subiu 5 (0->5)
        bal_res = await client.get("/api/v1/stock/balances", headers=vendas_headers)
        assert bal_res.status_code == 200
        bal = next(b for b in bal_res.json() if b["product_sku"] == sku)
        assert bal["quantity_available"] == 15
        assert bal["quantity_reserved"] == 5

        # Financeiro: título RECEBER criado com valor da venda
        fin_res = await client.get("/api/v1/finance", headers=finance_headers)
        assert fin_res.status_code == 200
        entry = next(
            e for e in fin_res.json()
            if e["description"] == f"Venda {order_data['order_number']}"
        )
        assert entry["entry_type"] == "RECEBER"
        assert entry["entity_name"] == "Cliente T5"
        assert entry["category"] == "Vendas"
        assert entry["amount"] == 600.0
        assert entry["status"] == "Pendente"


@pytest.mark.asyncio
async def test_t5_sales_insufficient_stock_rolls_back_everything():
    await init_db()
    await seed_initial_data()

    sku = f"SKU-T5-LOW-{uuid.uuid4().hex[:6].upper()}"
    await _seed_stock(sku, "Produto Escasso", "CD Principal", available=3, reserved=0)

    vendas_headers = _auth_header("vendas@bamboo.com", "VENDAS")

    async with async_session_factory() as session:
        sales_before = len((await session.execute(select(SalesOrderORM))).scalars().all())
        fin_before = len((await session.execute(select(FinancialEntryORM))).scalars().all())

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/v1/sales",
            headers=vendas_headers,
            json={
                "customer_name": "Cliente Sem Saldo",
                "items": [
                    {"product_sku": sku, "product_name": "Produto Escasso", "quantity": 5, "unit_price": 50.0}
                ],
            },
        )
        assert res.status_code == 400
        assert f"Saldo insuficiente para o SKU {sku}" in res.json()["detail"]

        # Nada gravado: estoque, vendas e financeiro inalterados
        async with async_session_factory() as session:
            sales_after = len((await session.execute(select(SalesOrderORM))).scalars().all())
            fin_after = len((await session.execute(select(FinancialEntryORM))).scalars().all())
            bal = (
                await session.execute(select(StockBalanceORM).where(StockBalanceORM.product_sku == sku))
            ).scalar_one()
            assert sales_after == sales_before
            assert fin_after == fin_before
            assert bal.quantity_available == 3
            assert bal.quantity_reserved == 0


# ==============================================================================
# T6 — COMPRA INTEGRADA AO FINANCEIRO E ESTOQUE
# ==============================================================================
@pytest.mark.asyncio
async def test_t6_purchase_creates_payable_and_receives_into_stock_once():
    await init_db()
    await seed_initial_data()

    sku = f"SKU-T6-{uuid.uuid4().hex[:6].upper()}"
    admin_headers = _auth_header("admin@bamboo.com", "ADMIN")
    vendas_headers = _auth_header("vendas@bamboo.com", "VENDAS")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        po_res = await client.post(
            "/api/v1/purchases",
            headers=admin_headers,
            json={
                "supplier_name": "Fornecedor T6",
                "items": [
                    {"product_sku": sku, "product_name": "Insumo T6", "quantity": 12, "unit_price": 25.0}
                ],
            },
        )
        assert po_res.status_code == 201
        po = po_res.json()
        assert po["total_amount"] == 300.0

        # Título PAGAR gerado
        fin_res = await client.get("/api/v1/finance", headers=admin_headers)
        assert fin_res.status_code == 200
        payable = next(
            e for e in fin_res.json()
            if e["description"] == f"Compra {po['po_number']}"
        )
        assert payable["entry_type"] == "PAGAR"
        assert payable["category"] == "Compras"
        assert payable["amount"] == 300.0
        assert payable["status"] == "Pendente"

        # Perfil errado -> 403
        res_403 = await client.patch(
            f"/api/v1/purchases/{po['id']}/status",
            headers=vendas_headers,
            json={"status": "Aprovado"},
        )
        assert res_403.status_code == 403

        # Status inválido -> 422
        res_422 = await client.patch(
            f"/api/v1/purchases/{po['id']}/status",
            headers=admin_headers,
            json={"status": "Invalido"},
        )
        assert res_422.status_code == 422

        # Aprovado -> 200
        res_apr = await client.patch(
            f"/api/v1/purchases/{po['id']}/status",
            headers=admin_headers,
            json={"status": "Aprovado"},
        )
        assert res_apr.status_code == 200
        assert res_apr.json()["status"] == "Aprovado"

        # Recebido -> 200 e entrada no CD Principal
        res_rec = await client.patch(
            f"/api/v1/purchases/{po['id']}/status",
            headers=admin_headers,
            json={"status": "Recebido"},
        )
        assert res_rec.status_code == 200
        assert res_rec.json()["status"] == "Recebido"

        bal_res = await client.get("/api/v1/stock/balances", headers=admin_headers)
        bal = next(
            b for b in bal_res.json()
            if b["product_sku"] == sku and b["warehouse_name"] == "CD Principal"
        )
        assert bal["quantity_available"] == 12

        async with async_session_factory() as session:
            movs = (
                await session.execute(
                    select(StockMovementORM).where(StockMovementORM.product_sku == sku)
                )
            ).scalars().all()
            assert len(movs) == 1
            assert movs[0].movement_type == "Entrada"
            assert movs[0].quantity == 12

        # Repetir mudança após Recebido -> 400 (não duplica entrada)
        res_dup = await client.patch(
            f"/api/v1/purchases/{po['id']}/status",
            headers=admin_headers,
            json={"status": "Recebido"},
        )
        assert res_dup.status_code == 400


# ==============================================================================
# T7 — MUDANÇA DE STATUS NOS MÓDULOS + CANCELAMENTO DE VENDA + SUMMARY
# ==============================================================================
@pytest.mark.asyncio
async def test_t7_status_endpoints_rbac_validation_and_side_effects():
    await init_db()
    await seed_initial_data()

    admin_headers = _auth_header("admin@bamboo.com", "ADMIN")
    vendas_headers = _auth_header("vendas@bamboo.com", "VENDAS")
    logistica_headers = _auth_header("logistica@bamboo.com", "LOGISTICA")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Importações
        imp_res = await client.post(
            "/api/v1/imports",
            headers=logistica_headers,
            json={"supplier_name": "China Co"},
        )
        assert imp_res.status_code == 201
        imp_id = imp_res.json()["id"]

        assert (await client.patch(f"/api/v1/imports/{imp_id}/status", headers=vendas_headers, json={"status": "No porto"})).status_code == 403
        assert (await client.patch(f"/api/v1/imports/{imp_id}/status", headers=logistica_headers, json={"status": "Outro"})).status_code == 422
        r_imp = await client.patch(f"/api/v1/imports/{imp_id}/status", headers=logistica_headers, json={"status": "Desembaraçado"})
        assert r_imp.status_code == 200
        assert r_imp.json()["status"] == "Desembaraçado"

        # 2. Entregas
        del_res = await client.post(
            "/api/v1/deliveries",
            headers=logistica_headers,
            json={"customer_name": "Cli T7", "destination_city": "Recife/PE", "total_volumes": 10},
        )
        assert del_res.status_code == 201
        del_id = del_res.json()["id"]

        assert (await client.patch(f"/api/v1/deliveries/{del_id}/status", headers=vendas_headers, json={"status": "Em rota"})).status_code == 403
        assert (await client.patch(f"/api/v1/deliveries/{del_id}/status", headers=logistica_headers, json={"status": "Perdido"})).status_code == 422
        r_del = await client.patch(f"/api/v1/deliveries/{del_id}/status", headers=logistica_headers, json={"status": "Entregue"})
        assert r_del.status_code == 200
        assert r_del.json()["status"] == "Entregue"

        # 3. Vendas: mudança de status + cancelamento devolve reservado e cancela título RECEBER
        sku = f"SKU-T7-{uuid.uuid4().hex[:6].upper()}"
        await _seed_stock(sku, "Produto T7", "CD Principal", available=10, reserved=0)

        sale_res = await client.post(
            "/api/v1/sales",
            headers=vendas_headers,
            json={
                "customer_name": "Cliente Cancelamento",
                "items": [{"product_sku": sku, "product_name": "Produto T7", "quantity": 4, "unit_price": 50.0}],
            },
        )
        assert sale_res.status_code == 201
        sale = sale_res.json()

        assert (await client.patch(f"/api/v1/sales/{sale['id']}/status", headers=logistica_headers, json={"status": "Expedido"})).status_code == 403
        assert (await client.patch(f"/api/v1/sales/{sale['id']}/status", headers=vendas_headers, json={"status": "Invalido"})).status_code == 422

        r_cancel = await client.patch(
            f"/api/v1/sales/{sale['id']}/status",
            headers=vendas_headers,
            json={"status": "Cancelado"},
        )
        assert r_cancel.status_code == 200
        assert r_cancel.json()["status"] == "Cancelado"

        bal_res = await client.get("/api/v1/stock/balances", headers=vendas_headers)
        bal = next(b for b in bal_res.json() if b["product_sku"] == sku)
        assert bal["quantity_available"] == 10
        assert bal["quantity_reserved"] == 0

        fin_res = await client.get("/api/v1/finance", headers=admin_headers)
        fin_sale = next(e for e in fin_res.json() if e["description"] == f"Venda {sale['order_number']}")
        assert fin_sale["status"] == "Cancelado"

        # 4. Financeiro: status e /finance/summary apenas com Pendente
        sum_before = (await client.get("/api/v1/finance/summary", headers=admin_headers)).json()

        new_fin = await client.post(
            "/api/v1/finance",
            headers=admin_headers,
            json={
                "entry_type": "PAGAR",
                "description": f"Despesa T7 {uuid.uuid4().hex[:5]}",
                "entity_name": "Fornecedor T7",
                "amount": 1000.0,
            },
        )
        assert new_fin.status_code == 201
        fin_id = new_fin.json()["id"]

        sum_with_pending = (await client.get("/api/v1/finance/summary", headers=admin_headers)).json()
        assert round(sum_with_pending["total_payable"] - sum_before["total_payable"], 2) == 1000.0

        assert (await client.patch(f"/api/v1/finance/{fin_id}/status", headers=vendas_headers, json={"status": "Pago"})).status_code == 403
        assert (await client.patch(f"/api/v1/finance/{fin_id}/status", headers=admin_headers, json={"status": "Outro"})).status_code == 422

        r_paid = await client.patch(
            f"/api/v1/finance/{fin_id}/status",
            headers=admin_headers,
            json={"status": "Pago"},
        )
        assert r_paid.status_code == 200
        assert r_paid.json()["status"] == "Pago"

        sum_after_paid = (await client.get("/api/v1/finance/summary", headers=admin_headers)).json()
        assert sum_after_paid["total_payable"] == sum_before["total_payable"]


# ==============================================================================
# T8 — CORREÇÕES DO ESTOQUE (AJUSTE NEGATIVO E TRANSFERÊNCIA)
# ==============================================================================
@pytest.mark.asyncio
async def test_t8_stock_negative_adjustment_and_transfer():
    await init_db()
    await seed_initial_data()

    sku = f"SKU-T8-{uuid.uuid4().hex[:6].upper()}"
    await _seed_stock(sku, "Produto T8", "CD Principal", available=20, reserved=0)

    logistica_headers = _auth_header("logistica@bamboo.com", "LOGISTICA")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Ajuste negativo válido (-3 -> 17)
        r_adj = await client.post(
            "/api/v1/stock/movements",
            headers=logistica_headers,
            json={
                "movement_type": "Ajuste",
                "product_sku": sku,
                "product_name": "Produto T8",
                "warehouse_name": "CD Principal",
                "quantity": -3,
                "reason": "Avaria",
            },
        )
        assert r_adj.status_code == 201
        assert r_adj.json()["new_quantity_available"] == 17

        # 2. Ajuste negativo que deixaria saldo < 0 -> 400
        r_adj_neg = await client.post(
            "/api/v1/stock/movements",
            headers=logistica_headers,
            json={
                "movement_type": "Ajuste",
                "product_sku": sku,
                "product_name": "Produto T8",
                "warehouse_name": "CD Principal",
                "quantity": -25,
                "reason": "Erro",
            },
        )
        assert r_adj_neg.status_code == 400

        # 3. Entrada/Saída com quantidade <= 0 -> 422
        r_neg_in = await client.post(
            "/api/v1/stock/movements",
            headers=logistica_headers,
            json={
                "movement_type": "Entrada",
                "product_sku": sku,
                "product_name": "Produto T8",
                "warehouse_name": "CD Principal",
                "quantity": -5,
                "reason": "Inválido",
            },
        )
        assert r_neg_in.status_code == 422

        # 4. Transferência sem destination_warehouse -> 422
        r_no_dest = await client.post(
            "/api/v1/stock/movements",
            headers=logistica_headers,
            json={
                "movement_type": "Transferência",
                "product_sku": sku,
                "product_name": "Produto T8",
                "warehouse_name": "CD Principal",
                "quantity": 5,
                "reason": "Sem destino",
            },
        )
        assert r_no_dest.status_code == 422

        # 5. Transferência para o mesmo depósito -> 400
        r_same_dest = await client.post(
            "/api/v1/stock/movements",
            headers=logistica_headers,
            json={
                "movement_type": "Transferência",
                "product_sku": sku,
                "product_name": "Produto T8",
                "warehouse_name": "CD Principal",
                "destination_warehouse": "CD Principal",
                "quantity": 5,
                "reason": "Mesmo destino",
            },
        )
        assert r_same_dest.status_code == 400

        # 6. Transferência válida: 10 de CD Principal para CD Recife (17->7, Recife=10)
        r_trans = await client.post(
            "/api/v1/stock/movements",
            headers=logistica_headers,
            json={
                "movement_type": "Transferência",
                "product_sku": sku,
                "product_name": "Produto T8",
                "warehouse_name": "CD Principal",
                "destination_warehouse": "CD Recife",
                "quantity": 10,
                "reason": "Abastecimento Recife",
            },
        )
        assert r_trans.status_code == 201
        assert r_trans.json()["new_quantity_available"] == 7

        bal_res = await client.get("/api/v1/stock/balances", headers=logistica_headers)
        balances = [b for b in bal_res.json() if b["product_sku"] == sku]
        cd_princ = next(b for b in balances if b["warehouse_name"] == "CD Principal")
        cd_recife = next(b for b in balances if b["warehouse_name"] == "CD Recife")
        assert cd_princ["quantity_available"] == 7
        assert cd_recife["quantity_available"] == 10
