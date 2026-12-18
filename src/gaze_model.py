"""Calibração: aprende como transformar a posição dos olhos em um ponto na tela.

Durante a calibração a pessoa olha para pontos conhecidos da tela. Guardamos
as medidas dos olhos em cada ponto e ajustamos uma função (polinômio de grau 2)
que leva das medidas para as coordenadas da tela.
"""

import json

import numpy as np

from config import CALIBRATION_PATH, write_json_atomic


def calibration_targets(screen_w, screen_h, margin=0.08):
    """9 pontos (grade 3x3), começando pelo centro."""
    xs = [margin, 0.5, 1 - margin]
    ys = [margin, 0.5, 1 - margin]
    order = [(1, 1), (0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2), (0, 1)]
    return [(xs[i] * screen_w, ys[j] * screen_h) for i, j in order]


def _design(feats):
    x, y = feats[:, 0], feats[:, 1]
    return np.column_stack([np.ones_like(x), x, y, x * x, x * y, y * y])


def robust_samples(samples):
    """Remove leituras muito diferentes das outras (piscadas, tremores)."""
    samples = np.asarray(samples, dtype=float)
    median = np.median(samples, axis=0)
    dist = np.linalg.norm(samples - median, axis=1)
    limit = 2.5 * np.median(dist) + 1e-9
    return samples[dist <= limit]


class GazeModel:
    def __init__(self, mean, std, coef, screen_size, error_px=None):
        self.mean = np.asarray(mean, dtype=float)
        self.std = np.asarray(std, dtype=float)
        self.coef = np.asarray(coef, dtype=float)
        self.screen_size = tuple(screen_size)
        self.error_px = error_px

    @classmethod
    def fit(cls, samples_per_target, targets, screen_size, ridge=1e-3):
        """samples_per_target: lista (uma por ponto) de listas de medidas [h, v]."""
        if len(samples_per_target) != len(targets):
            raise ValueError("Precisa de uma lista de medidas para cada ponto")
        cleaned = [robust_samples(s) for s in samples_per_target if len(s) > 0]
        if len(cleaned) < 5 or len(cleaned) != len(targets):
            raise ValueError("Poucas medidas: tente calibrar de novo")
        feats = np.vstack(cleaned)
        goal = np.vstack([np.tile(t, (len(s), 1)) for s, t in zip(cleaned, targets)])

        mean = feats.mean(axis=0)
        std = feats.std(axis=0)
        std[std < 1e-9] = 1.0
        X = _design((feats - mean) / std)
        reg = ridge * np.eye(X.shape[1])
        reg[0, 0] = 0  # não penaliza o termo constante
        coef = np.linalg.solve(X.T @ X + reg, X.T @ goal)

        model = cls(mean, std, coef, screen_size)
        medians = np.array([np.median(s, axis=0) for s in cleaned])
        predicted = np.array([model.predict(m) for m in medians])
        model.error_px = float(np.sqrt(np.mean(np.sum((predicted - np.asarray(targets)) ** 2, axis=1))))
        return model

    def predict(self, feature):
        f = (np.asarray(feature, dtype=float).reshape(1, 2) - self.mean) / self.std
        return (_design(f) @ self.coef)[0]

    def quality(self):
        """'boa', 'razoável' ou 'ruim', comparando o erro com o tamanho da tela."""
        diag = float(np.hypot(*self.screen_size))
        ratio = (self.error_px or 0) / diag
        if ratio < 0.05:
            return "boa"
        if ratio < 0.10:
            return "razoável"
        return "ruim"

    def to_dict(self):
        return {
            "mean": self.mean.tolist(),
            "std": self.std.tolist(),
            "coef": self.coef.tolist(),
            "screen_size": list(self.screen_size),
            "error_px": self.error_px,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(d["mean"], d["std"], d["coef"], d["screen_size"], d.get("error_px"))


def load_model(mode, screen_size, path=CALIBRATION_PATH):
    """Devolve a calibração salva para este modo, ou None se não existir ou não servir mais."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        model = GazeModel.from_dict(data[mode])
    except (FileNotFoundError, KeyError, TypeError, ValueError, OSError):
        return None
    if tuple(model.screen_size) != tuple(screen_size):
        return None  # a tela mudou (outro monitor): precisa calibrar de novo
    return model


def save_model(mode, model, path=CALIBRATION_PATH):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            data = {}
    except (FileNotFoundError, ValueError, OSError):
        data = {}
    data[mode] = model.to_dict()
    write_json_atomic(path, data)


class CalibrationSequence:
    """Controla o tempo de cada ponto da calibração (sem desenhar nada).

    Para cada ponto: o alvo viaja até a posição (`travel`), espera os olhos
    pararem (`settle`) e depois coleta medidas (`collect`). Se coletou poucas
    medidas (por exemplo, a pessoa piscou muito), continua coletando por até
    `max_extra` segundos.
    """

    def __init__(self, targets, travel=0.6, settle=0.5, collect=1.0, min_samples=10, max_extra=2.0):
        self.targets = list(targets)
        self.travel = travel
        self.settle = settle
        self.collect = collect
        self.min_samples = min_samples
        self.max_extra = max_extra
        self.samples = [[] for _ in self.targets]
        self.index = 0
        self._point_start = None

    @property
    def done(self):
        return self.index >= len(self.targets)

    def _elapsed(self, now):
        if self._point_start is None:
            self._point_start = now
        return now - self._point_start

    def state(self, now):
        """Devolve (posição_do_alvo, fase, progresso_da_coleta).

        fase: "travel", "settle" ou "collect". Avança para o próximo ponto sozinho.
        """
        while not self.done:
            t = self._elapsed(now)
            target = self.targets[self.index]
            travel = self.travel if self.index > 0 else 0.0  # o primeiro ponto já começa no lugar
            if t < travel:
                prev = self.targets[self.index - 1]
                k = t / travel
                k = k * k * (3 - 2 * k)  # começa e termina devagar
                pos = (prev[0] + (target[0] - prev[0]) * k, prev[1] + (target[1] - prev[1]) * k)
                return pos, "travel", 0.0
            if t < travel + self.settle:
                return target, "settle", 0.0
            collect_t = t - travel - self.settle
            enough = len(self.samples[self.index]) >= self.min_samples
            if collect_t < self.collect or (not enough and collect_t < self.collect + self.max_extra):
                return target, "collect", min(1.0, collect_t / self.collect)
            self.index += 1
            self._point_start = now
        return None, "done", 1.0

    def add_sample(self, now, feature):
        _, phase, _ = self.state(now)
        if phase == "collect":
            self.samples[self.index].append(list(feature))
