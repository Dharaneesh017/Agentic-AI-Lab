# Prompt Chaining: Interview Question Coach

## What is prompt chaining?

Prompt chaining breaks one task into a **fixed sequence of LLM calls**. Each
step's output becomes the next step's input. Between the steps there is a
**gate**: a plain-Python check that decides whether the output is good enough
to pass on.

The steps are always the same and always run in the same order. That is what
makes this a *workflow* and not an *agent*: the code, not the model, decides
what happens next.

## Why this example

Preparing for an interview splits naturally into three steps, and each one
needs the previous one's output:

1. Which questions will I probably be asked?
2. What does a good answer to one of them sound like?
3. What should I avoid when I answer it?

Each step is a small, focused prompt. A small model handles three simple prompts
much better than one big prompt asking for everything at once.

## The flow

```
  Role (typed by the user, checked in code)
    |
    v
  STEP 1  LLM: "list 3 interview questions"
    |
  GATE 1  exactly 3 questions?  --no--> retry with a stricter prompt (max 2), then stop
    |
    v   (user picks one question)
  STEP 2  LLM: "write a 60-100 word sample answer"
    |
  GATE 2  40-130 words?  --no--> retry, telling the model the word count (max 1), then stop
    |
    v
  STEP 3  LLM: "one tip on what to avoid"
    |
  GATE 3  non-empty and under 40 words?  --no--> retry (max 1), then cut to the first sentence
    |
    v
  CHAIN SUMMARY  role, question, answer, tip, LLM calls used, gates that retried
```

## What each gate checks

| Gate | Check (plain Python) | If it fails |
|------|----------------------|-------------|
| GATE 1 | Strip the numbering, keep the lines ending in `?`, then count them: there must be exactly 3. | Retry up to 2 times and say what went wrong. Then stop the chain. |
| GATE 2 | The answer is not empty and is 40-130 words long, counted in code. | Retry once and tell the model its word count. Then stop the chain. |
| GATE 3 | The tip is not empty and is under 40 words. | Retry once. Then keep only the first sentence and mark it "(shortened)". |

### Why gates matter with a small model

`llama3.2` (3B) is small. It sometimes adds an intro line ("Sure! Here are
some questions:"), returns 2 or 5 items instead of 3, or writes far too much.
Without gates, a bad output from one step goes straight into the next prompt
and the mistake grows through the chain. Gates catch the problem early, while
it can still be fixed, using checks that are cheap and predictable because they
are plain code.

The code also tidies up the model's replies. It removes numbering, bullets and
`**bold**` markers, and drops a first line ending in `:` such as "Here is a
sample answer:".

## How to run

The `llm/` folder must be next to this folder, and Ollama must be running.
From the `Task-1` folder:

```
python -m Promptchaining.main
```

Type a job role, or press Enter for "Python developer". Pick one of the three
questions, then wait for the answer and the tip. You can then type another role,
or `q` to quit. On a CPU-only laptop, each step can take from a few seconds to a
minute.

## Sample run

```
(Replace this with your real output.)

Job role (Enter = Python developer, q = quit):

============================================================
STEP 1: Questions
============================================================
GATE 1 passed: 3 questions found
  1. ...?
  2. ...?
  3. ...?
...

============================================================
CHAIN SUMMARY
============================================================
...
```
