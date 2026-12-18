import json

import config


def test_defaults_when_file_missing(tmp_path):
    assert config.load_config(tmp_path / "nao_existe.json") == config.DEFAULTS


def test_broken_file_uses_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{ isto não é json")
    assert config.load_config(path) == config.DEFAULTS


def test_values_are_clamped_and_types_checked():
    cfg = config.validate({"dwell_time": 99, "dwell_radius": "grande", "mode": "pe", "sound": "sim", "smoothing": 0})
    assert cfg["dwell_time"] == 3.0
    assert cfg["dwell_radius"] == config.DEFAULTS["dwell_radius"]
    assert cfg["mode"] == "eyes"
    assert cfg["sound"] is True
    assert cfg["smoothing"] == 1


def test_old_fixation_time_is_migrated():
    cfg = config.validate({"sensitivity": 6.0, "fixation_time": 2.0})
    assert cfg["dwell_time"] == 2.0
    assert "sensitivity" not in cfg


def test_step_value_respects_limits():
    cfg = dict(config.DEFAULTS, dwell_time=2.95)
    assert config.step_value(cfg, "dwell_time", +1)["dwell_time"] == 3.0
    cfg = dict(config.DEFAULTS, smoothing=1)
    assert config.step_value(cfg, "smoothing", -1)["smoothing"] == 1
    assert config.step_value(cfg, "smoothing", +1)["smoothing"] == 2


def test_step_avoids_float_noise():
    cfg = dict(config.DEFAULTS)
    for _ in range(3):
        cfg = config.step_value(cfg, "dwell_time", +1)
    assert cfg["dwell_time"] == 1.5


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "settings" / "config.json"
    cfg = dict(config.DEFAULTS, mode="head", sound=False, dwell_time=2.0)
    config.save_config(cfg, path)
    assert config.load_config(path) == cfg
    assert json.loads(path.read_text())["mode"] == "head"


def test_presets_exist_for_every_level():
    for level in range(1, 6):
        cfg = dict(config.DEFAULTS, smoothing=level, mouth_sensitivity=level)
        assert config.smoothing_params(cfg)["min_cutoff"] > 0
        assert 0 < config.mouth_threshold(cfg) < 1
        assert config.cursor_gain(dict(config.DEFAULTS, cursor_speed=level)) > 0
