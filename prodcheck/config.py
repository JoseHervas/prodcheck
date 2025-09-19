"""
Configuration management for the ProdCheck application.

This module handles loading and validation of configuration from environment
variables, configuration files, and command-line arguments.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Set

from dotenv import load_dotenv

from prodcheck.domain.value_objects import IgnorePatterns, ModelConfig


@dataclass
class AppConfig:
    """Main application configuration."""
    
    # OpenAI Configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-3.5-turbo"
    openai_max_tokens: int = 4000
    openai_temperature: float = 0.1
    
    # Analysis Configuration
    max_file_size_mb: float = 1.0
    include_hidden_files: bool = False
    ignore_patterns: Set[str] = field(default_factory=lambda: {
        'node_modules/**',
        '*.pyc',
        '__pycache__/**',
        '.git/**',
        '*.log',
        'dist/**',
        'build/**',
        '.venv/**',
        'venv/**',
        '.env',
        '*.tmp',
        '*.cache',
        '.DS_Store',
        'Thumbs.db',
    })
    
    # Logging Configuration
    log_level: str = "INFO"
    log_format: str = "json"
    
    # Output Configuration
    default_output_format: str = "html"
    
    @classmethod
    def load_from_env(cls, env_file: Optional[Path] = None) -> "AppConfig":
        """Load configuration from environment variables."""
        
        # Load .env file if specified
        if env_file and env_file.exists():
            load_dotenv(env_file)
        else:
            # Try to load from common locations
            for env_path in [".env", ".env.local"]:
                if Path(env_path).exists():
                    load_dotenv(env_path)
                    break
        
        # Parse ignore patterns
        ignore_patterns_str = os.getenv("IGNORE_PATTERNS", "")
        ignore_patterns = set()
        if ignore_patterns_str:
            ignore_patterns = {
                pattern.strip() 
                for pattern in ignore_patterns_str.split(",")
                if pattern.strip()
            }
        
        # If no custom patterns, use defaults
        if not ignore_patterns:
            ignore_patterns = cls.__dataclass_fields__['ignore_patterns'].default_factory()
        
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
            openai_max_tokens=int(os.getenv("OPENAI_MAX_TOKENS", "4000")),
            openai_temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.1")),
            max_file_size_mb=float(os.getenv("MAX_FILE_SIZE_MB", "1.0")),
            include_hidden_files=os.getenv("INCLUDE_HIDDEN_FILES", "false").lower() == "true",
            ignore_patterns=ignore_patterns,
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            log_format=os.getenv("LOG_FORMAT", "json"),
            default_output_format=os.getenv("DEFAULT_OUTPUT_FORMAT", "html"),
        )
    
    def get_model_config(self) -> ModelConfig:
        """Get OpenAI model configuration."""
        return ModelConfig(
            model_name=self.openai_model,
            max_tokens=self.openai_max_tokens,
            temperature=self.openai_temperature,
        )
    
    def get_ignore_patterns(self) -> IgnorePatterns:
        """Get ignore patterns configuration."""
        return IgnorePatterns(self.ignore_patterns)
    
    def validate(self) -> List[str]:
        """Validate configuration and return any issues."""
        issues = []
        
        if not self.openai_api_key:
            issues.append("OpenAI API key is required (set OPENAI_API_KEY)")
        
        if self.openai_max_tokens <= 0:
            issues.append("OpenAI max tokens must be positive")
        
        if not (0.0 <= self.openai_temperature <= 2.0):
            issues.append("OpenAI temperature must be between 0.0 and 2.0")
        
        if self.max_file_size_mb <= 0:
            issues.append("Max file size must be positive")
        
        if self.log_level not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            issues.append("Invalid log level")
        
        if self.log_format not in ["json", "text"]:
            issues.append("Log format must be 'json' or 'text'")
        
        if self.default_output_format not in ["html", "json", "markdown"]:
            issues.append("Default output format must be 'html', 'json', or 'markdown'")
        
        return issues
    
    def to_dict(self) -> dict:
        """Convert configuration to dictionary."""
        return {
            "openai": {
                "model": self.openai_model,
                "max_tokens": self.openai_max_tokens,
                "temperature": self.openai_temperature,
            },
            "analysis": {
                "max_file_size_mb": self.max_file_size_mb,
                "include_hidden_files": self.include_hidden_files,
                "ignore_patterns": list(self.ignore_patterns),
            },
            "logging": {
                "level": self.log_level,
                "format": self.log_format,
            },
            "output": {
                "default_format": self.default_output_format,
            },
        }
