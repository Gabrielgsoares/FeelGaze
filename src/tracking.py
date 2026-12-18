"""FeelGaze: controle o computador com os olhos (ou a cabeça) e a boca.

Como rodar:  python src/tracking.py

Teclas (com a janela da câmera selecionada):
    Q ou Esc  fecha o programa
    C         calibra de novo
    Espaço    pausa / retoma o controle do cursor
"""

import os
import subprocess
import sys
import time

import cv2
import pyautogui

from calibration_ui import run_calibration
from config import cursor_gain, load_config, mouth_threshold, smoothing_params
from face_geometry import EYES, features_for_mode, is_blinking, mouth_open_ratio
from face_tracker import FaceTracker
from filters import PointFilter
from gaze_model import load_model, save_model
from gestures import DwellClicker, HoldTrigger
from overlay_client import Overlay
from ui_text import draw_texts

# Sem isto o PyAutoGUI espera 0,1 s depois de cada movimento e o cursor fica travado.
pyautogui.PAUSE = 0
pyautogui.FAILSAFE = False

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_SCRIPT = os.path.join(SRC_DIR, "settings_window.py")

PREVIEW_WINDOW = "FeelGaze"
PREVIEW_WIDTH = 480

MOUTH_HOLD_TIME = 0.4  # segundos de boca aberta para ligar/desligar o clique
MENU_HOLD_TIME = 2.5  # segundos olhando para o canto para abrir os ajustes
CORNER_SIZE = 0.08  # tamanho do canto superior direito (fração da tela)

# Códigos de saída da janela de ajustes
SETTINGS_RECALIBRATE = 3
SETTINGS_QUIT = 4

SOUNDS = {
    "click": "/System/Library/Sounds/Tink.aiff",
    "on": "/System/Library/Sounds/Pop.aiff",
    "off": "/System/Library/Sounds/Bottle.aiff",
    "menu": "/System/Library/Sounds/Glass.aiff",
}


def check_accessibility():
    """No Mac, avisa se falta a permissão de Acessibilidade (sem ela o clique não funciona)."""
    if sys.platform != "darwin":
        return
    try:
        import ctypes

        lib = ctypes.cdll.LoadLibrary(
            "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
        )
        lib.AXIsProcessTrusted.restype = ctypes.c_bool
        trusted = lib.AXIsProcessTrusted()
    except (OSError, AttributeError):
        return
    if not trusted:
        print()
        print("⚠️  Falta a permissão de Acessibilidade: o FeelGaze não vai conseguir clicar.")
        print("    Abra Ajustes do Sistema → Privacidade e Segurança → Acessibilidade")
        print("    e ligue o Terminal (ou o app que você usa para rodar o FeelGaze).")
        print()


def open_camera(index):
    cam = cv2.VideoCapture(index)
    if not cam.isOpened():
        return None
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cam


