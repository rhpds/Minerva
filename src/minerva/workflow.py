#!/usr/bin/env python3
"""LangGraph workflow for Minerva error processing."""

import json
import os
import sys
from typing import Dict, Any, Optional
from pathlib import Path

from langgraph.graph import StateGraph, END
from rich.console import Console
from openai import OpenAI

from .basemodels import ErrorTask, ErrorDiagnosis, ErrorProcessingState, ReasoningStep, LLMMetadata
from datetime import datetime
import time

# Import config from root level
sys.path.append(str(Path(__file__).parent.parent.parent))
try:
    import config.config as llm_config
except ImportError:
    # Fallback if config not found
    llm_config = None

console = Console(stderr=True)  # Output to stderr to keep stdout clean for JSON


def load_error_node(state: ErrorProcessingState) -> Dict[str, Any]:
    """Load error from file and create ErrorTask."""
    start_time = time.time()
    timestamp = datetime.now().isoformat()

    if state.verbose:
        console.print("📥 Node: Loading error...")

    file_path = state.file_path
    if not file_path:
        # Record failed reasoning step
        step = ReasoningStep(
            node_name="load_error",
            timestamp=timestamp,
            description="Failed to load error: No file path provided",
            status="error",
            duration_ms=(time.time() - start_time) * 1000
        )
        return {
            "errors": ["No file path provided"],
            "messages": ["Load failed - no file path"],
            "reasoning_steps": state.reasoning_steps + [step]
        }

    try:
        # Load JSON from file (reusing existing logic pattern)
        with open(file_path, 'r') as f:
            error_data = json.load(f)

        # Create ErrorTask instance
        error_task = ErrorTask(original_error_task=error_data)

        event_id = error_data.get('event_id', 'Unknown')
        event_type = error_data.get('event', 'Unknown')

        if state.verbose:
            console.print(f"   [blue]Event ID:[/blue] {event_id}")
            console.print(f"   [blue]Event Type:[/blue] {event_type}")

        # Record successful reasoning step
        step = ReasoningStep(
            node_name="load_error",
            timestamp=timestamp,
            description=f"Loaded Ansible error event {event_id} (type: {event_type}) from log file",
            status="success",
            duration_ms=(time.time() - start_time) * 1000,
            details={"event_id": event_id, "event_type": event_type, "file_path": file_path}
        )

        return {
            "error_task": error_task,
            "messages": [f"Successfully loaded error from {file_path}"],
            "reasoning_steps": state.reasoning_steps + [step]
        }

    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON in {file_path}: {e}"
        console.print(f"[red]❌ {error_msg}[/red]")
        step = ReasoningStep(
            node_name="load_error",
            timestamp=timestamp,
            description=f"Failed to load error: Invalid JSON format",
            status="error",
            duration_ms=(time.time() - start_time) * 1000,
            details={"error": str(e)}
        )
        return {
            "errors": [error_msg],
            "messages": ["Load failed - invalid JSON"],
            "reasoning_steps": state.reasoning_steps + [step]
        }
    except FileNotFoundError:
        error_msg = f"File not found: {file_path}"
        console.print(f"[red]❌ {error_msg}[/red]")
        step = ReasoningStep(
            node_name="load_error",
            timestamp=timestamp,
            description=f"Failed to load error: File not found",
            status="error",
            duration_ms=(time.time() - start_time) * 1000,
            details={"file_path": file_path}
        )
        return {
            "errors": [error_msg],
            "messages": ["Load failed - file not found"],
            "reasoning_steps": state.reasoning_steps + [step]
        }
    except Exception as e:
        error_msg = f"Error loading {file_path}: {e}"
        console.print(f"[red]❌ {error_msg}[/red]")
        step = ReasoningStep(
            node_name="load_error",
            timestamp=timestamp,
            description=f"Failed to load error: Unexpected error occurred",
            status="error",
            duration_ms=(time.time() - start_time) * 1000,
            details={"error": str(e)}
        )
        return {
            "errors": [error_msg],
            "messages": ["Load failed - unexpected error"],
            "reasoning_steps": state.reasoning_steps + [step]
        }


