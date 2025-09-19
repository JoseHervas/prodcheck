"""
Report generation service for creating comprehensive assessment reports.

This service generates detailed reports in multiple formats (HTML, JSON, Markdown)
with visualizations and actionable insights.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import structlog
from rich.console import Console
from rich.table import Table
from rich.text import Text

from prodcheck.domain.entities import (
    AssessmentReport,
    ChecklistCategory,
    ComplianceStatus,
    ItemAssessmentResult,
)
from prodcheck.domain.value_objects import FilePath

logger = structlog.get_logger()


class ReportGenerator:
    """Generates comprehensive assessment reports in multiple formats."""
    
    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()
    
    async def generate_report(
        self,
        report: AssessmentReport,
        output_path: FilePath,
        format_type: str = "auto",
    ) -> None:
        """Generate a report in the specified format."""
        logger.info("Generating report", output_path=str(output_path), format=format_type)
        
        # Determine format from file extension if auto
        if format_type == "auto":
            format_type = self._detect_format(output_path)
        
        # Ensure output directory exists
        output_path.path.parent.mkdir(parents=True, exist_ok=True)
        
        if format_type == "html":
            await self._generate_html_report(report, output_path)
        elif format_type == "json":
            await self._generate_json_report(report, output_path)
        elif format_type == "markdown":
            await self._generate_markdown_report(report, output_path)
        else:
            raise ValueError(f"Unsupported report format: {format_type}")
        
        logger.info("Report generated successfully", output_path=str(output_path))
    
    def display_console_summary(self, report: AssessmentReport) -> None:
        """Display a rich console summary of the assessment."""
        
        # Title
        self.console.print("\n🔍 Production Readiness Assessment", style="bold blue")
        self.console.print("=" * 50)
        
        # Project info
        project_table = Table(show_header=False, box=None)
        project_table.add_column("Field", style="bold")
        project_table.add_column("Value")
        
        project_table.add_row("Project Path", report.project_path)
        project_table.add_row("Assessed At", report.assessed_at.strftime("%Y-%m-%d %H:%M:%S"))
        project_table.add_row("Overall Score", f"{report.overall_score:.2f}")
        project_table.add_row("Compliance Rate", f"{report.compliance_percentage:.1f}%")
        
        if report.project_structure:
            project_table.add_row("Project Type", report.project_structure.project_type.value.title())
            project_table.add_row("Total Files", str(report.project_structure.total_files))
            if report.project_structure.discovered_technologies:
                tech_list = ", ".join(sorted(report.project_structure.discovered_technologies))
                project_table.add_row("Technologies", tech_list)
        
        self.console.print(project_table)
        self.console.print()
        
        # Compliance summary
        status_counts = self._get_status_counts(report.item_results)
        
        summary_table = Table(title="Compliance Summary")
        summary_table.add_column("Status", style="bold")
        summary_table.add_column("Count", justify="right")
        summary_table.add_column("Percentage", justify="right")
        
        total_items = len(report.item_results)
        for status, count in status_counts.items():
            percentage = (count / total_items * 100) if total_items > 0 else 0
            
            # Style based on status
            status_style = self._get_status_style(status)
            status_text = Text(status.replace("_", " ").title(), style=status_style)
            
            summary_table.add_row(
                status_text,
                str(count),
                f"{percentage:.1f}%"
            )
        
        self.console.print(summary_table)
        self.console.print()
        
        # Category breakdown
        category_table = Table(title="Category Breakdown")
        category_table.add_column("Category", style="bold")
        category_table.add_column("Compliant", justify="right", style="green")
        category_table.add_column("Non-Compliant", justify="right", style="red")
        category_table.add_column("Partial", justify="right", style="yellow")
        category_table.add_column("Total", justify="right")
        
        category_stats = self._get_category_stats(report.item_results)
        for category, stats in category_stats.items():
            category_table.add_row(
                category.replace("_", " ").title(),
                str(stats["compliant"]),
                str(stats["non_compliant"]),
                str(stats["partial"]),
                str(stats["total"])
            )
        
        self.console.print(category_table)
        self.console.print()
        
        # High priority issues
        high_priority_issues = [
            r for r in report.item_results
            if r.status == ComplianceStatus.NON_COMPLIANT and r.item.priority == 1
        ]
        
        if high_priority_issues:
            self.console.print("🚨 High Priority Issues", style="bold red")
            for issue in high_priority_issues[:5]:  # Show top 5
                self.console.print(f"• {issue.item.title}", style="red")
            self.console.print()
        
        # Recommendations summary
        total_recommendations = sum(
            len(r.recommendations) for r in report.item_results
            if r.recommendations
        )
        
        if total_recommendations > 0:
            self.console.print(f"💡 Total Recommendations: {total_recommendations}", style="bold yellow")
        
        self.console.print("\n" + "=" * 50)
    
    async def _generate_html_report(self, report: AssessmentReport, output_path: FilePath) -> None:
        """Generate an HTML report with interactive features."""
        
        html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Production Readiness Assessment Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; margin: 0; padding: 20px; background-color: #f8f9fa; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ text-align: center; margin-bottom: 40px; }}
        .title {{ color: #2c3e50; margin-bottom: 10px; }}
        .subtitle {{ color: #7f8c8d; }}
        .metrics {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 40px; }}
        .metric {{ background: #f8f9fa; padding: 20px; border-radius: 6px; text-align: center; border-left: 4px solid #3498db; }}
        .metric-value {{ font-size: 2em; font-weight: bold; color: #2c3e50; }}
        .metric-label {{ color: #7f8c8d; margin-top: 5px; }}
        .section {{ margin-bottom: 40px; }}
        .section-title {{ color: #2c3e50; border-bottom: 2px solid #ecf0f1; padding-bottom: 10px; margin-bottom: 20px; }}
        .status-compliant {{ color: #27ae60; font-weight: bold; }}
        .status-non-compliant {{ color: #e74c3c; font-weight: bold; }}
        .status-partial {{ color: #f39c12; font-weight: bold; }}
        .status-not-applicable {{ color: #95a5a6; font-weight: bold; }}
        .status-unknown {{ color: #9b59b6; font-weight: bold; }}
        .item {{ background: #f8f9fa; margin-bottom: 20px; padding: 20px; border-radius: 6px; border-left: 4px solid #bdc3c7; }}
        .item-title {{ font-weight: bold; margin-bottom: 10px; }}
        .item-category {{ background: #3498db; color: white; padding: 2px 8px; border-radius: 3px; font-size: 0.8em; }}
        .item-priority {{ margin-left: 10px; }}
        .priority-1 {{ color: #e74c3c; }}
        .priority-2 {{ color: #f39c12; }}
        .priority-3 {{ color: #27ae60; }}
        .evidence {{ margin-top: 15px; }}
        .evidence-title {{ font-weight: bold; margin-bottom: 10px; }}
        .file-list {{ background: #ecf0f1; padding: 10px; border-radius: 4px; font-family: monospace; font-size: 0.9em; }}
        .recommendations {{ margin-top: 15px; }}
        .recommendation {{ margin-bottom: 5px; }}
        .footer {{ text-align: center; margin-top: 40px; color: #7f8c8d; font-size: 0.9em; }}
        .summary-box {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; margin-bottom: 30px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1 class="title">Production Readiness Assessment Report</h1>
            <p class="subtitle">Generated on {timestamp}</p>
        </div>
        
        <div class="summary-box">
            <h2>Executive Summary</h2>
            <p>{summary}</p>
        </div>
        
        <div class="metrics">
            <div class="metric">
                <div class="metric-value">{overall_score:.2f}</div>
                <div class="metric-label">Overall Score</div>
            </div>
            <div class="metric">
                <div class="metric-value">{compliance_percentage:.1f}%</div>
                <div class="metric-label">Compliance Rate</div>
            </div>
            <div class="metric">
                <div class="metric-value">{total_items}</div>
                <div class="metric-label">Total Items</div>
            </div>
            <div class="metric">
                <div class="metric-value">{compliant_count}</div>
                <div class="metric-label">Compliant</div>
            </div>
        </div>
        
        <div class="section">
            <h2 class="section-title">Project Information</h2>
            <p><strong>Project Path:</strong> {project_path}</p>
            <p><strong>Checklist:</strong> {checklist_path}</p>
            {project_info}
        </div>
        
        <div class="section">
            <h2 class="section-title">Assessment Results</h2>
            {assessment_items}
        </div>
        
        <div class="footer">
            <p>Report generated by ProdCheck v1.0.0</p>
        </div>
    </div>
</body>
</html>
"""
        
        # Prepare data for template
        project_info = ""
        if report.project_structure:
            project_info = f"""
            <p><strong>Project Type:</strong> {report.project_structure.project_type.value.title()}</p>
            <p><strong>Total Files:</strong> {report.project_structure.total_files}</p>
            <p><strong>Project Size:</strong> {report.project_structure.total_size_mb:.2f} MB</p>
            """
            if report.project_structure.discovered_technologies:
                tech_list = ", ".join(sorted(report.project_structure.discovered_technologies))
                project_info += f"<p><strong>Technologies:</strong> {tech_list}</p>"
        
        # Generate assessment items HTML
        assessment_items = ""
        for result in report.item_results:
            status_class = f"status-{result.status.value.replace('_', '-')}"
            priority_class = f"priority-{result.item.priority}"
            
            evidence_html = ""
            if result.evidence.file_paths:
                file_list = "<br>".join(result.evidence.file_paths)
                evidence_html += f"""
                <div class="evidence">
                    <div class="evidence-title">Evidence Files:</div>
                    <div class="file-list">{file_list}</div>
                </div>
                """
            
            if result.evidence.reasoning:
                evidence_html += f"""
                <div class="evidence">
                    <div class="evidence-title">Reasoning:</div>
                    <p>{result.evidence.reasoning}</p>
                </div>
                """
            
            recommendations_html = ""
            if result.recommendations:
                recs = "".join([f"<li class='recommendation'>{rec}</li>" for rec in result.recommendations])
                recommendations_html = f"""
                <div class="recommendations">
                    <div class="evidence-title">Recommendations:</div>
                    <ul>{recs}</ul>
                </div>
                """
            
            assessment_items += f"""
            <div class="item">
                <div class="item-title">
                    {result.item.title}
                    <span class="item-category">{result.item.category.value}</span>
                    <span class="item-priority {priority_class}">Priority {result.item.priority}</span>
                </div>
                <div class="{status_class}">Status: {result.status.value.replace('_', ' ').title()}</div>
                <p>{result.item.description}</p>
                {evidence_html}
                {recommendations_html}
            </div>
            """
        
        # Format the HTML
        html_content = html_template.format(
            timestamp=report.assessed_at.strftime("%Y-%m-%d %H:%M:%S"),
            summary=report.summary.replace('\n', '<br>'),
            overall_score=report.overall_score,
            compliance_percentage=report.compliance_percentage,
            total_items=report.total_items,
            compliant_count=report.compliant_count,
            project_path=report.project_path,
            checklist_path=report.checklist_path,
            project_info=project_info,
            assessment_items=assessment_items,
        )
        
        # Write the file
        with open(output_path.path, 'w', encoding='utf-8') as f:
            f.write(html_content)
    
    async def _generate_json_report(self, report: AssessmentReport, output_path: FilePath) -> None:
        """Generate a JSON report for programmatic consumption."""
        
        # Convert to JSON-serializable format
        report_data = {
            "id": report.id,
            "project_path": report.project_path,
            "checklist_path": report.checklist_path,
            "assessed_at": report.assessed_at.isoformat(),
            "overall_score": report.overall_score,
            "compliance_percentage": report.compliance_percentage,
            "summary": report.summary,
            "project_structure": None,
            "assessment_results": []
        }
        
        # Add project structure if available
        if report.project_structure:
            report_data["project_structure"] = {
                "root_path": str(report.project_structure.root_path),
                "project_type": report.project_structure.project_type.value,
                "total_files": report.project_structure.total_files,
                "total_size_mb": report.project_structure.total_size_mb,
                "discovered_technologies": list(report.project_structure.discovered_technologies),
            }
        
        # Add assessment results
        for result in report.item_results:
            result_data = {
                "item": {
                    "id": result.item.id,
                    "title": result.item.title,
                    "description": result.item.description,
                    "category": result.item.category.value,
                    "priority": result.item.priority,
                    "tags": list(result.item.tags),
                    "is_required": result.item.is_required,
                },
                "status": result.status.value,
                "evidence": {
                    "file_paths": result.evidence.file_paths,
                    "code_snippets": result.evidence.code_snippets,
                    "reasoning": result.evidence.reasoning,
                    "confidence_score": result.evidence.confidence_score,
                },
                "recommendations": result.recommendations,
                "assessed_at": result.assessed_at.isoformat(),
            }
            report_data["assessment_results"].append(result_data)
        
        # Write JSON file
        with open(output_path.path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
    
    async def _generate_markdown_report(self, report: AssessmentReport, output_path: FilePath) -> None:
        """Generate a Markdown report for documentation."""
        
        md_content = f"""# Production Readiness Assessment Report

**Generated:** {report.assessed_at.strftime("%Y-%m-%d %H:%M:%S")}  
**Project:** `{report.project_path}`  
**Checklist:** `{report.checklist_path}`

## Executive Summary

{report.summary}

## Metrics

| Metric | Value |
|--------|-------|
| Overall Score | {report.overall_score:.2f} |
| Compliance Rate | {report.compliance_percentage:.1f}% |
| Total Items | {report.total_items} |
| Compliant Items | {report.compliant_count} |

"""
        
        # Add project information
        if report.project_structure:
            md_content += f"""## Project Information

- **Type:** {report.project_structure.project_type.value.title()}
- **Total Files:** {report.project_structure.total_files}
- **Size:** {report.project_structure.total_size_mb:.2f} MB
"""
            if report.project_structure.discovered_technologies:
                tech_list = ", ".join(sorted(report.project_structure.discovered_technologies))
                md_content += f"- **Technologies:** {tech_list}\n"
        
        # Add assessment results by category
        md_content += "\n## Assessment Results\n"
        
        results_by_category = {}
        for result in report.item_results:
            category = result.item.category.value
            if category not in results_by_category:
                results_by_category[category] = []
            results_by_category[category].append(result)
        
        for category, results in results_by_category.items():
            md_content += f"\n### {category.replace('_', ' ').title()}\n\n"
            
            for result in results:
                status_emoji = {
                    "compliant": "✅",
                    "non_compliant": "❌",
                    "partial": "⚠️",
                    "not_applicable": "ℹ️",
                    "unknown": "❓",
                }.get(result.status.value, "❓")
                
                priority_text = {1: "High", 2: "Medium", 3: "Low"}.get(result.item.priority, "Unknown")
                
                md_content += f"#### {status_emoji} {result.item.title}\n\n"
                md_content += f"**Status:** {result.status.value.replace('_', ' ').title()}  \n"
                md_content += f"**Priority:** {priority_text}  \n"
                
                if result.item.description:
                    md_content += f"**Description:** {result.item.description}  \n"
                
                if result.evidence.reasoning:
                    md_content += f"\n**Assessment:** {result.evidence.reasoning}\n"
                
                if result.evidence.file_paths:
                    md_content += "\n**Evidence Files:**\n"
                    for file_path in result.evidence.file_paths:
                        md_content += f"- `{file_path}`\n"
                
                if result.recommendations:
                    md_content += "\n**Recommendations:**\n"
                    for rec in result.recommendations:
                        md_content += f"- {rec}\n"
                
                md_content += "\n---\n\n"
        
        # Write markdown file
        with open(output_path.path, 'w', encoding='utf-8') as f:
            f.write(md_content)
    
    def _detect_format(self, output_path: FilePath) -> str:
        """Detect output format from file extension."""
        extension = output_path.path.suffix.lower()
        
        format_map = {
            '.html': 'html',
            '.htm': 'html',
            '.json': 'json',
            '.md': 'markdown',
            '.markdown': 'markdown',
        }
        
        return format_map.get(extension, 'html')
    
    def _get_status_counts(self, results: List[ItemAssessmentResult]) -> Dict[str, int]:
        """Get counts for each compliance status."""
        counts = {}
        for result in results:
            status = result.status.value
            counts[status] = counts.get(status, 0) + 1
        return counts
    
    def _get_category_stats(self, results: List[ItemAssessmentResult]) -> Dict[str, Dict[str, int]]:
        """Get statistics by category."""
        stats = {}
        
        for result in results:
            category = result.item.category.value
            if category not in stats:
                stats[category] = {
                    "compliant": 0,
                    "non_compliant": 0,
                    "partial": 0,
                    "total": 0
                }
            
            stats[category]["total"] += 1
            if result.status == ComplianceStatus.COMPLIANT:
                stats[category]["compliant"] += 1
            elif result.status == ComplianceStatus.NON_COMPLIANT:
                stats[category]["non_compliant"] += 1
            elif result.status == ComplianceStatus.PARTIAL:
                stats[category]["partial"] += 1
        
        return stats
    
    def _get_status_style(self, status: str) -> str:
        """Get Rich style for compliance status."""
        style_map = {
            "compliant": "bold green",
            "non_compliant": "bold red", 
            "partial": "bold yellow",
            "not_applicable": "bold blue",
            "unknown": "bold magenta",
        }
        return style_map.get(status, "white")
