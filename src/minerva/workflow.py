#!/usr/bin/env python3
"""LangGraph workflow for Minerva error processing."""

import json
from typing import Dict, Any
from pathlib import Path

from langgraph.graph import StateGraph, END
from rich.console import Console

from .basemodels import ErrorTask, ErrorDiagnosis, ErrorProcessingState

console = Console()


def load_error_node(state: ErrorProcessingState) -> Dict[str, Any]:
    """Load error from file and create ErrorTask."""
    if state.verbose:
        console.print("📥 Node: Loading error...")
    
    file_path = state.file_path
    if not file_path:
        return {
            "errors": ["No file path provided"],
            "messages": ["Load failed - no file path"]
        }
    
    try:
        # Load JSON from file (reusing existing logic pattern)
        with open(file_path, 'r') as f:
            error_data = json.load(f)
        
        # Create ErrorTask instance
        error_task = ErrorTask(original_error_task=error_data)
        
        if state.verbose:
            event_id = error_data.get('event_id', 'Unknown')
            event_type = error_data.get('event', 'Unknown')
            console.print(f"   [blue]Event ID:[/blue] {event_id}")
            console.print(f"   [blue]Event Type:[/blue] {event_type}")
        
        return {
            "error_task": error_task,
            "messages": [f"Successfully loaded error from {file_path}"]
        }
        
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON in {file_path}: {e}"
        console.print(f"[red]❌ {error_msg}[/red]")
        return {
            "errors": [error_msg],
            "messages": ["Load failed - invalid JSON"]
        }
    except FileNotFoundError:
        error_msg = f"File not found: {file_path}"
        console.print(f"[red]❌ {error_msg}[/red]")
        return {
            "errors": [error_msg],
            "messages": ["Load failed - file not found"]
        }
    except Exception as e:
        error_msg = f"Error loading {file_path}: {e}"
        console.print(f"[red]❌ {error_msg}[/red]")
        return {
            "errors": [error_msg],
            "messages": ["Load failed - unexpected error"]
        }


def diagnose_error_node(state: ErrorProcessingState) -> Dict[str, Any]:
    """Diagnose error using placeholder function."""
    if state.verbose:
        console.print("🔍 Node: Diagnosing error...")
    
    # Skip if there are errors from previous nodes
    if state.errors:
        return {"messages": ["Diagnosis skipped due to previous errors"]}
    
    error_task = state.error_task
    if not error_task:
        return {
            "errors": ["No error task to diagnose"],
            "messages": ["Diagnosis failed - no error task"]
        }
    
    try:
        # Placeholder diagnosis function
        diagnosis_result = _placeholder_diagnose_error(error_task, state.verbose)
        
        return {
            "error_diagnosis": diagnosis_result,
            "messages": ["Error diagnosis completed"]
        }
        
    except Exception as e:
        error_msg = f"Error during diagnosis: {e}"
        console.print(f"[red]❌ {error_msg}[/red]")
        return {
            "errors": [error_msg],
            "messages": ["Diagnosis failed"]
        }


def output_error_node(state: ErrorProcessingState) -> Dict[str, Any]:
    """Format and output the error diagnosis results."""
    if state.verbose:
        console.print("📤 Node: Outputting results...")
    
    # Skip if there are errors from previous nodes
    if state.errors:
        return {"messages": ["Output skipped due to previous errors"]}
    
    error_diagnosis = state.error_diagnosis
    if not error_diagnosis:
        return {
            "errors": ["No error diagnosis to output"],
            "messages": ["Output failed - no diagnosis"]
        }
    
    try:
        # Format output
        file_name = Path(state.file_path).name if state.file_path else "unknown"
        
        # Display results
        console.print(f"[green]✅ Processed:[/green] {file_name}")
        console.print(f"   [blue]Diagnosis:[/blue] {error_diagnosis.diagnosis}")
        console.print(f"   [blue]Confidence:[/blue] {error_diagnosis.confidence}/9")
        
        # Create final output
        final_output = {
            "success": True,
            "file_path": state.file_path,
            "diagnosis": error_diagnosis.diagnosis,
            "confidence": error_diagnosis.confidence,
            "messages": state.messages,
            "errors": state.errors
        }
        
        return {
            "final_output": final_output,
            "messages": ["Output completed successfully"]
        }
        
    except Exception as e:
        error_msg = f"Error during output: {e}"
        console.print(f"[red]❌ {error_msg}[/red]")
        return {
            "errors": [error_msg],
            "messages": ["Output failed"]
        }


