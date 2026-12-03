"""Cliente Gemini (google-genai) com suporte a Tool Calling assíncrono e RBAC."""

from typing import Any, Dict, List, Optional
from google import genai
from google.genai import types
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import settings
from src.modules.ai_agent.application.tools.agent_tools import (
    calcular_carga_3d,
    comparar_frota,
    consultar_estoque,
    listar_vendas,
    resumo_financeiro,
)

SYSTEM_INSTRUCTION = (
    "Você é o Assistente Inteligente do Bamboo One ERP (Grupo Bamboo). "
    "Responda sempre em português do Brasil, de forma clara, objetiva e profissional. "
    "Quando o usuário perguntar sobre cubagem, carga de caminhão, frota, estoque, vendas ou financeiro, "
    "utilize as ferramentas disponíveis para obter os dados reais do sistema antes de responder. "
    "Se uma ferramenta retornar erro de permissão, informe claramente ao usuário que ele não possui permissão."
)

TOOL_DECLARATIONS: List[types.FunctionDeclaration] = [
    types.FunctionDeclaration(
        name="calcular_carga_3d",
        description="Calcula o empacotamento/cubagem 3D de uma carga em um veículo específico (toco, truck ou carreta).",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "veiculo": types.Schema(
                    type=types.Type.STRING,
                    description="Tipo de veículo: 'toco', 'truck' ou 'carreta'.",
                    enum=["toco", "truck", "carreta"],
                ),
                "itens": types.Schema(
                    type=types.Type.ARRAY,
                    description="Lista opcional de itens {name, quantity, length_m, width_m, height_m, weight_kg}.",
                    items=types.Schema(type=types.Type.OBJECT),
                ),
            },
            required=["veiculo"],
        ),
    ),
    types.FunctionDeclaration(
        name="comparar_frota",
        description="Compara em paralelo todos os veículos da frota (Toco, Truck e Carreta) para encontrar o mais eficiente.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "itens": types.Schema(
                    type=types.Type.ARRAY,
                    description="Lista opcional de itens {name, quantity, length_m, width_m, height_m, weight_kg}.",
                    items=types.Schema(type=types.Type.OBJECT),
                ),
            },
        ),
    ),
    types.FunctionDeclaration(
        name="consultar_estoque",
        description="Consulta saldos atuais de estoque nos depósitos do ERP, opcionalmente filtrando por SKU.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "sku": types.Schema(
                    type=types.Type.STRING,
                    description="Código SKU do produto (opcional).",
                ),
            },
        ),
    ),
    types.FunctionDeclaration(
        name="resumo_financeiro",
        description="Consulta o resumo financeiro (total a pagar, total a receber e saldo projetado). Restrito a ADMIN e FINANCEIRO.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={},
        ),
    ),
    types.FunctionDeclaration(
        name="listar_vendas",
        description="Lista os pedidos de venda mais recentes cadastrados no ERP.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "limite": types.Schema(
                    type=types.Type.INTEGER,
                    description="Quantidade máxima de pedidos a retornar (padrão 10).",
                ),
            },
        ),
    ),
]


async def _execute_tool(
    tool_name: str,
    tool_args: Dict[str, Any],
    user_role: str,
    session: Optional[AsyncSession] = None,
) -> Dict[str, Any]:
    """Despacha a chamada de ferramenta solicitada pelo modelo respeitando o perfil do usuário."""
    if tool_name == "calcular_carga_3d":
        return await calcular_carga_3d(
            veiculo=tool_args.get("veiculo", "truck"),
            itens=tool_args.get("itens"),
        )
    if tool_name == "comparar_frota":
        return await comparar_frota(itens=tool_args.get("itens"))
    if tool_name == "consultar_estoque":
        return await consultar_estoque(sku=tool_args.get("sku"), session=session)
    if tool_name == "resumo_financeiro":
        return await resumo_financeiro(user_role=user_role, session=session)
    if tool_name == "listar_vendas":
        return await listar_vendas(limite=tool_args.get("limite", 10), session=session)
    return {"error": f"Ferramenta desconhecida: {tool_name}"}


class GeminiAgentClient:
    """Cliente de integração com a API Gemini para Tool Calling."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model if model is not None else settings.GEMINI_MODEL
        self._client = genai.Client(api_key=self.api_key)

    async def generate_with_tools(
        self,
        prompt: str,
        user_role: str,
        session: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Envia o prompt ao Gemini, executa a ferramenta solicitada e retorna a resposta final."""
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=[types.Tool(function_declarations=TOOL_DECLARATIONS)],
        )

        first_response = await self._client.aio.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config,
        )

        function_calls = getattr(first_response, "function_calls", None) or []
        if not function_calls:
            return {
                "reply": (getattr(first_response, "text", None) or "").strip(),
                "tool_called": "none",
                "tool_parameters": {},
                "tool_result": {},
                "engine": "gemini",
            }

        fc = function_calls[0]
        tool_name = fc.name
        tool_args = dict(fc.args or {})
        tool_result = await _execute_tool(
            tool_name=tool_name,
            tool_args=tool_args,
            user_role=user_role,
            session=session,
        )

        candidates = getattr(first_response, "candidates", None) or []
        if candidates and getattr(candidates[0], "content", None) is not None:
            model_content = candidates[0].content
        else:
            model_content = types.Content(
                role="model",
                parts=[types.Part.from_function_call(name=tool_name, args=tool_args)],
            )

        tool_response_content = types.Content(
            role="user",
            parts=[types.Part.from_function_response(name=tool_name, response=tool_result)],
        )

        second_response = await self._client.aio.models.generate_content(
            model=self.model,
            contents=[prompt, model_content, tool_response_content],
            config=config,
        )

        return {
            "reply": (getattr(second_response, "text", None) or "").strip(),
            "tool_called": tool_name,
            "tool_parameters": tool_args,
            "tool_result": tool_result,
            "engine": "gemini",
        }
