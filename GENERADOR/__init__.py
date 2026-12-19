"""Registro de modelos disponibles.

Para agregar un modelo: crea una clase en backends/<nombre>.py (ver
AGREGAR_MODELO.md), impórtala aquí y regístrala con `register(...)`.

La variable de entorno ENABLED_BACKENDS (ids separados por comas) limita qué
modelos aparecen en la interfaz. Por defecto: h3_comfy,mock.
"""

import os
from typing import Dict, List, Optional

from .base import ModelLimits, SwapRequest, VideoBackend
from .h3_comfy import H3ComfyBackend
from .mock import MockBackend

_REGISTRY: Dict[str, VideoBackend] = {}


def register(backend: VideoBackend) -> None:
    _REGISTRY[backend.id] = backend


def _enabled_ids() -> List[str]:
    raw = os.environ.get("ENABLED_BACKENDS", "h3_comfy,mock")
    return [x.strip() for x in raw.split(",") if x.strip()]


def list_backends() -> List[VideoBackend]:
    """Modelos activos, en el orden de ENABLED_BACKENDS."""
    return [_REGISTRY[i] for i in _enabled_ids() if i in _REGISTRY]


def get_backend(backend_id: Optional[str]) -> Optional[VideoBackend]:
    for b in list_backends():
        if b.id == backend_id:
            return b
    return None


# Modelos incluidos de serie.
register(H3ComfyBackend())
register(MockBackend())

__all__ = [
    "ModelLimits",
    "SwapRequest",
    "VideoBackend",
    "get_backend",
    "list_backends",
    "register",
]
