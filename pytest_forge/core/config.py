"""
ForgeConfig: Configuration management for pytest-forge.

Loads and validates configuration from YAML files based on the ENV
environment variable, with Pydantic-powered type checking and defaults.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings


class ForgeConfig(BaseSettings):
    """
    Central configuration object for pytest-forge.

    Can be loaded from YAML files or environment variables.
    Pydantic-Settings handles coercion and validation automatically.
    """

    # --- Network / Target ---
    base_url: str = Field(default="http://localhost:8000", description="Base URL under test")
    environment: str = Field(default="dev", description="Target environment: dev | staging | prod")

    # --- Execution ---
    parallel_workers: int = Field(default=4, ge=1, description="Number of parallel pytest-xdist workers")
    retry_count: int = Field(default=2, ge=0, description="Number of times to retry a failed test")
    retry_delay: float = Field(default=1.0, ge=0.0, description="Initial retry delay in seconds (exponential backoff base)")

    # --- Screenshots ---
    screenshot_on_failure: bool = Field(default=True, description="Capture screenshot when a test fails")

    # --- Slack ---
    slack_webhook_url: Optional[str] = Field(default=None, description="Slack incoming webhook URL for notifications")
    slack_notify_on: List[str] = Field(default=["failure"], description="Events that trigger Slack notifications")

    # --- Reporting ---
    allure_results_dir: str = Field(default="./allure-results", description="Directory for Allure XML results")
    html_report_path: str = Field(default="./reports/report.html", description="Path for the HTML summary report")

    # --- Database ---
    db_url: Optional[str] = Field(default=None, description="SQLAlchemy database URL (e.g. postgresql+psycopg2://...)")

    # --- Browser ---
    headless: bool = Field(default=True, description="Run browser in headless mode")
    browser: str = Field(default="chromium", description="Browser engine: chromium | firefox | webkit")
    timeout: int = Field(default=30000, ge=1000, description="Default Playwright timeout in milliseconds")

    # --- Flakiness ---
    flakiness_threshold: float = Field(default=0.2, ge=0.0, le=1.0, description="Flakiness score above which a test is flagged")

    model_config = {"env_prefix": "FORGE_", "extra": "ignore"}

    @classmethod
    def load_from_yaml(cls, path: str) -> "ForgeConfig":
        """
        Load a ForgeConfig from a YAML file.

        Args:
            path: Filesystem path to the YAML configuration file.

        Returns:
            A fully-validated ForgeConfig instance.

        Raises:
            FileNotFoundError: If the YAML file does not exist.
            ValueError: If the YAML contains invalid configuration values.
        """
        yaml_path = Path(path)
        if not yaml_path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        with yaml_path.open("r", encoding="utf-8") as fh:
            raw: dict = yaml.safe_load(fh) or {}

        return cls(**raw)

    @classmethod
    def get_active_config(cls) -> "ForgeConfig":
        """
        Determine the active environment and load the matching config YAML.

        Reads the ``FORGE_ENV`` (or ``ENV``) environment variable to select
        the YAML file from the ``configs/`` directory adjacent to the working
        directory.  Falls back to ``dev`` if neither variable is set.

        Returns:
            A fully-validated ForgeConfig for the active environment.
        """
        env: str = os.environ.get("FORGE_ENV", os.environ.get("ENV", "dev")).lower()
        # Search for configs/ relative to cwd
        configs_dir = Path.cwd() / "configs"
        yaml_path = configs_dir / f"{env}.yml"

        if yaml_path.exists():
            return cls.load_from_yaml(str(yaml_path))

        # Fallback: return defaults with environment set correctly
        return cls(environment=env)
