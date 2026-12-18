"""Medidas do rosto a partir dos pontos (landmarks) do MediaPipe.

Todas as funções recebem `pts`: um array numpy (478, 2) com x e y de cada ponto,
já corrigidos para a proporção da imagem (x multiplicado por largura/altura),
para que distâncias horizontais e verticais fiquem na mesma escala.
"""

import numpy as np

# Índices dos pontos do MediaPipe Face Mesh (com íris).
RIGHT_EYE = {"corners": (33, 133), "lids": (159, 145), "iris": 468}
LEFT_EYE = {"corners": (362, 263), "lids": (386, 374), "iris": 473}
EYES = (RIGHT_EYE, LEFT_EYE)
NOSE_TIP = 1
EYE_OUTER_CORNERS = (33, 263)
LIPS_VERTICAL = (13, 14)
LIPS_HORIZONTAL = (61, 291)

NUM_LANDMARKS = 478
BLINK_THRESHOLD = 0.15


def landmarks_to_array(landmarks, frame_w, frame_h):
    aspect = frame_w / frame_h
    return np.array([(lm.x * aspect, lm.y) for lm in landmarks], dtype=float)


def _eye_axes(pts, eye):
    """Eixo do olho: origem no canto da esquerda, u aponta para a direita, n para baixo."""
    a, b = pts[eye["corners"][0]], pts[eye["corners"][1]]
    if a[0] > b[0]:
        a, b = b, a
    axis = b - a
    length = float(np.linalg.norm(axis))
    u = axis / length
    n = np.array([-u[1], u[0]])
    return a, u, n, length


def eye_features(pts, eye):
    """Posição da íris dentro do olho.

    h: 0 = íris encostada no canto esquerdo, 1 = no canto direito (centro ~0.5).
    v: deslocamento vertical da íris em relação à linha entre os cantos.
    Como é medido em relação aos cantos do próprio olho, mexer a cabeça
    de lado quase não altera o valor: só o movimento dos olhos altera.
    """
    origin, u, n, length = _eye_axes(pts, eye)
    d = pts[eye["iris"]] - origin
    return np.array([np.dot(d, u) / length, np.dot(d, n) / length])


def eye_openness(pts, eye):
    """Altura da abertura do olho dividida pela largura (~0.3 aberto, ~0.05 fechado)."""
    _, _, _, length = _eye_axes(pts, eye)
    upper, lower = eye["lids"]
    return float(np.linalg.norm(pts[upper] - pts[lower]) / length)


def is_blinking(pts, threshold=BLINK_THRESHOLD):
    return min(eye_openness(pts, eye) for eye in EYES) < threshold


def gaze_features(pts):
    """Média da posição da íris nos dois olhos (menos ruído do que um olho só)."""
    return np.mean([eye_features(pts, eye) for eye in EYES], axis=0)


def head_features(pts):
    """Para onde o nariz aponta, em relação ao meio dos olhos.

    Dividido pela distância entre os olhos, então não muda se a pessoa
    chegar mais perto ou mais longe da câmera.
    """
    a, b = pts[EYE_OUTER_CORNERS[0]], pts[EYE_OUTER_CORNERS[1]]
    if a[0] > b[0]:
        a, b = b, a
    axis = b - a
    iod = float(np.linalg.norm(axis))
    u = axis / iod
    n = np.array([-u[1], u[0]])
    d = pts[NOSE_TIP] - (a + b) / 2
    return np.array([np.dot(d, u) / iod, np.dot(d, n) / iod])


def features_for_mode(pts, mode):
    return head_features(pts) if mode == "head" else gaze_features(pts)


def mouth_open_ratio(pts):
    """Abertura da boca dividida pela largura (~0 fechada, ~0.5+ bem aberta)."""
    top, bottom = LIPS_VERTICAL
    left, right = LIPS_HORIZONTAL
    width = np.linalg.norm(pts[right] - pts[left])
    if width == 0:
        return 0.0
    return float(np.linalg.norm(pts[bottom] - pts[top]) / width)
