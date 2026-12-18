"""
The `llm` package: the single shared connection to the local Ollama model.

Workflows import from here instead of talking to Ollama themselves:

    from llm import ask, check_connection, MODEL
"""

from .ollama_client import MODEL, ask, check_connection

__all__ = ["ask", "check_connection", "MODEL"]
