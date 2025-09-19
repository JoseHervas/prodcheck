"""
Domain entities representing core business concepts.

This module contains the fundamental business entities that represent
the core concepts in the production readiness assessment domain.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set

from pydantic import BaseModel, Field


class ComplianceStatus(str, Enum):
    """Represents the compliance status of a checklist item."""
    
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    PARTIAL = "partial"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


class ChecklistCategory(str, Enum):
    """Categories of production readiness checks."""
    
    IDE = "ide"
    SOFTWARE_DESIGN = "software_design"
    INFRASTRUCTURE = "infrastructure"
    DOCUMENTATION = "documentation"
    SECURITY = "security"
    MONITORING = "monitoring"
    TESTING = "testing"


class ProjectType(str, Enum):
    """Supported project types for analysis."""
    
    PYTHON = "python"
    NODEJS = "nodejs"
    GO = "go"
    RUST = "rust"
    JAVA = "java"
    DOCKER = "docker"
    KUBERNETES = "kubernetes"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ChecklistItem:
    """Represents a single item in a production readiness checklist."""
    
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""
    category: ChecklistCategory = ChecklistCategory.SOFTWARE_DESIGN
    priority: int = 1  # 1=high, 2=medium, 3=low
    tags: Set[str] = field(default_factory=set)
    is_required: bool = True
    
    def __post_init__(self) -> None:
        if not self.title:
            raise ValueError("ChecklistItem title cannot be empty")


@dataclass
class FileInfo:
    """Information about a project file."""
    
    path: Path
    size_bytes: int
    is_binary: bool = False
    mime_type: Optional[str] = None
    content_preview: Optional[str] = None  # First 500 chars for text files
    
    @property
    def relative_path(self) -> str:
        """Get the relative path as a string."""
        return str(self.path)
    
    @property
    def size_mb(self) -> float:
        """Get file size in MB."""
        return self.size_bytes / (1024 * 1024)


@dataclass
class ProjectStructure:
    """Represents the structure and metadata of a project."""
    
    root_path: Path
    project_type: ProjectType = ProjectType.UNKNOWN
    files: List[FileInfo] = field(default_factory=list)
    ignored_patterns: Set[str] = field(default_factory=set)
    total_files: int = 0
    total_size_bytes: int = 0
    discovered_technologies: Set[str] = field(default_factory=set)
    
    @property
    def total_size_mb(self) -> float:
        """Get total project size in MB."""
        return self.total_size_bytes / (1024 * 1024)
    
    def get_files_by_pattern(self, pattern: str) -> List[FileInfo]:
        """Get files matching a specific pattern."""
        import fnmatch
        return [f for f in self.files if fnmatch.fnmatch(str(f.path), pattern)]
    
    def get_files_by_extension(self, extension: str) -> List[FileInfo]:
        """Get files with a specific extension."""
        return [f for f in self.files if f.path.suffix == extension]


@dataclass
class AssessmentEvidence:
    """Evidence supporting an assessment decision."""
    
    file_paths: List[str] = field(default_factory=list)
    code_snippets: List[str] = field(default_factory=list)
    reasoning: str = ""
    confidence_score: float = 0.0  # 0.0 to 1.0
    
    def add_file_evidence(self, file_path: str, snippet: Optional[str] = None) -> None:
        """Add file-based evidence."""
        self.file_paths.append(file_path)
        if snippet:
            self.code_snippets.append(snippet)


@dataclass
class ItemAssessmentResult:
    """Result of assessing a single checklist item."""
    
    item: ChecklistItem
    status: ComplianceStatus
    evidence: AssessmentEvidence = field(default_factory=AssessmentEvidence)
    recommendations: List[str] = field(default_factory=list)
    assessed_at: datetime = field(default_factory=datetime.utcnow)
    
    @property
    def is_compliant(self) -> bool:
        """Check if the item is fully compliant."""
        return self.status == ComplianceStatus.COMPLIANT
    
    @property
    def needs_attention(self) -> bool:
        """Check if the item needs attention."""
        return self.status in [
            ComplianceStatus.NON_COMPLIANT, 
            ComplianceStatus.PARTIAL
        ]


class AssessmentReport(BaseModel):
    """Comprehensive assessment report."""
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_path: str
    checklist_path: str
    assessed_at: datetime = Field(default_factory=datetime.utcnow)
    project_structure: Optional[ProjectStructure] = None
    item_results: List[ItemAssessmentResult] = Field(default_factory=list)
    overall_score: float = Field(ge=0.0, le=1.0, default=0.0)
    summary: str = ""
    
    @property
    def compliant_count(self) -> int:
        """Number of compliant items."""
        return sum(1 for r in self.item_results if r.is_compliant)
    
    @property
    def total_items(self) -> int:
        """Total number of assessed items."""
        return len(self.item_results)
    
    @property
    def compliance_percentage(self) -> float:
        """Percentage of compliant items."""
        if not self.total_items:
            return 0.0
        return (self.compliant_count / self.total_items) * 100
    
    def get_items_by_status(self, status: ComplianceStatus) -> List[ItemAssessmentResult]:
        """Get items with a specific compliance status."""
        return [r for r in self.item_results if r.status == status]
    
    def get_items_by_category(self, category: ChecklistCategory) -> List[ItemAssessmentResult]:
        """Get items in a specific category."""
        return [r for r in self.item_results if r.item.category == category]


# Legacy alias for backward compatibility
AssessmentResult = AssessmentReport
