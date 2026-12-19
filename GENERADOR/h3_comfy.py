"""Modelo MiniMax H3 + LoRA Character Swap, ejecutado en un servidor ComfyUI."""

import comfy_client

from .base import ModelLimits, SwapRequest, VideoBackend

MODEL_ID = "akatz-ai/MiniMax-H3-Character-Swap-LoRA"


class H3ComfyBackend(VideoBackend):
    id = "h3_comfy"
    label = "MiniMax H3 + Character Swap LoRA (ComfyUI)"
    description = (
        "Reemplaza un personaje del video usando una imagen de referencia. "
        "Experimental: los cortes duros, las expresiones faciales y los clips "
        "largos son poco fiables."
    )
    license_note = (
        "Licencia MiniMax H3 Community (no es Apache-2.0). Su concesión territorial "
        "estándar excluye EE. UU., la UE, el Reino Unido y Corea del Sur. Lee los "
        f"términos completos en https://huggingface.co/{MODEL_ID}."
    )
    # La ficha del modelo: clips de 4 a 5 s, 24 fps.
    limits = ModelLimits(max_seconds=5.0, fps=24.0)

    def is_available(self):
        if not comfy_client.is_configured():
            return False, "Falta la variable COMFYUI_URL (ver INSTALACION.md)."
        return True, ""

    def build_prompt(self, req: SwapRequest) -> str:
        target = (req.target or "").strip() or "the man in the purple shirt"
        if req.short_prompt:
            # Formato de los subtítulos de entrenamiento.
            return f"Swap {target} in <Video 1> with the character in <Picture 1>."
        prompt = f"Replace only {target} in <Video 1> with the character in <Picture 1>."
        if req.preserve:
            prompt += (
                " Keep the replacement character's identity, outfit, and art style from"
                " <Picture 1>. Preserve the source video's camera, background, lighting,"
                " objects, and all other people. Match the target person's position,"
                " scale, pose, and movement. Do not show the reference sheet or its"
                " background."
            )
        return prompt

    def generate(self, req, prompt, progress=None):
        return comfy_client.run_workflow(
            req.video_path, req.image_path, prompt, progress=progress
        )
