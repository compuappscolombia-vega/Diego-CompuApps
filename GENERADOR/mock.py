"""Modelo de prueba: no genera nada, devuelve el mismo video de entrada.

Sirve para probar la interfaz, las validaciones y el flujo completo sin
necesitar GPU ni servidor. Se puede ocultar en producción quitándolo de
ENABLED_BACKENDS.
"""

import os
import shutil
import tempfile

from .base import ModelLimits, SwapRequest, VideoBackend


class MockBackend(VideoBackend):
    id = "mock"
    label = "Prueba (devuelve el mismo video, no genera)"
    description = "Solo para probar la interfaz y el flujo. No modifica el video."
    limits = ModelLimits(max_seconds=5.0, fps=24.0)

    def build_prompt(self, req: SwapRequest) -> str:
        target = (req.target or "").strip() or "the selected person"
        return f"[mock] Replace {target} in the video with the character in the image."

    def generate(self, req, prompt, progress=None):
        if progress:
            progress("Copiando el video de entrada…")
        out_dir = tempfile.mkdtemp(prefix="mock_")
        out_path = os.path.join(out_dir, "resultado_prueba" + os.path.splitext(req.video_path)[1])
        shutil.copyfile(req.video_path, out_path)
        return out_path
