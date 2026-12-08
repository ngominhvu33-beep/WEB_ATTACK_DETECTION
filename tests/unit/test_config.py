import pytest

from src.common.config import (
    ConfigFileNotFoundError,
    ConfigFormatError,
    load_all_configs,
    load_config,
)


def test_load_all_configs_uses_project_paths_from_any_working_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    monkeypatch.chdir(tmp_path)

    configs = load_all_configs()

    assert set(configs) == {"app", "model", "waf", "monitoring"}
    assert configs["app"]["app"]["name"] == "WEB_ATTACK_DETECTION"
    assert configs["waf"]["modsecurity"]["engine_mode"] == "DetectionOnly"


def test_load_config_raises_for_missing_file(tmp_path) -> None:
    with pytest.raises(ConfigFileNotFoundError, match="Configuration file not found"):
        load_config("app", config_dir=tmp_path)


def test_load_config_raises_for_invalid_yaml(tmp_path) -> None:
    config_path = tmp_path / "app" / "config.yaml"
    config_path.parent.mkdir()
    config_path.write_text("settings: [\n", encoding="utf-8")

    with pytest.raises(ConfigFormatError, match="Invalid YAML"):
        load_config("app", config_dir=tmp_path)
