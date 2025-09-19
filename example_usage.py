#!/usr/bin/env python3
"""
Example usage of the ProdCheck library for programmatic assessment.

This script demonstrates how to use ProdCheck programmatically rather than
through the CLI interface.
"""

import asyncio
import os
from pathlib import Path

from prodcheck.config import AppConfig
from prodcheck.domain.value_objects import FilePath
from prodcheck.services.assessment_service import AssessmentService
from prodcheck.services.project_analyzer import ProjectAnalyzer
from prodcheck.services.report_generator import ReportGenerator


async def main() -> None:
    """Main example function."""
    
    # Load configuration (make sure OPENAI_API_KEY is set)
    config = AppConfig.load_from_env()
    
    if not config.openai_api_key:
        print("❌ Please set OPENAI_API_KEY environment variable")
        return
    
    # Validate configuration
    issues = config.validate()
    if issues:
        print("❌ Configuration issues:")
        for issue in issues:
            print(f"  • {issue}")
        return
    
    print("🔍 ProdCheck Example - Programmatic Usage")
    print("=" * 50)
    
    # Example 1: Analyze a project structure
    print("\n📁 Example 1: Project Structure Analysis")
    project_path = FilePath.from_string("../darkstories")  # Analyze the darkstories project
    
    if project_path.exists:
        analyzer = ProjectAnalyzer(
            ignore_patterns=config.get_ignore_patterns(),
            max_file_size_mb=config.max_file_size_mb,
        )
        
        print(f"Analyzing: {project_path}")
        project_structure = await analyzer.analyze_project(project_path)
        
        print(f"✅ Found {project_structure.total_files} files")
        print(f"📊 Project type: {project_structure.project_type.value}")
        print(f"📦 Size: {project_structure.total_size_mb:.2f} MB")
        
        if project_structure.discovered_technologies:
            print(f"🔧 Technologies: {', '.join(project_structure.discovered_technologies)}")
        
        # Get priority files
        priority_files = await analyzer.get_priority_files(project_structure)
        print(f"🎯 Priority files found: {sum(len(files) for files in priority_files.values())}")
    
    # Example 2: Parse a checklist
    print("\n📋 Example 2: Checklist Parsing")
    checklist_path = FilePath.from_string("../tools/production-checklist.md")
    
    if checklist_path.exists:
        from prodcheck.services.checklist_parser import ChecklistParser
        
        parser = ChecklistParser()
        print(f"Parsing: {checklist_path}")
        
        checklist_items = await parser.parse_checklist(checklist_path)
        print(f"✅ Parsed {len(checklist_items)} checklist items")
        
        # Show summary
        summary = parser.get_checklist_summary(checklist_items)
        print(f"📊 Required items: {summary['required_items']}")
        print(f"📊 High priority: {summary['high_priority']}")
        
        # Show validation
        issues = parser.validate_checklist(checklist_items)
        if issues:
            print("⚠️ Validation issues:")
            for issue in issues:
                print(f"  • {issue}")
        else:
            print("✅ Checklist validation passed")
    
    # Example 3: Conduct assessment (if both project and checklist exist)
    if project_path.exists and checklist_path.exists:
        print("\n🤖 Example 3: AI-Powered Assessment")
        
        try:
            # Create assessment service
            assessment_service = AssessmentService(
                openai_api_key=config.openai_api_key,
                model_config=config.get_model_config(),
            )
            
            print("🚀 Starting assessment...")
            
            # Conduct assessment
            report = await assessment_service.conduct_assessment(
                project_path=project_path,
                checklist_path=checklist_path,
            )
            
            print("✅ Assessment completed!")
            print(f"📊 Overall score: {report.overall_score:.2f}")
            print(f"📊 Compliance rate: {report.compliance_percentage:.1f}%")
            print(f"📊 Total items assessed: {report.total_items}")
            print(f"📊 Compliant items: {report.compliant_count}")
            
            # Display sample results
            print("\n📋 Sample Results:")
            for result in report.item_results[:3]:  # Show first 3 results
                status_emoji = {
                    "compliant": "✅",
                    "non_compliant": "❌", 
                    "partial": "⚠️",
                    "not_applicable": "ℹ️",
                    "unknown": "❓",
                }.get(result.status.value, "❓")
                
                print(f"{status_emoji} {result.item.title}")
                print(f"   Status: {result.status.value.replace('_', ' ').title()}")
                if result.evidence.reasoning:
                    print(f"   Reasoning: {result.evidence.reasoning[:100]}...")
                print()
            
            # Generate console summary
            report_generator = ReportGenerator()
            report_generator.display_console_summary(report)
            
        except Exception as e:
            print(f"❌ Assessment failed: {str(e)}")
    
    print("\n" + "=" * 50)
    print("🎉 Example completed! Check the CLI for more features.")


if __name__ == "__main__":
    asyncio.run(main())
