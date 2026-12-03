"""Ferramentas assíncronas (Tool Calling) disponíveis para o agente de IA do Bamboo One ERP."""

from typing import Any, Dict, List, Literal, Optional
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import async_session_factory
from src.core.models import FinancialEntryORM, SalesOrderORM, StockBalanceORM
from src.modules.logistics.domain.services.packing_service import PackingService

DEFAULT_CARGO_ITEMS: List[Dict[str, Any]] = [
    {"name": "Caixa Master A", "quantity": 24, "length_m": 1.2, "width_m": 0.8, "height_m": 0.7, "weight_kg": 185.0},
    {"name": "Pallet B", "quantity": 8, "length_m": 1.0, "width_m": 1.0, "height_m": 1.45, "weight_kg": 410.0},
    {"name": "Volume Frágil", "quantity": 12, "length_m": 0.7, "width_m": 0.55, "height_m": 0.6, "weight_kg": 76.0},
]

VEHICLE_SPECS: Dict[str, Dict[str, Any]] = {
    "toco": {
        "truck_name": "Toco Urbano",
        "truck_length": 6.2,
        "truck_width": 2.4,
        "truck_height": 2.45,
        "truck_max_weight_kg": 8500.0,
    },
    "truck": {
        "truck_name": "Truck Baú",
        "truck_length": 8.2,
        "truck_width": 2.45,
        "truck_height": 2.6,
        "truck_max_weight_kg": 14000.0,
    },
    "carreta": {
        "truck_name": "Carreta LS",
        "truck_length": 13.5,
        "truck_width": 2.48,
        "truck_height": 2.75,
        "truck_max_weight_kg": 28000.0,
    },
}

FINANCE_ALLOWED_ROLES = {"ADMIN", "FINANCEIRO"}


def _normalize_vehicle(veiculo: str) -> Optional[Dict[str, Any]]:
    key = (veiculo or "").strip().lower()
    if key in VEHICLE_SPECS:
        return VEHICLE_SPECS[key]
    for k, spec in VEHICLE_SPECS.items():
        if k in key:
            return spec
    return None


async def calcular_carga_3d(
    veiculo: Literal["toco", "truck", "carreta"] = "truck",
    itens: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Calcula a cubagem 3D de uma carga em um veículo específico (toco, truck ou carreta)."""
    spec = _normalize_vehicle(veiculo)
    if spec is None:
        return {"error": f"Veículo inválido: '{veiculo}'. Utilize 'toco', 'truck' ou 'carreta'."}

    cargo = itens if itens else DEFAULT_CARGO_ITEMS
    return await PackingService.calculate_packing_async(
        truck_name=spec["truck_name"],
        truck_length=spec["truck_length"],
        truck_width=spec["truck_width"],
        truck_height=spec["truck_height"],
        truck_max_weight_kg=spec["truck_max_weight_kg"],
        items_data=cargo,
    )


async def comparar_frota(itens: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Compara em paralelo todos os veículos da frota (Toco, Truck, Carreta) para a carga informada."""
    cargo = itens if itens else DEFAULT_CARGO_ITEMS
    return await PackingService.calculate_fleet_parallel_async(items_data=cargo)


async def _fetch_stock(session: AsyncSession, sku: Optional[str]) -> Dict[str, Any]:
    stmt = select(StockBalanceORM).order_by(StockBalanceORM.product_sku.asc())
    if sku and sku.strip():
        stmt = stmt.where(StockBalanceORM.product_sku.ilike(f"%{sku.strip()}%"))
    res = await session.execute(stmt)
    rows = res.scalars().all()
    items = [
        {
            "product_sku": row.product_sku,
            "product_name": row.product_name,
            "warehouse_name": row.warehouse_name,
            "quantity_available": row.quantity_available,
            "quantity_reserved": row.quantity_reserved,
        }
        for row in rows
    ]
    return {"items": items, "total": len(items)}


async def consultar_estoque(
    sku: Optional[str] = None,
    session: Optional[AsyncSession] = None,
) -> Dict[str, Any]:
    """Consulta saldos atuais de estoque por depósito, opcionalmente filtrando por SKU."""
    if session is not None:
        return await _fetch_stock(session, sku)
    async with async_session_factory() as db_session:
        return await _fetch_stock(db_session, sku)


async def _fetch_finance_summary(session: AsyncSession) -> Dict[str, Any]:
    stmt = select(
        func.coalesce(func.sum(case((FinancialEntryORM.entry_type == "PAGAR", FinancialEntryORM.amount), else_=0.0)), 0.0),
        func.coalesce(func.sum(case((FinancialEntryORM.entry_type == "RECEBER", FinancialEntryORM.amount), else_=0.0)), 0.0),
    )
    res = await session.execute(stmt)
    row = res.one()
    payable = float(row[0] or 0.0)
    receivable = float(row[1] or 0.0)
    return {
        "total_payable": round(payable, 2),
        "total_receivable": round(receivable, 2),
        "projected_balance": round(receivable - payable, 2),
    }


async def resumo_financeiro(
    user_role: str,
    session: Optional[AsyncSession] = None,
) -> Dict[str, Any]:
    """Retorna o resumo financeiro (a pagar, a receber e saldo projetado) para perfis autorizados."""
    if (user_role or "").strip().upper() not in FINANCE_ALLOWED_ROLES:
        return {"error": "sem permissão para acessar resumo financeiro"}

    if session is not None:
        return await _fetch_finance_summary(session)
    async with async_session_factory() as db_session:
        return await _fetch_finance_summary(db_session)


async def _fetch_sales(session: AsyncSession, limite: int) -> Dict[str, Any]:
    safe_limit = max(1, min(int(limite or 10), 50))
    stmt = select(SalesOrderORM).order_by(SalesOrderORM.id.desc()).limit(safe_limit)
    res = await session.execute(stmt)
    rows = res.scalars().all()
    orders = [
        {
            "order_number": row.order_number,
            "customer_name": row.customer_name,
            "representative_name": row.representative_name,
            "total_amount": row.total_amount,
            "status": row.status,
        }
        for row in rows
    ]
    return {"orders": orders, "total": len(orders)}


async def listar_vendas(
    limite: int = 10,
    session: Optional[AsyncSession] = None,
) -> Dict[str, Any]:
    """Lista os pedidos de venda mais recentes do ERP."""
    if session is not None:
        return await _fetch_sales(session, limite)
    async with async_session_factory() as db_session:
        return await _fetch_sales(db_session, limite)
