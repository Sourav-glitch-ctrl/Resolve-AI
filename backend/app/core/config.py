from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    app_name: str = "Support Triage Copilot"
    app_env: str = "development"

    github_repo: str = "microsoft/vscode"
    github_token: str = ""
    github_issue_limit: int = 100

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8"
    )


settings = Settings()