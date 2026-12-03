"""Roteadores FastAPI para o Módulo de Compras Nacionais."""

from typing import List, Literal, Optional
from datetime import datetime, timedelta
import uuid
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db_session
from src.core.models import (
    FinancialEntryORM,
    PurchaseOrderORM,
    PurchaseOrderItemORM,
    StockBalanceORM,
    StockMovementORM,
    UserORM,
)
from src.modules.auth.presentation.routes.auth_routes import require_roles
from src.modules.estoque.presentation.routes.estoque_routes import _stock_lock

router = APIRouter(prefix="/api/v1/purchases", tags=["Compras Nacionais"])


class PurchaseItemInput(BaseModel):
    product_sku: str
    product_name: str
    quantity: int = Field(default=1, ge=1)
    unit_price: float = Field(default=0.0, ge=0)


class PurchaseOrderCreateDTO(BaseModel):
    supplier_name: str
    items: List[PurchaseItemInput]


class PurchaseOrderResponseDTO(BaseModel):
    id: int
    po_number: str
    supplier_name: str
    total_amount: float
    status: str
    created_at: Optional[datetime] = None


class PurchaseStatusUpdateDTO(BaseModel):
    status: Literal["Aberto", "Aprovado", "Recebido", "Cancelado"]


@router.post("", response_model=PurchaseOrderResponseDTO, status_code=status.HTTP_201_CREATED)
async def create_purchase_order(
    dto: PurchaseOrderCreateDTO,
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["COMPRAS"]))
):
    if not dto.items:
        raise HTTPException(status_code=400, detail="O pedido de compra deve conter ao menos um item.")

    po_num = f"PO-{datetime.utcnow().year}-{uuid.uuid4().hex[:6].upper()}"
    total = sum(it.quantity * it.unit_price for it in dto.items)
    due_date = (datetime.utcnow() + timedelta(days=30)).strftime("%d/%m/%Y")

    po = PurchaseOrderORM(
        po_number=po_num,
        supplier_name=dto.supplier_name,
        total_amount=total,
        status="Enviado"
    )
    session.add(po)
    await session.flush()

    for item in dto.items:
        it_orm = PurchaseOrderItemORM(
            po_id=po.id,
            product_sku=item.product_sku,
            product_name=item.product_name,
            quantity=item.quantity,
            unit_price=item.unit_price,
            total_price=item.quantity * item.unit_price
        )
        session.add(it_orm)

    fin_entry = FinancialEntryORM(
        entry_type="PAGAR",
        description=f"Compra {po_num}",
        entity_name=dto.supplier_name,
        category="Compras",
        amount=total,
        due_date=due_date,
        status="Pendente"
    )
    session.add(fin_entry)

    await session.commit()
    await session.refresh(po)
    return PurchaseOrderResponseDTO(
        id=po.id,
        po_number=po.po_number,
        supplier_name=po.supplier_name,
        total_amount=po.total_amount,
        status=po.status,
        created_at=po.created_at
    )


@router.patch("/{po_id}/status", response_model=PurchaseOrderResponseDTO)
async def update_purchase_order_status(
    po_id: int,
    dto: PurchaseStatusUpdateDTO,
    session: AsyncSession = Depends(get_db_session),
    current_user: UserORM = Depends(require_roles(["COMPRAS"]))
):
    stmt = select(PurchaseOrderORM).where(PurchaseOrderORM.id == po_id)
    res = await session.execute(stmt)
    po = res.scalar_one_or_none()
    if not po:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pedido de compra não encontrado.")

    if po.status in {"Recebido", "Cancelado"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Pedido de compra já está '{po.status}' e não pode ser alterado."
        )

    if dto.status == "Recebido":
        items_stmt = select(PurchaseOrderItemORM).where(PurchaseOrderItemORM.po_id == po.id)
        items_res = await session.execute(items_stmt)
        items = items_res.scalars().all()

        async with _stock_lock:
            for item in items:
                bal_stmt = (
                    select(StockBalanceORM)
                    .where(
                        StockBalanceORM.product_sku == item.product_sku,
                        StockBalanceORM.warehouse_name == "CD Principal"
                    )
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
                bal_res = await session.execute(bal_stmt)
                balance = bal_res.scalar_one_or_none()
                if not balance:
                    balance = StockBalanceORM(
                        product_sku=item.product_sku,
                        product_name=item.product_name,
                        warehouse_name="CD Principal",
                        quantity_available=item.quantity,
                        quantity_reserved=0
                    )
                    session.add(balance)
                    await session.flush()
                else:
                    balance.quantity_available += item.quantity
                    await session.flush()

                mov = StockMovementORM(
                    movement_number=f"MOV-{uuid.uuid4().hex[:6].upper()}",
                    movement_type="Entrada",
                    product_sku=item.product_sku,
                    warehouse_name="CD Principal",
                    quantity=item.quantity,
                    reason=f"Recebimento Compra {po.po_number}",
                    user_name=current_user.name
                )
                session.add(mov)

    po.status = dto.status
    await session.commit()
    await session.refresh(po)
    return PurchaseOrderResponseDTO(
        id=po.id,
        po_number=po.po_number,
        supplier_name=po.supplier_name,
        total_amount=po.total_amount,
        status=po.status,
        created_at=po.created_at
    )


@router.get("", response_model=List[PurchaseOrderResponseDTO])
async def list_purchase_orders(
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["COMPRAS", "FINANCEIRO", "LOGISTICA"]))
):
    stmt = select(PurchaseOrderORM).order_by(PurchaseOrderORM.id.desc())
    res = await session.execute(stmt)
    return [
        PurchaseOrderResponseDTO(
            id=po.id,
            po_number=po.po_number,
            supplier_name=po.supplier_name,
            total_amount=po.total_amount,
            status=po.status,
            created_at=po.created_at
        )
        for po in res.scalars().all()
    ]
