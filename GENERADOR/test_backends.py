"""Pruebas rápidas de la capa de modelos. No necesitan gradio, GPU ni red.

Ejecutar:  python test_backends.py
"""

import os
import tempfile

import cv2
import numpy as np

import backends
from backends import SwapRequest, VideoBackend, get_backend, list_backends, register
from clip_checks import clip_notes


def make_clip(seconds, fps):
    path = os.path.join(tempfile.mkdtemp(), "clip.mp4")
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 64))
    for _ in range(int(seconds * fps)):
        w.write(np.zeros((64, 64, 3), dtype=np.uint8))
    w.release()
    return path


def test_registry_defaults():
    ids = [b.id for b in list_backends()]
    assert ids == ["h3_comfy", "mock"], ids


def test_enabled_backends_filter():
    os.environ["ENABLED_BACKENDS"] = "mock"
    assert [b.id for b in list_backends()] == ["mock"]
    assert get_backend("h3_comfy") is None
    del os.environ["ENABLED_BACKENDS"]


def test_h3_prompt_variants():
    b = get_backend("h3_comfy")
    full = b.build_prompt(SwapRequest(None, None, "the woman in red", True, False))
    assert full.startswith("Replace only the woman in red in <Video 1>")
    assert "Preserve the source video's camera" in full
    plain = b.build_prompt(SwapRequest(None, None, "the woman in red", False, False))
    assert plain == "Replace only the woman in red in <Video 1> with the character in <Picture 1>."
    short = b.build_prompt(SwapRequest(None, None, "the woman in red", True, True))
    assert short == "Swap the woman in red in <Video 1> with the character in <Picture 1>."


def test_h3_unavailable_without_url():
    os.environ.pop("COMFYUI_URL", None)
    ok, why = get_backend("h3_comfy").is_available()
    assert not ok and "COMFYUI_URL" in why


def test_mock_generates_copy():
    src = make_clip(1, 24)
    b = get_backend("mock")
    seen = []
    out = b.generate(SwapRequest(src, src, "x"), "p", progress=seen.append)
    assert os.path.exists(out) and out != src
    assert os.path.getsize(out) == os.path.getsize(src)
    assert seen


def test_clip_notes_warns_on_long_and_wrong_fps():
    limits = get_backend("h3_comfy").limits
    ok = clip_notes(make_clip(4, 24), limits)
    assert len(ok) == 1  # solo la línea informativa
    bad = clip_notes(make_clip(8, 30), limits)
    assert any("recorta" in n.lower() for n in bad)
    assert any("24 fps" in n for n in bad)


def test_custom_backend_can_be_registered():
    class Eco(VideoBackend):
        id = "eco"
        label = "Eco"

        def build_prompt(self, req):
            return "eco:" + req.target

    register(Eco())
    os.environ["ENABLED_BACKENDS"] = "eco"
    assert get_backend("eco").build_prompt(SwapRequest(None, None, "a")) == "eco:a"
    del os.environ["ENABLED_BACKENDS"]


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok  ", t.__name__)
    print(f"\n{len(tests)} pruebas correctas")
