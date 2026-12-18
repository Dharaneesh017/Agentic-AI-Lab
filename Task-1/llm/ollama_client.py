"""
Shared connection to the local Ollama model.

Every workflow in this project talks to the LLM ONLY through this file,
so there is exactly one place that knows about Ollama. The workflows just do:

    from llm import ask
    reply = ask("Summarise this text: ...")

No agent framework is used: this is the official `ollama` Python client
plus a few lines of plain Python.
"""

import os

import ollama

# --- Settings -------------------------------------------------------------
# Both can be changed with environment variables, without editing the code.
#   PowerShell example:  $env:OLLAMA_MODEL = "llama3.2:latest"
HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:latest")

# This laptop runs the model on the CPU, so replies can be slow (especially
# the first call, while the model loads into memory). 300 seconds is generous.
TIMEOUT_SECONDS = 300

# One client, created once and reused by every call.
client = ollama.Client(host=HOST, timeout=TIMEOUT_SECONDS)


def ask(prompt, system="You are a helpful assistant.", temperature=0.2, as_json=False):
    """
    Send one prompt to the model and return its reply as a stripped string.

    prompt      -- the user message (the actual task for the model)
    system      -- the system message (the model's role / instructions)
    temperature -- 0 = predictable, higher = more creative
    as_json     -- if True, ask Ollama to force the reply into valid JSON.
                   The caller still has to parse it with json.loads() and
                   should be ready for missing or unexpected keys.
    """
    response = client.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        options={"temperature": temperature},
        format="json" if as_json else None,
    )
    # Works for both the newer object-style response and the older dict-style
    # one, because the newer response objects also support ["key"] access.
    return response["message"]["content"].strip()


def _same_model(a, b):
    """Treat 'llama3.2' and 'llama3.2:latest' as the same model name."""

    def normalise(name):
        name = name.strip().lower()
        return name[: -len(":latest")] if name.endswith(":latest") else name

    return normalise(a) == normalise(b)


def _installed_model_names():
    """
    Return the names of the models installed in Ollama.

    Different versions of the `ollama` library return client.list() in
    different shapes, so we handle both:
      - older: a dict  {"models": [{"name": "llama3.2:latest", ...}]}
      - newer: an object with .models, each item having a .model attribute
    """
    result = client.list()

    if isinstance(result, dict):
        models = result.get("models", [])
    else:
        models = getattr(result, "models", []) or []

    names = []
    for m in models:
        if isinstance(m, dict):
            name = m.get("model") or m.get("name")
        else:
            name = getattr(m, "model", None) or getattr(m, "name", None)
        if name:
            names.append(name)
    return names


def check_connection():
    """
    Check that Ollama is running and that MODEL is installed.

    Returns (ok, message):
      (True,  "...")  -> everything is ready
      (False, "...")  -> a message explaining what is wrong and how to fix it
    """
    # Case 1: is the Ollama server running and reachable?
    try:
        installed = _installed_model_names()
    except Exception as error:  # connection refused, timeout, etc.
        return (
            False,
            f"Could not reach Ollama at {HOST}.\n"
            "Ollama is probably not running. Start it from the Windows Start menu "
            "(search for 'Ollama'), wait a few seconds, then try again.\n"
            f"Details: {error}",
        )

    # Case 2: is the model we want actually downloaded?
    if not any(_same_model(MODEL, name) for name in installed):
        found = ", ".join(installed) if installed else "none"
        return (
            False,
            f"Ollama is running, but the model '{MODEL}' is not installed.\n"
            f"Installed models: {found}\n"
            f"Fix: run  ollama pull {MODEL}  (or set OLLAMA_MODEL to one of the installed models).",
        )

    return True, f"Connected to Ollama at {HOST}. Model '{MODEL}' is installed."
