"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Container for strongly-typed runtime configuration."""

    bot_token: str = Field(..., alias="BOT_TOKEN")
    db_dsn: str = Field(..., alias="DB_DSN")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    tp_api_token: str | None = Field(default=None, alias="TP_API_TOKEN")
    tp_marker: str | None = Field(default=None, alias="TP_MARKER")
    avs_api_token: str | None = Field(default=None, alias="AVS_API_TOKEN")
    currency: str = Field(default="EUR", alias="CURRENCY")
    locale_default: str = Field(default="en")
    locales_path: Path = Field(default=Path("i18n"))
    db_echo: bool = Field(default=False)
    search_include_nearby_default: bool = Field(default=True, alias="SEARCH_INCLUDE_NEARBY")
    search_nearby_radius_default: int = Field(default=150, alias="SEARCH_NEARBY_RADIUS_KM")

    model_config = SettingsConfigDict(
        env_file=('.env',),
        env_file_encoding='utf-8',
        extra='ignore',
        case_sensitive=False,
    )


@lru_cache(maxsize=1)
def get_settings() -> "AppSettings":
    """Return cached settings instance to avoid repeated env parsing."""

    return AppSettings()  # type: ignore[arg-type]
