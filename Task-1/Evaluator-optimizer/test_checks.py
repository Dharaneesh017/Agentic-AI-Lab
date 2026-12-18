import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import code_checks

INPUTS = {"name": "Priya", "field": "Computer Science", "skills": ["Python", "SQL", "teamwork"]}

GOOD = (
    "Priya is a Computer Science student who builds data tools with Python and SQL. "
    "Priya enjoys teamwork on group projects and explains technical ideas clearly."
)

CASES = [
    ("too long (60+ words)", GOOD + " Priya also" + " writes clean code" * 12 + ".", {"At most 50 words"}),
    ("banned word", "Priya is a passionate Computer Science student skilled in Python and SQL.", {"No cliche words"}),
    ("first person", "I am a Computer Science student skilled in Python and SQL.", {"Written in the third person"}),
    ("missing skills", "Priya is a Computer Science student who enjoys building websites.", {"Mentions at least 2 skills"}),
    ("good draft", GOOD, set()),
]

passed = 0
for case_name, draft, expected_failures in CASES:
    failed = {name for name, problem in code_checks(draft, INPUTS) if problem}
    ok = failed == expected_failures
    if ok:
        passed += 1
    status = "PASS" if ok else "FAIL"
    shown = ", ".join(sorted(failed)) if failed else "all checks passed"
    print(f"{status}  {case_name:22} ({len(draft.split())} words) -> {shown}")

print(f"\n{passed}/{len(CASES)} passed")
