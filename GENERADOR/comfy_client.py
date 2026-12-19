"""Cliente HTTP para ejecutar un workflow de ComfyUI (formato API) desde el Space.

Flujo:
  1. sube el video y la imagen de referencia a ComfyUI (/upload/image),
  2. carga el workflow exportado con "Save (API Format)",
  3. inyecta archivos y prompt en los nodos indicados en workflow_map.json,
  4. envía el trabajo (/prompt) y espera el resultado (/history/<id>),
  5. descarga el video generado (/view) y devuelve su ruta local.

Variables de entorno:
  COMFYUI_URL          URL del servidor, p. ej. https://mi-servidor:8188   (obligatoria)
  COMFY_API_TOKEN      token Bearer si tienes un proxy con autenticación    (opcional)
  COMFY_WORKFLOW_PATH  ruta al workflow en formato API (def.: workflow_api.json)
  COMFY_MAP_PATH       ruta al mapa de nodos (def.: workflow_map.json)
  COMFY_TIMEOUT_S      tiempo máximo de espera en segundos (def.: 1800)
"""

import json
import os
import random
import shutil
import tempfile
import time
import uuid

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO_EXT = (".mp4", ".webm", ".mov", ".mkv", ".gif")


class ComfyConfigError(RuntimeError):
    pass


def _base_url() -> str:
    url = os.environ.get("COMFYUI_URL", "").strip().rstrip("/")
    if not url:
        raise ComfyConfigError("COMFYUI_URL no está configurada.")
    return url


def _headers() -> dict:
    token = os.environ.get("COMFY_API_TOKEN", "").strip()
    return {"Authorization": f"Bearer {token}"} if token else {}


def is_configured() -> bool:
    return bool(os.environ.get("COMFYUI_URL", "").strip())


def _load_json(env_name: str, default_name: str) -> dict:
    path = os.environ.get(env_name) or os.path.join(HERE, default_name)
    if not os.path.exists(path):
        raise ComfyConfigError(f"No se encontró {path}.")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _upload(base: str, local_path: str) -> str:
    """Sube un archivo al directorio input de ComfyUI y devuelve el nombre remoto."""
    remote_name = f"{uuid.uuid4().hex[:8]}_{os.path.basename(local_path)}"
    with open(local_path, "rb") as f:
        r = requests.post(
            f"{base}/upload/image",
            headers=_headers(),
            files={"image": (remote_name, f)},
            data={"overwrite": "true"},
            timeout=300,
        )
    r.raise_for_status()
    return r.json().get("name", remote_name)


def _set_input(workflow: dict, spec: dict, value):
    node = str(spec["node"])
    if node not in workflow:
        raise ComfyConfigError(f"El nodo {node} no existe en el workflow.")
    workflow[node].setdefault("inputs", {})[spec["field"]] = value


def _find_video_output(history_entry: dict, preferred_node: str | None):
    outputs = history_entry.get("outputs", {})
    nodes = [preferred_node] if preferred_node and preferred_node in outputs else list(outputs)
    for node_id in nodes:
        for items in outputs[node_id].values():
            if not isinstance(items, list):
                continue
            for item in items:
                if isinstance(item, dict) and str(item.get("filename", "")).lower().endswith(VIDEO_EXT):
                    return item
    return None


def run_workflow(video_path: str, image_path: str, prompt: str, progress=None) -> str:
    """Ejecuta el workflow y devuelve la ruta local del video resultante."""
    base = _base_url()
    mapping = _load_json("COMFY_MAP_PATH", "workflow_map.json")
    workflow = _load_json("COMFY_WORKFLOW_PATH", "workflow_api.json")
    timeout_s = int(os.environ.get("COMFY_TIMEOUT_S", "1800"))

    def tick(msg):
        if progress:
            progress(msg)

    tick("Subiendo archivos…")
    _set_input(workflow, mapping["video"], _upload(base, video_path))
    _set_input(workflow, mapping["image"], _upload(base, image_path))
    _set_input(workflow, mapping["prompt"], prompt)
    if "seed" in mapping:
        _set_input(workflow, mapping["seed"], random.randint(0, 2**31 - 1))

    tick("Enviando trabajo a ComfyUI…")
    client_id = uuid.uuid4().hex
    r = requests.post(
        f"{base}/prompt",
        headers=_headers(),
        json={"prompt": workflow, "client_id": client_id},
        timeout=60,
    )
    if r.status_code != 200:
        raise RuntimeError(f"ComfyUI rechazó el workflow: {r.text[:500]}")
    prompt_id = r.json()["prompt_id"]

    tick("Generando (puede tardar varios minutos)…")
    deadline = time.time() + timeout_s
    entry = None
    while time.time() < deadline:
        h = requests.get(f"{base}/history/{prompt_id}", headers=_headers(), timeout=30)
        h.raise_for_status()
        data = h.json()
        if prompt_id in data:
            entry = data[prompt_id]
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise RuntimeError(f"ComfyUI reportó un error: {json.dumps(status)[:500]}")
            if entry.get("outputs"):
                break
        time.sleep(3)
    if not entry or not entry.get("outputs"):
        raise TimeoutError(f"No hubo resultado tras {timeout_s} s.")

    item = _find_video_output(entry, str(mapping.get("output_node")) if mapping.get("output_node") else None)
    if not item:
        raise RuntimeError("El workflow terminó pero no produjo un archivo de video.")

    tick("Descargando resultado…")
    v = requests.get(
        f"{base}/view",
        headers=_headers(),
        params={
            "filename": item["filename"],
            "subfolder": item.get("subfolder", ""),
            "type": item.get("type", "output"),
        },
        stream=True,
        timeout=300,
    )
    v.raise_for_status()
    out_dir = tempfile.mkdtemp(prefix="h3swap_")
    out_path = os.path.join(out_dir, item["filename"])
    with open(out_path, "wb") as f:
        shutil.copyfileobj(v.raw, f)
    return out_path