class FeelGaze:
    def __init__(self, cam, tracker, overlay):
        self.cam = cam
        self.tracker = tracker
        self.overlay = overlay
        self.screen = tuple(pyautogui.size())
        self.start = time.monotonic()

        self.click_enabled = False
        self.paused = False
        self.face_found = False
        self.running = True
        self.cursor = (self.screen[0] / 2, self.screen[1] / 2)
        self.settings_proc = None

        self.apply_config(load_config())

    # --- Preferências e calibração ---

    def apply_config(self, cfg):
        self.cfg = cfg
        self.filter = PointFilter(**smoothing_params(cfg))
        self.dwell = DwellClicker(cfg["dwell_time"], cfg["dwell_radius"])
        self.mouth = HoldTrigger(MOUTH_HOLD_TIME)
        self.menu = HoldTrigger(MENU_HOLD_TIME)
        self.model = load_model(cfg["mode"], self.screen)

    def calibrate(self):
        self.overlay.send(calibrating=True)
        model = run_calibration(self.cam, self.tracker, self.screen, self.cfg["mode"])
        if model is not None:
            save_model(self.cfg["mode"], model)
            self.model = model
            self.play("menu")
            print(f"Calibração concluída. Precisão {model.quality()} (erro médio ~{model.error_px:.0f} px).")
        self.filter.reset()
        self.dwell.reset()

    # --- Sons ---

    def play(self, name):
        if self.cfg["sound"] and sys.platform == "darwin" and os.path.exists(SOUNDS[name]):
            subprocess.Popen(["afplay", SOUNDS[name]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # --- Janela de ajustes ---

    def open_settings(self):
        if self.settings_proc is None:
            self.play("menu")
            self.settings_proc = subprocess.Popen([sys.executable, SETTINGS_SCRIPT])

    def check_settings_closed(self):
        if self.settings_proc is None or self.settings_proc.poll() is None:
            return
        code = self.settings_proc.returncode
        self.settings_proc = None
        self.apply_config(load_config())
        if code == SETTINGS_QUIT:
            self.running = False
        elif code == SETTINGS_RECALIBRATE or self.model is None:
            self.calibrate()

    # --- Um quadro da câmera ---

    def step(self, frame, now):
        pts = self.tracker.process(frame, (now - self.start) * 1000)
        self.face_found = pts is not None
        dwell_progress = None
        menu_progress = None
        event = None

        if pts is None:
            # Sem rosto: o cursor fica parado e nada é clicado.
            self.dwell.reset()
            self.mouth.reset()
            self.menu.reset()
        else:
            _, toggled = self.mouth.update(now, mouth_open_ratio(pts) > mouth_threshold(self.cfg))
            if toggled:
                self.click_enabled = not self.click_enabled
                self.play("on" if self.click_enabled else "off")
                event = "toggle"
                self.dwell.reset()

            # Piscar só atrapalha o modo olhos. No modo cabeça, virar a cabeça para
            # cima deixa os olhos "meio fechados" na câmera e travava o cursor.
            blinking = self.cfg["mode"] == "eyes" and is_blinking(pts)
            if not self.paused and self.model is not None and not blinking:
                x, y = self.model.predict(features_for_mode(pts, self.cfg["mode"]))
                # Velocidade do cursor: aproxima ou afasta do centro da tela.
                gain = cursor_gain(self.cfg)
                x = self.screen[0] / 2 + (x - self.screen[0] / 2) * gain
                y = self.screen[1] / 2 + (y - self.screen[1] / 2) * gain
                x = min(max(x, 0), self.screen[0] - 1)
                y = min(max(y, 0), self.screen[1] - 1)
                self.cursor = self.filter(now, (x, y))
                pyautogui.moveTo(*self.cursor)

            if self.click_enabled and not self.paused:
                in_corner = (
                    self.cursor[0] > self.screen[0] * (1 - CORNER_SIZE)
                    and self.cursor[1] < self.screen[1] * CORNER_SIZE
                )
                menu_progress, open_menu = self.menu.update(now, in_corner and self.settings_proc is None)
                if open_menu:
                    self.open_settings()
                if in_corner:
                    self.dwell.reset()  # no canto o olhar abre os ajustes, não clica
                else:
                    dwell_progress, clicked = self.dwell.update(now, self.cursor)
                    if clicked:
                        pyautogui.click()
                        self.play("click")
                        event = "click"
            else:
                self.dwell.reset()
                self.menu.reset()

        self.overlay.send(
            x=round(self.cursor[0]),
            y=round(self.cursor[1]),
            click_enabled=self.click_enabled,
            face=self.face_found,
            paused=self.paused,
            calibrating=False,
            dwell=None if dwell_progress is None else round(dwell_progress, 2),
            menu=None if menu_progress is None else round(menu_progress, 2),
            event=event,
        )
        return pts

    # --- Janela da câmera ---

    def draw_preview(self, frame, pts):
        h, w = frame.shape[:2]
        scale = PREVIEW_WIDTH / w
        small = cv2.resize(frame, (PREVIEW_WIDTH, int(h * scale)))
        if pts is not None:
            aspect = w / h
            for eye in EYES:
                for idx in (*eye["corners"], eye["iris"]):
                    px = int(pts[idx][0] / aspect * PREVIEW_WIDTH)
                    py = int(pts[idx][1] * small.shape[0])
                    cv2.circle(small, (px, py), 3, (0, 220, 255) if idx == eye["iris"] else (255, 255, 255), -1)

        bar_h = 64
        canvas = cv2.copyMakeBorder(small, 0, bar_h, 0, 0, cv2.BORDER_CONSTANT, value=(30, 30, 30))
        if not self.face_found:
            status, color = "Rosto não encontrado: fique de frente para a câmera", (80, 200, 255)
        elif self.paused:
            status, color = "Pausado", (80, 200, 255)
        elif self.model is None:
            status, color = "Sem calibração: aperte C", (80, 200, 255)
        elif self.click_enabled:
            status, color = "Clique ATIVADO (abra a boca para desligar)", (120, 220, 120)
        else:
            status, color = "Clique DESATIVADO (abra a boca para ligar)", (200, 200, 200)
        y0 = small.shape[0]
        return draw_texts(canvas, [
            (status, (10, y0 + 8), 17, color, "left"),
            ("Q sair    C calibrar    Espaço pausar", (10, y0 + 36), 15, (160, 160, 160), "left"),
        ])

    def handle_key(self, key):
        if key in (ord("q"), ord("Q"), 27):
            self.running = False
        elif key in (ord("c"), ord("C")):
            self.calibrate()
        elif key == ord(" "):
            self.paused = not self.paused
            self.filter.reset()

    # --- Laço principal ---

    def run(self):
        pyautogui.moveTo(*self.cursor)
        if self.model is None:
            self.calibrate()

        failures = 0
        window_seen = False
        while self.running:
            self.check_settings_closed()
            ok, frame = self.cam.read()
            if not ok:
                failures += 1
                if failures > 30:
                    print("A câmera parou de responder.")
                    break
                time.sleep(0.05)
                continue
            failures = 0

            frame = cv2.flip(frame, 1)
            pts = self.step(frame, time.monotonic())
            cv2.imshow(PREVIEW_WINDOW, self.draw_preview(frame, pts))
            # waitKey roda sempre, com ou sem rosto: assim a janela nunca congela.
            key = cv2.waitKey(1) & 0xFF
            if key != 255:
                self.handle_key(key)
            visible = cv2.getWindowProperty(PREVIEW_WINDOW, cv2.WND_PROP_VISIBLE) >= 1
            if visible:
                window_seen = True
            elif window_seen:
                self.running = False  # a pessoa fechou a janela da câmera

    def close(self):
        if self.settings_proc is not None and self.settings_proc.poll() is None:
            self.settings_proc.terminate()


def main():
    print("FeelGaze iniciando...")
    check_accessibility()

    cfg = load_config()
    cam = open_camera(cfg["camera_index"])
    if cam is None:
        print("Não consegui abrir a câmera.")
        print("No Mac, libere a câmera em Ajustes do Sistema → Privacidade e Segurança → Câmera")
        print("para o Terminal (ou o app que você usa para rodar o FeelGaze) e tente de novo.")
        sys.exit(1)

    tracker = FaceTracker()
    overlay = Overlay()
    app = FeelGaze(cam, tracker, overlay)
    try:
        app.run()
    except KeyboardInterrupt:
        pass
    finally:
        app.close()
        overlay.close()
        tracker.close()
        cam.release()
        cv2.destroyAllWindows()
        print("FeelGaze encerrado.")


if __name__ == "__main__":
    main()