def diagnose_error_node(state: ErrorProcessingState) -> Dict[str, Any]:
    """Diagnose error using placeholder function."""
    start_time = time.time()
    timestamp = datetime.now().isoformat()

    if state.verbose:
        console.print("🔍 Node: Diagnosing error...")

    # Skip if there are errors from previous nodes
    if state.errors:
        step = ReasoningStep(
            node_name="diagnose_error",
            timestamp=timestamp,
            description="Diagnosis skipped due to previous errors",
            status="skipped",
            duration_ms=(time.time() - start_time) * 1000
        )
        return {
            "messages": ["Diagnosis skipped due to previous errors"],
            "reasoning_steps": state.reasoning_steps + [step]
        }

    error_task = state.error_task
    if not error_task:
        step = ReasoningStep(
            node_name="diagnose_error",
            timestamp=timestamp,
            description="Failed to diagnose: No error task available",
            status="error",
            duration_ms=(time.time() - start_time) * 1000
        )
        return {
            "errors": ["No error task to diagnose"],
            "messages": ["Diagnosis failed - no error task"],
            "reasoning_steps": state.reasoning_steps + [step]
        }

    try:
        # Determine provider for reasoning step
        api_key, base_url = _get_api_key_and_base_url()
        if api_key and base_url and llm_config:
            provider = "Gemini" if "gemini" in llm_config.model else "OpenAI" if "gpt" in llm_config.model else "Ollama"
            model = llm_config.model
        else:
            provider = "Fallback"
            model = "rule-based"

        # Create reasoning step before LLM call
        pre_step = ReasoningStep(
            node_name="diagnose_error",
            timestamp=timestamp,
            description=f"Analyzing error with LLM (provider: {provider}, model: {model})",
            status="in_progress",
            duration_ms=0,
            details={"provider": provider, "model": model}
        )

        # LLM-based diagnosis function
        diagnosis_result, llm_metadata = _llm_diagnose_error(error_task, state.verbose)

        # Create reasoning step after successful diagnosis
        post_step = ReasoningStep(
            node_name="diagnose_error",
            timestamp=datetime.now().isoformat(),
            description=f"Successfully diagnosed error: {diagnosis_result.diagnosis[:100]}...",
            status="success",
            duration_ms=(time.time() - start_time) * 1000,
            details={
                "confidence": diagnosis_result.confidence,
                "diagnosis_length": len(diagnosis_result.diagnosis)
            }
        )

        return {
            "error_diagnosis": diagnosis_result,
            "llm_metadata": llm_metadata,
            "messages": ["Error diagnosis completed"],
            "reasoning_steps": state.reasoning_steps + [pre_step, post_step]
        }

    except Exception as e:
        error_msg = f"Error during diagnosis: {e}"
        console.print(f"[red]❌ {error_msg}[/red]")
        step = ReasoningStep(
            node_name="diagnose_error",
            timestamp=datetime.now().isoformat(),
            description=f"Failed to diagnose error: {str(e)}",
            status="error",
            duration_ms=(time.time() - start_time) * 1000,
            details={"error": str(e)}
        )
        return {
            "errors": [error_msg],
            "messages": ["Diagnosis failed"],
            "reasoning_steps": state.reasoning_steps + [step]
        }


