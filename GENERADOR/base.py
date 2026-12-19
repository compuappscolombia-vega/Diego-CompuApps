"""Contrato común para todos los modelos de video.

Cada modelo se escribe como una clase que hereda de `VideoBackend` y rellena
cuatro cosas: cómo se llama, qué límites recomienda, cómo arma su prompt y
cómo genera el video. La interfaz (app.py) solo habla con este contrato, así
que agregar o cambiar un modelo no obliga a tocarla.
"""

from dataclasses import dataclass
from typing import Callable, Optional, Tuple


@dataclass
class SwapRequest:
    """Lo que el usuario pidió, sin detalles de ningún modelo concreto."""

    video_path: Optional[str]
    image_path: Optional[str]
    target: str = ""            # a quién reemplazar, en texto libre
    preserve: bool = True       # pedir que se conserve el resto de la escena
    short_prompt: bool = False  # versión corta del prompt si el modelo la admite


@dataclass
class ModelLimits:
    """Condiciones en las que el modelo rinde mejor (solo avisos, no bloquean)."""

    max_seconds: Optional[float] = None
    fps: Optional[float] = None


class VideoBackend:
    # Identificador interno, sin espacios (se usa en ENABLED_BACKENDS).
    id: str = "base"
    # Nombre que ve el usuario en la lista desplegable.
    label: str = "Modelo base"
    # Texto corto que se muestra al elegir el modelo.
    description: str = ""
    # Nota de licencia / uso aceptable que se muestra en la interfaz.
    license_note: str = ""
    limits: ModelLimits = ModelLimits()

    def is_available(self) -> Tuple[bool, str]:
        """(True, "") si está listo; (False, motivo) si falta configuración."""
        return True, ""

    def build_prompt(self, req: SwapRequest) -> str:
        raise NotImplementedError

    def generate(
        self,
        req: SwapRequest,
        prompt: str,
        progress: Optional[Callable[[str], None]] = None,
    ) -> str:
        """Genera el video y devuelve la ruta local del archivo resultante."""
        raise NotImplementedError
