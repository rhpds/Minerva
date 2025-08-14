#!/usr/bin/env python3
"""CLI interface for Minerva."""

import json
import os
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from .basemodels import ErrorTask

app = typer.Typer(
    name="minerva",
    help="Ansible Error Diagnosis Tool - Process JSON errors from Red Hat Ansible Automation Controllers with LLM-based diagnosis",
    rich_markup_mode="rich",
)
console = Console()


@app.command()
def diagnose(
    path: Optional[str] = typer.Argument(None, help="Path to error JSON file or directory"),
    error_file: Optional[str] = typer.Option(None, "--error-file", help="Load a single JSON error file"),
    error_directory: Optional[str] = typer.Option(None, "--error-directory", help="Load all JSON files from a directory"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose output"),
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
    
    # Create a single ErrorTask instance to reuse
    error_task = ErrorTask(original_error_task={})
    
    if mode == "single_file":
        _process_single_file(source_path, error_task, verbose)
    elif mode == "directory":
        _process_directory(source_path, error_task, verbose)


def _process_single_file(file_path: str, error_task: ErrorTask, verbose: bool) -> None:
    """Process a single JSON error file."""
    try:
        with open(file_path, 'r') as f:
            error_data = json.load(f)
        
        # Update the ErrorTask instance with new data
        error_task.original_error_task = error_data
        
        # Print filename and basic info
        console.print(f"[green]✅ Loaded:[/green] {file_path}")
        
        if verbose:
            event_id = error_data.get('event_id', 'Unknown')
            event_type = error_data.get('event', 'Unknown')
            console.print(f"   [blue]Event ID:[/blue] {event_id}")
            console.print(f"   [blue]Event Type:[/blue] {event_type}")
            
    except json.JSONDecodeError as e:
        console.print(f"[red]❌ Invalid JSON in {file_path}: {e}[/red]")
    except FileNotFoundError:
        console.print(f"[red]❌ File not found: {file_path}[/red]")
    except Exception as e:
        console.print(f"[red]❌ Error processing {file_path}: {e}[/red]")


def _process_directory(directory_path: str, error_task: ErrorTask, verbose: bool) -> None:
    """Process all JSON files in a directory."""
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
        
        successful_loads = 0
        failed_loads = 0
        
        for json_file in sorted(json_files):
            try:
                with open(json_file, 'r') as f:
                    error_data = json.load(f)
                
                # Update the same ErrorTask instance with new data
                error_task.original_error_task = error_data
                
                # Print filename
                console.print(f"[green]✅ Loaded:[/green] {json_file.name}")
                
                if verbose:
                    event_id = error_data.get('event_id', 'Unknown')
                    event_type = error_data.get('event', 'Unknown')
                    console.print(f"   [blue]Event ID:[/blue] {event_id}")
                    console.print(f"   [blue]Event Type:[/blue] {event_type}")
                
                successful_loads += 1
                    
            except json.JSONDecodeError as e:
                console.print(f"[red]❌ Invalid JSON in {json_file.name}: {e}[/red]")
                failed_loads += 1
            except Exception as e:
                console.print(f"[red]❌ Error processing {json_file.name}: {e}[/red]")
                failed_loads += 1
        
        # Summary
        console.print(f"\n[blue]Summary:[/blue] {successful_loads} successful, {failed_loads} failed")
        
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
