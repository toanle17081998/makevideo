import os
from urllib.parse import urlparse

import keyring

from backend.core.models import Settings

SERVICE = "MascotAIStudio"
ENVIRONMENT = {"openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}


def secret(provider: str) -> str:
    value = os.getenv(ENVIRONMENT[provider])
    if value:
        return value
    try:
        return keyring.get_password(SERVICE, provider) or ""
    except keyring.errors.KeyringError:
        return ""


def save_secret(provider: str, value: str):
    try:
        if value:
            keyring.set_password(SERVICE, provider, value)
        else:
            try:
                keyring.delete_password(SERVICE, provider)
            except keyring.errors.PasswordDeleteError:
                pass
    except keyring.errors.KeyringError as exc:
        raise ValueError("OS credential store unavailable; use a process environment variable") from exc


def settings(storage) -> Settings:
    try:
        return Settings.model_validate(storage.get("settings", "application"))
    except KeyError:
        return Settings()


def public_settings(storage) -> dict:
    return dict(**settings(storage).model_dump(),
                hasOpenaiKey=bool(secret("openai")), hasGeminiKey=bool(secret("gemini")))


def local_endpoint(endpoint: str) -> str:
    parsed = urlparse(endpoint)
    if (parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost", "::1")
            or parsed.username or parsed.password or parsed.query or parsed.fragment
            or parsed.path not in ("", "/")):
        raise ValueError("Local adapters accept only an HTTP loopback endpoint without a path")
    return endpoint.rstrip("/")
