"""
Entry point for running ProdCheck as a module.

This allows the package to be run with: python -m prodcheck
"""

from prodcheck.main import cli

if __name__ == "__main__":
    cli()
