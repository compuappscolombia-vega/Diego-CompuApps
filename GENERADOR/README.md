---
title: MiniMax H3 Character Swap LoRA
emoji: 🎭
colorFrom: purple
colorTo: indigo
sdk: gradio
app_file: app.py
pinned: false
license: other
models:
  - akatz-ai/MiniMax-H3-Character-Swap-LoRA
---

# MiniMax H3 Character Swap LoRA: demo

Demo Space for [akatz-ai/MiniMax-H3-Character-Swap-LoRA](https://huggingface.co/akatz-ai/MiniMax-H3-Character-Swap-LoRA),
an experimental LoRA that replaces a selected character in a video using a reference image.

## Architecture

- **This Space** is the web front end (Gradio, no GPU needed).
- **`backends/`** is a swappable model layer: every model implements the same contract (`VideoBackend`),
  so the interface does not depend on any single model. Included: `h3_comfy` and a `mock` test model.
  See `AGREGAR_MODELO.md` to add another one. `ENABLED_BACKENDS` (comma-separated ids) controls which are shown.
- **A separate GPU server with ComfyUI** runs the MiniMax H3 base model plus the LoRA.
- `comfy_client.py` sends the job to ComfyUI (upload, queue, poll, download) using an exported
  workflow (`workflow_api.json`) and a node map (`workflow_map.json`).

If `COMFYUI_URL` is not set, the H3 model reports itself as unavailable and only the prompt is built.

## Tests

`python test_backends.py` and `python test_comfy_client.py` run without GPU, network or gradio.

## Setup

See `INSTALACION.md` for the full step-by-step guide (server, models, workflow export, Space deployment, troubleshooting).

## Responsible use and license

The adapter is under the MiniMax H3 Community License Agreement, which is not Apache-2.0 and excludes the
US, EU, UK and Republic of Korea from its standard territorial grant. Read the full terms on the model page.
The app requires a consent and rights confirmation before generating, and must not be used for sexual content
of real people, content involving minors, or deceptive impersonation.