def output_error_node(state: ErrorProcessingState) -> Dict[str, Any]:
    """Format and output the error diagnosis results."""
    start_time = time.time()
    timestamp = datetime.now().isoformat()

    if state.verbose:
        console.print("📤 Node: Outputting results...")

    # Skip if there are errors from previous nodes
    if state.errors:
        step = ReasoningStep(
            node_name="output_error",
            timestamp=timestamp,
            description="Output skipped due to previous errors",
            status="skipped",
            duration_ms=(time.time() - start_time) * 1000
        )
        return {
            "messages": ["Output skipped due to previous errors"],
            "reasoning_steps": state.reasoning_steps + [step]
        }

    error_diagnosis = state.error_diagnosis
    if not error_diagnosis:
        step = ReasoningStep(
            node_name="output_error",
            timestamp=timestamp,
            description="Failed to output: No error diagnosis available",
            status="error",
            duration_ms=(time.time() - start_time) * 1000
        )
        return {
            "errors": ["No error diagnosis to output"],
            "messages": ["Output failed - no diagnosis"],
            "reasoning_steps": state.reasoning_steps + [step]
        }

    try:
        # Create reasoning step for formatting
        step = ReasoningStep(
            node_name="output_error",
            timestamp=timestamp,
            description="Formatting diagnosis results for output",
            status="success",
            duration_ms=(time.time() - start_time) * 1000
        )

        # Format output
        file_name = Path(state.file_path).name if state.file_path else "unknown"

        # Display results
        console.print(f"[green]✅ Processed:[/green] {file_name}")
        console.print(f"   [blue]Diagnosis:[/blue] {error_diagnosis.diagnosis}")
        console.print(f"   [blue]Confidence:[/blue] {error_diagnosis.confidence}/9")

        # Create final output with reasoning_steps and llm_metadata
        final_output = {
            "success": True,
            "file_path": state.file_path,
            "diagnosis": error_diagnosis.diagnosis,
            "confidence": error_diagnosis.confidence,
            "messages": state.messages,
            "errors": state.errors,
            "reasoning_steps": [step.model_dump() for step in state.reasoning_steps + [step]],
            "llm_metadata": state.llm_metadata.model_dump() if state.llm_metadata else None
        }

        return {
            "final_output": final_output,
            "messages": ["Output completed successfully"],
            "reasoning_steps": state.reasoning_steps + [step]
        }

    except Exception as e:
        error_msg = f"Error during output: {e}"
        console.print(f"[red]❌ {error_msg}[/red]")
        step = ReasoningStep(
            node_name="output_error",
            timestamp=datetime.now().isoformat(),
            description=f"Failed to output results: {str(e)}",
            status="error",
            duration_ms=(time.time() - start_time) * 1000,
            details={"error": str(e)}
        )
        return {
            "errors": [error_msg],
            "messages": ["Output failed"],
            "reasoning_steps": state.reasoning_steps + [step]
        }


def _get_api_key_and_base_url() -> tuple[Optional[str], Optional[str]]:
    """Get API key and base URL from environment variables and config."""
    if not llm_config:
        return None, None
    
    # Check for Gemini API key first (default)
    gemini_key = os.getenv('GEMINI_API_KEY')
    if gemini_key:
        return gemini_key, llm_config.base_url
    
    # Check for OpenAI API key
    openai_key = os.getenv('OPENAI_API_KEY')  
    if openai_key:
        return openai_key, "https://api.openai.com/v1"
    
    # Check for Ollama (local)
    ollama_url = os.getenv('OLLAMA_BASE_URL')
    if ollama_url:
        return "dummy", ollama_url  # Ollama doesn't need real API key
    
    return None, None


