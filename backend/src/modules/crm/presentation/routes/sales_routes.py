"""Roteadores FastAPI para o Módulo Comercial / Vendas."""

from typing import List, Literal, Optional
from datetime import datetime, timedelta
import uuid
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db_session
from src.core.models import FinancialEntryORM, SalesOrderORM, SalesOrderItemORM, StockBalanceORM, UserORM
from src.modules.auth.presentation.routes.auth_routes import require_roles
from src.modules.estoque.presentation.routes.estoque_routes import _stock_lock

router = APIRouter(prefix="/api/v1/sales", tags=["Comercial & Vendas"])


class SalesOrderItemInput(BaseModel):
    product_sku: str
    product_name: str
    quantity: int = Field(default=1, ge=1)
    unit_price: float = Field(default=0.0, ge=0)


class SalesOrderCreateDTO(BaseModel):
    customer_name: str
    representative_name: Optional[str] = "Vendas Diretas"
    items: List[SalesOrderItemInput]


class SalesOrderResponseDTO(BaseModel):
    id: int
    order_number: str
    customer_name: str
    representative_name: str
    total_amount: float
    status: str
    created_at: Optional[datetime] = None


class SalesStatusUpdateDTO(BaseModel):
    status: Literal["Em separação", "Expedido", "Entregue", "Cancelado"]


@router.post("", response_model=SalesOrderResponseDTO, status_code=status.HTTP_201_CREATED)
async def create_sales_order(
    dto: SalesOrderCreateDTO,
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["VENDAS"]))
):
    if not dto.items:
        raise HTTPException(status_code=400, detail="O pedido de venda deve conter ao menos um item.")

    ord_num = f"VEN-{datetime.utcnow().year}-{uuid.uuid4().hex[:6].upper()}"
    total = sum(it.quantity * it.unit_price for it in dto.items)
    due_date = (datetime.utcnow() + timedelta(days=30)).strftime("%d/%m/%Y")

    async with _stock_lock:
        for it in dto.items:
            stmt = (
                select(StockBalanceORM)
                .where(StockBalanceORM.product_sku == it.product_sku)
                .order_by(StockBalanceORM.quantity_available.desc())
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            res = await session.execute(stmt)
            balance = res.scalars().first()
            if not balance or balance.quantity_available < it.quantity:
                await session.rollback()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Saldo insuficiente para o SKU {it.product_sku}"
                )
            balance.quantity_available -= it.quantity
            balance.quantity_reserved += it.quantity
            await session.flush()

        order = SalesOrderORM(
            order_number=ord_num,
            customer_name=dto.customer_name,
            representative_name=dto.representative_name or "Vendas Diretas",
            total_amount=total,
            status="Confirmado"
        )
        session.add(order)
        await session.flush()

        for it in dto.items:
            it_orm = SalesOrderItemORM(
                order_id=order.id,
                product_sku=it.product_sku,
                product_name=it.product_name,
                quantity=it.quantity,
                unit_price=it.unit_price,
                total_price=it.quantity * it.unit_price
            )
            session.add(it_orm)

        fin_entry = FinancialEntryORM(
            entry_type="RECEBER",
            description=f"Venda {ord_num}",
            entity_name=dto.customer_name,
            category="Vendas",
            amount=total,
            due_date=due_date,
            status="Pendente"
        )
        session.add(fin_entry)

        await session.commit()
        await session.refresh(order)

    return SalesOrderResponseDTO(
        id=order.id,
        order_number=order.order_number,
        customer_name=order.customer_name,
        representative_name=order.representative_name,
        total_amount=order.total_amount,
        status=order.status,
        created_at=order.created_at
    )


@router.patch("/{order_id}/status", response_model=SalesOrderResponseDTO)
async def update_sales_order_status(
    order_id: int,
    dto: SalesStatusUpdateDTO,
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["VENDAS"]))
):
    stmt = select(SalesOrderORM).where(SalesOrderORM.id == order_id)
    res = await session.execute(stmt)
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pedido de venda não encontrado.")

    if dto.status == "Cancelado" and order.status != "Cancelado":
        items_stmt = select(SalesOrderItemORM).where(SalesOrderItemORM.order_id == order.id)
        items_res = await session.execute(items_stmt)
        items = items_res.scalars().all()

        async with _stock_lock:
            for it in items:
                bal_stmt = (
                    select(StockBalanceORM)
                    .where(StockBalanceORM.product_sku == it.product_sku)
                    .order_by(StockBalanceORM.quantity_reserved.desc())
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
                bal_res = await session.execute(bal_stmt)
                balance = bal_res.scalars().first()
                if balance:
                    release_qty = min(balance.quantity_reserved, it.quantity)
                    balance.quantity_reserved -= release_qty
                    balance.quantity_available += release_qty
                    await session.flush()

        fin_stmt = select(FinancialEntryORM).where(
            FinancialEntryORM.entry_type == "RECEBER",
            FinancialEntryORM.description == f"Venda {order.order_number}",
            FinancialEntryORM.status != "Cancelado"
        )
        fin_res = await session.execute(fin_stmt)
        for fin_entry in fin_res.scalars().all():
            fin_entry.status = "Cancelado"

    order.status = dto.status
    await session.commit()
    await session.refresh(order)
    return SalesOrderResponseDTO(
        id=order.id,
        order_number=order.order_number,
        customer_name=order.customer_name,
        representative_name=order.representative_name or "Vendas Diretas",
        total_amount=order.total_amount,
        status=order.status,
        created_at=order.created_at
    )


@router.get("", response_model=List[SalesOrderResponseDTO])
async def list_sales_orders(
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["VENDAS", "FINANCEIRO", "LOGISTICA"]))
):
    stmt = select(SalesOrderORM).order_by(SalesOrderORM.id.desc())
    res = await session.execute(stmt)
    orders = res.scalars().all()

    if not orders:
        seed = [
            SalesOrderORM(order_number="VEN-2026-0081", customer_name="Cliente Atlântico Ltda", total_amount=78200.0, status="Em separação"),
            SalesOrderORM(order_number="VEN-2026-0080", customer_name="Distribuidora Sul", total_amount=43150.0, status="Expedido")
        ]
        for it in seed:
            session.add(it)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
        stmt = select(SalesOrderORM).order_by(SalesOrderORM.id.desc())
        res = await session.execute(stmt)
        orders = res.scalars().all()

    return [
        SalesOrderResponseDTO(
            id=o.id,
            order_number=o.order_number,
            customer_name=o.customer_name,
            representative_name=o.representative_name or "Vendas Diretas",
            total_amount=o.total_amount,
            status=o.status,
            created_at=o.created_at
        )
        for o in orders
    ]
