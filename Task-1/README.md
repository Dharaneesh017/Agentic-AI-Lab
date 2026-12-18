# Task 1: Agentic Workflows from Scratch

I made three agentic workflows in plain Python, without any framework.
The AI model is `llama3.2`. It runs on my laptop using Ollama.

| Workflow | Example |
|----------|---------|
| [Prompt Chaining](Promptchaining/) | Interview Question Coach |
| [Routing](Routing/) | College Help Desk |
| [Evaluator-Optimizer](Evaluator-optimizer/) | Student Bio Writer |

## How to run

Start Ollama. Then run these in the `Task-1` folder:

```
ollama pull llama3.2
python -m pip install -r requirements.txt
python test_connection.py
```

Each workflow folder shows how to run that workflow.
