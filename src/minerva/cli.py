#!/usr/bin/env python3
"""CLI interface for Minerva."""

import os
import json
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from .workflow import process_error_with_graph

app = typer.Typer(
    name="minerva",
    help="Ansible Error Diagnosis Tool - Process JSON errors from Red Hat Ansible Automation Controllers with LLM-based diagnosis",
    rich_markup_mode="rich",
)
console = Console(stderr=True)  # Output to stderr to keep stdout clean for JSON


@app.command()
def diagnose(
    path: Optional[str] = typer.Argument(None, help="Path to error JSON file or directory"),
    error_file: Optional[str] = typer.Option(None, "--error-file", help="Load a single JSON error file"),
    error_directory: Optional[str] = typer.Option(None, "--error-directory", help="Load all JSON files from a directory"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose output"),
    trace: bool = typer.Option(True, "--trace/--no-trace", "-t", help="Include reasoning trace in output (default: enabled)"),
) -> None:
    """Diagnose Ansible automation errors using LLM analysis."""
    
    # Determine the source of input
    if error_file:
        source_path = error_file
        mode = "single_file"
    elif error_directory:
        source_path = error_directory
        mode = "directory"
    elif path:
        source_path = path
        # Auto-detect if path is file or directory
        if os.path.isfile(path):
            mode = "single_file"
        elif os.path.isdir(path):
            mode = "directory"
        else:
            console.print(f"[red]Error: Path '{path}' does not exist[/red]")
            return
    else:
        console.print("[red]Error: Must specify either a path, --error-file, or --error-directory[/red]")
        return

    console.print(
        Panel(
            f"[bold green]Processing:[/bold green] {source_path}\n"
            f"[bold blue]Mode:[/bold blue] {mode}\n"
            f"[bold blue]Verbose:[/bold blue] {verbose}",
            title="Minerva Diagnosis",
            border_style="blue",
        )
    )
    
    # Process using LangGraph workflow
    if mode == "single_file":
        _process_single_file_with_graph(source_path, verbose, trace)
    elif mode == "directory":
        _process_directory_with_graph(source_path, verbose, trace)


def _process_single_file_with_graph(file_path: str, verbose: bool, include_reasoning: bool = True) -> None:
    """Process a single JSON error file using LangGraph workflow."""
    try:
        # Execute the graph for this file
        result = process_error_with_graph(file_path, verbose, include_reasoning)

        # Output final_output as JSON to stdout for API consumption
        # This allows the backend API to parse reasoning_steps and llm_metadata
        if result.get("final_output"):
            print(json.dumps(result["final_output"]), file=sys.stdout, flush=True)

        # Display human-readable summary to stderr (for terminal users)
        if result.get("success", False):
            file_name = Path(file_path).name
            diagnosis = result.get("final_output", {}).get("diagnosis", "No diagnosis")
            confidence = result.get("final_output", {}).get("confidence", "N/A")
            console.print(f"[green]✅ Processed:[/green] {file_name}")
            console.print(f"   [blue]Diagnosis:[/blue] {diagnosis}")
            console.print(f"   [blue]Confidence:[/blue] {confidence}/9")
        else:
            # Graph execution failed, but don't crash - just report errors
            errors = result.get("errors", ["Unknown error"])
            for error in errors:
                console.print(f"[red]❌ {error}[/red]")

    except Exception as e:
        console.print(f"[red]❌ Graph execution failed for {file_path}: {e}[/red]")


def _process_directory_with_graph(directory_path: str, verbose: bool, include_reasoning: bool = True) -> None:
    """Process all JSON files in a directory using LangGraph workflow."""
    try:
        directory = Path(directory_path)

        if not directory.exists():
            console.print(f"[red]❌ Directory not found: {directory_path}[/red]")
            return

        if not directory.is_dir():
            console.print(f"[red]❌ Path is not a directory: {directory_path}[/red]")
            return

        # Find all .json files
        json_files = list(directory.glob("*.json"))

        if not json_files:
            console.print(f"[yellow]⚠️ No JSON files found in: {directory_path}[/yellow]")
            return

        console.print(f"[blue]Found {len(json_files)} JSON files[/blue]")

        successful_processes = 0
        failed_processes = 0

        # Process each file with the graph (loop n times as specified)
        for json_file in sorted(json_files):
            try:
                # Execute the graph for this file
                result = process_error_with_graph(str(json_file), verbose, include_reasoning)
                
                if result.get("success", False):
                    successful_processes += 1
                else:
                    failed_processes += 1
                    # Don't crash - continue processing (graceful error handling)
                    
            except Exception as e:
                console.print(f"[red]❌ Graph execution failed for {json_file.name}: {e}[/red]")
                failed_processes += 1
        
        # Summary
        console.print(f"\n[blue]Summary:[/blue] {successful_processes} successful, {failed_processes} failed")
        
    except Exception as e:
        console.print(f"[red]❌ Error accessing directory {directory_path}: {e}[/red]")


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