def _llm_diagnose_error(error_task: ErrorTask, verbose: bool = False) -> tuple[ErrorDiagnosis, Optional[LLMMetadata]]:
    """Diagnose error using LLM via OpenAI client library.

    Falls back to placeholder logic if LLM call fails.
    Returns tuple of (ErrorDiagnosis, LLMMetadata).
    """
    # Try LLM diagnosis first
    try:
        api_key, base_url = _get_api_key_and_base_url()

        if not api_key or not base_url or not llm_config:
            if verbose:
                console.print("   [yellow]No API keys found, using fallback diagnosis[/yellow]")
            diagnosis = _fallback_diagnose_error(error_task, verbose)
            return diagnosis, None

        # Determine provider
        provider = "Gemini" if "gemini" in llm_config.model else "OpenAI" if "gpt" in llm_config.model else "Ollama"

        if verbose:
            console.print(f"   [blue]Calling {provider} LLM for diagnosis...[/blue]")

        # Setup OpenAI client
        client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )

        # Prepare the error data for LLM
        error_json = json.dumps(error_task.original_error_task, indent=2)

        # Track API call start time
        api_start_time = time.time()

        # Make LLM API call
        response = client.chat.completions.create(
            model=llm_config.model,
            messages=[
                {"role": "system", "content": llm_config.SYSTEM_PROMPT},
                {"role": "user", "content": f"Please analyze this Ansible error event:\n\n{error_json}"}
            ],
            temperature=llm_config.temperature,
            max_tokens=1000
        )

        # Calculate latency
        latency_ms = int((time.time() - api_start_time) * 1000)

        # Extract token usage if available
        input_tokens = response.usage.prompt_tokens if hasattr(response, 'usage') and response.usage else None
        output_tokens = response.usage.completion_tokens if hasattr(response, 'usage') and response.usage else None
        total_tokens = response.usage.total_tokens if hasattr(response, 'usage') and response.usage else None

        # Create LLM metadata
        llm_metadata = LLMMetadata(
            provider=provider,
            model=llm_config.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms
        )

        # Extract response content
        llm_response = response.choices[0].message.content
        if llm_response is None:
            raise ValueError("LLM returned empty response")
        llm_response = llm_response.strip()

        if verbose:
            console.print(f"   [green]LLM response received[/green]")

        # Try to parse JSON response (handle markdown code fences)
        try:
            # Remove markdown code fences if present
            json_content = llm_response
            if llm_response.startswith("```json"):
                json_content = llm_response.split("```json", 1)[1]
                if "```" in json_content:
                    json_content = json_content.rsplit("```", 1)[0]
            elif llm_response.startswith("```"):
                json_content = llm_response.split("```", 1)[1]
                if "```" in json_content:
                    json_content = json_content.rsplit("```", 1)[0]

            json_content = json_content.strip()
            parsed_response = json.loads(json_content)
            diagnosis = parsed_response.get("diagnosis", "LLM provided invalid response format")
            confidence = int(parsed_response.get("confidence", 5))

            # Validate confidence range
            confidence = max(0, min(9, confidence))

            if verbose:
                console.print(f"   [green]Successfully parsed LLM JSON response[/green]")

            return ErrorDiagnosis(diagnosis=diagnosis, confidence=confidence), llm_metadata

        except json.JSONDecodeError:
            # If LLM didn't return valid JSON, use the raw response
            if verbose:
                console.print("   [yellow]LLM response not in JSON format, using raw response[/yellow]")

            return ErrorDiagnosis(
                diagnosis=llm_response,
                confidence=5
            ), llm_metadata

    except Exception as e:
        error_msg = f"LLM API call failed: {e}"
        if verbose:
            console.print(f"   [red]❌ {error_msg}[/red]")
            console.print("   [yellow]Falling back to rule-based diagnosis[/yellow]")

        # Fall back to placeholder logic
        diagnosis = _fallback_diagnose_error(error_task, verbose)
        return diagnosis, None


def _fallback_diagnose_error(error_task: ErrorTask, verbose: bool = False) -> ErrorDiagnosis:
    """Fallback diagnosis function using rule-based analysis.
    
    This is used when LLM API calls fail or no API keys are available.
    """
    if verbose:
        console.print("   [yellow]Using rule-based fallback diagnosis[/yellow]")
    
    # Extract some basic info from the error task
    error_data = error_task.original_error_task
    event_type = error_data.get('event', 'unknown')
    
    # Generate diagnosis based on event type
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
    
    # Look for specific error patterns in event data
    event_data = error_data.get('event_data', {})
    res = event_data.get('res', {})
    
    if isinstance(res, dict) and 'msg' in res:
        error_msg = str(res['msg']).lower()
        
        if 'undefined' in error_msg and 'variable' in error_msg:
            diagnosis = "Undefined variable detected. Check variable definitions and scope."
            confidence = 8
        elif 'certificate' in error_msg and 'expired' in error_msg:
            diagnosis = "SSL certificate has expired. Update or renew the certificate."
            confidence = 9
        elif 'insufficient' in error_msg and 'capacity' in error_msg:
            diagnosis = "Insufficient system capacity. Consider scaling resources or retrying later."
            confidence = 7
        elif 'connection' in error_msg and ('refused' in error_msg or 'timeout' in error_msg):
            diagnosis = "Network connectivity issue. Check network configuration and target host availability."
            confidence = 7
        elif 'permission' in error_msg and 'denied' in error_msg:
            diagnosis = "Permission denied. Check user privileges and file/directory permissions."
            confidence = 8
    
    return ErrorDiagnosis(diagnosis=diagnosis, confidence=confidence)


def create_error_processing_graph():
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
def process_error_with_graph(file_path: str, verbose: bool = False, include_reasoning: bool = True) -> Dict[str, Any]:
    """Process a single error file using the LangGraph workflow."""
    # Create initial state
    initial_state = ErrorProcessingState(
        file_path=file_path,
        verbose=verbose,
        include_reasoning=include_reasoning,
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
