from fastapi import FastAPI

from src.common.config import load_all_configs
from src.common.logging import configure_logging


def create_app() -> FastAPI:
    configs = load_all_configs()
    app_config = configs["app"]["app"]
    configure_logging(configs["app"]["logging"])

    application = FastAPI(title=app_config["name"])
    application.state.configs = configs

    @application.get("/health")
    def health_check() -> dict[str, str]:
        return {"status": "healthy"}

    return application


app = create_app()
