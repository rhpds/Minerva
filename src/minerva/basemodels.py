#!/usr/bin/env python3
"""Pydantic BaseModels for Minerva error processing."""

from typing import Dict, Any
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
