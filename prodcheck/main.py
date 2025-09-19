"""
Main CLI interface for the ProdCheck application.

This module provides a sophisticated command-line interface for conducting
production readiness assessments with rich output and comprehensive options.
"""

import asyncio
import sys
from pathlib import Path
from typing import Optional

import click
import structlog
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from prodcheck.config import AppConfig
from prodcheck.domain.value_objects import FilePath
from prodcheck.services.assessment_service import AssessmentService
from prodcheck.services.project_analyzer import ProjectAnalyzer
from prodcheck.services.report_generator import ReportGenerator

# Initialize console for rich output
console = Console()


def setup_logging(config: AppConfig, verbose: bool = False) -> None:
    """Setup structured logging based on verbosity level."""
    
    # Configure logging level based on verbosity
    import logging
    if verbose:
        # Verbose mode: show all logs with structured format
        logging.getLogger().setLevel(logging.DEBUG)
        if config.log_format == "json":
            structlog.configure(
                processors=[
                    structlog.stdlib.filter_by_level,
                    structlog.stdlib.add_logger_name,
                    structlog.stdlib.add_log_level,
                    structlog.stdlib.PositionalArgumentsFormatter(),
                    structlog.processors.TimeStamper(fmt="iso"),
                    structlog.processors.StackInfoRenderer(),
                    structlog.processors.format_exc_info,
                    structlog.processors.JSONRenderer()
                ],
                context_class=dict,
                logger_factory=structlog.stdlib.LoggerFactory(),
                wrapper_class=structlog.stdlib.BoundLogger,
                cache_logger_on_first_use=True,
            )
        else:
            structlog.configure(
                processors=[
                    structlog.stdlib.filter_by_level,
                    structlog.stdlib.add_logger_name,
                    structlog.stdlib.add_log_level,
                    structlog.stdlib.PositionalArgumentsFormatter(),
                    structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
                    structlog.dev.ConsoleRenderer()
                ],
                context_class=dict,
                logger_factory=structlog.stdlib.LoggerFactory(),
                wrapper_class=structlog.stdlib.BoundLogger,
                cache_logger_on_first_use=True,
            )
    else:
        # Normal mode: suppress technical logs, only show critical errors
        import logging
        
        # Set very high logging level to suppress all logs except critical
        logging.getLogger().setLevel(logging.CRITICAL)
        
        # Configure structlog with minimal processors for clean output
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.dev.ConsoleRenderer()
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )


@click.group()
@click.option('--config', '-c', help='Path to configuration file')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.option('--api-key', help='OpenAI API key (overrides config)')
@click.pass_context
def cli(ctx: click.Context, config: Optional[str], verbose: bool, api_key: Optional[str]) -> None:
    """🔍 ProdCheck - AI-powered production readiness assessment tool.
    
    Analyze your software projects against production readiness checklists
    using advanced AI to identify compliance gaps and provide actionable recommendations.
    
    Supports multiple AI models:
    • gpt-3.5-turbo (fast, cost-effective)
    • gpt-4 (high quality analysis)  
    • o4-mini (reasoning model)
    """
    
    # Load configuration
    config_path = Path(config) if config else None
    app_config = AppConfig.load_from_env(config_path)
    
    # Override API key if provided
    if api_key:
        app_config.openai_api_key = api_key
    
    # Set verbose logging
    if verbose:
        app_config.log_level = "DEBUG"
    
    # Setup logging with verbosity control
    setup_logging(app_config, verbose)
    
    # Store config in context first
    ctx.ensure_object(dict)
    ctx.obj['config'] = app_config
    
    # Some commands don't need full config validation
    info_commands = ['list-checklists', 'config-info', 'validate-checklist']
    
    # Check if we're running an info command
    import sys
    needs_api_key = True
    if len(sys.argv) > 1:
        for cmd in info_commands:
            if cmd.replace('-', '_') in sys.argv[1] or cmd in sys.argv[1]:
                needs_api_key = False
                break
    
    # Only validate API key for commands that need it
    if needs_api_key:
        config_issues = app_config.validate()
        if config_issues:
            console.print("❌ Configuration Issues:", style="bold red")
            for issue in config_issues:
                console.print(f"  • {issue}", style="red")
            sys.exit(1)
    


@cli.command()
@click.argument('project_path', type=click.Path(exists=True, path_type=Path))
@click.argument('checklist_path', type=click.Path(exists=True, path_type=Path))
@click.option('--output', '-o', help='Output file path (format auto-detected)')
@click.option('--format', '-f', type=click.Choice(['html', 'json', 'markdown', 'auto']), 
              default='auto', help='Output format')
