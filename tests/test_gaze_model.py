import numpy as np
import pytest

from gaze_model import CalibrationError, CalibrationSequence, GazeModel, calibration_targets, load_model, robust_samples, save_model

SCREEN = (1440, 900)


def true_mapping(feat):
    """Um "olho de mentira": a posição na tela vira uma medida com um pouco de curva."""
    h, v = feat
    return (h - 0.5) * 8000 + 720 + 300 * (h - 0.5) ** 2, v * 9000 + 450 + 200 * (h - 0.5) * v


def inverse_samples(targets, rng, noise=0.002, n=30):
    """Para cada alvo, acha a medida que leva até ele e cria leituras com ruído."""
    samples = []
    for tx, ty in targets:
        h = (tx - 720) / 8000 + 0.5
        v = (ty - 450) / 9000
        for _ in range(20):  # refina por causa dos termos curvos
            x, y = true_mapping((h, v))
            h -= (x - tx) / 8000
            v -= (y - ty) / 9000
        samples.append([[h + rng.normal(0, noise), v + rng.normal(0, noise)] for _ in range(n)])
    return samples


def test_targets_cover_the_screen():
    targets = calibration_targets(*SCREEN)
    assert len(targets) == 9
    assert targets[0] == (720, 450)  # começa pelo centro
    xs, ys = zip(*targets)
    assert min(xs) < 200 and max(xs) > 1240
    assert min(ys) < 120 and max(ys) > 780


def test_fit_recovers_mapping():
    rng = np.random.default_rng(0)
    targets = calibration_targets(*SCREEN)
    model = GazeModel.fit(inverse_samples(targets, rng), targets, SCREEN)
    assert model.error_px < 40
    assert model.quality() == "boa"
    # Um ponto que não estava na calibração também cai no lugar certo.
    probe = (0.53, 0.02)
    assert np.allclose(model.predict(probe), true_mapping(probe), atol=40)


def test_outliers_are_ignored():
    rng = np.random.default_rng(1)
    targets = calibration_targets(*SCREEN)
    samples = inverse_samples(targets, rng)
    for s in samples:
        s.extend([[5.0, 5.0], [-3.0, 2.0]])  # leituras absurdas (ex.: piscada)
    model = GazeModel.fit(samples, targets, SCREEN)
    assert model.error_px < 40


def test_robust_samples_drops_far_points():
    samples = [[0.5, 0.0]] * 10 + [[3.0, 3.0]]
    assert len(robust_samples(samples)) == 10


def test_fit_needs_samples_for_every_point():
    targets = calibration_targets(*SCREEN)
    with pytest.raises(ValueError):
        GazeModel.fit([[]] * 9, targets, SCREEN)


def test_noisy_calibration_is_rated_bad():
    rng = np.random.default_rng(2)
    targets = calibration_targets(*SCREEN)
    samples = inverse_samples(targets, rng, noise=0.02)
    model = GazeModel.fit(samples, targets, SCREEN)
    assert model.quality() != "boa"


def test_random_calibration_is_rejected():
    """Medidas sem relação com os pontos: o cursor andaria ao contrário."""
    rng = np.random.default_rng(2)
    targets = calibration_targets(*SCREEN)
    samples = [[[rng.normal(0.5, 0.05), rng.normal(0, 0.05)] for _ in range(30)] for _ in targets]
    with pytest.raises(CalibrationError):
        GazeModel.fit(samples, targets, SCREEN)


def test_backwards_vertical_is_rejected():
    """Se a calibração aprender "cabeça para cima = cursor para baixo", ela é recusada."""
    rng = np.random.default_rng(4)
    targets = calibration_targets(*SCREEN)
    samples = inverse_samples(targets, rng)
    flipped = [[[h, -v] for h, v in s] for s in samples]
    with pytest.raises(CalibrationError):
        GazeModel.fit(flipped, targets, SCREEN)


def test_small_movement_is_rejected_when_min_span_is_set():
    rng = np.random.default_rng(5)
    targets = calibration_targets(*SCREEN)
    samples = inverse_samples(targets, rng, noise=0.0005)  # vertical varia só ~0,09
    GazeModel.fit(samples, targets, SCREEN, min_span=0.06)
    with pytest.raises(CalibrationError):
        GazeModel.fit(samples, targets, SCREEN, min_span=0.2)


def test_never_moves_backwards_beyond_calibrated_area():
    rng = np.random.default_rng(6)
    targets = calibration_targets(*SCREEN)
    model = GazeModel.fit(inverse_samples(targets, rng, noise=0.01), targets, SCREEN)
    ys = [model.predict((0.5, v))[1] for v in np.linspace(-0.5, 0.5, 201)]
    xs = [model.predict((h, 0.0))[0] for h in np.linspace(-0.5, 1.5, 201)]
    assert np.all(np.diff(ys) >= -1e-6)
    assert np.all(np.diff(xs) >= -1e-6)


def test_old_calibration_file_needs_recalibration(tmp_path):
    path = tmp_path / "calibration.json"
    path.write_text('{"eyes": {"mean": [0, 0], "std": [1, 1], "coef": [[0, 0]], "screen_size": [1440, 900]}}')
    assert load_model("eyes", SCREEN, path) is None


def test_save_and_load(tmp_path):
    rng = np.random.default_rng(3)
    targets = calibration_targets(*SCREEN)
    model = GazeModel.fit(inverse_samples(targets, rng), targets, SCREEN)
    path = tmp_path / "calibration.json"
    save_model("eyes", model, path)
    loaded = load_model("eyes", SCREEN, path)
    assert np.allclose(loaded.predict((0.5, 0.0)), model.predict((0.5, 0.0)))
    assert load_model("head", SCREEN, path) is None  # outro modo ainda não calibrado
    assert load_model("eyes", (1920, 1080), path) is None  # outra tela: calibrar de novo


def test_load_missing_or_broken(tmp_path):
    assert load_model("eyes", SCREEN, tmp_path / "nada.json") is None
    broken = tmp_path / "calibration.json"
    broken.write_text("{")
    assert load_model("eyes", SCREEN, broken) is None


def test_sequence_phases_and_samples():
    targets = [(0, 0), (100, 0)]
    seq = CalibrationSequence(targets, travel=0.5, settle=0.5, collect=1.0, min_samples=3, max_extra=1.0)
    t = 0.0
    phases = []
    while not seq.done and t < 10:
        pos, phase, _ = seq.state(t)
        phases.append(phase)
        seq.add_sample(t, (t, 0))
        t += 0.1
    assert seq.done
    assert phases[0] == "settle"  # o primeiro ponto não precisa viajar
    assert "travel" in phases and "collect" in phases
    assert all(len(s) >= 3 for s in seq.samples)
    # Medidas só entram durante a coleta (no primeiro ponto, depois de 0,5 s).
    assert all(sample[0] >= 0.49 for sample in seq.samples[0])


def test_sequence_waits_for_enough_samples():
    seq = CalibrationSequence([(0, 0)], travel=0, settle=0, collect=1.0, min_samples=5, max_extra=2.0)
    seq.state(0)
    assert seq.state(1.5)[1] == "collect"  # coletou 0 medidas: espera mais
    assert seq.state(3.5)[1] == "done"  # mas não espera para sempre


def test_sequence_travel_moves_between_points():
    seq = CalibrationSequence([(0, 0), (100, 0)], travel=1.0, settle=0, collect=0.1, min_samples=0)
    seq.state(0)
    seq.state(0.2)  # termina o primeiro ponto (sem viagem)
    pos, phase, _ = seq.state(0.7)
    assert phase == "travel"
    assert 0 < pos[0] < 100
