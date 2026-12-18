from llm import MODEL, ask, check_connection


def main():
    print(f"Checking connection to Ollama (model: {MODEL})...")
    ok, message = check_connection()
    print(message)

    if not ok:
        return

    print("\nSending a test prompt (the first call can take a minute on CPU)...")
    reply = ask("Reply with one short sentence: what is an AI agent?")
    print(f"Model reply: {reply}")


if __name__ == "__main__":
    main()
