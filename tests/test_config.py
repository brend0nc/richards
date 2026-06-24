import copy

from richards import config as cfg


def test_load_config_does_not_leak_into_defaults(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(cfg, "CONFIG_FILE", tmp_path / "config.yaml")
    pristine = copy.deepcopy(cfg.DEFAULT_CONFIG)
    (tmp_path / "config.yaml").write_text(
        "providers:\n  claude:\n    api_key: SECRET\n")

    loaded = cfg.load_config()

    assert loaded["providers"]["claude"]["api_key"] == "SECRET"
    assert cfg.DEFAULT_CONFIG == pristine
    assert cfg.DEFAULT_CONFIG["providers"]["claude"]["api_key"] == ""
