"""
Value objects for the domain layer.

Value objects are immutable objects that represent concepts in the domain
that are defined by their attributes rather than their identity.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import FrozenSet, Pattern


@dataclass(frozen=True)
class FilePath:
    """Immutable file path value object."""
    
    path: Path
    
    def __post_init__(self) -> None:
        if not isinstance(self.path, Path):
            object.__setattr__(self, 'path', Path(self.path))
    
    @classmethod
    def from_string(cls, path_str: str) -> FilePath:
        """Create FilePath from string."""
        return cls(Path(path_str))
    
    @property
    def exists(self) -> bool:
        """Check if the file exists."""
        return self.path.exists()
    
    @property
    def is_file(self) -> bool:
        """Check if it's a file."""
        return self.path.is_file()
    
    @property
    def is_dir(self) -> bool:
        """Check if it's a directory."""
        return self.path.is_dir()
    
    @property
    def extension(self) -> str:
        """Get file extension."""
        return self.path.suffix
    
    @property
    def name(self) -> str:
        """Get file name."""
        return self.path.name
    
    def relative_to(self, base: FilePath) -> FilePath:
        """Get path relative to base."""
        return FilePath(self.path.relative_to(base.path))
    
    def __str__(self) -> str:
        return str(self.path)


@dataclass(frozen=True)
class IgnorePatterns:
    """Immutable collection of file ignore patterns."""
    
    patterns: FrozenSet[str]
    compiled_patterns: FrozenSet[Pattern[str]]
    
    def __init__(self, patterns: set[str] | list[str]):
        if isinstance(patterns, list):
            patterns = set(patterns)
        
        object.__setattr__(self, 'patterns', frozenset(patterns))
        
        compiled = set()
        for pattern in patterns:
            try:
                # Convert glob patterns to regex
                regex_pattern = pattern.replace('**', '.*').replace('*', '[^/]*')
                compiled.add(re.compile(regex_pattern))
            except re.error:
                # Skip invalid patterns
                continue
        
        object.__setattr__(self, 'compiled_patterns', frozenset(compiled))
    
    def should_ignore(self, file_path: FilePath) -> bool:
        """Check if a file should be ignored."""
        path_str = str(file_path.path)
        
        # Check against compiled regex patterns
        for pattern in self.compiled_patterns:
            if pattern.search(path_str):
                return True
        
        return False
    
    @classmethod
    def default(cls) -> IgnorePatterns:
        """Create default ignore patterns."""
        return cls({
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


@dataclass(frozen=True)
class FileSize:
    """Immutable file size value object."""
    
    bytes: int
    
    def __post_init__(self) -> None:
        if self.bytes < 0:
            raise ValueError("File size cannot be negative")
    
    @property
    def kb(self) -> float:
        """Size in kilobytes."""
        return self.bytes / 1024
    
    @property
    def mb(self) -> float:
        """Size in megabytes."""
        return self.bytes / (1024 * 1024)
    
    @property
    def gb(self) -> float:
        """Size in gigabytes."""
        return self.bytes / (1024 * 1024 * 1024)
    
    def __str__(self) -> str:
        if self.gb >= 1:
            return f"{self.gb:.2f} GB"
        elif self.mb >= 1:
            return f"{self.mb:.2f} MB"
        elif self.kb >= 1:
            return f"{self.kb:.2f} KB"
        else:
            return f"{self.bytes} bytes"
    
    def __lt__(self, other: FileSize) -> bool:
        return self.bytes < other.bytes
    
    def __le__(self, other: FileSize) -> bool:
        return self.bytes <= other.bytes
    
    def __gt__(self, other: FileSize) -> bool:
        return self.bytes > other.bytes
    
    def __ge__(self, other: FileSize) -> bool:
        return self.bytes >= other.bytes


@dataclass(frozen=True)
class ModelConfig:
    """Configuration for OpenAI model."""
    
    model_name: str
    max_tokens: int
    temperature: float
    
    def __post_init__(self) -> None:
        if not self.model_name:
            raise ValueError("Model name cannot be empty")
        if self.max_tokens <= 0:
            raise ValueError("Max tokens must be positive")
        if not (0.0 <= self.temperature <= 2.0):
            raise ValueError("Temperature must be between 0.0 and 2.0")
    
    @classmethod
    def default(cls) -> ModelConfig:
        """Create default model configuration."""
        return cls(
            model_name="gpt-3.5-turbo",
            max_tokens=4000,
            temperature=0.1
        )
    
    @classmethod
    def for_analysis(cls) -> ModelConfig:
        """Create configuration optimized for code analysis."""
        return cls(
            model_name="gpt-3.5-turbo",
            max_tokens=4000,
            temperature=0.0  # Deterministic for analysis
        )


@dataclass(frozen=True)
class ConfidenceScore:
    """Represents confidence in an assessment result."""
    
    value: float
    
    def __post_init__(self) -> None:
        if not (0.0 <= self.value <= 1.0):
            raise ValueError("Confidence score must be between 0.0 and 1.0")
    
    @property
    def percentage(self) -> float:
        """Get confidence as percentage."""
        return self.value * 100
    
    @property
    def is_high(self) -> bool:
        """Check if confidence is high (>= 0.8)."""
        return self.value >= 0.8
    
    @property
    def is_medium(self) -> bool:
        """Check if confidence is medium (0.5-0.8)."""
        return 0.5 <= self.value < 0.8
    
    @property
    def is_low(self) -> bool:
        """Check if confidence is low (< 0.5)."""
        return self.value < 0.5
    
    def __str__(self) -> str:
        return f"{self.percentage:.1f}%"
