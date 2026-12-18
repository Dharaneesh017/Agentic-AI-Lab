import os

import ollama

HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:latest")

TIMEOUT_SECONDS = 300

client = ollama.Client(host=HOST, timeout=TIMEOUT_SECONDS)


def ask(prompt, system="You are a helpful assistant.", temperature=0.2, as_json=False):
    response = client.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        options={"temperature": temperature},
        format="json" if as_json else None,
    )
    return response["message"]["content"].strip()


def _same_model(a, b):
    def normalise(name):
        name = name.strip().lower()
        return name[: -len(":latest")] if name.endswith(":latest") else name

    return normalise(a) == normalise(b)


def _installed_model_names():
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
    try:
        installed = _installed_model_names()
    except Exception as error:
        return (
            False,
            f"Could not reach Ollama at {HOST}.\n"
            "Ollama is probably not running. Start it from the Windows Start menu "
            "(search for 'Ollama'), wait a few seconds, then try again.\n"
            f"Details: {error}",
        )

    if not any(_same_model(MODEL, name) for name in installed):
        found = ", ".join(installed) if installed else "none"
        return (
            False,
            f"Ollama is running, but the model '{MODEL}' is not installed.\n"
            f"Installed models: {found}\n"
            f"Fix: run  ollama pull {MODEL}  (or set OLLAMA_MODEL to one of the installed models).",
        )

    return True, f"Connected to Ollama at {HOST}. Model '{MODEL}' is installed."
