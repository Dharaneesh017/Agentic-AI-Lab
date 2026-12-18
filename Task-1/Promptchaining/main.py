"""
Prompt Chaining workflow: Interview Question Coach

A fixed sequence of 3 LLM calls. Each step's output feeds the next step,
and a plain-Python "gate" checks the output between steps:

    Role -> Step 1 -> GATE 1 -> Step 2 -> GATE 2 -> Step 3 -> GATE 3 -> Summary

Run from the Task-1 folder:
    python -m Promptchaining.main
"""

import os
import sys

# Let Python find the shared `llm` folder in Task-1 (needed for VS Code's Run button).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm import ask

DEFAULT_ROLE = "Python developer"

# ---------------- Prompts ----------------
SYSTEM = "You are a job interview coach. Follow the output format exactly and add no extra text."

QUESTIONS_PROMPT = """List exactly 3 likely interview questions for the role: {role}
Write them as a numbered list (1., 2., 3.), one question per line, each ending with "?".
Output ONLY the list."""

ANSWER_PROMPT = """Role: {role}
Interview question: {question}
Write a strong sample answer, 60 to 100 words, in first person ("I ...").
Output ONLY the answer, with no title or introduction."""

TIP_PROMPT = """Role: {role}
Interview question: {question}
Sample answer: {answer}
Give ONE short tip (one sentence, under 30 words) on what a candidate should AVOID
when answering this question. Output ONLY the tip."""


# ---------------- Helpers ----------------
def word_count(text):
    return len(text.split())


def clean_reply(text):
    """Remove an intro line like 'Here is a sample answer:' and wrapping quotes."""
    lines = text.strip().splitlines()
    if len(lines) > 1 and lines[0].strip().endswith(":"):
        lines = lines[1:]
    return "\n".join(lines).strip().strip('"')


def parse_questions(text):
    """Strip numbering/bullets from each line and keep only lines ending with '?'."""
    questions = []
    for line in text.splitlines():
        line = line.replace("**", "")              # remove markdown bold
        line = line.strip().lstrip("0123456789.)-* ")  # remove "1.", "2)", "-", "*"
        if line.endswith("?"):
            questions.append(line)
    return questions


# ---------------- Gates (plain Python checks) ----------------
def gate_1(questions):
    """GATE 1: exactly 3 questions."""
    return len(questions) == 3


def gate_2(answer):
    """GATE 2: answer is 40 to 130 words (this also rejects an empty answer)."""
    return 40 <= word_count(answer) <= 130


def gate_3(tip):
    """GATE 3: tip is not empty and under 40 words."""
    return 0 < word_count(tip) < 40


# ---------------- Steps ----------------
# Each step returns (result, number_of_llm_calls). result is None if its gate never passed.

def generate_questions(role):
    """STEP 1: get 3 questions. Gate 1 allows up to 2 retries."""
    prompt = QUESTIONS_PROMPT.format(role=role)
    for attempt in range(1, 4):  # 1 try + 2 retries
        questions = parse_questions(ask(prompt, system=SYSTEM))
        if gate_1(questions):
            print("GATE 1 passed: 3 questions found")
            return questions, attempt
        if attempt < 3:
            print(f"GATE 1 failed (found {len(questions)}), retrying ({attempt}/2)")
            # Stricter prompt: tell the model what went wrong.
            prompt = (QUESTIONS_PROMPT.format(role=role)
                      + f"\nYour last reply had {len(questions)} questions. Write EXACTLY 3 lines.")
    print(f"GATE 1 failed (found {len(questions)}), no retries left")
    return None, 3


def write_answer(role, question):
    """STEP 2: write a sample answer. Gate 2 allows 1 retry."""
    prompt = ANSWER_PROMPT.format(role=role, question=question)
    for attempt in range(1, 3):  # 1 try + 1 retry
        answer = clean_reply(ask(prompt, system=SYSTEM))
        words = word_count(answer)
        if gate_2(answer):
            print(f"GATE 2 passed: {words} words")
            return answer, attempt
        if attempt < 2:
            print(f"GATE 2 failed ({words} words, need 40-130), retrying (1/1)")
            # Tell the model the word count problem.
            prompt = (ANSWER_PROMPT.format(role=role, question=question)
                      + f"\nYour last answer had {words} words. Write between 60 and 100 words.")
    print(f"GATE 2 failed ({words} words), no retries left")
    return None, 2


