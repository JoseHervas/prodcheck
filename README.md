# 🔍 ProdCheck - AI-Powered Production Readiness Assessment

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A sophisticated AI-powered tool that analyzes software projects against production readiness checklists, providing comprehensive compliance assessments and actionable recommendations.

## ✨ Features

- **🤖 AI-Powered Analysis**: Leverages OpenAI's GPT models for intelligent project assessment
- **📋 Flexible Checklists**: Supports custom production readiness checklists in Markdown format
- **🎯 Smart File Detection**: Automatically identifies and prioritizes relevant project files
- **📊 Rich Reporting**: Generates detailed reports in HTML, JSON, and Markdown formats
- **⚡ Performance Optimized**: Efficient token usage and smart file filtering
- **🔧 Highly Configurable**: Extensive configuration options via environment variables
- **📈 Beautiful Console Output**: Rich terminal interface with progress indicators
- **🏗️ Enterprise Ready**: Clean architecture with SOLID principles and comprehensive error handling

## 🚀 Quick Start

### One-Command Installation (Recommended)

**Install ProdCheck as a system-wide CLI tool:**

```bash
# Clone and install in one step
git clone https://github.com/your-username/prodcheck.git
cd prodcheck
./install.sh
```

The installation script will:
- ✅ **Check Python 3.11+ compatibility**
- ✅ **Create isolated virtual environment**
- ✅ **Install all dependencies automatically** 
- ✅ **Configure OpenAI API key interactively**
- ✅ **Add `prodcheck` command to your PATH**
- ✅ **Test the installation**

After installation, use `prodcheck` from anywhere:
```bash
prodcheck --help
prodcheck list-checklists
prodcheck assess /path/to/project checklists/web-app.md
```

### Manual Installation (Alternative)

```bash
# Clone the repository
git clone https://github.com/your-username/prodcheck.git
cd prodcheck

# Install dependencies
pip install -e .

# Or install development dependencies
pip install -e ".[dev]"
```

### Configuration

Create a `.env` file in the project root:

```bash
# Required
OPENAI_API_KEY=your_openai_api_key_here

# Optional (with defaults)
OPENAI_MODEL=gpt-3.5-turbo
OPENAI_MAX_TOKENS=4000
OPENAI_TEMPERATURE=0.1
MAX_FILE_SIZE_MB=1.0
LOG_LEVEL=INFO
```

### Basic Usage

```bash
# List available pre-built checklists
prodcheck list-checklists

# Conduct assessment with pre-built checklist
prodcheck assess /path/to/your/project checklists/web-application.md

# Use specific AI model for assessment
prodcheck assess /path/to/project checklists/startup-mvp.md --model gpt-4

# Quick assessment with fastest model
prodcheck assess /path/to/project checklists/minimal-test.md --model gpt-3.5-turbo

# Enable verbose logging for debugging
prodcheck --verbose assess /path/to/project checklists/web-app.md

# Analyze project structure only
prodcheck analyze /path/to/your/project

# Test connection with specific model
prodcheck test-connection --model o4-mini

# Validate a checklist file
prodcheck validate-checklist checklists/microservices.md
```

## 📋 Pre-Built Checklists

ProdCheck comes with a comprehensive library of production-ready checklists:

### 🌐 **Web Applications**
- **`web-application.md`** - Modern web applications (frontend + backend)
- **`microservices.md`** - Microservices architecture best practices
- **`python-web-app.md`** - Python web apps (Django/FastAPI/Flask)

### ☁️ **Cloud & Infrastructure**
- **`cloud-native.md`** - Cloud-native applications and patterns
- **`kubernetes.md`** - Kubernetes deployment and operations
- **`startup-mvp.md`** - Startup MVP and rapid development

### 🔒 **Security & Compliance**
- **`security-focused.md`** - Comprehensive security checklist
- More compliance checklists coming soon...

```bash
# List all available checklists
prodcheck list-checklists

# Use a pre-built checklist
prodcheck assess ./my-project checklists/web-application.md
```

## 📝 Custom Checklist Format

You can also create custom checklists using Markdown format:

```markdown
# Production Checklist

## Infrastructure
- [ ] Docker & docker-compose
- [ ] CI/CD pipeline configured
- [ ] Monitoring dashboard with alarms

## Software Design
- [ ] Repository pattern implemented
- [ ] DTOs for service contracts
- [ ] OpenAPI documentation

## Security
- [ ] Environment variables for secrets
- [ ] Input validation implemented
- [ ] Authentication & authorization
```

### Categories

The tool automatically categorizes checklist items into:

- **IDE**: Development environment setup
- **Software Design**: Architecture and code patterns
- **Infrastructure**: Deployment and operations
- **Documentation**: Project documentation
- **Security**: Security measures
- **Monitoring**: Observability and alerting
- **Testing**: Test coverage and quality

## 🏗️ Architecture

ProdCheck follows Clean Architecture principles with clear separation of concerns:

