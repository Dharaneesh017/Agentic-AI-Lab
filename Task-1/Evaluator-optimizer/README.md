# Evaluator-Optimizer: Student Bio Writer

## What is evaluator-optimizer?

Two roles work in a loop:

- The **generator** (an LLM call) writes a draft.
- The **evaluator** checks the draft against clear criteria and writes
  feedback.

If the draft fails, the generator **rewrites it using that feedback**, and the
evaluator checks it again. The loop stops when the draft passes, or after a
maximum number of rounds.

This is how a person edits their own writing: write, review, fix, review again.

## Why this example

A short professional bio has **clear, checkable rules**: a word limit, required
facts, no clichés, third person. It also has a **subjective side**: does it
sound professional and clear? A first draft from a small model usually breaks
at least one rule, so the loop has something real to fix, and you can watch the
bio improve from round to round.

## The loop

```
  Inputs: name, field of study, 2-4 skills (checked in code)
    |
    v
  GENERATE draft 1 (LLM)
    |
    v
  EVALUATE ---------------------------------------------+
    A) code checks (Python): length, skills, field,      |
       cliche words, third person                        |
    B) LLM judge (JSON): tone and clarity                |
    |                                                    |
    v                                                    |
  all code checks pass AND judge passes?                 |
    | yes                         | no                   |
    v                             v                      |
  DONE                 round < MAX_ROUNDS (3)?           |
                         | yes            | no           |
                         v                v              |
          REWRITE with feedback (LLM)   return the BEST  |
                         |              draft so far     |
                         +-------------------------------+
```

## Evaluation criteria

**A) Code checks** are objective and run in plain Python:

| # | Check | Fails when |
|---|-------|-----------|
| 1 | At most 50 words | the word count is over 50 |
| 2 | Mentions at least 2 skills | fewer than 2 of the given skills appear (any letter case) |
| 3 | Mentions the field of study | the field doesn't appear (any letter case) |
| 4 | No cliché words | it uses one of `BANNED_WORDS`: passionate, hard-working, hardworking, team player, results-driven, dynamic |
| 5 | Third person | it contains "I" or "my" as a word, or starts with "I" |

**B) LLM judge** is subjective. It uses temperature 0 and JSON mode, and only
judges **tone and clarity**: is the bio professional, specific and easy to
read? It replies with `{"pass": true/false, "feedback": "one short sentence"}`.

A draft **passes only if all five code checks pass and the judge says pass.**
The feedback sent to the generator combines the failed checks and the judge's
advice into one short text.

### Why a hybrid evaluator?

A 3B model is unreliable at objective tasks. It miscounts words, misses a
banned word, or claims a skill is mentioned when it isn't. Plain Python does
these checks **exactly, instantly and the same way every time**. The LLM is
only asked what code *can't* check: whether the writing reads well.

If the judge returns broken JSON, the program treats its result as a pass and
prints a note. A broken judge should never block the loop; the code checks still
apply.

## How the loop stops

1. **The draft passes**: "Stopped: draft passed in round N".
2. **MAX_ROUNDS (3) is reached**: "Stopped: reached max rounds, returning the
   best draft".

A maximum is needed because a small model may never satisfy every rule, or may
fix one problem while creating another. Without a limit the loop could run
forever, and every round costs two slow CPU calls.

The program remembers the **best draft so far**, the one with the fewest failed
code checks. If round 3 is worse than round 2, you still get round 2's draft.

At the end, an **improvement log** shows the number of failed checks per round,
for example `Round 1: 2 problems -> Round 2: 1 problem -> Round 3: 0 problems`.

## How to run

Ollama must be running. From the `Task-1` folder:

```
python -m Evaluator-optimizer.main
```

Type a name, a field of study and 2 to 4 comma-separated skills (for example
"Python, SQL, teamwork"). None of them can be empty. Type `q` at the name prompt
to quit.

To test the code checks offline, without the model:

```
python -m Evaluator-optimizer.test_checks
```

## Sample run

```
(Replace this with your real output.)

Name (q = quit): ...
Field of study: ...
Skills, comma-separated (2 to 4): ...

=== ROUND 1: Generate ===
...
Word count: ...

=== ROUND 1: Evaluate ===
  PASS  At most 50 words
  FAIL  No cliche words: Remove the cliche words: passionate.
  ...
Verdict: FAIL

=== RESULT ===
Stopped: draft passed in round 2
Final bio: ...

=== IMPROVEMENT LOG (failed code checks per round) ===
Round 1: 1 problem -> Round 2: 0 problems
```
