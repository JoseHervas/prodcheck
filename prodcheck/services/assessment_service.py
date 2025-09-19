"""
Main assessment service orchestrating the entire production readiness assessment.

This service coordinates project analysis, checklist parsing, AI assessment,
and report generation to provide comprehensive production readiness evaluations.
"""

import asyncio
from typing import List, Optional

import structlog

from prodcheck.domain.entities import (
    AssessmentReport,
    ChecklistItem,
    ItemAssessmentResult,
    ProjectStructure,
)
from prodcheck.domain.value_objects import FilePath, ModelConfig
from prodcheck.infrastructure.openai_client import OpenAIAssessmentClient
from prodcheck.services.checklist_parser import ChecklistParser
from prodcheck.services.project_analyzer import ProjectAnalyzer
from prodcheck.services.report_generator import ReportGenerator

logger = structlog.get_logger()


class AssessmentService:
    """Main service for conducting production readiness assessments."""
    
    def __init__(
        self,
        openai_api_key: str,
        model_config: Optional[ModelConfig] = None,
        project_analyzer: Optional[ProjectAnalyzer] = None,
        checklist_parser: Optional[ChecklistParser] = None,
        report_generator: Optional[ReportGenerator] = None,
    ):
        self.openai_client = OpenAIAssessmentClient(openai_api_key, model_config)
        self.project_analyzer = project_analyzer or ProjectAnalyzer()
        self.checklist_parser = checklist_parser or ChecklistParser()
        self.report_generator = report_generator or ReportGenerator()
    
    async def conduct_assessment(
        self,
        project_path: FilePath,
        checklist_path: FilePath,
        output_path: Optional[FilePath] = None,
    ) -> AssessmentReport:
        """Conduct a complete production readiness assessment."""
        logger.info(
            "Starting production readiness assessment",
            project_path=str(project_path),
            checklist_path=str(checklist_path),
        )
        
        try:
            # Step 1: Parse checklist
            logger.info("Parsing checklist")
            checklist_items = await self.checklist_parser.parse_checklist(checklist_path)
            
            if not checklist_items:
                raise ValueError("No checklist items found in the provided file")
            
            # Validate checklist
            validation_issues = self.checklist_parser.validate_checklist(checklist_items)
            if validation_issues:
                logger.warning("Checklist validation issues", issues=validation_issues)
            
            # Step 2: Analyze project structure
            logger.info("Analyzing project structure")
            project_structure = await self.project_analyzer.analyze_project(project_path)
            
            # Step 3: Get priority files for assessment
            logger.info("Identifying priority files")
            priority_files = await self.project_analyzer.get_priority_files(
                project_structure
            )
            
            total_priority_files = sum(len(files) for files in priority_files.values())
            logger.info("Found priority files", count=total_priority_files)
            
            # Step 4: Conduct AI assessment
            logger.info("Conducting AI assessment")
            assessment_results = await self.openai_client.assess_checklist_items(
                checklist_items,
                project_structure,
                priority_files,
            )
            
            # Step 5: Generate report
            logger.info("Generating assessment report")
            report = AssessmentReport(
                project_path=str(project_path),
                checklist_path=str(checklist_path),
                project_structure=project_structure,
                item_results=assessment_results,
                overall_score=self._calculate_overall_score(assessment_results),
                summary=self._generate_summary(assessment_results, project_structure),
            )
            
            # Step 6: Save report if output path provided
            if output_path:
                await self.report_generator.generate_report(report, output_path)
                logger.info("Report saved", output_path=str(output_path))
            
            logger.info(
                "Assessment completed successfully",
                total_items=len(assessment_results),
                compliance_percentage=report.compliance_percentage,
                overall_score=report.overall_score,
            )
            
            return report
            
        except Exception as e:
            logger.error("Assessment failed", error=str(e))
            raise
    
    async def quick_assessment(
        self,
        project_path: FilePath,
        checklist_items: List[ChecklistItem],
    ) -> List[ItemAssessmentResult]:
        """Conduct a quick assessment without full report generation."""
        logger.info("Starting quick assessment", project_path=str(project_path))
        
        # Analyze project structure
        project_structure = await self.project_analyzer.analyze_project(project_path)
        
        # Get priority files
        priority_files = await self.project_analyzer.get_priority_files(
            project_structure
        )
        
        # Conduct assessment
        results = await self.openai_client.assess_checklist_items(
            checklist_items,
            project_structure,
            priority_files,
        )
        
        logger.info("Quick assessment completed", results_count=len(results))
        return results
    
    def _calculate_overall_score(self, results: List[ItemAssessmentResult]) -> float:
        """Calculate an overall compliance score."""
        if not results:
            return 0.0
        
        # Weight scores by priority (high priority = more weight)
        total_weighted_score = 0.0
        total_weights = 0.0
        
        for result in results:
            # Score based on compliance status
            if result.status.value == "compliant":
                score = 1.0
            elif result.status.value == "partial":
                score = 0.5
            elif result.status.value == "not_applicable":
                continue  # Don't count N/A items
            else:  # non_compliant or unknown
                score = 0.0
            
            # Weight based on priority (1=high, 2=medium, 3=low)
            priority_weight = {1: 3.0, 2: 2.0, 3: 1.0}.get(result.item.priority, 1.0)
            
            # Weight based on confidence (higher confidence = more weight)
            confidence_weight = max(result.evidence.confidence_score, 0.1)
            
            weight = priority_weight * confidence_weight
            total_weighted_score += score * weight
            total_weights += weight
        
        if total_weights == 0:
            return 0.0
        
        return total_weighted_score / total_weights
    
    def _generate_summary(
        self,
        results: List[ItemAssessmentResult],
        project_structure: ProjectStructure,
    ) -> str:
        """Generate a summary of the assessment."""
        if not results:
            return "No assessment results available."
        
        compliant = len([r for r in results if r.status.value == "compliant"])
        non_compliant = len([r for r in results if r.status.value == "non_compliant"])
        partial = len([r for r in results if r.status.value == "partial"])
        not_applicable = len([r for r in results if r.status.value == "not_applicable"])
        unknown = len([r for r in results if r.status.value == "unknown"])
        
        total_assessed = len(results) - not_applicable
        compliance_rate = (compliant / total_assessed * 100) if total_assessed > 0 else 0
        
        # Identify top issues
        non_compliant_high_priority = [
            r for r in results 
            if r.status.value == "non_compliant" and r.item.priority == 1
        ]
        
        summary = f"""
Project Assessment Summary:

Project Type: {project_structure.project_type.value.title()}
Total Files Analyzed: {project_structure.total_files}
Technologies Detected: {', '.join(sorted(project_structure.discovered_technologies)) or 'None detected'}

Compliance Results:
- ✅ Compliant: {compliant} items
- ❌ Non-compliant: {non_compliant} items
- ⚠️  Partial: {partial} items
- ℹ️  Not applicable: {not_applicable} items
- ❓ Unknown: {unknown} items

Overall Compliance Rate: {compliance_rate:.1f}%

""".strip()
        
        if non_compliant_high_priority:
            summary += "\n\nHigh Priority Issues:\n"
            for result in non_compliant_high_priority[:5]:  # Top 5
                summary += f"- {result.item.title}\n"
        
        # Add recommendations count
        total_recommendations = sum(
            len(r.recommendations) for r in results 
            if r.recommendations
        )
        
        if total_recommendations > 0:
            summary += f"\n\nTotal Recommendations: {total_recommendations}"
        
        return summary
    
    async def validate_configuration(self) -> List[str]:
        """Validate the service configuration."""
        issues = []
        
        # Test OpenAI connection
        try:
            # Simple test call
            response = await self.openai_client.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5,
            )
            if not response.choices:
                issues.append("OpenAI API test failed - no response")
        except Exception as e:
            issues.append(f"OpenAI API connection failed: {str(e)}")
        
        # Validate other components
        if not self.project_analyzer:
            issues.append("Project analyzer not configured")
        
        if not self.checklist_parser:
            issues.append("Checklist parser not configured")
        
        if not self.report_generator:
            issues.append("Report generator not configured")
        
        return issues
