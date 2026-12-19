# Guía de instalación paso a paso

El proyecto tiene dos partes:

1. **Servidor GPU con ComfyUI**: aquí corre el modelo MiniMax H3 con el LoRA. Es la parte pesada.
2. **El Space (interfaz web en Gradio)**: no necesita GPU; envía los trabajos al servidor de la parte 1.

El LoRA es solo un adaptador. El modelo base y los VAE se descargan aparte (ver ficha del modelo).

---

## Parte A. Servidor GPU con ComfyUI

### A1. Requisitos

- Linux con GPU NVIDIA y drivers CUDA instalados.
- Python 3.10 o superior, git y suficiente disco para los pesos del modelo base.
- VRAM: la ficha del modelo no indica requisitos de inferencia (el entrenamiento usó una GPU de 32 GB con descarga de capas). Revisa la página de `Comfy-Org/MiniMax-H3` para ver los requisitos del modelo base antes de alquilar o comprar hardware.

### A2. Instalar ComfyUI

```bash
git clone https://github.com/comfyanonymous/ComfyUI
cd ComfyUI
python3 -m venv venv && source venv/bin/activate
# Instala PyTorch con CUDA siguiendo las instrucciones de https://pytorch.org
pip install -r requirements.txt
```

Usa una versión reciente de ComfyUI: el soporte de H3 es nuevo y depende de nodos recientes.

### A3. Descargar los modelos

```bash
pip install -U "huggingface_hub[cli]"

# LoRA de intercambio de personaje
hf download akatz-ai/MiniMax-H3-Character-Swap-LoRA \
  h3_character_swap_pro4500_1000.safetensors \
  --local-dir ComfyUI/models/loras
```

Modelo base y VAE: entra a https://huggingface.co/Comfy-Org/MiniMax-H3, abre la pestaña **Files** y descarga los archivos que indica su README en las carpetas de ComfyUI que ahí se señalan. La ficha del LoRA usó como base `minimax_h3_ref2va_pruned_int8_convrot.safetensors`.

### A4. Arrancar ComfyUI y crear el workflow

```bash
python main.py --listen 127.0.0.1 --port 8188
```

1. Abre `http://127.0.0.1:8188` (usa un túnel SSH si el servidor es remoto).
2. Carga la plantilla de workflow **Ref2VA** de MiniMax H3 que acompaña a ComfyUI o al repositorio `Comfy-Org/MiniMax-H3`.
3. Añade un cargador de LoRA **solo para el modelo** con `h3_character_swap_pro4500_1000.safetensors` a **fuerza 1.0**.
4. Conecta el video de origen como `<Video 1>` y la imagen de referencia como `<Picture 1>`, a 24 fps.
5. Prueba el workflow en la propia interfaz con un clip corto de 4 a 5 segundos hasta que genere un resultado correcto.

### A5. Exportar el workflow en formato API

1. En Ajustes activa **Dev mode** y **Node ID badge mode** (así ves el número de cada nodo).
2. Usa **Save (API Format)** y guarda el archivo como `workflow_api.json`.
3. Cópialo a la carpeta del Space junto a `app.py`.

### A6. Rellenar `workflow_map.json`

Indica a la app en qué nodos y campos debe inyectar cada dato:

```json
{
  "video":  { "node": "10", "field": "video" },
  "image":  { "node": "11", "field": "image" },
  "prompt": { "node": "12", "field": "text" },
  "seed":   { "node": "13", "field": "seed" },
  "output_node": "20"
}
```

Sustituye los números y nombres de campo por los reales de tu `workflow_api.json`. `seed` y `output_node` son opcionales.

### A7. Exponer el servidor de forma segura

No publiques el puerto 8188 sin protección: ComfyUI no trae autenticación propia.

- Pon delante un proxy inverso (Nginx, Caddy o un túnel de Cloudflare) con HTTPS.
- Exige un token en la cabecera `Authorization: Bearer <token>` y guárdalo como `COMFY_API_TOKEN` en la app.

---

## Parte B. El Space (interfaz)

### B1. Probar en tu equipo

```bash
pip install -r requirements.txt
export COMFYUI_URL="https://tu-servidor"        # sin barra final
export COMFY_API_TOKEN="tu-token"                # solo si usas proxy con token
python app.py
```

Abre la URL local que imprime Gradio, elige el modelo, sube un clip corto y una imagen, marca la confirmación de consentimiento y pulsa **Generar**.

Para comprobar el flujo sin GPU, elige el modelo **Prueba** (devuelve el mismo video). Para ocultarlo en producción: `export ENABLED_BACKENDS="h3_comfy"`.

Pruebas automáticas (sin GPU, red ni gradio): `python test_backends.py` y `python test_comfy_client.py`.

### B2. Publicar en Hugging Face

```bash
hf auth login
hf repo create TU_USUARIO/minimax-h3-character-swap --repo-type space --space_sdk gradio
hf upload TU_USUARIO/minimax-h3-character-swap . --repo-type space
```

En el Space, ve a **Settings → Variables and secrets** y crea:

| Nombre | Tipo | Valor |
|---|---|---|
| `COMFYUI_URL` | Variable | URL de tu servidor ComfyUI |
| `COMFY_API_TOKEN` | Secret | Tu token (si aplica) |

El hardware del Space puede ser CPU básico, porque la GPU está en tu servidor.

---

## Parte C. Problemas frecuentes

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| "COMFYUI_URL is not set" | Falta la variable | Define `COMFYUI_URL` |
| "No se encontró workflow_api.json" | Falta el archivo | Cópialo junto a `app.py` (paso A5) |
| "El nodo X no existe en el workflow" | Mapa desactualizado | Corrige `workflow_map.json` (paso A6) |
| "ComfyUI rechazó el workflow" | Falta un modelo o un nodo | Lee el detalle del error; revisa los pasos A3 y A4 |
| El resultado no cambia al personaje | Prompt o clip inadecuado | Usa clips de 4 a 5 s y describe bien a quién reemplazar |
| Tiempo agotado | Clip largo o GPU lenta | Acorta el clip o sube `COMFY_TIMEOUT_S` |

## Variables de entorno

| Variable | Obligatoria | Descripción |
|---|---|---|
| `COMFYUI_URL` | Sí | URL base del servidor ComfyUI |
| `COMFY_API_TOKEN` | No | Token Bearer para el proxy |
| `COMFY_WORKFLOW_PATH` | No | Ruta al workflow API (por defecto `workflow_api.json`) |
| `COMFY_MAP_PATH` | No | Ruta al mapa de nodos (por defecto `workflow_map.json`) |
| `COMFY_TIMEOUT_S` | No | Espera máxima en segundos (por defecto 1800) |
| `ENABLED_BACKENDS` | No | Modelos visibles en la interfaz, separados por comas (por defecto `h3_comfy,mock`) |

## Uso responsable y licencia

El adaptador se publica bajo la MiniMax H3 Community License Agreement (no es Apache-2.0), con condiciones de uso aceptable, y excluye de su concesión territorial estándar a EE. UU., la UE, el Reino Unido y Corea del Sur. Léela completa en la página del modelo antes de usar o compartir resultados. La app exige confirmar que tienes los derechos y el consentimiento de las personas que aparecen, y no debe usarse para contenido sexual de personas reales, contenido con menores ni suplantación engañosa.