@click.option('--console/--no-console', 'console_summary', default=True, help='Display console summary')
@click.option('--quick', '-q', is_flag=True, help='Quick assessment mode (faster, less detailed)')
@click.option('--model', '-m', help='OpenAI model to use (e.g., gpt-3.5-turbo, gpt-4, o4-mini)')
@click.pass_context
def assess(
    ctx: click.Context,
    project_path: Path,
    checklist_path: Path,
    output: Optional[str],
    format: str,
    console_summary: bool,
    quick: bool,
    model: Optional[str],
) -> None:
    """Conduct a comprehensive production readiness assessment.
    
    PROJECT_PATH: Path to the project to assess
    CHECKLIST_PATH: Path to the production checklist file
    """
    
    config: AppConfig = ctx.obj['config']
    
    # Override model if specified
    if model:
        config.openai_model = model
        console.print(f"🤖 Using model: {model}", style="bold cyan")
    
    console.print("🚀 Starting Production Readiness Assessment", style="bold blue")
    console.print(f"📁 Project: {project_path}")
    console.print(f"📋 Checklist: {checklist_path}")
    console.print()
    
    async def run_assessment() -> None:
        try:
            # Create service components
            project_analyzer = ProjectAnalyzer(
                ignore_patterns=config.get_ignore_patterns(),
                max_file_size_mb=config.max_file_size_mb,
                include_hidden=config.include_hidden_files,
            )
            
            report_generator = ReportGenerator(console)
            
            assessment_service = AssessmentService(
                openai_api_key=config.openai_api_key,
                model_config=config.get_model_config(),
                project_analyzer=project_analyzer,
                report_generator=report_generator,
            )
            
            # Determine output path
            output_path = None
            if output:
                output_path = FilePath.from_string(output)
            elif format != 'auto':
                # Generate default filename
                project_name = project_path.name
                ext = {'html': '.html', 'json': '.json', 'markdown': '.md'}[format]
                output_path = FilePath.from_string(f"{project_name}_assessment{ext}")
            
            # Run assessment with progress indicator
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                
                task = progress.add_task("Conducting assessment...", total=None)
                
                report = await assessment_service.conduct_assessment(
                    project_path=FilePath(project_path),
                    checklist_path=FilePath(checklist_path),
                    output_path=output_path,
                )
                
                progress.update(task, description="Assessment completed!")
            
            console.print("✅ Assessment completed successfully!", style="bold green")
            
            # Display console summary
            if console_summary:
                report_generator.display_console_summary(report)
            
            # Show output file location
            if output_path:
                console.print(f"\n📄 Report saved to: {output_path}", style="bold")
            
        except Exception as e:
            console.print(f"❌ Assessment failed: {str(e)}", style="bold red")
            if config.log_level == "DEBUG":
                import traceback
                console.print(traceback.format_exc())
            sys.exit(1)
    
    # Run async assessment
    asyncio.run(run_assessment())


@cli.command()
@click.argument('project_path', type=click.Path(exists=True, path_type=Path))
@click.option('--categories', '-c', multiple=True, 
              help='Categories to analyze (can be used multiple times)')
@click.option('--model', '-m', help='OpenAI model to use (only affects AI-powered features)')
@click.pass_context
def analyze(
    ctx: click.Context,
    project_path: Path,
    categories: tuple[str, ...],
    model: Optional[str],
) -> None:
    """Analyze project structure and identify key files.
    
    PROJECT_PATH: Path to the project to analyze
    """
    
    config: AppConfig = ctx.obj['config']
    
    # Override model if specified (for future AI-powered analysis features)
    if model:
        config.openai_model = model
        console.print(f"🤖 Model set to: {model}", style="bold cyan")
    
    console.print("🔍 Analyzing Project Structure", style="bold blue")
    console.print(f"📁 Project: {project_path}")
    console.print()
    
    async def run_analysis() -> None:
        try:
            project_analyzer = ProjectAnalyzer(
                ignore_patterns=config.get_ignore_patterns(),
                max_file_size_mb=config.max_file_size_mb,
                include_hidden=config.include_hidden_files,
            )
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                
                task = progress.add_task("Analyzing project...", total=None)
                
                project_structure = await project_analyzer.analyze_project(
                    FilePath(project_path)
                )
                
                progress.update(task, description="Getting priority files...")
                
                priority_files = await project_analyzer.get_priority_files(
                    project_structure,
                    list(categories) if categories else None,
                )
                
                progress.update(task, description="Analysis completed!")
            
            # Display results
            console.print("✅ Analysis completed!", style="bold green")
            console.print()
            
            # Project summary
            from rich.table import Table
            
            summary_table = Table(title="Project Summary")
            summary_table.add_column("Property", style="bold")
            summary_table.add_column("Value")
            
            summary_table.add_row("Type", project_structure.project_type.value.title())
            summary_table.add_row("Total Files", str(project_structure.total_files))
            summary_table.add_row("Size", f"{project_structure.total_size_mb:.2f} MB")
            
            if project_structure.discovered_technologies:
                tech_list = ", ".join(sorted(project_structure.discovered_technologies))
                summary_table.add_row("Technologies", tech_list)
            
            console.print(summary_table)
            console.print()
            
            # Priority files by category
            for category, files in priority_files.items():
                if files:
                    console.print(f"📂 {category.replace('_', ' ').title()}", style="bold")
                    for file_info in files[:10]:  # Show first 10
                        size_str = f"({file_info.size_mb:.2f}MB)" if file_info.size_mb > 0.1 else ""
                        console.print(f"  • {file_info.relative_path} {size_str}")
                    
                    if len(files) > 10:
                        console.print(f"  ... and {len(files) - 10} more files")
                    console.print()
            
        except Exception as e:
            console.print(f"❌ Analysis failed: {str(e)}", style="bold red")
            sys.exit(1)
    
    asyncio.run(run_analysis())


