# Cómo agregar otro modelo de video

La interfaz (`app.py`) no conoce ningún modelo en concreto. Cada modelo es una clase en `backends/` que cumple un contrato fijo. Para sumar uno nuevo no se toca la interfaz.

## Idea en una frase

Un modelo es como un aparato con un enchufe estándar: el Space es la pared. Mientras el aparato tenga el enchufe correcto (la clase `VideoBackend`), se puede conectar uno u otro.

## Pasos

1. Crea `backends/mi_modelo.py` con una clase que herede de `VideoBackend`.
2. Rellena estos puntos:

| Qué | Para qué |
|---|---|
| `id` | Identificador interno sin espacios (se usa en `ENABLED_BACKENDS`). |
| `label` | Nombre que ve el usuario en la lista desplegable. |
| `description` y `license_note` | Texto que se muestra al elegir el modelo; incluye su licencia. |
| `limits` | Duración y fps recomendados (solo generan avisos). |
| `is_available()` | Devuelve `(True, "")` si está listo o `(False, motivo)` si falta configuración. |
| `build_prompt(req)` | Arma el texto que ese modelo espera. Cada modelo tiene su propio formato. |
| `generate(req, prompt, progress)` | Genera el video y devuelve la ruta del archivo. |

3. Regístralo en `backends/__init__.py`:

```python
from .mi_modelo import MiModeloBackend
register(MiModeloBackend())
```

4. Actívalo con la variable de entorno:

```bash
export ENABLED_BACKENDS="h3_comfy,mi_modelo"
```

## Esqueleto

```python
from .base import ModelLimits, SwapRequest, VideoBackend


class MiModeloBackend(VideoBackend):
    id = "mi_modelo"
    label = "Mi modelo"
    description = "Qué hace y qué limitaciones tiene."
    license_note = "Licencia y condiciones de uso: léelas antes de publicar."
    limits = ModelLimits(max_seconds=8.0, fps=24.0)

    def is_available(self):
        import os
        if not os.environ.get("MI_MODELO_URL"):
            return False, "Falta MI_MODELO_URL."
        return True, ""

    def build_prompt(self, req: SwapRequest) -> str:
        return f"Reemplaza a {req.target} por el personaje de la imagen."

    def generate(self, req, prompt, progress=None):
        if progress:
            progress("Generando…")
        # Llama aquí a tu servidor o API y devuelve la ruta local del video.
        raise NotImplementedError
```

## Antes de publicar un modelo nuevo

- Lee su licencia: algunas limitan el uso comercial, el territorio o el tipo de contenido.
- Mantén la casilla de consentimiento de la interfaz; no es específica de ningún modelo.
- Escribe una prueba en `test_backends.py` (hay ejemplos) para su `build_prompt` y su `is_available`.

## Probar sin GPU

```bash
python test_backends.py        # capa de modelos y avisos del clip
python test_comfy_client.py    # cliente de ComfyUI contra un servidor falso
```
