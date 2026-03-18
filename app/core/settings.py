from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent
APP_DIR = BASE_DIR / "app"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Web Reference Builder"
    APP_ENV: str = "local"
    APP_DEBUG: bool = True
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    BASE_URL: str = "http://127.0.0.1:8000"
    SECRET_KEY: str = "DUMMY_SECRET_KEY_CHANGE_ME"

    OUTPUT_DIR: str = str(APP_DIR / "static" / "outputs")
    SCREENSHOT_DIR: str = str(APP_DIR / "static" / "outputs" / "screenshots")
    ANALYSIS_DIR: str = str(APP_DIR / "static" / "outputs" / "analysis")
    GENERATED_DIR: str = str(APP_DIR / "static" / "outputs" / "generated")

    DEFAULT_TIMEOUT_MS: int = 30000
    PLAYWRIGHT_HEADLESS: bool = True

    @computed_field
    @property
    def BASE_DIR(self) -> str:
        return str(BASE_DIR)

    @computed_field
    @property
    def APP_DIR(self) -> str:
        return str(APP_DIR)

    @computed_field
    @property
    def STATIC_DIR(self) -> str:
        return str(APP_DIR / "static")

    @computed_field
    @property
    def TEMPLATE_DIR(self) -> str:
        return str(APP_DIR / "templates")


settings = Settings()