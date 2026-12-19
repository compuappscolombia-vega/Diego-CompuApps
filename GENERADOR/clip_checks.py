"""Revisión del clip de entrada contra los límites que recomienda cada modelo."""


def inspect_video(path):
    """Devuelve (duración_s, fps) o None si no se puede leer."""
    try:
        import cv2

        cap = cv2.VideoCapture(path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 0
        frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
        cap.release()
        if fps <= 0 or frames <= 0:
            return None
        return frames / fps, fps
    except Exception:
        return None


def clip_notes(path, limits):
    """Avisos sobre el clip según los límites del modelo (no bloquean nada)."""
    info = inspect_video(path)
    if not info:
        return []
    duration, fps = info
    notes = [f"Clip de origen: {duration:.1f} s a {fps:.1f} fps."]
    if limits.max_seconds and duration > limits.max_seconds:
        notes.append(
            f"Este modelo rinde mejor con clips de hasta ~{limits.max_seconds:.0f} s. "
            "Considera recortarlo."
        )
    if limits.fps and abs(fps - limits.fps) > 0.5:
        notes.append(f"Este modelo recomienda {limits.fps:.0f} fps; el clip difiere.")
    return notes