@cli.command()
@click.argument('checklist_path', type=click.Path(exists=True, path_type=Path))
@click.pass_context
def validate_checklist(ctx: click.Context, checklist_path: Path) -> None:
    """Validate a production readiness checklist file.
    
    CHECKLIST_PATH: Path to the checklist file to validate
    """
    
    console.print("📋 Validating Checklist", style="bold blue")
    console.print(f"📄 File: {checklist_path}")
    console.print()
    
    async def run_validation() -> None:
        try:
            from prodcheck.services.checklist_parser import ChecklistParser
            
            parser = ChecklistParser()
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                
                task = progress.add_task("Parsing checklist...", total=None)
                
                items = await parser.parse_checklist(FilePath(checklist_path))
                
                progress.update(task, description="Validating...")
                
                issues = parser.validate_checklist(items)
                summary = parser.get_checklist_summary(items)
                
                progress.update(task, description="Validation completed!")
            
            console.print("✅ Checklist parsed successfully!", style="bold green")
            console.print()
            
            # Display summary
            from rich.table import Table
            
            summary_table = Table(title="Checklist Summary")
            summary_table.add_column("Metric", style="bold")
            summary_table.add_column("Value", justify="right")
            
            summary_table.add_row("Total Items", str(summary['total_items']))
            summary_table.add_row("Required Items", str(summary['required_items']))
            summary_table.add_row("Optional Items", str(summary['optional_items']))
            summary_table.add_row("High Priority", str(summary['high_priority']))
            summary_table.add_row("Medium Priority", str(summary['medium_priority']))
            summary_table.add_row("Low Priority", str(summary['low_priority']))
            
            console.print(summary_table)
            console.print()
            
            # Display issues
            if issues:
                console.print("⚠️  Validation Issues:", style="bold yellow")
                for issue in issues:
                    console.print(f"  • {issue}", style="yellow")
            else:
                console.print("✅ No validation issues found!", style="bold green")
            
        except Exception as e:
            console.print(f"❌ Validation failed: {str(e)}", style="bold red")
            sys.exit(1)
    
    asyncio.run(run_validation())


@cli.command()
@click.option('--format', '-f', type=click.Choice(['table', 'list', 'json']), 
              default='table', help='Output format')
