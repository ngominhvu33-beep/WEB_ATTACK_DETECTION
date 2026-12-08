import logging
from collections.abc import Mapping
from typing import Any


DEFAULT_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def configure_logging(config: Mapping[str, Any]) -> None:
    level_name = config.get("level", "INFO")
    if not isinstance(level_name, str):
        raise ValueError("Logging level must be a string")

    level = getattr(logging, level_name.upper(), None)
    if not isinstance(level, int):
        raise ValueError(f"Invalid logging level: {level_name}")

    output = config.get("output", "console")
    if output != "console":
        raise ValueError(f"Unsupported logging output: {output}")

    log_format = config.get("format", DEFAULT_LOG_FORMAT)
    if not isinstance(log_format, str):
        raise ValueError("Logging format must be a string")

    logging.basicConfig(level=level, format=log_format)
    logging.getLogger().setLevel(level)
