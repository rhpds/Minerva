#!/usr/bin/env python3
"""CLI interface for Minerva."""

import typer
from rich.console import Console
from rich.panel import Panel

app = typer.Typer(
    name="minerva",
    help="Ansible Error Diagnosis Tool - Process JSON errors from Red Hat Ansible Automation Controllers with LLM-based diagnosis",
    rich_markup_mode="rich",
)
console = Console()


@app.command()
def diagnose(
    path: str = typer.Argument(..., help="Path to error JSON file or directory"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose output"),
) -> None:
    """Diagnose Ansible automation errors using LLM analysis."""
    console.print(
        Panel(
            f"[bold green]Processing:[/bold green] {path}\n"
            f"[bold blue]Verbose:[/bold blue] {verbose}",
            title="Minerva Diagnosis",
            border_style="blue",
        )
    )
    # TODO: Implement actual diagnosis logic
    console.print("[yellow]Note: Diagnosis functionality not yet implemented[/yellow]")


@app.command()
def version() -> None:
    """Show version information."""
    from . import __version__
    
    console.print(f"[bold blue]Minerva[/bold blue] version [green]{__version__}[/green]")


def main() -> None:
    """Main entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
