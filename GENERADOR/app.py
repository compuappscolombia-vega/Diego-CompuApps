"""Space de demostración de intercambio de personajes en video.

La interfaz no conoce ningún modelo en concreto: habla con la capa
`backends/`, donde cada modelo implementa el mismo contrato (nombre, límites,
prompt y generación). Para agregar otro modelo ver AGREGAR_MODELO.md.

Modelos incluidos:
  - h3_comfy: MiniMax H3 + Character Swap LoRA en un servidor ComfyUI
              (requiere COMFYUI_URL, ver INSTALACION.md).
  - mock:     modelo de prueba que devuelve el mismo video.

Variables de entorno útiles: ENABLED_BACKENDS (qué modelos se muestran).
"""

import gradio as gr

from backends import SwapRequest, get_backend, list_backends
from clip_checks import clip_notes


def describe(backend_id):
    b = get_backend(backend_id)
    if not b:
        return "No hay modelos habilitados."
    ok, why = b.is_available()
    text = f"**{b.label}**\n\n{b.description}"
    if b.license_note:
        text += f"\n\n*{b.license_note}*"
    if not ok:
        text += f"\n\n⚠️ No disponible: {why}"
    return text


def generate(video, image, target, preserve, short, consent, backend_id,
             progress=gr.Progress()):
    backend = get_backend(backend_id)
    if backend is None:
        return "", None, "No hay un modelo seleccionado o habilitado."

    req = SwapRequest(
        video_path=video, image_path=image, target=target,
        preserve=preserve, short_prompt=short,
    )
    prompt = backend.build_prompt(req)

    if video is None or image is None:
        return prompt, None, "Sube primero un video de origen y una imagen de referencia."
    if not consent:
        return prompt, None, "Confirma la declaración de consentimiento y derechos antes de generar."

    notes = clip_notes(video, backend.limits)

    ok, why = backend.is_available()
    if not ok:
        notes.append(
            f"{why} El prompt de arriba queda listo para usarlo en tu propio flujo."
        )
        return prompt, None, "\n\n".join(notes)

    try:
        out = backend.generate(
            req, prompt, progress=lambda m: progress(None, desc=m)
        )
        notes.append("Listo.")
        return prompt, out, "\n\n".join(notes)
    except Exception as e:  # los errores del modelo se muestran en la interfaz
        notes.append(f"La generación falló: {e}")
        return prompt, None, "\n\n".join(notes)


_backends = list_backends()
_choices = [(b.label, b.id) for b in _backends]
_default = _backends[0].id if _backends else None

with gr.Blocks(title="Intercambio de personajes en video") as demo:
    gr.Markdown(
        "# Intercambio de personajes en video\n"
        "Reemplaza a un personaje seleccionado en un clip corto por otro "
        "tomado de una imagen de referencia. Elige el modelo a la derecha."
    )

    with gr.Row():
        with gr.Column():
            backend = gr.Dropdown(choices=_choices, value=_default, label="Modelo")
            info = gr.Markdown(describe(_default) if _default else "")
            video = gr.Video(label="Video de origen (ideal: 4 a 5 s a 24 fps)")
            image = gr.Image(label="Imagen del personaje de reemplazo", type="filepath")
            target = gr.Textbox(
                label="A quién reemplazar",
                value="the man in the purple shirt",
                info="Describe a la persona objetivo en el texto del prompt.",
            )
            preserve = gr.Checkbox(value=True, label="Añadir instrucciones de preservación")
            short = gr.Checkbox(value=False, label="Usar prompt corto (si el modelo lo admite)")
            consent = gr.Checkbox(
                value=False,
                label=(
                    "Tengo los derechos y el consentimiento de todas las personas que "
                    "aparecen en el video y la imagen, y no crearé contenido sexual de "
                    "personas reales, contenido con menores ni suplantación engañosa."
                ),
            )
            btn = gr.Button("Generar", variant="primary")
        with gr.Column():
            prompt_out = gr.Textbox(label="Prompt", lines=6, show_copy_button=True)
            video_out = gr.Video(label="Resultado")
            status = gr.Markdown()

    backend.change(describe, inputs=backend, outputs=info)
    btn.click(
        generate,
        inputs=[video, image, target, preserve, short, consent, backend],
        outputs=[prompt_out, video_out, status],
    )

if __name__ == "__main__":
    demo.launch()
