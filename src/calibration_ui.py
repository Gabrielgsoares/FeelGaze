"""Tela de calibração: mostra pontos na tela inteira enquanto a pessoa olha para eles."""

import time

import cv2
import numpy as np

from face_geometry import features_for_mode, is_blinking
from gaze_model import CalibrationError, CalibrationSequence, GazeModel, calibration_targets
from ui_text import draw_texts

WINDOW = "FeelGaze - Calibracao"
BG = (40, 30, 25)
WHITE = (255, 255, 255)
GRAY = (190, 190, 190)
ACCENT = (255, 170, 40)  # azul (BGR)
WARN = (80, 200, 255)  # amarelo (BGR)
HEAD_MIN_SPAN = 0.06

INSTRUCTIONS = {
    "eyes": (
        "Calibração do olhar",
        "Olhe para cada ponto azul até ele sumir.",
        "Mexa só os olhos e tente manter a cabeça parada.",
    ),
    "head": (
        "Calibração da cabeça",
        "Aponte o nariz para cada ponto azul, como se fosse uma lanterna.",
        "Mexa a cabeça de verdade, não só os olhos.",
    ),
}


class Cancelled(Exception):
    pass


def _open_window():
    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)


def _close_window():
    cv2.destroyWindow(WINDOW)
    for _ in range(5):  # no Mac a janela só some depois de alguns ciclos
        cv2.waitKey(1)


def _show(canvas):
    cv2.imshow(WINDOW, canvas)
    key = cv2.waitKey(1) & 0xFF
    if key in (27, ord("q")):  # Esc ou q cancelam
        raise Cancelled()


def _read_face(cam, tracker, start):
    ok, frame = cam.read()
    if not ok:
        return None
    frame = cv2.flip(frame, 1)
    return tracker.process(frame, (time.monotonic() - start) * 1000)


def _background(w, h, texts):
    canvas = np.full((h, w, 3), BG, dtype=np.uint8)
    return draw_texts(canvas, texts)


def run_calibration(cam, tracker, screen_size, mode):
    """Faz a calibração. Devolve um GazeModel, ou None se a pessoa cancelar."""
    w, h = int(screen_size[0]), int(screen_size[1])
    title, line1, line2 = INSTRUCTIONS[mode]
    start = time.monotonic()
    _open_window()
    try:
        _intro(cam, tracker, w, h, title, line1, line2, start)
        try:
            model, problem = _collect(cam, tracker, w, h, mode, start), None
        except CalibrationError as e:
            model, problem = None, str(e)
        _result(model, w, h, problem, mode)
        return model
    except Cancelled:
        return None
    finally:
        _close_window()


def _intro(cam, tracker, w, h, title, line1, line2, start):
    base = [
        (title, (w // 2, h // 2 - 150), 48, WHITE, "center"),
        (line1, (w // 2, h // 2 - 60), 30, GRAY, "center"),
        (line2, (w // 2, h // 2 - 20), 30, GRAY, "center"),
        ("Esc cancela", (w // 2, h - 70), 22, GRAY, "center"),
    ]
    screens = {}
    countdown_end = None
    while True:
        face = _read_face(cam, tracker, start)
        now = time.monotonic()
        if face is None:
            countdown_end = None
            key = "noface"
            extra = [("Não estou vendo seu rosto. Fique de frente para a câmera.", (w // 2, h // 2 + 70), 30, WARN, "center")]
        else:
            if countdown_end is None:
                countdown_end = now + 3.0
            remaining = countdown_end - now
            if remaining <= 0:
                return
            key = int(remaining) + 1
            extra = [(f"Começando em {key}...", (w // 2, h // 2 + 70), 34, ACCENT, "center")]
        if key not in screens:
            screens[key] = _background(w, h, base + extra)
        _show(screens[key])


def _collect(cam, tracker, w, h, mode, start):
    targets = calibration_targets(w, h)
    seq = CalibrationSequence(targets)
    total = len(targets)
    screens = {}
    while True:
        face = _read_face(cam, tracker, start)
        now = time.monotonic()
        if face is not None and not is_blinking(face):
            seq.add_sample(now, features_for_mode(face, mode))
        pos, phase, progress = seq.state(now)
        if phase == "done":
            break

        cache_key = (seq.index, face is None)
        if cache_key not in screens:
            # Texto entre os pontos de cima e o do centro, para não cobrir nenhum alvo.
            label_y = int(h * 0.27)
            texts = [(f"Ponto {seq.index + 1} de {total}", (w // 2, label_y), 24, GRAY, "center")]
            if face is None:
                texts.append(("Não estou vendo seu rosto", (w // 2, label_y + 40), 26, WARN, "center"))
            screens.clear()
            screens[cache_key] = _background(w, h, texts)
        canvas = screens[cache_key].copy()

        center = (int(pos[0]), int(pos[1]))
        if phase == "collect":
            outer = int(34 - 22 * progress)
            cv2.circle(canvas, center, outer, ACCENT, 3, cv2.LINE_AA)
        else:
            cv2.circle(canvas, center, 34, ACCENT, 3, cv2.LINE_AA)
        cv2.circle(canvas, center, 8, ACCENT, -1, cv2.LINE_AA)
        cv2.circle(canvas, center, 3, WHITE, -1, cv2.LINE_AA)
        _show(canvas)

    # No modo cabeça a pessoa precisa virar a cabeça de verdade (uns 4 graus para
    # cada lado, no mínimo). Se só mexer os olhos, o cursor ficaria sensível demais.
    min_span = HEAD_MIN_SPAN if mode == "head" else 0.0
    return GazeModel.fit(seq.samples, targets, (w, h), min_span=min_span)


def _result(model, w, h, problem, mode):
    if model is None:
        tip = "Na calibração da cabeça, mexa a cabeça (não só os olhos) até cada ponto." if mode == "head" else (
            "Olhe direto para cada ponto, com o rosto bem iluminado."
        )
        texts = [
            ("Não deu certo desta vez", (w // 2, h // 2 - 100), 44, WARN, "center"),
            (problem or "", (w // 2, h // 2 - 20), 28, GRAY, "center"),
            (tip, (w // 2, h // 2 + 20), 28, GRAY, "center"),
            ("Tente de novo com a tecla C (ou Calibrar de novo nos ajustes).", (w // 2, h // 2 + 60), 28, GRAY, "center"),
        ]
    else:
        quality = model.quality()
        texts = [
            ("Calibração concluída!", (w // 2, h // 2 - 80), 48, WHITE, "center"),
            (f"Precisão {quality}", (w // 2, h // 2), 34, ACCENT if quality != "ruim" else WARN, "center"),
        ]
        if quality != "boa":
            texts.append((
                "Dica: melhore a luz no rosto, fique a uns 50 cm da tela e calibre de novo (tecla C).",
                (w // 2, h // 2 + 60), 26, GRAY, "center",
            ))
    canvas = _background(w, h, texts)
    end = time.monotonic() + (2.5 if model is not None else 6.0)
    while time.monotonic() < end:
        cv2.imshow(WINDOW, canvas)
        if cv2.waitKey(30) & 0xFF in (27, 13, 32):
            break
