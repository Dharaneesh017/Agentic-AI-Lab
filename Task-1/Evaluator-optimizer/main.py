import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm import ask

MAX_ROUNDS = 3
MAX_WORDS = 50
BANNED_WORDS = ["passionate", "hard-working", "hardworking", "team player", "results-driven", "dynamic"]

GENERATOR_SYSTEM = "You write short professional bios. Output only the bio text."

GENERATE_PROMPT = """Write a professional bio for this student.
Name: {name}
Field of study: {field}
Skills: {skills}

Rules:
- Third person: refer to the student by name, never use "I" or "my".
- At most 50 words.
- Mention the field of study and at least two of the skills.
- Output ONLY the bio, with no introduction and no quotes."""

REWRITE_PROMPT = """{task}

Your previous draft:
{draft}

Reviewer feedback:
{feedback}

Write an improved version that fixes every point in the feedback.
Output ONLY the bio."""

JUDGE_SYSTEM = "You are a strict reviewer of professional bios. You reply only with JSON."

JUDGE_PROMPT = """Review this short professional bio of a {field} student.

Bio: "{draft}"

Judge ONLY the tone and clarity: is it professional, specific and easy to read?
Do not judge the length or which skills are listed; those are checked separately.

Reply with JSON exactly like this:
{{"pass": true, "feedback": "one short sentence of advice"}}
Use "pass": false if the tone or clarity needs improving."""


def clean_draft(text):
    lines = text.strip().splitlines()
    if len(lines) > 1 and lines[0].strip().endswith(":"):
        lines = lines[1:]
    text = " ".join(line.strip() for line in lines if line.strip())
    return text.strip().strip('"“”').strip()


def generate(inputs, previous_draft=None, feedback=None):
    task = GENERATE_PROMPT.format(
        name=inputs["name"],
        field=inputs["field"],
        skills=", ".join(inputs["skills"]),
    )
    if previous_draft is None:
        prompt = task
    else:
        prompt = REWRITE_PROMPT.format(task=task, draft=previous_draft, feedback=feedback)
    return clean_draft(ask(prompt, system=GENERATOR_SYSTEM, temperature=0.5))


def code_checks(draft, inputs):
    text = draft.lower()
    results = []

    words = len(draft.split())
    problem = "" if words <= MAX_WORDS else f"The bio has {words} words; cut it to at most {MAX_WORDS}."
    results.append((f"At most {MAX_WORDS} words", problem))

    mentioned = [skill for skill in inputs["skills"] if skill.lower() in text]
    problem = "" if len(mentioned) >= 2 else (
        f"Mention at least two of these skills: {', '.join(inputs['skills'])}."
    )
    results.append(("Mentions at least 2 skills", problem))

    problem = "" if inputs["field"].lower() in text else f"Mention the field of study: {inputs['field']}."
    results.append(("Mentions the field of study", problem))

    found = [word for word in BANNED_WORDS if word in text]
    problem = "" if not found else f"Remove the cliche words: {', '.join(found)}."
    results.append(("No cliche words", problem))

    padded = " " + text + " "
    for mark in ".,;:!?'\"()":
        padded = padded.replace(mark, " ")
    first_person = " i " in padded or " my " in padded
    problem = "" if not first_person else "Write in the third person: use the name, not 'I' or 'my'."
    results.append(("Written in the third person", problem))

    return results


def llm_judge(draft, inputs):
    reply = ask(
        JUDGE_PROMPT.format(field=inputs["field"], draft=draft),
        system=JUDGE_SYSTEM,
        temperature=0,
        as_json=True,
    )
    try:
        data = json.loads(reply)
        passed = data["pass"]
        feedback = str(data.get("feedback", "")).strip()
    except (ValueError, KeyError, TypeError, AttributeError):
        print(f"  Note: the judge's output was invalid, treating it as a pass. Raw reply: {reply!r}")
        return True, ""

    if isinstance(passed, str):
        passed = passed.strip().lower() == "true"
    return bool(passed), feedback


def evaluate(draft, inputs):
    checks = code_checks(draft, inputs)
    problems = [problem for name, problem in checks if problem]
    judge_passed, judge_feedback = llm_judge(draft, inputs)

    feedback_parts = list(problems)
    if judge_feedback:
        feedback_parts.append(judge_feedback)

    return {
        "checks": checks,
        "problems": problems,
        "judge_passed": judge_passed,
        "judge_feedback": judge_feedback,
        "passed": len(problems) == 0 and judge_passed,
        "feedback": " ".join(feedback_parts),
    }


def run_loop(inputs):
    draft = None
    feedback = None
    best_draft = None
    best_problem_count = None
    problem_counts = []
    stop_reason = "Stopped: reached max rounds, returning the best draft"

    try:
        for round_number in range(1, MAX_ROUNDS + 1):
            print(f"\n=== ROUND {round_number}: Generate ===")
            draft = generate(inputs, previous_draft=draft, feedback=feedback)
            print(draft)
            print(f"Word count: {len(draft.split())}")

            print(f"\n=== ROUND {round_number}: Evaluate ===")
            result = evaluate(draft, inputs)
            for name, problem in result["checks"]:
                if problem:
                    print(f"  FAIL  {name}: {problem}")
                else:
                    print(f"  PASS  {name}")
            judge_text = "pass" if result["judge_passed"] else "fail"
            if result["judge_feedback"]:
                judge_text += f" ({result['judge_feedback']})"
            print(f"  LLM judge: {judge_text}")
            print(f"Feedback for next round: {result['feedback'] or '(none)'}")

            count = len(result["problems"])
            problem_counts.append(count)
            if best_problem_count is None or count <= best_problem_count:
                best_draft = draft
                best_problem_count = count

            if result["passed"]:
                print("Verdict: PASS")
                best_draft = draft
                stop_reason = f"Stopped: draft passed in round {round_number}"
                break
            print("Verdict: FAIL")
            feedback = result["feedback"]

    except Exception as error:
        print("\nCould not reach the model. Start Ollama from the Windows Start menu and try again.")
        print(f"Details: {error}")
        return None

    print("\n=== RESULT ===")
    print(stop_reason)
    print(f"Final bio: {best_draft}")

    print("\n=== IMPROVEMENT LOG (failed code checks per round) ===")
    log = []
    for number, count in enumerate(problem_counts, start=1):
        word = "problem" if count == 1 else "problems"
        log.append(f"Round {number}: {count} {word}")
    print(" -> ".join(log))
    return best_draft


def ask_required(label):
    while True:
        value = input(f"{label}: ").strip()
        if value:
            return value
        print("This cannot be empty, please type a value.")


def read_inputs():
    print()
    while True:
        name = ask_required("Name (q = quit)")
        if name.lower() == "q":
            return None
        if len(name) <= 40:
            break
        print("Please keep the name to 40 characters or fewer.")

    while True:
        field = ask_required("Field of study")
        if len(field) <= 60:
            break
        print("Please keep the field to 60 characters or fewer.")

    while True:
        raw = ask_required("Skills, comma-separated (2 to 4)")
        skills = [skill.strip() for skill in raw.split(",") if skill.strip()]
        if 2 <= len(skills) <= 4:
            break
        print(f"Please enter 2 to 4 skills separated by commas (you entered {len(skills)}).")

    return {"name": name, "field": field, "skills": skills}


if __name__ == "__main__":
    print("Student Bio Writer (Evaluator-Optimizer)")
    while True:
        inputs = read_inputs()
        if inputs is None:
            print("Goodbye!")
            break
        run_loop(inputs)