def _placeholder_diagnose_error(error_task: ErrorTask, verbose: bool = False) -> ErrorDiagnosis:
    """Placeholder function for error diagnosis.
    
    This will be replaced with actual LLM-based diagnosis in future iterations.
    """
    if verbose:
        console.print("   [yellow]Using placeholder diagnosis function[/yellow]")
    
    # Extract some basic info from the error task
    error_data = error_task.original_error_task
    event_type = error_data.get('event', 'unknown')
    
    # Generate placeholder diagnosis based on event type
    if event_type == 'runner_on_failed':
        diagnosis = "Ansible task execution failed. Check task configuration and system state."
        confidence = 6
    elif event_type == 'runner_item_on_failed':
        diagnosis = "Ansible task item failed during loop execution. Verify item data and task logic."
        confidence = 5
    elif event_type == 'playbook_on_task_start':
        diagnosis = "Task started but encountered issues. Review task dependencies and prerequisites."
        confidence = 4
    else:
        diagnosis = f"Detected {event_type} event. Further investigation needed to determine root cause."
        confidence = 3
    
    # Look for specific error patterns
    if 'res' in error_data and 'msg' in error_data['res']:
        error_msg = error_data['res']['msg'].lower()
        if 'undefined' in error_msg and 'variable' in error_msg:
            diagnosis = "Undefined variable detected. Check variable definitions and scope."
            confidence = 8
        elif 'certificate' in error_msg and 'expired' in error_msg:
            diagnosis = "SSL certificate has expired. Update or renew the certificate."
            confidence = 9
        elif 'insufficient' in error_msg and 'capacity' in error_msg:
            diagnosis = "Insufficient system capacity. Consider scaling resources or retrying later."
            confidence = 7
    
    return ErrorDiagnosis(diagnosis=diagnosis, confidence=confidence)


def create_error_processing_graph() -> StateGraph:
    """Create the error processing graph following the sample pattern."""
    # Create graph with ErrorProcessingState
    graph = StateGraph(ErrorProcessingState)
    
    # Add nodes in order
    graph.add_node("load_error", load_error_node)
    graph.add_node("diagnose_error", diagnose_error_node)
    graph.add_node("output_error", output_error_node)
    
    # Define linear flow (no conditional edges as specified)
    graph.add_edge("load_error", "diagnose_error")
    graph.add_edge("diagnose_error", "output_error")
    graph.add_edge("output_error", END)
    
    # Set entry point
    graph.set_entry_point("load_error")
    
    return graph.compile()


# Main function to process a single error file using the graph
def process_error_with_graph(file_path: str, verbose: bool = False) -> Dict[str, Any]:
    """Process a single error file using the LangGraph workflow."""
    # Create initial state
    initial_state = ErrorProcessingState(
        file_path=file_path,
        verbose=verbose,
        messages=[],
        errors=[],
        error_task=None,
        error_diagnosis=None,
        final_output=None
    )
    
    # Create and run graph
    graph = create_error_processing_graph()
    result = graph.invoke(initial_state)
    
    # Handle case where result might be None or missing final_output
    if result and result.get("final_output"):
        return result["final_output"]
    else:
        # Return error result if graph execution failed
        return {
            "success": False,
            "file_path": file_path,
            "errors": result.get("errors", ["Graph execution failed"]) if result else ["Graph execution failed"],
            "messages": result.get("messages", []) if result else []
        }
