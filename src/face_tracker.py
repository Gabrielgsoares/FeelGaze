"""Encontra o rosto na imagem da câmera usando o MediaPipe Face Landmarker."""

import os

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

from config import ROOT_DIR
from face_geometry import NUM_LANDMARKS, landmarks_to_array

MODEL_PATH = os.path.join(ROOT_DIR, "models", "face_landmarker.task")


class FaceTracker:
    def __init__(self, model_path=MODEL_PATH):
        # Lê o modelo como bytes: evita problemas com acentos no caminho da pasta.
        with open(model_path, "rb") as f:
            model_bytes = f.read()
        options = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_buffer=model_bytes),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._landmarker = vision.FaceLandmarker.create_from_options(options)
        self._last_ts = -1

    def process(self, frame_bgr, timestamp_ms):
        """Devolve um array (478, 2) com os pontos do rosto, ou None se não achou rosto."""
        timestamp_ms = max(int(timestamp_ms), self._last_ts + 1)
        self._last_ts = timestamp_ms
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        if not result.face_landmarks:
            return None
        landmarks = result.face_landmarks[0]
        if len(landmarks) < NUM_LANDMARKS:
            return None
        h, w = frame_bgr.shape[:2]
        return landmarks_to_array(landmarks, w, h)

    def close(self):
        self._landmarker.close()
