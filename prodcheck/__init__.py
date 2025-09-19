"""
ProdCheck: AI-powered production readiness assessment tool.

A sophisticated tool that analyzes software projects against production readiness 
checklists using OpenAI's API to provide comprehensive compliance assessments.
"""

__version__ = "1.0.0"
__author__ = "Jose"
__email__ = "your.email@example.com"

from prodcheck.domain.entities import (
    ChecklistItem,
    ProjectStructure,
    AssessmentResult,
    ComplianceStatus,
)
from prodcheck.services.assessment_service import AssessmentService
from prodcheck.infrastructure.openai_client import OpenAIAssessmentClient

__all__ = [
    "ChecklistItem",
    "ProjectStructure", 
    "AssessmentResult",
    "ComplianceStatus",
    "AssessmentService",
    "OpenAIAssessmentClient",
]
