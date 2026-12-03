"""Roteadores FastAPI para o Módulo de AI Agent (Tool Calling).

O agente interpreta a intenção do operador em linguagem natural via Gemini (com fallback
determinístico por regras/palavras-chave), aciona as ferramentas do sistema e devolve
a resposta estruturada acompanhada de síntese explicativa.
"""

import logging
from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import settings
from src.core.database import get_db_session
from src.core.models import UserORM
from src.modules.ai_agent.application.tools.agent_tools import resumo_financeiro
from src.modules.ai_agent.infrastructure.clients.gemini_client import GeminiAgentClient
from src.modules.auth.presentation.routes.auth_routes import get_current_user
from src.modules.logistics.domain.services.packing_service import PackingService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/ai", tags=["AI Agent (Tool Calling)"])


class ChatMessageRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000, description="Pergunta ou instrução do operador em linguagem natural")
    truck_name: Optional[str] = "Truck Baú"
    cargo_quantity: Optional[int] = Field(default=44, ge=1, le=500)


class ChatMessageResponse(BaseModel):
    reply: str
    tool_called: str
    tool_parameters: Dict[str, Any]
    tool_result: Dict[str, Any]
    engine: Literal["gemini", "regras"] = "regras"


async def _fallback_rules_chat(
    req: ChatMessageRequest,
    current_user: UserORM,
    session: AsyncSession,
) -> ChatMessageResponse:
    """Fallback determinístico por palavras-chave quando GEMINI_API_KEY está vazia ou falha."""
    prompt_lower = req.prompt.lower()

    # Verifica solicitação financeira respeitando o perfil do usuário
    if any(term in prompt_lower for term in ["resumo financeiro", "financeiro", "contas a pagar", "contas a receber"]):
        fin_result = await resumo_financeiro(user_role=current_user.role, session=session)
        if "error" in fin_result:
            return ChatMessageResponse(
                reply="Você não tem permissão para acessar o resumo financeiro (restrito a ADMIN e FINANCEIRO).",
                tool_called="resumo_financeiro",
                tool_parameters={"user_role": current_user.role},
                tool_result=fin_result,
                engine="regras",
            )
        return ChatMessageResponse(
            reply=(
                f"Resumo financeiro atual: Contas a Pagar R$ {fin_result['total_payable']:,.2f}, "
                f"Contas a Receber R$ {fin_result['total_receivable']:,.2f}, "
                f"Saldo Projetado R$ {fin_result['projected_balance']:,.2f}."
            ),
            tool_called="resumo_financeiro",
            tool_parameters={"user_role": current_user.role},
            tool_result=fin_result,
            engine="regras",
        )

    # Tool Calling Determinístico: detecta solicitação de cubagem ou arrumação de caminhão
    if any(term in prompt_lower for term in ["caixa", "cabe", "arrum", "caminh", "baú", "otimiz", "truck", "toco", "carreta"]):
        tool_name = "calculate_truck_packing"

        truck_len = 8.2
        truck_wid = 2.45
        truck_hei = 2.6
        truck_max_kg = 14000.0
        truck_name = req.truck_name or "Truck Baú"

        if "toco" in prompt_lower:
            truck_name = "Toco Urbano"
            truck_len = 6.2
            truck_wid = 2.4
            truck_hei = 2.45
            truck_max_kg = 8500.0
        elif "carreta" in prompt_lower:
            truck_name = "Carreta LS"
            truck_len = 13.5
            truck_wid = 2.48
            truck_hei = 2.75
            truck_max_kg = 28000.0

        items = [
            {"name": "Caixa Master A", "quantity": 24, "length_m": 1.2, "width_m": 0.8, "height_m": 0.7, "weight_kg": 185.0},
            {"name": "Pallet B", "quantity": 8, "length_m": 1.0, "width_m": 1.0, "height_m": 1.45, "weight_kg": 410.0},
            {"name": "Volume Frágil", "quantity": 12, "length_m": 0.7, "width_m": 0.55, "height_m": 0.6, "weight_kg": 76.0},
        ]

        packing_result = await PackingService.calculate_packing_async(
            truck_name=truck_name,
            truck_length=truck_len,
            truck_width=truck_wid,
            truck_height=truck_hei,
            truck_max_weight_kg=truck_max_kg,
            items_data=items,
        )

        tool_params = {
            "vehicle": truck_name,
            "useful_dimensions": f"{truck_len}m x {truck_wid}m x {truck_hei}m",
            "max_payload": f"{truck_max_kg} kg",
            "cargo_items_count": len(items),
        }

        nl_reply = (
            f"Olá! Analisei sua solicitação com o motor matemático de 3D Bin Packing do Grupo Bamboo. "
            f"Para o veículo **{packing_result['truck_name']}**, o plano foi classificado como **{packing_result['status']}**.\n\n"
            f"📊 **Métricas Calculadas:**\n"
            f"- **Ocupação Volumétrica:** {packing_result['volumetric_efficiency_pct']}%\n"
            f"- **Peso Utilizado:** {packing_result['fitted_weight_kg']:,.1f} kg de {packing_result['max_payload_kg']:,.0f} kg ({packing_result['weight_efficiency_pct']}%)\n"
            f"- **Volumes Alocados:** {packing_result['total_items_allocated']}\n\n"
            f"💡 **Recomendação Operacional de Carregamento:**\n"
            f"{packing_result['alert_message']}\n"
            f"Posicione as bases de Pallet B no piso central para estabilização do centro de gravidade, "
            f"as Caixas Master A no fundo e reserve a área próxima à porta para os volumes frágeis."
        )

        return ChatMessageResponse(
            reply=nl_reply,
            tool_called=tool_name,
            tool_parameters=tool_params,
            tool_result=packing_result,
            engine="regras",
        )

    return ChatMessageResponse(
        reply=(
            "Olá! Sou o Assistente de Inteligência Logística do Grupo Bamboo. "
            "Posso ajudá-lo com cálculos exatos de cubagem 3D para caminhões, simulação de planos de carga, "
            "consulta de status de pedidos e verificação de capacidade de frota. "
            "Experimente perguntar: *'Quantas caixas padrão cabem no baú do Truck?'*"
        ),
        tool_called="none",
        tool_parameters={},
        tool_result={},
        engine="regras",
    )


@router.post("/chat", response_model=ChatMessageResponse, status_code=status.HTTP_200_OK)
async def chat_with_agent(
    req: ChatMessageRequest,
    current_user: UserORM = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    """Processa o prompt do operador via Gemini (Tool Calling) com fallback determinístico."""
    if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
        try:
            client = GeminiAgentClient(
                api_key=settings.GEMINI_API_KEY.strip(),
                model=settings.GEMINI_MODEL,
            )
            result = await client.generate_with_tools(
                prompt=req.prompt,
                user_role=current_user.role,
                session=session,
            )
            return ChatMessageResponse(**result)
        except Exception as exc:
            logger.warning("Falha na chamada ao Gemini, acionando fallback por regras: %s", type(exc).__name__)

    return await _fallback_rules_chat(req=req, current_user=current_user, session=session)
