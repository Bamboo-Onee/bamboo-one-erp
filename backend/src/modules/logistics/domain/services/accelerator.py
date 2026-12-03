"""Camada de aceleração numérica para pré-filtro vetorial da frota.

Tenta utilizar CuPy (GPU/CUDA) e faz fallback automático para NumPy (CPU).
"""

from typing import Any, Dict, List

try:
    import cupy as xp  # type: ignore[import-not-found]
    BACKEND = "gpu"
except ImportError:
    import numpy as xp
    BACKEND = "cpu"


def pre_filtro_frota(
    itens: List[Dict[str, Any]],
    veiculos: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Filtra em lote (vetorizado com xp) os veículos que comportam volume e peso totais da carga.

    Descarta veículos cujo volume interno ou capacidade máxima de peso seja menor
    que o total exigido pelos itens antes de executar a cubagem 3D.
    """
    if not veiculos:
        return []

    if not itens:
        return list(veiculos)

    qty = xp.asarray([float(it.get("quantity", 1)) for it in itens], dtype=xp.float64)
    lengths = xp.asarray([float(it.get("length_m", 1.0)) for it in itens], dtype=xp.float64)
    widths = xp.asarray([float(it.get("width_m", 1.0)) for it in itens], dtype=xp.float64)
    heights = xp.asarray([float(it.get("height_m", 1.0)) for it in itens], dtype=xp.float64)
    weights = xp.asarray([float(it.get("weight_kg", 10.0)) for it in itens], dtype=xp.float64)

    total_volume = float(xp.sum(qty * lengths * widths * heights))
    total_weight = float(xp.sum(qty * weights))

    v_lengths = xp.asarray([float(v.get("truck_length", 0.0)) for v in veiculos], dtype=xp.float64)
    v_widths = xp.asarray([float(v.get("truck_width", 0.0)) for v in veiculos], dtype=xp.float64)
    v_heights = xp.asarray([float(v.get("truck_height", 0.0)) for v in veiculos], dtype=xp.float64)
    v_max_weights = xp.asarray([float(v.get("truck_max_weight_kg", 0.0)) for v in veiculos], dtype=xp.float64)

    v_volumes = v_lengths * v_widths * v_heights
    mask = (v_volumes >= total_volume) & (v_max_weights >= total_weight)

    mask_list = mask.get().tolist() if hasattr(mask, "get") else mask.tolist()
    return [v for v, keep in zip(veiculos, mask_list) if keep]
