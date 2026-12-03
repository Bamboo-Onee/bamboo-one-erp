"""Roteadores FastAPI para exportação de Relatórios em CSV (UTF-8 com BOM, separador ';')."""

import csv
import io
from typing import Iterable, Sequence
from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db_session
from src.core.models import FinancialEntryORM, SalesOrderORM, StockBalanceORM, UserORM
from src.modules.auth.presentation.routes.auth_routes import require_roles
from src.modules.logistics.domain.services.packing_service import PackingService

router = APIRouter(prefix="/api/v1/reports", tags=["Relatórios CSV"])

EXAMPLE_CARGO_ITEMS = [
    {"name": "Caixa Master A", "quantity": 24, "length_m": 1.2, "width_m": 0.8, "height_m": 0.7, "weight_kg": 185.0},
    {"name": "Pallet B", "quantity": 8, "length_m": 1.0, "width_m": 1.0, "height_m": 1.45, "weight_kg": 410.0},
    {"name": "Volume Frágil", "quantity": 12, "length_m": 0.7, "width_m": 0.55, "height_m": 0.6, "weight_kg": 76.0},
]


def _build_csv_response(headers: Sequence[str], rows: Iterable[Sequence[object]], filename: str) -> Response:
    """Gera resposta HTTP CSV em UTF-8 com BOM (\\ufeff) e separador ';' para abertura direta no Excel."""
    buffer = io.StringIO()
    buffer.write("\ufeff")
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)

    return Response(
        content=buffer.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/stock.csv")
async def export_stock_csv(
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["LOGISTICA", "COMPRAS", "VENDAS", "ADMIN"])),
) -> Response:
    """Exporta saldos de estoque em CSV."""
    stmt = select(StockBalanceORM).order_by(StockBalanceORM.id.asc())
    res = await session.execute(stmt)
    balances = res.scalars().all()

    rows = [
        [
            b.product_sku,
            b.product_name,
            b.warehouse_name,
            b.quantity_available,
            b.quantity_reserved,
        ]
        for b in balances
    ]
    return _build_csv_response(
        headers=["SKU", "Produto", "Depósito", "Disponível", "Reservado"],
        rows=rows,
        filename="estoque_bamboo.csv",
    )


@router.get("/finance.csv")
async def export_finance_csv(
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["FINANCEIRO", "ADMIN"])),
) -> Response:
    """Exporta lançamentos financeiros (Contas a Pagar e Receber) em CSV."""
    stmt = select(FinancialEntryORM).order_by(FinancialEntryORM.id.asc())
    res = await session.execute(stmt)
    entries = res.scalars().all()

    rows = [
        [
            e.id,
            e.entry_type,
            e.description,
            e.entity_name,
            e.category,
            f"{e.amount:.2f}",
            e.due_date,
            e.status,
        ]
        for e in entries
    ]
    return _build_csv_response(
        headers=["ID", "Tipo", "Descrição", "Entidade", "Categoria", "Valor (R$)", "Vencimento", "Status"],
        rows=rows,
        filename="financeiro_bamboo.csv",
    )


@router.get("/sales.csv")
async def export_sales_csv(
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["VENDAS", "FINANCEIRO", "ADMIN"])),
) -> Response:
    """Exporta pedidos de venda em CSV."""
    stmt = select(SalesOrderORM).order_by(SalesOrderORM.id.asc())
    res = await session.execute(stmt)
    orders = res.scalars().all()

    rows = [
        [
            o.order_number,
            o.customer_name,
            o.representative_name or "",
            f"{o.total_amount:.2f}",
            o.status,
        ]
        for o in orders
    ]
    return _build_csv_response(
        headers=["Pedido", "Cliente", "Representante", "Valor Total (R$)", "Status"],
        rows=rows,
        filename="vendas_bamboo.csv",
    )


@router.get("/fleet.csv")
async def export_fleet_csv(
    _: UserORM = Depends(require_roles(["LOGISTICA", "ADMIN"])),
) -> Response:
    """Exporta ocupação de cada veículo da frota para a carga de exemplo usando o PackingService."""
    fleet_plan = await PackingService.calculate_fleet_parallel_async(EXAMPLE_CARGO_ITEMS)
    simulations = fleet_plan.get("fleet_simulations", [])

    rows = [
        [
            sim.get("truck_name", ""),
            sim.get("status", ""),
            "Sim" if sim.get("is_viable") else "Não",
            sim.get("volumetric_efficiency_pct", 0.0),
            sim.get("weight_efficiency_pct", 0.0),
            sim.get("fitted_weight_kg", 0.0),
            sim.get("max_payload_kg", 0.0),
            sim.get("total_items_allocated", ""),
            sim.get("unfitted_items_count", 0),
        ]
        for sim in simulations
    ]
    return _build_csv_response(
        headers=[
            "Veículo",
            "Status",
            "Viável",
            "Ocupação Volumétrica (%)",
            "Ocupação Peso (%)",
            "Peso Alocado (kg)",
            "Capacidade Máxima (kg)",
            "Volumes Alocados",
            "Excedentes",
        ],
        rows=rows,
        filename="frota_ocupacao_bamboo.csv",
    )
