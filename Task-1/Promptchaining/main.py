import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm import ask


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


def word_count(text):
    return len(text.split())


def clean_reply(text):
    lines = text.strip().splitlines()
    if len(lines) > 1 and lines[0].strip().endswith(":"):
        lines = lines[1:]
    return "\n".join(lines).strip().strip('"')


def parse_questions(text):
    questions = []
    for line in text.splitlines():
        line = line.replace("**", "")
        line = line.strip().lstrip("0123456789.)-* ")
        if line.endswith("?"):
            questions.append(line)
    return questions


def gate_1(questions):
    return len(questions) == 3


def gate_2(answer):
    return 40 <= word_count(answer) <= 130


def gate_3(tip):
    return 0 < word_count(tip) < 40


def generate_questions(role):
    prompt = QUESTIONS_PROMPT.format(role=role)
    for attempt in range(1, 4):
        questions = parse_questions(ask(prompt, system=SYSTEM))
        if gate_1(questions):
            print("GATE 1 passed: 3 questions found")
            return questions, attempt
        if attempt < 3:
            print(f"GATE 1 failed (found {len(questions)}), retrying ({attempt}/2)")
            prompt = (QUESTIONS_PROMPT.format(role=role)
                      + f"\nYour last reply had {len(questions)} questions. Write EXACTLY 3 lines.")
    print(f"GATE 1 failed (found {len(questions)}), no retries left")
    return None, 3


def write_answer(role, question):
    prompt = ANSWER_PROMPT.format(role=role, question=question)
    for attempt in range(1, 3):
        answer = clean_reply(ask(prompt, system=SYSTEM))
        words = word_count(answer)
        if gate_2(answer):
            print(f"GATE 2 passed: {words} words")
            return answer, attempt
        if attempt < 2:
            print(f"GATE 2 failed ({words} words, need 40-130), retrying (1/1)")
            prompt = (ANSWER_PROMPT.format(role=role, question=question)
                      + f"\nYour last answer had {words} words. Write between 60 and 100 words.")
    print(f"GATE 2 failed ({words} words), no retries left")
    return None, 2


def give_tip(role, question, answer):
    prompt = TIP_PROMPT.format(role=role, question=question, answer=answer)
    for attempt in range(1, 3):
        tip = clean_reply(ask(prompt, system=SYSTEM))
        if gate_3(tip):
            print(f"GATE 3 passed: {word_count(tip)} words")
            return tip, attempt
        if attempt < 2:
            print(f"GATE 3 failed ({word_count(tip)} words), retrying (1/1)")
            prompt = TIP_PROMPT.format(role=role, question=question, answer=answer) \
                + f"\nYour last tip had {word_count(tip)} words. Use ONE sentence under 30 words."

    if tip == "":
        print("GATE 3 failed, the model gave no tip")
        return "(no tip given)", 2
    print("GATE 3 failed, keeping only the first sentence")
    first = tip.split(". ")[0].strip()
    return first + " (shortened)", 2


def read_role():
    while True:
        role = input("\nJob role (q = quit): ").strip()
        if role.lower() == "q":
            return None
        if role == "":
            print("Please type a job role, for example: Nurse.")
            continue
        if len(role) <= 60:
            return role
        print("Please keep the role to 60 characters or fewer.")


def pick_question(questions):
    while True:
        choice = input("\nPick a question (1-3, Enter = 1): ").strip()
        if choice == "":
            choice = "1"
        if choice in ("1", "2", "3"):
            return questions[int(choice) - 1]
        print("Please type 1, 2 or 3.")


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
        print("\nCould not reach the model. Start Ollama from the Windows Start menu and try again.")
        print(f"Details: {error}")
        return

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
