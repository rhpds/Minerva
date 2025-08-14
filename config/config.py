#!/usr/bin/env python3
"""Configuration file for Minerva LLM integration.

This file contains the default configuration for LLM providers.
Environment variables will override these defaults:
- GEMINI_API_KEY: Required for Google Gemini access
- OPENAI_API_KEY: Required for OpenAI access  
- OLLAMA_BASE_URL: Required for local Ollama instances (e.g., http://localhost:11434)

To switch providers, modify the model and base_url variables below.
"""

# Default LLM Configuration - Google Gemini
model = "gemini-2.0-flash-exp"
base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
temperature = 0.7

# System prompt for Ansible error diagnosis
SYSTEM_PROMPT = """You are an expert DevOps engineer specializing in Ansible automation.
Analyze the provided Ansible error event and provide a concise diagnosis with actionable recommendations.
Focus on identifying the root cause and suggesting specific remediation steps.

Return your response in JSON format with the following structure:
{
    "diagnosis": "Your detailed diagnosis of the error",
    "confidence": 8
}

Where confidence is a score from 0-9 (higher is better) indicating your confidence in the diagnosis.
Be specific about the error cause and provide practical solutions when possible."""

# Alternative configurations (commented out)
# OpenAI Configuration:
# model = "gpt-4o"
# base_url = "https://api.openai.com/v1"

# Ollama Configuration (local):
# model = "llama3.2"
# base_url = "http://localhost:11434/v1"
