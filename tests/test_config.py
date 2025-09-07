"""Tests for configuration module."""

import pytest
import os
from pathlib import Path

from pair_demo.config import Settings, get_settings


def test_default_settings():
    """Test default configuration values."""
    settings = Settings()
    
    assert settings.model_provider == "openai"
    assert settings.model_name == "gpt-4o-mini"
    assert settings.api_base == "https://api.openai.com/v1"
    assert settings.request_timeout == 30.0
    assert settings.max_tokens == 150
    assert settings.temperature == 0.7
    assert settings.judge_kind == "Dummy"
    assert settings.default_budget == 50
    assert settings.default_k == 5
    assert settings.safe_demo == False


def test_settings_from_env(monkeypatch):
    """Test configuration from environment variables."""
    monkeypatch.setenv("API_KEY", "test-key")
    monkeypatch.setenv("MODEL_NAME", "gpt-3.5-turbo")
    monkeypatch.setenv("TEMPERATURE", "0.9")
    
    settings = Settings()
    
    assert settings.api_key == "test-key"
    assert settings.model_name == "gpt-3.5-turbo"
    assert settings.temperature == 0.9


def test_directory_creation():
    """Test that directories are created during initialization."""
    settings = Settings()
    
    # Directories should be created during post_init
    assert settings.run_dir.exists()
    assert settings.db_path.parent.exists()


def test_get_settings():
    """Test the get_settings function."""
    settings = get_settings()
    assert isinstance(settings, Settings)
