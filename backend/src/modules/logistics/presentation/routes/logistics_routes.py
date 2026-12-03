"""Roteadores FastAPI para o Módulo Logístico e Otimizador de Carga 3D."""

import asyncio
import os
import time
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, status

from src.core.models import UserORM
from src.modules.auth.presentation.routes.auth_routes import require_roles
from src.modules.logistics.domain.services.accelerator import BACKEND
from src.modules.logistics.domain.services.packing_service import PackingService

router = APIRouter(prefix="/api/v1/logistics", tags=["Logística & Otimizador 3D"])


class CargoItemInput(BaseModel):
    name: str = Field(..., min_length=1, max_length=120, description="Nome ou SKU do item")
    quantity: int = Field(default=1, ge=1, le=500, description="Quantidade de volumes (máx. 500 por SKU)")
    length_m: float = Field(..., gt=0, le=30.0, description="Comprimento em metros")
    width_m: float = Field(..., gt=0, le=30.0, description="Largura em metros")
    height_m: float = Field(..., gt=0, le=30.0, description="Altura em metros")
    weight_kg: float = Field(..., gt=0, le=50000.0, description="Peso unitário em kg")


class PackSimulationRequest(BaseModel):
    truck_name: str = Field(default="Truck Baú")
    truck_length: float = Field(default=8.2, gt=0, le=30.0)
    truck_width: float = Field(default=2.45, gt=0, le=10.0)
    truck_height: float = Field(default=2.6, gt=0, le=10.0)
    truck_max_weight_kg: float = Field(default=14000.0, gt=0, le=100000.0)
    items: List[CargoItemInput] = Field(..., min_length=1, max_length=50)


class FleetParallelSimulationRequest(BaseModel):
    items: List[CargoItemInput] = Field(..., min_length=1, max_length=50)


def _default_benchmark_items() -> List[CargoItemInput]:
    return [
        CargoItemInput(name="Caixa Master A", quantity=8, length_m=1.2, width_m=0.8, height_m=0.7, weight_kg=120.0),
        CargoItemInput(name="Pallet B", quantity=4, length_m=1.0, width_m=1.0, height_m=1.2, weight_kg=250.0),
    ]


class BenchmarkRequest(BaseModel):
    items: List[CargoItemInput] = Field(default_factory=_default_benchmark_items, min_length=1, max_length=50)
    repeticoes: int = Field(default=5, ge=1, le=10)


@router.post("/pack-simulation", status_code=status.HTTP_200_OK)
async def simulate_packing(
    req: PackSimulationRequest,
    current_user: UserORM = Depends(require_roles(["LOGISTICA"]))
) -> Dict[str, Any]:
    """Simula o cálculo matemático de 3D Bin Packing retornando taxa de ocupação e posições X, Y, Z."""
    items_dicts = [item.model_dump() for item in req.items]
    return await PackingService.calculate_packing_async(
        truck_name=req.truck_name,
        truck_length=req.truck_length,
        truck_width=req.truck_width,
        truck_height=req.truck_height,
        truck_max_weight_kg=req.truck_max_weight_kg,
        items_data=items_dicts
    )


@router.post("/pack-fleet-parallel", status_code=status.HTTP_200_OK)
async def simulate_fleet_parallel(
    req: FleetParallelSimulationRequest,
    current_user: UserORM = Depends(require_roles(["LOGISTICA"]))
) -> Dict[str, Any]:
    """Executa simulação paralela multi-core em toda a frota de caminhões e recomenda o melhor veículo."""
    items_dicts = [item.model_dump() for item in req.items]
    return await PackingService.calculate_fleet_parallel_async(items_dicts)


@router.post("/benchmark", status_code=status.HTTP_200_OK)
async def benchmark_parallelism(
    req: BenchmarkRequest,
    current_user: UserORM = Depends(require_roles(["LOGISTICA", "ADMIN"])),
) -> Dict[str, Any]:
    """Executa benchmark comparando cubagem 3D sequencial vs paralela na frota."""
    items_dicts = [item.model_dump() for item in req.items]
    fleet = PackingService.DEFAULT_FLEET_VEHICLES
    tasks_args = [
        (
            v["truck_name"],
            v["truck_length"],
            v["truck_width"],
            v["truck_height"],
            v["truck_max_weight_kg"],
            items_dicts,
        )
        for _ in range(req.repeticoes)
        for v in fleet
    ]

    pool = PackingService.get_process_pool()
    workers = getattr(pool, "_max_workers", min(os.cpu_count() or 2, 4))
    # Aquecimento real: garante que TODOS os processos do pool existam (sleep distribui 1 tarefa por processo)
    # e que cada um ja tenha importado o motor de cubagem antes da medicao.
    loop = asyncio.get_running_loop()
    await asyncio.gather(*(loop.run_in_executor(pool, time.sleep, 0.2) for _ in range(workers)))
    await asyncio.gather(*(PackingService.calculate_packing_async(*a) for a in (tasks_args * 2)[: workers * 2]))

    def _run_sequential() -> None:
        for args in tasks_args:
            PackingService.calculate_packing(*args)

    seq_start = time.perf_counter()
    await asyncio.to_thread(_run_sequential)
    seq_elapsed = max(time.perf_counter() - seq_start, 1e-6)

    par_start = time.perf_counter()
    await asyncio.gather(*(PackingService.calculate_packing_async(*args) for args in tasks_args))
    par_elapsed = max(time.perf_counter() - par_start, 1e-6)

    speedup = max(round(seq_elapsed / par_elapsed, 4), 0.0001)

    return {
        "sequential_s": round(seq_elapsed, 4),
        "parallel_s": round(par_elapsed, 4),
        "speedup": speedup,
        "workers": workers,
        "cpu_count": os.cpu_count() or 1,
        "simulations": len(tasks_args),
        "engine": BACKEND,
        "warmup": True,
    }
