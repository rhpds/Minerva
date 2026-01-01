#!/usr/bin/env python3
"""Pydantic BaseModels for Minerva error processing."""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class ErrorTask(BaseModel):
    """Base model for error tasks from Ansible Automation Controllers."""

    original_error_task: Dict[str, Any] = Field(
        ...,
        description="The Original unnormalized error task"
    )


class ErrorDiagnosis(BaseModel):
    """Base model for LLM diagnostic outputs."""

    diagnosis: str = Field(
        ...,
        description="The LLM's best effort diagnosis of the error"
    )
    confidence: int = Field(
        ...,
        ge=0,
        le=9,
        description="Confidence level in the diagnosis on a scale of 0-9, higher is better"
    )


class ReasoningStep(BaseModel):
    """A single step in the reasoning process."""

    node_name: str = Field(..., description="Name of the LangGraph node")
    timestamp: str = Field(..., description="ISO timestamp when step started")
    description: str = Field(..., description="Human-readable description of what this step did")
    status: str = Field(..., description="Status: 'success', 'error', or 'skipped'")
    duration_ms: Optional[float] = Field(None, description="Duration in milliseconds")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional step-specific details")


class LLMMetadata(BaseModel):
    """Metadata about LLM API calls made during diagnosis."""

    provider: str = Field(..., description="LLM provider: 'openai', 'gemini', or 'ollama'")
    model: str = Field(..., description="Model name used (e.g., 'gpt-4', 'gemini-pro')")
    total_tokens: Optional[int] = Field(None, description="Total tokens used")
    prompt_tokens: Optional[int] = Field(None, description="Tokens in prompts")
    completion_tokens: Optional[int] = Field(None, description="Tokens in completions")
    latency_ms: Optional[float] = Field(None, description="API call latency in milliseconds")
    api_calls_count: int = Field(default=1, description="Number of API calls made")


class ErrorProcessingState(BaseModel):
    """State model for LangGraph error processing workflow."""

    # Input data
    file_path: Optional[str] = Field(
        None,
        description="Path to the error file being processed"
    )
    verbose: bool = Field(
        False,
        description="Enable verbose output"
    )
    include_reasoning: bool = Field(
        True,
        description="Include reasoning steps in output for transparency"
    )

    # Processing data
    error_task: Optional[ErrorTask] = Field(
        None,
        description="Loaded error task data"
    )
    error_diagnosis: Optional[ErrorDiagnosis] = Field(
        None,
        description="Generated error diagnosis"
    )

    # State management (following sample code pattern)
    messages: List[str] = Field(
        default_factory=list,
        description="Processing messages"
    )
    errors: List[str] = Field(
        default_factory=list,
        description="Processing errors"
    )

    # AI Reasoning Transparency
    reasoning_steps: List[ReasoningStep] = Field(
        default_factory=list,
        description="Step-by-step reasoning process for transparency"
    )
    llm_metadata: Optional[LLMMetadata] = Field(
        None,
        description="Metadata about LLM API calls (provider, model, tokens, latency)"
    )

    # Output
    final_output: Optional[Dict[str, Any]] = Field(
        None,
        description="Final formatted output"
    )
