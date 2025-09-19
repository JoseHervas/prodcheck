#!/usr/bin/env python3
"""
Quick demo script to showcase ProdCheck capabilities.

This script provides a quick demonstration of what ProdCheck can do
without requiring a full assessment.
"""

import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from prodcheck.services.checklist_parser import ChecklistParser
from prodcheck.services.project_analyzer import ProjectAnalyzer
from prodcheck.domain.value_objects import FilePath

console = Console()


async def demo_project_analysis() -> None:
    """Demonstrate project analysis capabilities."""
    console.print(Panel.fit("🔍 Project Analysis Demo", style="bold blue"))
    
    # Analyze current project
    project_path = FilePath.from_string(".")
    analyzer = ProjectAnalyzer()
    
    console.print("Analyzing current project structure...")
    
    try:
        structure = await analyzer.analyze_project(project_path)
        
        # Display results
        table = Table(title="Project Analysis Results")
        table.add_column("Property", style="bold")
        table.add_column("Value")
        
        table.add_row("Project Type", structure.project_type.value.title())
        table.add_row("Total Files", str(structure.total_files))
        table.add_row("Total Size", f"{structure.total_size_mb:.2f} MB")
        
        if structure.discovered_technologies:
            tech_list = ", ".join(sorted(structure.discovered_technologies))
            table.add_row("Technologies", tech_list)
        
        console.print(table)
        
        # Show priority files
        priority_files = await analyzer.get_priority_files(structure)
        
        console.print("\n📂 Priority Files by Category:")
        for category, files in priority_files.items():
            if files:
                console.print(f"\n[bold]{category.replace('_', ' ').title()}[/bold]")
                for file_info in files[:5]:  # Show first 5
                    console.print(f"  • {file_info.relative_path}")
                if len(files) > 5:
                    console.print(f"  ... and {len(files) - 5} more")
        
    except Exception as e:
        console.print(f"[red]Error analyzing project: {e}[/red]")


async def demo_checklist_parsing() -> None:
    """Demonstrate checklist parsing capabilities."""
    console.print(Panel.fit("📋 Checklist Parsing Demo", style="bold green"))
    
    # Look for a checklist file
    checklist_paths = [
        "../tools/production-checklist.md",
        "./tools/production-checklist.md",
        "./production-checklist.md"
    ]
    
    checklist_path = None
    for path in checklist_paths:
        if Path(path).exists():
            checklist_path = FilePath.from_string(path)
            break
    
    if not checklist_path:
        console.print("[yellow]No checklist file found. Creating a sample...[/yellow]")
        
        # Create a sample checklist
        sample_checklist = """# Sample Production Checklist

## Infrastructure
- [ ] Docker & docker-compose setup
- [ ] CI/CD pipeline configured (high priority)
- [ ] Monitoring dashboard with alarms

## Software Design  
- [ ] Repository pattern implemented
- [ ] DTOs for service contracts (medium priority)
- [ ] API versioning (/api/v1/)

## Security
- [ ] Environment variables for secrets
- [ ] Input validation implemented (high priority)
- [ ] Authentication & authorization
"""
        
        syntax = Syntax(sample_checklist, "markdown", theme="monokai", line_numbers=True)
        console.print(Panel(syntax, title="Sample Checklist"))
        
        return
    
    parser = ChecklistParser()
    
    try:
        console.print(f"Parsing checklist: {checklist_path}")
        
        items = await parser.parse_checklist(checklist_path)
        
        # Display summary
        summary = parser.get_checklist_summary(items)
        
        table = Table(title="Checklist Summary")
        table.add_column("Metric", style="bold")
        table.add_column("Count", justify="right")
        
        table.add_row("Total Items", str(summary['total_items']))
        table.add_row("Required Items", str(summary['required_items']))
        table.add_row("High Priority", str(summary['high_priority']))
        table.add_row("Medium Priority", str(summary['medium_priority']))
        table.add_row("Low Priority", str(summary['low_priority']))
        
        console.print(table)
        
        # Show sample items
        console.print("\n📋 Sample Checklist Items:")
        for i, item in enumerate(items[:3], 1):
            priority_text = {1: "High", 2: "Medium", 3: "Low"}.get(item.priority, "Unknown")
            priority_style = {1: "red", 2: "yellow", 3: "green"}.get(item.priority, "white")
            
            console.print(f"{i}. [bold]{item.title}[/bold]")
            console.print(f"   Category: {item.category.value.replace('_', ' ').title()}")
            console.print(f"   Priority: [{priority_style}]{priority_text}[/{priority_style}]")
            if item.description:
                console.print(f"   Description: {item.description}")
            console.print()
        
        # Validation
        issues = parser.validate_checklist(items)
        if issues:
            console.print("\n⚠️ [yellow]Validation Issues:[/yellow]")
            for issue in issues:
                console.print(f"  • {issue}")
        else:
            console.print("\n✅ [green]Checklist validation passed![/green]")
        
    except Exception as e:
        console.print(f"[red]Error parsing checklist: {e}[/red]")


def show_architecture_overview() -> None:
    """Show the architecture overview."""
    console.print(Panel.fit("🏗️ Architecture Overview", style="bold magenta"))
    
    architecture = """
ProdCheck follows Clean Architecture principles:

📦 Domain Layer
   ├── entities.py          # Business entities (ChecklistItem, ProjectStructure, etc.)
   └── value_objects.py     # Immutable values (FilePath, FileSize, etc.)

⚙️ Service Layer  
   ├── assessment_service.py    # Main orchestration service
   ├── project_analyzer.py     # Smart project analysis
   ├── checklist_parser.py     # Markdown checklist parsing
   └── report_generator.py     # Multi-format report generation

🔌 Infrastructure Layer
   └── openai_client.py        # OpenAI API integration

🖥️ Interface Layer
   ├── main.py                 # Rich CLI interface
   └── config.py               # Configuration management

Key Features:
• AI-powered compliance assessment using OpenAI GPT models
• Smart file filtering and prioritization for token efficiency  
• Multi-format reporting (HTML, JSON, Markdown)
• Extensible architecture with dependency injection
• Comprehensive error handling and logging
• Rich terminal interface with progress indicators
"""
    
    console.print(architecture)


async def main() -> None:
    """Main demo function."""
    console.print("\n🎉 [bold blue]Welcome to ProdCheck Demo![/bold blue]")
    console.print("This demo showcases the key capabilities of ProdCheck.\n")
    
    try:
        # Show architecture
        show_architecture_overview()
        console.print()
        
        # Demo project analysis
        await demo_project_analysis()
        console.print()
        
        # Demo checklist parsing
        await demo_checklist_parsing()
        console.print()
        
        # Show next steps
        console.print(Panel.fit("""
🚀 Next Steps:

1. Set your OpenAI API key:
   export OPENAI_API_KEY="your-key-here"

2. Run a full assessment:
   prodcheck assess /path/to/project /path/to/checklist.md

3. Try other commands:
   prodcheck analyze /path/to/project
   prodcheck validate-checklist checklist.md
   prodcheck test-connection

4. Check out the example_usage.py for programmatic usage!
        """, title="Getting Started", style="bold cyan"))
        
    except KeyboardInterrupt:
        console.print("\n👋 Demo interrupted. Thanks for trying ProdCheck!")
    except Exception as e:
        console.print(f"\n❌ [red]Demo failed: {e}[/red]")


if __name__ == "__main__":
    asyncio.run(main())