def give_tip(role, question, answer):
    """STEP 3: one tip on what to avoid. Gate 3 allows 1 retry, then shortens the tip."""
    prompt = TIP_PROMPT.format(role=role, question=question, answer=answer)
    for attempt in range(1, 3):  # 1 try + 1 retry
        tip = clean_reply(ask(prompt, system=SYSTEM))
        if gate_3(tip):
            print(f"GATE 3 passed: {word_count(tip)} words")
            return tip, attempt
        if attempt < 2:
            print(f"GATE 3 failed ({word_count(tip)} words), retrying (1/1)")
            prompt = TIP_PROMPT.format(role=role, question=question, answer=answer) \
                + f"\nYour last tip had {word_count(tip)} words. Use ONE sentence under 30 words."

    # Still failing: keep only the first sentence instead of stopping the chain.
    if tip == "":
        print("GATE 3 failed, the model gave no tip")
        return "(no tip given)", 2
    print("GATE 3 failed, keeping only the first sentence")
    first = tip.split(". ")[0].strip()
    return first + " (shortened)", 2


# ---------------- User input ----------------
def read_role():
    """Ask for a role. Returns None if the user types 'q'."""
    while True:
        role = input(f"\nJob role (Enter = {DEFAULT_ROLE}, q = quit): ").strip()
        if role.lower() == "q":
            return None
        if role == "":
            return DEFAULT_ROLE
        if len(role) <= 60:
            return role
        print("Please keep the role to 60 characters or fewer.")


def pick_question(questions):
    """Let the user choose question 1, 2 or 3 (Enter = 1)."""
    while True:
        choice = input("\nPick a question (1-3, Enter = 1): ").strip()
        if choice == "":
            choice = "1"
        if choice in ("1", "2", "3"):
            return questions[int(choice) - 1]
        print("Please type 1, 2 or 3.")


# ---------------- The chain ----------------
def run_chain(role):
    try:
        print("\n=== STEP 1: Questions ===")
        questions, calls_1 = generate_questions(role)
        if questions is None:
            print("Chain stopped: the model did not give 3 usable questions.")
            return
        for i, q in enumerate(questions, start=1):
            print(f"  {i}. {q}")
        question = pick_question(questions)

        print("\n=== STEP 2: Sample answer ===")
        answer, calls_2 = write_answer(role, question)
        if answer is None:
            print("Chain stopped: the model could not write an answer of the right length.")
            return
        print(answer)

        print("\n=== STEP 3: What to avoid ===")
        tip, calls_3 = give_tip(role, question, answer)
        print(tip)

    except Exception as error:
        # Most likely Ollama is not running, or the request timed out.
        print("\nCould not reach the model. Start Ollama from the Windows Start menu and try again.")
        print(f"Details: {error}")
        return

    # Which gates needed a retry? (more than 1 call means at least one retry)
    retried = []
    if calls_1 > 1:
        retried.append("GATE 1")
    if calls_2 > 1:
        retried.append("GATE 2")
    if calls_3 > 1:
        retried.append("GATE 3")

    print("\n=== CHAIN SUMMARY ===")
    print(f"Role:      {role}")
    print(f"Question:  {question}")
    print(f"Answer:    {answer}")
    print(f"Tip:       {tip}")
    print(f"LLM calls: {calls_1 + calls_2 + calls_3}")
    print(f"Retries:   {', '.join(retried) if retried else 'none'}")


if __name__ == "__main__":
    print("Interview Question Coach (Prompt Chaining)")
    while True:
        role = read_role()
        if role is None:
            print("Goodbye!")
            break
        run_chain(role)