```
prodcheck/
├── domain/           # Business entities and value objects
│   ├── entities.py   # Core business entities
│   └── value_objects.py  # Immutable value objects
├── services/         # Business logic and orchestration
│   ├── assessment_service.py    # Main orchestration
│   ├── project_analyzer.py     # Project structure analysis
│   ├── checklist_parser.py     # Checklist parsing
│   └── report_generator.py     # Report generation
├── infrastructure/   # External service integrations
│   └── openai_client.py        # OpenAI API client
├── config.py         # Configuration management
└── main.py          # CLI interface
```

### Key Design Patterns

- **Repository Pattern**: Clean data access abstraction
- **Service Layer**: Business logic encapsulation
- **Dependency Injection**: Testable and flexible components
- **Value Objects**: Immutable domain concepts
- **Factory Pattern**: Object creation management

## 💡 User Experience Features

### **Clean Console Output**
- **Normal mode**: Clean, professional interface with progress indicators
- **Verbose mode**: Full technical logs for debugging (`--verbose` flag)
- **Rich formatting**: Beautiful tables, colors, and progress animations

### **Model Flexibility**
- **Multiple AI models**: Choose from `gpt-3.5-turbo`, `gpt-4`, `o4-mini`
- **Performance optimization**: Smart batching and rate limiting
- **Cost control**: Select model based on speed vs quality needs

## 🔧 Configuration Management

### Automatic Configuration (Recommended)
The installation script creates a `.env` file in your installation directory:
```bash
~/.local/share/prodcheck/.env
```

### Manual Configuration
You can also use environment variables or a local `.env` file:

## 🛠️ Installation Management

### Uninstall
```bash
./install.sh uninstall
```

### Test Installation  
```bash
./install.sh test
```

### Update Configuration
Edit your configuration file:
```bash
# Location of config file after installation
~/.local/share/prodcheck/.env
```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | - | OpenAI API key (required) |
| `OPENAI_MODEL` | `gpt-3.5-turbo` | OpenAI model to use |
| `OPENAI_MAX_TOKENS` | `4000` | Maximum tokens per request |
| `OPENAI_TEMPERATURE` | `0.1` | Model temperature (0.0-2.0) |
| `MAX_FILE_SIZE_MB` | `1.0` | Maximum file size to analyze |
| `INCLUDE_HIDDEN_FILES` | `false` | Include hidden files in analysis |
| `IGNORE_PATTERNS` | See below | Comma-separated ignore patterns |
| `LOG_LEVEL` | `INFO` | Logging level |
| `LOG_FORMAT` | `json` | Log format (json/text) |

### Default Ignore Patterns

```
node_modules/**,*.pyc,__pycache__/**,.git/**,*.log,dist/**,build/**,.venv/**,venv/**,.env,*.tmp,*.cache,.DS_Store,Thumbs.db
```

## 📊 Report Formats

### HTML Report
Rich, interactive HTML reports with:
- Executive summary with key metrics
- Category breakdown with visual indicators
- Detailed findings with evidence
- Actionable recommendations

### JSON Report
Machine-readable format for integration with other tools:
```json
{
  "id": "assessment-uuid",
  "overall_score": 0.85,
  "compliance_percentage": 78.5,
  "assessment_results": [...],
  "project_structure": {...}
}
```

### Markdown Report
Documentation-friendly format for inclusion in project docs.

## 🧪 Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=prodcheck --cov-report=html

# Run type checking
mypy prodcheck/

# Run linting
ruff check prodcheck/
black --check prodcheck/
```

## 🔍 Assessment Strategy

ProdCheck uses a sophisticated multi-tier analysis approach:

### 1. Project Structure Mapping
- Discovers all project files efficiently
- Identifies project type (Python, Node.js, Go, etc.)
- Maps technologies and frameworks

### 2. Smart File Filtering
- Prioritizes files by relevance to checklist categories
- Respects `.gitignore` and custom ignore patterns
- Optimizes for token efficiency

### 3. AI-Powered Assessment
- Groups checklist items by category for efficient processing
- Provides detailed evidence and reasoning
- Assigns confidence scores to assessments

### 4. Comprehensive Reporting
- Generates actionable recommendations
- Calculates weighted compliance scores
- Provides category-level breakdowns

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes following the coding standards
4. Add tests for new functionality
5. Run the test suite: `pytest`
6. Commit your changes: `git commit -m 'Add amazing feature'`
7. Push to the branch: `git push origin feature/amazing-feature`
8. Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Run formatting
black prodcheck/
isort prodcheck/

# Run linting
ruff check prodcheck/
mypy prodcheck/
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI for providing the powerful GPT models
- The Rich library for beautiful terminal output
- Click for the excellent CLI framework
- The Python community for amazing tools and libraries

## 📞 Support

- 📧 Email: your.email@example.com
- 🐛 Issues: [GitHub Issues](https://github.com/your-username/prodcheck/issues)
- 💬 Discussions: [GitHub Discussions](https://github.com/your-username/prodcheck/discussions)

---

**Made with ❤️ for the developer community**
