#!/usr/bin/env python3
"""Pydantic BaseModels for Minerva error processing."""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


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
    
    # Output
    final_output: Optional[Dict[str, Any]] = Field(
        None,
        description="Final formatted output"
    )
