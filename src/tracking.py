import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import time
import json
import os
import subprocess
import sys

pyautogui.FAILSAFE = False
# === Constantes de Caminhos ===
# Os caminhos são calculados a partir da pasta deste arquivo, então o
# programa funciona não importa de qual pasta ele for executado.
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
SETTINGS_DIR = os.path.join(ROOT_DIR, "settings")
CONFIG_PATH = os.path.join(SETTINGS_DIR, "config.json")
CLICK_STATE_PATH = os.path.join(SETTINGS_DIR, "click_state.json")
OVERLAY_DIR = os.path.join(ROOT_DIR, "overlay")

# === Parâmetros Padrão ===
DEFAULT_SENSITIVITY = 6.0
DEFAULT_FIXATION_TIME = 1.2
FIXATION_DELAY = 0.3
FIXATION_TOLERANCE = 10
MOUTH_OPEN_THRESHOLD = 0.06
MENU_FIXATION_DURATION = 3.0
HISTORY_LENGTH = 10

# === Funções Utilitárias ===

def save_click_state(state: bool):
    try:
        os.makedirs(SETTINGS_DIR, exist_ok=True)
        with open(CLICK_STATE_PATH, 'w') as f:
            json.dump({"click_enabled": state}, f)
    except Exception as e:
        print("Erro ao salvar estado do clique:", e)

def load_config():
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, 'r') as f:
                config = json.load(f)
                return float(config.get("sensitivity", DEFAULT_SENSITIVITY)), float(config.get("fixation_time", DEFAULT_FIXATION_TIME))
    except json.JSONDecodeError:
        print("⚠️ AVISO: config.json inválido. Usando valores padrão.")
    return DEFAULT_SENSITIVITY, DEFAULT_FIXATION_TIME

def moving_average(history, new_value, length):
    history.append(new_value)
    if len(history) > length:
        history.pop(0)
    return np.mean(history)

def is_mouth_open(landmarks):
    return abs(landmarks[13].y - landmarks[14].y) > MOUTH_OPEN_THRESHOLD

def start_overlay():
    try:
        return subprocess.Popen(["npm", "start"], cwd=OVERLAY_DIR)
    except Exception as e:
        print("Erro ao iniciar overlay Electron:", e)
        return None

def open_settings_menu():
    return subprocess.Popen([sys.executable, os.path.join(SRC_DIR, "settings_window.py")])

def show_progress_indicator():
    return subprocess.Popen([sys.executable, os.path.join(SRC_DIR, "menu_indicator.py")])

def draw_landmark_points(frame, landmarks, indices, color, radius=6):
    points = []
    for idx in indices:
        x = int(landmarks[idx].x * frame.shape[1])
        y = int(landmarks[idx].y * frame.shape[0])
        points.append((x, y))
        cv2.circle(frame, (x, y), radius, color, -1)
    return points

def draw_lines_between_points(frame, points, color=(255, 255, 255), thickness=1):
    for i in range(len(points) - 1):
        cv2.line(frame, points[i], points[i + 1], color, thickness)

# === Função Principal ===

def main():
    cam = cv2.VideoCapture(0)
    face_mesh = mp.solutions.face_mesh.FaceMesh(refine_landmarks=True)
    screen_w, screen_h = pyautogui.size()

    sensitivity, fixation_time = load_config()

    x_history, y_history = [], []
    fixation_start = None
    fixation_ready = False
    last_cursor = None
    click_enabled = False
    menu_fixation_start = None
    menu_triggered = False
    menu_open = False
    menu_proc = None
    progress_proc = None
    mouth_open = False

    overlay_proc = start_overlay()
    pyautogui.moveTo(screen_w / 2, screen_h / 2)
    save_click_state(click_enabled)

    while True:
        if menu_open and menu_proc and menu_proc.poll() is not None:
            menu_open = False

        ret, frame = cam.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = face_mesh.process(rgb)

        if not result.multi_face_landmarks:
            continue

        landmarks = result.multi_face_landmarks[0].landmark
        frame_h, frame_w = frame.shape[:2]

        # --- Gesto da boca ---
        if is_mouth_open(landmarks):
            if not mouth_open:
                click_enabled = not click_enabled
                save_click_state(click_enabled)
                mouth_open = True
        else:
            mouth_open = False

        # --- Movimento dos olhos (olho direito: landmarks 474-477) ---
        eye_landmark = landmarks[475]
        screen_x = screen_w / 2 + (eye_landmark.x - 0.5) * screen_w * sensitivity
        screen_y = screen_h / 2 + (eye_landmark.y - 0.5) * screen_h * sensitivity
        screen_x = moving_average(x_history, screen_x, HISTORY_LENGTH)
        screen_y = moving_average(y_history, screen_y, HISTORY_LENGTH)
        screen_x = np.clip(screen_x, 0, screen_w)
        screen_y = np.clip(screen_y, 0, screen_h)
        pyautogui.moveTo(screen_x, screen_y)

        # --- Gaze no canto superior direito para abrir menu ---
        in_corner = screen_x > screen_w * 0.9 and screen_y < screen_h * 0.1
        if click_enabled and in_corner and not menu_open:
            if not menu_fixation_start and not menu_triggered:
                menu_fixation_start = time.time()
                progress_proc = show_progress_indicator()
            elif time.time() - menu_fixation_start >= MENU_FIXATION_DURATION:
                menu_triggered = True
                if progress_proc:
                    progress_proc.kill()
                menu_proc = open_settings_menu()
                menu_open = True
                menu_fixation_start = None
        else:
            if menu_fixation_start or menu_triggered:
                if progress_proc:
                    progress_proc.kill()
                    progress_proc = None
                menu_fixation_start = None
                if not in_corner:
                    menu_triggered = False

        # --- Clique por fixação ---
        current_cursor = (screen_x, screen_y)
        if click_enabled and last_cursor:
            distance = np.linalg.norm(np.array(current_cursor) - np.array(last_cursor))
            if distance < FIXATION_TOLERANCE:
                if fixation_start is None:
                    fixation_start = time.time()
                    fixation_ready = False
                elif not fixation_ready and time.time() - fixation_start >= FIXATION_DELAY:
                    fixation_ready = True
                    fixation_start = time.time()
                elif fixation_ready and time.time() - fixation_start >= fixation_time:
                    pyautogui.click()
                    fixation_start = None
                    fixation_ready = False
            else:
                fixation_start = None
                fixation_ready = False
        last_cursor = current_cursor

        # --- Desenho visual para depuração ---
        eye_right = draw_landmark_points(frame, landmarks, range(474, 478), (0, 0, 255))
        eye_left = draw_landmark_points(frame, landmarks, range(469, 473), (0, 0, 255))
        mouth = draw_landmark_points(frame, landmarks, [13, 14], (0, 255, 0), radius=8)
        draw_lines_between_points(frame, eye_right)
        draw_lines_between_points(frame, eye_left)
        if len(mouth) == 2:
            draw_lines_between_points(frame, mouth)

        cv2.imshow("FeelGaze - Eye Tracking", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cam.release()
    if overlay_proc:
        overlay_proc.kill()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()