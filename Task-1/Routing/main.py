import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm import ask

MAX_MESSAGE_LENGTH = 300
FALLBACK_ROUTE = "general"

ROUTES = {
    "academic": {
        "covers": "study help, assignments, exams, syllabus, timetable",
        "example": "How should I prepare for my data structures exam?",
        "temperature": 0.5,
        "system": (
            "You are a friendly teaching assistant at a college. "
            "Give a short, clear answer or study tip in at most 4 sentences. "
            "Never invent exam dates or deadlines."
        ),
    },
    "technical": {
        "covers": "wifi, college portal login, email, lab computers, software problems",
        "example": "The lab computer will not open Python.",
        "temperature": 0.2,
        "system": (
            "You are an IT support engineer at a college. "
            "Reply with 3 to 5 numbered troubleshooting steps. "
            "End with one final line saying when the student should contact the IT desk."
        ),
    },
    "administrative": {
        "covers": "fees, certificates, ID cards, hostel, scholarships, attendance",
        "example": "What is the process to pay my hostel fees?",
        "temperature": 0.2,
        "system": (
            "You are a polite, formal staff member in a college office. "
            "Explain the general process in at most 4 sentences. "
            "Never invent specific amounts, dates or phone numbers. "
            "Tell the student to confirm the details with the college office."
        ),
    },
    "general": {
        "covers": "anything else, including greetings",
        "example": "Good morning! Who are you?",
        "temperature": 0.5,
        "system": (
            "You are a friendly college help desk assistant. Answer briefly. "
            "Mention that you can help with academic, technical or administrative questions."
        ),
    },
}

ROUTER_SYSTEM = "You are a message classifier. Reply with one lowercase word only."

ROUTER_PROMPT = """Classify the student's message into exactly ONE of these categories:

{categories}

Message: "{message}"

Answer with ONE lowercase word only: {names}."""

DEMO_MESSAGES = [
    "Can you explain the difference between a stack and a queue?",
    "I cannot log in to the college portal, it says wrong password",
    "How do I apply for a bonafide certificate?",
    "Hi, what can you do?",
]


def build_router_prompt(message):
    lines = []
    for name, route in ROUTES.items():
        lines.append(f'- {name}: {route["covers"]} (example: "{route["example"]}")')
    return ROUTER_PROMPT.format(
        categories="\n".join(lines),
        message=message,
        names=", ".join(ROUTES),
    )


def classify(message):
    return ask(build_router_prompt(message), system=ROUTER_SYSTEM, temperature=0)


def normalise_label(text):
    text = text.lower()
    best_label = None
    best_position = len(text) + 1

    for name in ROUTES:
        position = text.find(name)
        if position != -1 and position < best_position:
            best_label = name
            best_position = position

    if best_label is None:
        return FALLBACK_ROUTE, True
    return best_label, False


def answer(message, route_name):
    route = ROUTES[route_name]
    return ask(message, system=route["system"], temperature=route["temperature"])


def route_message(message):
    try:
        print("\n=== STEP 1: Router ===")
        raw_reply = classify(message)
        route_name, used_fallback = normalise_label(raw_reply)
        print(f"Raw router reply: {raw_reply!r}")
        print(f"Normalised label: {route_name}")
        if used_fallback:
            print(f'Fallback used:    yes (no known category in the reply, so using "{FALLBACK_ROUTE}")')
        else:
            print("Fallback used:    no")

        print(f"\n=== STEP 2: Specialist ({route_name}) ===")
        reply = answer(message, route_name)
        print(reply)
        return route_name

    except Exception as error:
        print("\nCould not reach the model. Start Ollama from the Windows Start menu and try again.")
        print(f"Details: {error}")
        return None


def run_demo():
    results = []
    for number, message in enumerate(DEMO_MESSAGES, start=1):
        print(f"\n##### Demo {number}/{len(DEMO_MESSAGES)}: {message}")
        route_name = route_message(message)
        if route_name is None:
            route_name = "(error)"
        results.append((message, route_name))

    print("\n=== DEMO RESULTS ===")
    print(f"{'Message':<64} Route")
    print("-" * 80)
    for message, route_name in results:
        print(f"{message:<64} {route_name}")


def read_message():
    while True:
        message = input("\nYour message (demo = run samples, q = quit): ").strip()
        if message == "":
            print("Please type a message.")
            continue
        if len(message) > MAX_MESSAGE_LENGTH:
            print(f"Please keep it to {MAX_MESSAGE_LENGTH} characters or fewer (you typed {len(message)}).")
            continue
        return message


if __name__ == "__main__":
    print("College Help Desk Assistant (Routing)")
    while True:
        message = read_message()
        if message.lower() == "q":
            print("Goodbye!")
            break
        if message.lower() == "demo":
            run_demo()
        else:
            route_message(message)
