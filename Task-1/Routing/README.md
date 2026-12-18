# Routing: College Help Desk Assistant

## What is routing?

Routing **classifies the input first**, then sends it to a **specialised
handler**. Each kind of input gets its own prompt, tone, rules and
temperature, instead of one generic prompt that has to handle everything.

One prompt that tries to be a teacher, an IT engineer and an office clerk at the
same time ends up doing all three badly. With routing, each specialist prompt
only has to do one job well.

## Why this example

A college help desk gets very different questions: "explain a stack",
"my wifi is broken", "how do I get a certificate?", or just "hi". Each one needs
a different kind of answer: a short explanation, numbered troubleshooting
steps, a formal description of a process, or a friendly greeting. That makes
this a natural fit for routing.

## The flow

```
  Student message (checked in code: not empty, at most 300 characters)
    |
    v
  STEP 1  ROUTER (LLM, temperature 0)
          "Classify into ONE of: academic, technical, administrative, general"
    |
    v
  NORMALISE (plain Python)
          lowercase -> find each category name -> pick the earliest
          none found? -> fallback to "general"
    |
    +-------------+---------------+-----------------+
    v             v               v                 v
  academic     technical     administrative      general
  (teaching    (IT support   (college office,   (friendly
   assistant)   engineer)     formal)            assistant)
    |             |               |                 |
    +-------------+---------------+-----------------+
    |
    v
  STEP 2  SPECIALIST (LLM) answers the ORIGINAL message
```

## The 4 routes

| Route | Handles | Specialist | Temperature | Rules |
|-------|---------|------------|-------------|-------|
| `academic` | study help, assignments, exams, syllabus, timetable | Friendly teaching assistant | 0.5 | At most 4 sentences. Never invent exam dates. |
| `technical` | wifi, portal login, email, lab computers, software | IT support engineer | 0.2 | 3 to 5 numbered steps, then a line on when to contact the IT desk. |
| `administrative` | fees, certificates, ID cards, hostel, scholarships, attendance | Formal office staff member | 0.2 | At most 4 sentences. Never invent amounts, dates or phone numbers. Confirm with the office. |
| `general` | anything else, including greetings | Friendly assistant | 0.5 | Brief, and says what it can help with. |

Technical and administrative answers use a low temperature because they should
be careful and consistent. Academic and general use a higher one so they sound
more natural.

## Why normalise and fall back?

The router is asked for one lowercase word, but `llama3.2` (3B) is small and
doesn't always obey. It might reply:

- `Academic.` (capital letter and a full stop)
- `The category is technical` (extra words)
- `administrative or academic` (two labels)
- something unrelated, or nothing at all

`normalise_label()` handles all of these in plain Python. It lowercases the
reply, looks for each category name, and picks the one that appears
**earliest**. If none appears, it **falls back to `general`** and prints a note.
This means the program always ends up on a valid route and never crashes on
an unexpected label. Because the check is plain code, it behaves exactly the
same way every time.

You can test it offline, without the model:

```
python -m Routing.test_normalise
```

## How to add a new category

Add one entry to the `ROUTES` dictionary in `main.py`. For example:

```python
"placement": {
    "covers": "internships, campus placements, resumes, mock interviews",
    "example": "When do the campus placement drives start?",
    "temperature": 0.3,
    "system": "You are a college placement officer. ...",
},
```

The router prompt is built from `ROUTES`, so the new category is automatically
offered to the classifier and recognised by `normalise_label()`. Nothing else
needs to change.

## How to run

Ollama must be running. From the `Task-1` folder:

```
python -m Routing.main
```

Type a question, `demo` to run the 4 sample messages (one per category), or
`q` to quit.

## Sample run

```
(Replace this with your real output.)

Your message (demo = run samples, q = quit): demo

##### Demo 1/4: Can you explain the difference between a stack and a queue?

=== STEP 1: Router ===
Raw router reply: '...'
Normalised label: academic
Fallback used:    no

=== STEP 2: Specialist (academic) ===
...

=== DEMO RESULTS ===
Message                                                          Route
--------------------------------------------------------------------------------
...
```
