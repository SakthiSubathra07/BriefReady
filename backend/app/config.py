import ipaddress
import re
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.schemas.project import Mode


def public_https(url: str) -> bool:
    """Check operator configuration, never resolve destinations from request input."""
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if (
            parsed.scheme != "https"
            or parsed.username is not None
            or not host
            or "?" in url
            or "#" in url
            or "\\" in url
            or parsed.port == 0
            or any(c.isspace() for c in url)
        ):
            return False
        try:
            return ipaddress.ip_address(host).is_global
        except ValueError:
            return bool(
                re.fullmatch(r"(?:[a-z0-9][a-z0-9-]*\.)+[a-z]{2,}", host)
                and not host.endswith((".localhost", ".local"))
            )
    except ValueError:
        return False


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )
    app_env: Literal["development", "production"] = "development"
    host: str = Field(default="127.0.0.1", min_length=1)
    port: int = Field(default=8000, ge=1, le=65535)
    llm_mode: Mode = "demo"
    llm_provider: str = "cloud"
    groq_api_key: SecretStr = Field(default=SecretStr(""), repr=False, exclude=True)
    cloudflare_api_token: SecretStr = Field(
        default=SecretStr(""), repr=False, exclude=True
    )
    cloudflare_account_id: SecretStr = Field(
        default=SecretStr(""), repr=False, exclude=True
    )
    groq_model: str = Field(
        default="openai/gpt-oss-120b", pattern=r"^[A-Za-z0-9._/-]{1,128}$"
    )
    cloudflare_model: str = Field(
        default="@cf/google/gemma-4-26b-a4b-it", pattern=r"^@cf/[A-Za-z0-9._/-]{1,128}$"
    )
    inference_primary_provider: Literal["groq", "cloudflare"] = "groq"
    inference_fallback_provider: Literal["groq", "cloudflare"] = "cloudflare"
    inference_concurrency: int = Field(default=3, ge=1, le=32)
    inference_cooldown_seconds: float = Field(default=30, gt=0, le=3600)
    inference_deadline_seconds: float = Field(default=290, gt=0, le=290)
    llm_model: str = "gemma4:e4b"
    llm_api_key: SecretStr = Field(default=SecretStr(""), repr=False, exclude=True)
    inference_url: SecretStr = Field(default=SecretStr(""), repr=False, exclude=True)
    frontend_origin: str = "http://localhost:5173"
    max_request_length: int = Field(default=5000, gt=0)
    llm_timeout_seconds: float = Field(default=150, gt=0, le=300)

    @property
    def origins(self):
        return list(
            dict.fromkeys(
                s.strip().rstrip("/") for s in self.frontend_origin.split(",")
            )
        )

    @model_validator(mode="after")
    def validate_origins(self):
        if (
            self.llm_provider == "cloud"
            and self.inference_primary_provider == self.inference_fallback_provider
        ):
            raise ValueError("Choose distinct inference providers.")
        for origin in self.origins:
            url = urlsplit(origin)
            if (
                not url.hostname
                or url.path
                or url.query
                or url.fragment
                or url.username is not None
                or "*" in origin
                or url.port == 0
                or url.scheme not in {"https", "http"}
                or (self.app_env == "production" and not public_https(origin))
            ):
                raise ValueError(
                    "Use exact FRONTEND_ORIGIN values and HTTPS in production."
                )
        return self


def load_settings():
    try:
        return Settings()
    except ValidationError as exc:
        fields = ", ".join(
            str(e["loc"][0]).upper()
            if e["loc"]
            else "FRONTEND_ORIGIN or INFERENCE provider selection"
            for e in exc.errors()
        )
        raise RuntimeError(
            f"Invalid BriefReady startup configuration. Check {fields}."
        ) from None


settings = load_settings()