@click.pass_context
def list_checklists(ctx: click.Context, format: str) -> None:
    """List available pre-built production readiness checklists."""
    
    import json
    from pathlib import Path
    from rich.table import Table
    
    checklists_dir = Path(__file__).parent.parent / "checklists"
    
    if not checklists_dir.exists():
        console.print("❌ No checklists directory found", style="bold red")
        return
    
    # Checklist metadata
    checklist_info = {
        "web-application.md": {
            "title": "Web Application",
            "description": "Comprehensive checklist for modern web applications",
            "category": "General",
            "complexity": "Medium"
        },
        "microservices.md": {
            "title": "Microservices",
            "description": "Microservices architecture best practices",
            "category": "Architecture",
            "complexity": "High"
        },
        "python-web-app.md": {
            "title": "Python Web App",
            "description": "Python web applications (Django/FastAPI/Flask)",
            "category": "Language-Specific",
            "complexity": "Medium"
        },
        "startup-mvp.md": {
            "title": "Startup MVP",
            "description": "Minimum viable product checklist for startups",
            "category": "Business",
            "complexity": "Low"
        },
        "kubernetes.md": {
            "title": "Kubernetes",
            "description": "Kubernetes deployment checklist",
            "category": "Infrastructure",
            "complexity": "High"
        },
        "security-focused.md": {
            "title": "Security-Focused",
            "description": "Comprehensive security checklist",
            "category": "Security",
            "complexity": "High"
        },
        "cloud-native.md": {
            "title": "Cloud-Native",
            "description": "Cloud-native applications checklist",
            "category": "Cloud",
            "complexity": "High"
        }
    }
    
    available_checklists = []
    for checklist_file in checklists_dir.glob("*.md"):
        if checklist_file.name == "README.md":
            continue
        
        info = checklist_info.get(checklist_file.name, {
            "title": checklist_file.stem.replace("-", " ").title(),
            "description": "Custom checklist",
            "category": "Custom",
            "complexity": "Unknown"
        })
        
        available_checklists.append({
            "file": checklist_file.name,
            "path": str(checklist_file),
            **info
        })
    
    if not available_checklists:
        console.print("📋 No checklists found", style="yellow")
        return
    
    if format == "json":
        console.print(json.dumps(available_checklists, indent=2))
    elif format == "list":
        console.print("📋 Available Checklists:", style="bold blue")
        for checklist in available_checklists:
            console.print(f"  • {checklist['file']} - {checklist['description']}")
    else:  # table format
        console.print("📋 Available Production Readiness Checklists", style="bold blue")
        console.print()
        
        table = Table()
        table.add_column("Checklist", style="bold")
        table.add_column("Description")
        table.add_column("Category", style="dim")
        table.add_column("Complexity", style="dim")
        table.add_column("Usage", style="italic")
        
        for checklist in available_checklists:
            complexity_style = {
                "Low": "green",
                "Medium": "yellow", 
                "High": "red",
                "Unknown": "dim"
            }.get(checklist['complexity'], "dim")
            
            usage_example = f"prodcheck assess /path/to/project checklists/{checklist['file']}"
            
            table.add_row(
                checklist['title'],
                checklist['description'],
                checklist['category'],
                f"[{complexity_style}]{checklist['complexity']}[/{complexity_style}]",
                usage_example
            )
        
        console.print(table)
        console.print()
        console.print("💡 Use any checklist with:", style="bold")
        console.print("   prodcheck assess /path/to/project checklists/<checklist-name>.md")


@cli.command()
@click.pass_context
def config_info(ctx: click.Context) -> None:
    """Display current configuration information."""
    
    config: AppConfig = ctx.obj['config']
    
    console.print("⚙️  Current Configuration", style="bold blue")
    console.print()
    
    from rich.table import Table
    
    config_table = Table()
    config_table.add_column("Setting", style="bold")
    config_table.add_column("Value")
    
    config_table.add_row("OpenAI Model", config.openai_model)
    config_table.add_row("Max Tokens", str(config.openai_max_tokens))
    config_table.add_row("Temperature", str(config.openai_temperature))
    config_table.add_row("Max File Size", f"{config.max_file_size_mb} MB")
    config_table.add_row("Include Hidden Files", str(config.include_hidden_files))
    config_table.add_row("Log Level", config.log_level)
    config_table.add_row("Log Format", config.log_format)
    config_table.add_row("Default Output Format", config.default_output_format)
    
    # Mask API key for security
    api_key_display = config.openai_api_key[:8] + "..." if config.openai_api_key else "Not set"
    config_table.add_row("API Key", api_key_display)
    
    console.print(config_table)
    console.print()
    
    # Show ignore patterns
    console.print("🚫 Ignore Patterns:", style="bold")
    for pattern in sorted(config.ignore_patterns):
        console.print(f"  • {pattern}")


@cli.command()
@click.option('--model', '-m', help='Test connection with specific model')
@click.pass_context
def test_connection(ctx: click.Context, model: Optional[str]) -> None:
    """Test OpenAI API connection and configuration."""
    
    config: AppConfig = ctx.obj['config']
    
    # Override model if specified
    if model:
        config.openai_model = model
        console.print(f"🤖 Testing with model: {model}", style="bold cyan")
    
    console.print("🔌 Testing OpenAI Connection", style="bold blue")
    console.print()
    
    async def run_test() -> None:
        try:
            from prodcheck.services.assessment_service import AssessmentService
            
            service = AssessmentService(
                openai_api_key=config.openai_api_key,
                model_config=config.get_model_config(),
            )
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                
                task = progress.add_task("Testing connection...", total=None)
                
                issues = await service.validate_configuration()
                
                progress.update(task, description="Test completed!")
            
            if issues:
                console.print("❌ Connection test failed:", style="bold red")
                for issue in issues:
                    console.print(f"  • {issue}", style="red")
                sys.exit(1)
            else:
                console.print("✅ Connection test successful!", style="bold green")
                console.print("🤖 OpenAI API is working correctly", style="green")
        
        except Exception as e:
            console.print(f"❌ Connection test failed: {str(e)}", style="bold red")
            sys.exit(1)
    
    asyncio.run(run_test())


if __name__ == '__main__':
    cli()
