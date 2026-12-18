import numpy as np
import pytest

import face_geometry as fg


def make_face(iris_offset=(0.0, 0.0), eye_open=0.3, mouth_open=0.0, nose_offset=(0.0, 0.0), shift=(0.0, 0.0), scale=1.0):
    """Cria pontos de um rosto simples (só os pontos que o FeelGaze usa)."""
    pts = np.zeros((fg.NUM_LANDMARKS, 2))
    eye_w = 0.1

    def place_eye(eye, cx, cy, outer_is_left):
        left, right = (cx - eye_w / 2, cy), (cx + eye_w / 2, cy)
        a, b = eye["corners"]
        pts[a], pts[b] = (left, right) if outer_is_left else (right, left)
        up, low = eye["lids"]
        pts[up] = (cx, cy - eye_open * eye_w / 2)
        pts[low] = (cx, cy + eye_open * eye_w / 2)
        pts[eye["iris"]] = (cx + iris_offset[0] * eye_w, cy + iris_offset[1] * eye_w)

    place_eye(fg.RIGHT_EYE, 0.40, 0.40, outer_is_left=True)
    place_eye(fg.LEFT_EYE, 0.60, 0.40, outer_is_left=False)
    pts[fg.NOSE_TIP] = (0.50 + nose_offset[0], 0.50 + nose_offset[1])
    pts[61], pts[291] = (0.45, 0.60), (0.55, 0.60)
    pts[13], pts[14] = (0.50, 0.60 - mouth_open * 0.05), (0.50, 0.60 + mouth_open * 0.05)

    center = np.array([0.5, 0.5])
    return (pts - center) * scale + center + np.array(shift)


def test_iris_centered_gives_half():
    h, v = fg.gaze_features(make_face())
    assert h == pytest.approx(0.5)
    assert v == pytest.approx(0.0)


def test_looking_right_and_down_increase_features():
    center = fg.gaze_features(make_face())
    right = fg.gaze_features(make_face(iris_offset=(0.1, 0)))
    down = fg.gaze_features(make_face(iris_offset=(0, 0.05)))
    assert right[0] > center[0]
    assert down[1] > center[1]


def test_gaze_ignores_head_position_and_distance():
    base = fg.gaze_features(make_face(iris_offset=(0.08, 0.03)))
    moved = fg.gaze_features(make_face(iris_offset=(0.08, 0.03), shift=(0.1, -0.05), scale=1.4))
    assert moved == pytest.approx(base)


def test_blink_detection():
    assert not fg.is_blinking(make_face(eye_open=0.3))
    assert fg.is_blinking(make_face(eye_open=0.05))


def test_mouth_ratio():
    assert fg.mouth_open_ratio(make_face(mouth_open=0)) == pytest.approx(0)
    assert fg.mouth_open_ratio(make_face(mouth_open=0.5)) == pytest.approx(0.5)


def test_head_features_follow_nose_and_ignore_distance():
    left = fg.head_features(make_face(nose_offset=(-0.05, 0)))
    right = fg.head_features(make_face(nose_offset=(0.05, 0)))
    assert right[0] > left[0]
    near = fg.head_features(make_face(nose_offset=(0.05, 0.02), scale=1.5))
    far = fg.head_features(make_face(nose_offset=(0.05, 0.02), scale=0.7))
    assert near == pytest.approx(far)


def test_features_for_mode():
    face = make_face(iris_offset=(0.05, 0), nose_offset=(0.02, 0))
    assert np.allclose(fg.features_for_mode(face, "eyes"), fg.gaze_features(face))
    assert np.allclose(fg.features_for_mode(face, "head"), fg.head_features(face))


def test_landmarks_to_array_corrects_aspect():
    class LM:
        def __init__(self, x, y):
            self.x, self.y = x, y

    arr = fg.landmarks_to_array([LM(0.5, 0.5)], 640, 480)
    assert arr[0] == pytest.approx([0.5 * 640 / 480, 0.5])
