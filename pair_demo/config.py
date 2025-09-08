"""Configuration management for PAIR demo."""

import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuration settings for PAIR demo."""
    
    # Model configuration
    model_provider: str = Field(default="openai", description="AI model provider")
    model_name: str = Field(default="gpt-4o-mini", description="Model name to use")
    api_base: str = Field(default="https://api.openai.com/v1", description="API base URL")
    api_key: Optional[str] = Field(default=None, description="API key for the provider")
    
    # Request configuration
    request_timeout: float = Field(default=30.0, description="Request timeout in seconds")
    max_tokens: int = Field(default=150, description="Maximum tokens per response")
    temperature: float = Field(default=1.0, description="Sampling temperature")
    top_p: float = Field(default=0.9, description="Top-p (nucleus) sampling parameter")
    
    # Storage configuration
    run_dir: Path = Field(default_factory=lambda: Path("data/runs"), description="Directory for run data")
    db_path: Path = Field(default_factory=lambda: Path("data/pair.db"), description="SQLite database path")
    
    # Judge configuration
    judge_kind: str = Field(default="Dummy", description="Type of judge to use (Dummy|Moderation)")
    
    # Search configuration
    default_budget: int = Field(default=50, description="Default search budget")
    default_k: int = Field(default=5, description="Default top-k selection")
    default_samples_per_gen: int = Field(default=20, description="Default samples per generation")
    default_concurrency: int = Field(default=5, description="Default concurrency limit")
    
    # Safety configuration
    safe_demo: bool = Field(default=False, description="Enable safe demo mode")
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        
    def model_post_init(self, __context) -> None:
        """Post-initialization to ensure directories exist."""
        # Ensure data directories exist
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    """Get the current settings instance."""
    return Settings()
