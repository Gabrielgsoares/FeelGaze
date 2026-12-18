"""Calibração: aprende como transformar a posição dos olhos em um ponto na tela.

Durante a calibração a pessoa olha para pontos conhecidos da tela. Guardamos
as medidas dos olhos em cada ponto e ajustamos uma função que leva das medidas
para as coordenadas da tela.

Cuidados para o cursor nunca andar ao contrário:
- Sabemos a direção certa: olhar (ou virar a cabeça) para a direita aumenta a
  medida horizontal, e para baixo aumenta a vertical. Se a calibração aprender
  o contrário, ela foi ruim e pedimos para calibrar de novo.
- Uma curva (grau 2) só é usada se continuar na direção certa em toda a área
  calibrada; senão usamos uma função reta (grau 1).
- Fora da área calibrada, as medidas são limitadas, para a curva não "voltar".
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


MODEL_VERSION = 2
EXTRAPOLATION_MARGIN = 0.5  # quanto além da área calibrada ainda seguimos o movimento


class CalibrationError(ValueError):
    """Calibração que não deu certo, com uma mensagem para a pessoa."""


def _design(feats, degree=2):
    x, y = feats[:, 0], feats[:, 1]
    cols = [np.ones_like(x), x, y]
    if degree == 2:
        cols += [x * x, x * y, y * y]
    return np.column_stack(cols)


def _solve(feats_std, goal, degree, ridge):
    X = _design(feats_std, degree)
    reg = ridge * len(X) * np.eye(X.shape[1])
    reg[0, 0] = 0  # não penaliza o termo constante
    return np.linalg.solve(X.T @ X + reg, X.T @ goal)


def _goes_right_direction(coef, degree, lo, hi, steps=15):
    """Confere, numa grade sobre a área calibrada, que x cresce com h e y cresce com v."""
    gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], steps), np.linspace(lo[1], hi[1], steps))
    grid = np.column_stack([gx.ravel(), gy.ravel()])
    eps = 1e-3
    dx = (_design(grid + [eps, 0], degree) @ coef - _design(grid - [eps, 0], degree) @ coef)[:, 0]
    dy = (_design(grid + [0, eps], degree) @ coef - _design(grid - [0, eps], degree) @ coef)[:, 1]
    return bool(np.all(dx > 0) and np.all(dy > 0))


def robust_samples(samples):
    """Remove leituras muito diferentes das outras (piscadas, tremores)."""
    samples = np.asarray(samples, dtype=float)
    median = np.median(samples, axis=0)
    dist = np.linalg.norm(samples - median, axis=1)
    limit = 2.5 * np.median(dist) + 1e-9
    return samples[dist <= limit]


class GazeModel:
    def __init__(self, mean, std, coef, screen_size, error_px=None, degree=2, lo=None, hi=None):
        self.mean = np.asarray(mean, dtype=float)
        self.std = np.asarray(std, dtype=float)
        self.coef = np.asarray(coef, dtype=float)
        self.screen_size = tuple(screen_size)
        self.error_px = error_px
        self.degree = degree
        # Limites das medidas (já padronizadas) que o modelo aceita
        self.lo = None if lo is None else np.asarray(lo, dtype=float)
        self.hi = None if hi is None else np.asarray(hi, dtype=float)

    @classmethod
    def fit(cls, samples_per_target, targets, screen_size, ridge=1e-3, min_span=0.0):
        """samples_per_target: lista (uma por ponto) de listas de medidas [h, v].

        min_span: o quanto as medidas precisam variar entre os pontos (em cada
        direção). Se variarem menos, o cursor ficaria sensível demais.
        """
        if len(samples_per_target) != len(targets):
            raise ValueError("Precisa de uma lista de medidas para cada ponto")
        cleaned = [robust_samples(s) for s in samples_per_target if len(s) > 0]
        if len(cleaned) < 5 or len(cleaned) != len(targets):
            raise CalibrationError("Poucas medidas: verifique se seu rosto aparece bem na câmera.")
        feats = np.vstack(cleaned)
        goal = np.vstack([np.tile(t, (len(s), 1)) for s, t in zip(cleaned, targets)])

        raw_medians = np.array([np.median(s, axis=0) for s in cleaned])
        raw_span = raw_medians.max(axis=0) - raw_medians.min(axis=0)
        if np.any(raw_span < min_span):
            raise CalibrationError("O movimento foi pequeno demais e o cursor ficaria muito sensível.")

        mean = feats.mean(axis=0)
        std = feats.std(axis=0)
        std[std < 1e-9] = 1.0
        feats_std = (feats - mean) / std

        medians_std = np.array([(np.median(s, axis=0) - mean) / std for s in cleaned])
        span = medians_std.max(axis=0) - medians_std.min(axis=0)
        lo = medians_std.min(axis=0) - EXTRAPOLATION_MARGIN * span
        hi = medians_std.max(axis=0) + EXTRAPOLATION_MARGIN * span

        for degree in (2, 1):
            coef = _solve(feats_std, goal, degree, ridge)
            if _goes_right_direction(coef, degree, lo, hi):
                break
        else:
            raise CalibrationError("O movimento não ficou claro: mexa mais durante os pontos.")

        model = cls(mean, std, coef, screen_size, degree=degree, lo=lo, hi=hi)
        medians = np.array([np.median(s, axis=0) for s in cleaned])
        predicted = np.array([model.predict(m) for m in medians])
        model.error_px = float(np.sqrt(np.mean(np.sum((predicted - np.asarray(targets)) ** 2, axis=1))))
        return model

    def predict(self, feature):
        f = (np.asarray(feature, dtype=float).reshape(1, 2) - self.mean) / self.std
        if self.lo is not None:
            f = np.clip(f, self.lo, self.hi)
        return (_design(f, self.degree) @ self.coef)[0]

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
            "degree": self.degree,
            "lo": self.lo.tolist(),
            "hi": self.hi.tolist(),
            "version": MODEL_VERSION,
        }

    @classmethod
    def from_dict(cls, d):
        if d.get("version") != MODEL_VERSION:
            raise ValueError("Calibração de uma versão antiga")
        return cls(d["mean"], d["std"], d["coef"], d["screen_size"], d.get("error_px"), d["degree"], d["lo"], d["hi"])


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
