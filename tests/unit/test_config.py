"""
Unit tests for ForgeConfig — configuration loading and validation.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from pytest_forge.core.config import ForgeConfig


class TestForgeConfig:
    """Tests for ForgeConfig loading and validation."""

    def test_load_default_config(self, tmp_path: Path) -> None:
        """test_load_default_config: loads dev.yml and returns correct values."""
        yaml_content = (
            "base_url: 'http://localhost:8000'\n"
            "environment: 'dev'\n"
            "parallel_workers: 2\n"
            "retry_count: 2\n"
            "retry_delay: 1.0\n"
            "screenshot_on_failure: true\n"
            "headless: true\n"
            "browser: 'chromium'\n"
            "timeout: 30000\n"
            "allure_results_dir: './allure-results'\n"
            "html_report_path: './reports/report.html'\n"
            "flakiness_threshold: 0.2\n"
            "slack_webhook_url: null\n"
            "db_url: null\n"
        )
        dev_yml = tmp_path / "dev.yml"
        dev_yml.write_text(yaml_content, encoding="utf-8")

        cfg = ForgeConfig.load_from_yaml(str(dev_yml))

        assert cfg.environment == "dev"
        assert cfg.base_url == "http://localhost:8000"
        assert cfg.parallel_workers == 2
        assert cfg.retry_count == 2
        assert cfg.screenshot_on_failure is True
        assert cfg.browser == "chromium"

    def test_environment_override(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """test_environment_override: FORGE_ENV selects the correct config file."""
        staging_content = (
            "base_url: 'https://staging.example.com'\n"
            "environment: 'staging'\n"
            "parallel_workers: 4\n"
        )
        configs_dir = tmp_path / "configs"
        configs_dir.mkdir()
        (configs_dir / "staging.yml").write_text(staging_content, encoding="utf-8")

        monkeypatch.setenv("FORGE_ENV", "staging")
        monkeypatch.chdir(tmp_path)

        cfg = ForgeConfig.get_active_config()

        assert cfg.environment == "staging"
        assert cfg.base_url == "https://staging.example.com"
        assert cfg.parallel_workers == 4

    def test_missing_required_field_uses_defaults(self) -> None:
        """test_missing_required_field: omitting optional fields uses defaults."""
        cfg = ForgeConfig(base_url="http://example.com", environment="dev")
        assert cfg.parallel_workers == 4
        assert cfg.retry_count == 2
        assert cfg.headless is True

    def test_parallel_workers_default(self) -> None:
        """test_parallel_workers_default: parallel_workers defaults to 4."""
        cfg = ForgeConfig()
        assert cfg.parallel_workers == 4

    def test_custom_yaml_path(self, tmp_path: Path) -> None:
        """test_custom_yaml_path: loads from a custom YAML path correctly."""
        custom_yaml = tmp_path / "custom.yml"
        custom_yaml.write_text(
            "base_url: 'http://custom.example.com'\nenvironment: 'prod'\nparallel_workers: 8\n",
            encoding="utf-8",
        )

        cfg = ForgeConfig.load_from_yaml(str(custom_yaml))

        assert cfg.base_url == "http://custom.example.com"
        assert cfg.environment == "prod"
        assert cfg.parallel_workers == 8

    def test_file_not_found_raises(self) -> None:
        """test_file_not_found_raises: raises FileNotFoundError for missing YAML."""
        with pytest.raises(FileNotFoundError):
            ForgeConfig.load_from_yaml("/nonexistent/path/config.yml")

    def test_flakiness_threshold_range(self) -> None:
        """test_flakiness_threshold_range: threshold must be between 0 and 1."""
        with pytest.raises(ValidationError):
            ForgeConfig(flakiness_threshold=1.5)

    def test_slack_webhook_optional(self) -> None:
        """test_slack_webhook_optional: slack_webhook_url can be None."""
        cfg = ForgeConfig()
        assert cfg.slack_webhook_url is None

    def test_db_url_optional(self) -> None:
        """test_db_url_optional: db_url can be None without error."""
        cfg = ForgeConfig()
        assert cfg.db_url is None

    def test_env_prefix_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """test_env_prefix_override: FORGE_ prefixed env vars set config values."""
        monkeypatch.setenv("FORGE_PARALLEL_WORKERS", "16")
        cfg = ForgeConfig()
        assert cfg.parallel_workers == 16
