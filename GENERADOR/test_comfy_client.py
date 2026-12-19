"""Prueba el cliente de ComfyUI contra un servidor falso local (sin GPU ni red).

El servidor imita los cuatro endpoints que usa el cliente: /upload/image,
/prompt, /history/<id> y /view. Valida la inyección de datos en el workflow,
el sondeo del resultado y la descarga del video.

Ejecutar:  python test_comfy_client.py
"""

import json
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import comfy_client

STATE = {"uploads": [], "workflow": None, "polls": 0}
FAKE_VIDEO = b"VIDEO-BYTES-DE-PRUEBA"


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n)
        if self.path == "/upload/image":
            # El nombre del archivo viene en el multipart: filename="..."
            name = raw.split(b'filename="')[1].split(b'"')[0].decode()
            STATE["uploads"].append(name)
            return self._json({"name": name})
        if self.path == "/prompt":
            STATE["workflow"] = json.loads(raw)["prompt"]
            return self._json({"prompt_id": "abc123"})
        self._json({"error": "no"}, 404)

    def do_GET(self):
        if self.path.startswith("/history/abc123"):
            STATE["polls"] += 1
            if STATE["polls"] < 2:  # la primera consulta aún no tiene resultado
                return self._json({})
            return self._json({"abc123": {
                "status": {"status_str": "success"},
                "outputs": {"20": {"gifs": [
                    {"filename": "salida.mp4", "subfolder": "", "type": "output"}]}},
            }})
        if self.path.startswith("/view"):
            self.send_response(200)
            self.send_header("Content-Length", str(len(FAKE_VIDEO)))
            self.end_headers()
            self.wfile.write(FAKE_VIDEO)
            return
        self._json({}, 404)


def main():
    srv = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    tmp = tempfile.mkdtemp()
    workflow = {
        "10": {"inputs": {"video": ""}},
        "11": {"inputs": {"image": ""}},
        "12": {"inputs": {"text": ""}},
        "13": {"inputs": {"seed": 0}},
        "20": {"inputs": {}},
    }
    mapping = {
        "video": {"node": "10", "field": "video"},
        "image": {"node": "11", "field": "image"},
        "prompt": {"node": "12", "field": "text"},
        "seed": {"node": "13", "field": "seed"},
        "output_node": "20",
    }
    json.dump(workflow, open(os.path.join(tmp, "wf.json"), "w"))
    json.dump(mapping, open(os.path.join(tmp, "map.json"), "w"))
    for name in ("in.mp4", "ref.png"):
        open(os.path.join(tmp, name), "wb").write(b"x")

    os.environ["COMFYUI_URL"] = f"http://127.0.0.1:{srv.server_port}"
    os.environ["COMFY_WORKFLOW_PATH"] = os.path.join(tmp, "wf.json")
    os.environ["COMFY_MAP_PATH"] = os.path.join(tmp, "map.json")

    assert comfy_client.is_configured()
    msgs = []
    out = comfy_client.run_workflow(
        os.path.join(tmp, "in.mp4"), os.path.join(tmp, "ref.png"),
        "PROMPT DE PRUEBA", progress=msgs.append,
    )

    wf = STATE["workflow"]
    assert len(STATE["uploads"]) == 2
    assert wf["10"]["inputs"]["video"].endswith("in.mp4")
    assert wf["11"]["inputs"]["image"].endswith("ref.png")
    assert wf["12"]["inputs"]["text"] == "PROMPT DE PRUEBA"
    assert isinstance(wf["13"]["inputs"]["seed"], int) and wf["13"]["inputs"]["seed"] != 0
    assert STATE["polls"] >= 2
    assert open(out, "rb").read() == FAKE_VIDEO and out.endswith("salida.mp4")
    assert len(msgs) >= 3
    print("ok   subida, inyeccion en el workflow, sondeo y descarga")

    # Error de configuración: nodo inexistente en el mapa
    mapping["prompt"]["node"] = "99"
    json.dump(mapping, open(os.path.join(tmp, "map.json"), "w"))
    try:
        comfy_client.run_workflow(os.path.join(tmp, "in.mp4"), os.path.join(tmp, "ref.png"), "x")
        raise AssertionError("debia fallar")
    except comfy_client.ComfyConfigError as e:
        assert "99" in str(e)
    print("ok   error claro si el mapa apunta a un nodo inexistente")
    print("\n2 pruebas correctas")


if __name__ == "__main__":
    main()
