"""Preferências do FeelGaze: valores padrão, limites e leitura/gravação.

Este módulo não depende de câmera nem de interface, por isso é fácil de testar.
"""

import json
import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS_DIR = os.path.join(ROOT_DIR, "settings")
CONFIG_PATH = os.path.join(SETTINGS_DIR, "config.json")
CALIBRATION_PATH = os.path.join(SETTINGS_DIR, "calibration.json")

MODES = ("eyes", "head")

# Cada ajuste numérico tem: valor padrão, mínimo, máximo e passo (+/-).
NUMERIC_FIELDS = {
    # Segundos olhando para o mesmo lugar até o clique acontecer.
    "dwell_time": {"default": 1.2, "min": 0.5, "max": 3.0, "step": 0.1},
    # Quanto (em pixels) o cursor pode tremer sem cancelar o clique.
    "dwell_radius": {"default": 60, "min": 30, "max": 150, "step": 10},
    # 1 = precisa mexer mais (cursor calmo), 5 = mexe pouco e o cursor anda muito.
    "cursor_speed": {"default": 3, "min": 1, "max": 5, "step": 1},
    # 1 = cursor rápido e mais tremido, 5 = cursor lento e bem estável.
    "smoothing": {"default": 3, "min": 1, "max": 5, "step": 1},
    # 1 = precisa abrir bem a boca, 5 = basta abrir um pouco.
    "mouth_sensitivity": {"default": 3, "min": 1, "max": 5, "step": 1},
    # Número da câmera (0 = câmera embutida do Mac).
    "camera_index": {"default": 0, "min": 0, "max": 9, "step": 1},
}

DEFAULTS = {
    "mode": "eyes",
    "sound": True,
    **{key: spec["default"] for key, spec in NUMERIC_FIELDS.items()},
}

# Quanto a boca precisa abrir (abertura / largura) para cada nível de sensibilidade.
MOUTH_THRESHOLDS = {1: 0.55, 2: 0.45, 3: 0.35, 4: 0.28, 5: 0.22}

# Quanto o cursor se afasta do centro da tela para cada nível de velocidade.
CURSOR_GAINS = {1: 0.6, 2: 0.8, 3: 1.0, 4: 1.2, 5: 1.4}

# Parâmetros do filtro do cursor para cada nível de suavidade.
SMOOTHING_PRESETS = {
    1: {"min_cutoff": 2.0, "beta": 0.008},
    2: {"min_cutoff": 1.2, "beta": 0.004},
    3: {"min_cutoff": 0.7, "beta": 0.002},
    4: {"min_cutoff": 0.4, "beta": 0.001},
    5: {"min_cutoff": 0.2, "beta": 0.0005},
}


def _clamp_number(value, spec):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return spec["default"]
    value = min(spec["max"], max(spec["min"], value))
    if isinstance(spec["default"], int):
        return int(round(value))
    return round(float(value), 2)


def validate(raw):
    """Recebe um dicionário qualquer e devolve preferências sempre válidas."""
    raw = raw if isinstance(raw, dict) else {}
    # Versões antigas chamavam o tempo de clique de "fixation_time".
    if "dwell_time" not in raw and "fixation_time" in raw:
        raw = {**raw, "dwell_time": raw["fixation_time"]}

    cfg = dict(DEFAULTS)
    if raw.get("mode") in MODES:
        cfg["mode"] = raw["mode"]
    if isinstance(raw.get("sound"), bool):
        cfg["sound"] = raw["sound"]
    for key, spec in NUMERIC_FIELDS.items():
        if key in raw:
            cfg[key] = _clamp_number(raw[key], spec)
    return cfg


def step_value(cfg, key, direction):
    """Aumenta (direction=+1) ou diminui (direction=-1) um ajuste, respeitando os limites."""
    spec = NUMERIC_FIELDS[key]
    new_cfg = dict(cfg)
    new_cfg[key] = _clamp_number(cfg[key] + direction * spec["step"], spec)
    return new_cfg


def load_config(path=CONFIG_PATH):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return validate(json.load(f))
    except FileNotFoundError:
        return dict(DEFAULTS)
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        print("Aviso: não consegui ler", path, "- usando os ajustes padrão.")
        return dict(DEFAULTS)


def write_json_atomic(path, data):
    """Grava um JSON sem risco de deixar o arquivo pela metade."""
    path = os.fspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, path)


def save_config(cfg, path=CONFIG_PATH):
    write_json_atomic(path, validate(cfg))


def mouth_threshold(cfg):
    return MOUTH_THRESHOLDS[cfg["mouth_sensitivity"]]


def smoothing_params(cfg):
    return SMOOTHING_PRESETS[cfg["smoothing"]]


def cursor_gain(cfg):
    return CURSOR_GAINS[cfg["cursor_speed"]]
