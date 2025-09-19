# ProdCheck Makefile for development and deployment

.PHONY: help install install-dev test lint format clean demo run-example

# Default target
help:
	@echo "🔍 ProdCheck Development Commands"
	@echo ""
	@echo "📦 Installation:"
	@echo "  install      Install production dependencies"
	@echo "  install-dev  Install development dependencies"
	@echo ""
	@echo "🧪 Development:"
	@echo "  test         Run test suite"
	@echo "  lint         Run linting checks"
	@echo "  format       Format code with black and isort"
	@echo "  type-check   Run mypy type checking"
	@echo ""
	@echo "🚀 Usage:"
	@echo "  demo         Run interactive demo"
	@echo "  example      Run programmatic example"
	@echo "  assess       Run assessment on current project"
	@echo ""
	@echo "🧹 Maintenance:"
	@echo "  clean        Clean build artifacts"
	@echo "  clean-all    Clean everything including caches"

# Installation
install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"
	pre-commit install

# Development
test:
	pytest --cov=prodcheck --cov-report=term-missing --cov-report=html

lint:
	ruff check prodcheck/
	black --check prodcheck/
	isort --check-only prodcheck/

format:
	black prodcheck/
	isort prodcheck/
	ruff check --fix prodcheck/

type-check:
	mypy prodcheck/

# Usage examples
demo:
	@if [ -d "venv" ]; then \
		source venv/bin/activate && python3 demo.py; \
	else \
		python3 demo.py; \
	fi

example:
	@if [ -d "venv" ]; then \
		source venv/bin/activate && python3 example_usage.py; \
	else \
		python3 example_usage.py; \
	fi

assess:
	@if [ -z "$(PROJECT)" ]; then \
		echo "Usage: make assess PROJECT=/path/to/project [CHECKLIST=/path/to/checklist.md]"; \
		exit 1; \
	fi
	@if [ -d "venv" ]; then \
		if [ -z "$(CHECKLIST)" ]; then \
			source venv/bin/activate && python3 -m prodcheck assess "$(PROJECT)" "../tools/production-checklist.md"; \
		else \
			source venv/bin/activate && python3 -m prodcheck assess "$(PROJECT)" "$(CHECKLIST)"; \
		fi; \
	else \
		if [ -z "$(CHECKLIST)" ]; then \
			python3 -m prodcheck assess "$(PROJECT)" "../tools/production-checklist.md"; \
		else \
			python3 -m prodcheck assess "$(PROJECT)" "$(CHECKLIST)"; \
		fi; \
	fi

# Quick commands
analyze:
	@if [ -z "$(PROJECT)" ]; then \
		echo "Usage: make analyze PROJECT=/path/to/project"; \
		exit 1; \
	fi
	python3 -m prodcheck analyze "$(PROJECT)"

validate:
	@if [ -z "$(CHECKLIST)" ]; then \
		echo "Usage: make validate CHECKLIST=/path/to/checklist.md"; \
		exit 1; \
	fi
	python3 -m prodcheck validate-checklist "$(CHECKLIST)"

test-connection:
	python3 -m prodcheck test-connection

list-checklists:
	@if [ -d "venv" ]; then \
		OPENAI_API_KEY=dummy source venv/bin/activate && python3 -m prodcheck list-checklists; \
	else \
		OPENAI_API_KEY=dummy python3 -m prodcheck list-checklists; \
	fi

# Maintenance
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf build/
	rm -rf dist/

clean-all: clean
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .ruff_cache/

# Development workflow
dev-setup: install-dev
	@echo "✅ Development environment ready!"
	@echo "💡 Try: make demo"

dev-check: format lint type-check test
	@echo "✅ All checks passed!"

# Release preparation
build:
	python3 -m build

publish-test:
	python3 -m twine upload --repository testpypi dist/*

publish:
	python3 -m twine upload dist/*

# Docker (if needed)
docker-build:
	docker build -t prodcheck .

docker-run:
	docker run --rm -it -v $(PWD):/workspace prodcheck

# Documentation
docs:
	@echo "📚 Documentation is in README.md"
	@echo "🔗 Architecture overview available in demo"

# Show project status
status:
	@echo "🔍 ProdCheck Project Status"
	@echo "=========================="
	@echo "📁 Project structure:"
	@find prodcheck/ -name "*.py" | head -10
	@echo "..."
	@echo ""
	@echo "📊 Code stats:"
	@find prodcheck/ -name "*.py" -exec wc -l {} + | tail -1
	@echo ""
	@echo "🧪 Test coverage:"
	@if [ -f .coverage ]; then coverage report --show-missing | tail -1; else echo "Run 'make test' first"; fi
