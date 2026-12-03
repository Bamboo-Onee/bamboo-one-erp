"""Roteadores FastAPI para Produção & Expedição / Entregas."""

from typing import List, Literal, Optional
from datetime import datetime
import uuid
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db_session
from src.core.models import DeliveryORM, UserORM
from src.modules.auth.presentation.routes.auth_routes import require_roles

router = APIRouter(prefix="/api/v1/deliveries", tags=["Produção & Entregas"])


class DeliveryCreateDTO(BaseModel):
    customer_name: str
    destination_city: str
    total_volumes: int = Field(default=1, ge=1)
    vehicle_plate: Optional[str] = "BRA-2E19"
    status: str = "Carga pronta"


class DeliveryResponseDTO(DeliveryCreateDTO):
    id: int
    delivery_number: str
    created_at: Optional[datetime] = None


@router.post("", response_model=DeliveryResponseDTO, status_code=status.HTTP_201_CREATED)
async def create_delivery(
    dto: DeliveryCreateDTO,
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["LOGISTICA"]))
):
    del_num = f"ENT-{uuid.uuid4().hex[:6].upper()}"
    deliv = DeliveryORM(
        delivery_number=del_num,
        customer_name=dto.customer_name,
        destination_city=dto.destination_city,
        total_volumes=dto.total_volumes,
        vehicle_plate=dto.vehicle_plate,
        status=dto.status
    )
    session.add(deliv)
    await session.commit()
    await session.refresh(deliv)
    return DeliveryResponseDTO(
        id=deliv.id,
        delivery_number=deliv.delivery_number,
        customer_name=deliv.customer_name,
        destination_city=deliv.destination_city,
        total_volumes=deliv.total_volumes,
        vehicle_plate=deliv.vehicle_plate,
        status=deliv.status,
        created_at=deliv.created_at
    )


class DeliveryStatusUpdateDTO(BaseModel):
    status: Literal["Pendente", "Carga pronta", "Em rota", "Entregue"]


@router.patch("/{delivery_id}/status", response_model=DeliveryResponseDTO)
async def update_delivery_status(
    delivery_id: int,
    dto: DeliveryStatusUpdateDTO,
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["LOGISTICA"]))
):
    stmt = select(DeliveryORM).where(DeliveryORM.id == delivery_id)
    res = await session.execute(stmt)
    deliv = res.scalar_one_or_none()
    if not deliv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entrega não encontrada.")

    deliv.status = dto.status
    await session.commit()
    await session.refresh(deliv)
    return DeliveryResponseDTO(
        id=deliv.id,
        delivery_number=deliv.delivery_number,
        customer_name=deliv.customer_name,
        destination_city=deliv.destination_city,
        total_volumes=deliv.total_volumes,
        vehicle_plate=deliv.vehicle_plate,
        status=deliv.status,
        created_at=deliv.created_at
    )


@router.get("", response_model=List[DeliveryResponseDTO])
async def list_deliveries(
    session: AsyncSession = Depends(get_db_session),
    _: UserORM = Depends(require_roles(["LOGISTICA", "VENDAS"]))
):
    stmt = select(DeliveryORM).order_by(DeliveryORM.id.desc())
    res = await session.execute(stmt)
    deliveries = res.scalars().all()

    if not deliveries:
        seed = [
            DeliveryORM(delivery_number="ENT-00618", customer_name="Cliente Atlântico Ltda", destination_city="Recife/PE", total_volumes=44, vehicle_plate="BRA-2E19", status="Carga pronta"),
            DeliveryORM(delivery_number="ENT-00617", customer_name="Cliente Horizonte", destination_city="Jaboatão/PE", total_volumes=28, vehicle_plate="PE-9812", status="Em rota")
        ]
        for it in seed:
            session.add(it)
        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
        stmt = select(DeliveryORM).order_by(DeliveryORM.id.desc())
        res = await session.execute(stmt)
        deliveries = res.scalars().all()

    return [
        DeliveryResponseDTO(
            id=d.id,
            delivery_number=d.delivery_number,
            customer_name=d.customer_name,
            destination_city=d.destination_city,
            total_volumes=d.total_volumes,
            vehicle_plate=d.vehicle_plate,
            status=d.status,
            created_at=d.created_at
        )
        for d in deliveries
    ]
