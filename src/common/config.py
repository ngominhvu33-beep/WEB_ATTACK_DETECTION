from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "configs"
CONFIG_FILES = {
    "app": Path("app/config.yaml"),
    "model": Path("model/config.yaml"),
    "waf": Path("waf/config.yaml"),
    "monitoring": Path("monitoring/config.yaml"),
}


class ConfigError(Exception):
    """Base exception for configuration loading errors."""


class ConfigFileNotFoundError(ConfigError):
    """Raised when a required configuration file is missing."""


class ConfigFormatError(ConfigError):
    """Raised when a configuration file is invalid YAML or has an invalid root."""


def load_yaml_file(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as config_file:
            config = yaml.safe_load(config_file)
    except FileNotFoundError as error:
        raise ConfigFileNotFoundError(
            f"Configuration file not found: {path}"
        ) from error
    except yaml.YAMLError as error:
        raise ConfigFormatError(f"Invalid YAML in configuration file: {path}") from error
    except OSError as error:
        raise ConfigError(f"Cannot read configuration file {path}: {error}") from error

    if not isinstance(config, dict):
        raise ConfigFormatError(
            f"Configuration file must contain a YAML mapping: {path}"
        )

    return config


def load_config(name: str, config_dir: Path = CONFIG_DIR) -> dict[str, Any]:
    try:
        relative_path = CONFIG_FILES[name]
    except KeyError as error:
        valid_names = ", ".join(CONFIG_FILES)
        raise ValueError(
            f"Unknown configuration '{name}'. Expected one of: {valid_names}"
        ) from error

    return load_yaml_file(Path(config_dir) / relative_path)


def load_all_configs(config_dir: Path = CONFIG_DIR) -> dict[str, dict[str, Any]]:
    return {
        name: load_config(name, config_dir=config_dir)
        for name in CONFIG_FILES
    }
