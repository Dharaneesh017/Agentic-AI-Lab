import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from Routing.main import normalise_label

CASES = [
    ("academic", "academic", False),
    ("Academic.", "academic", False),
    ("The category is technical", "technical", False),
    ("administrative or academic", "administrative", False),
    ("banana", "general", True),
    ("", "general", True),
]

passed = 0
for text, expected_label, expected_fallback in CASES:
    label, used_fallback = normalise_label(text)
    ok = label == expected_label and used_fallback == expected_fallback
    if ok:
        passed += 1
    status = "PASS" if ok else "FAIL"
    print(f"{status}  {text!r:32} -> {label} (fallback: {used_fallback})")

print(f"\n{passed}/{len(CASES)} passed")
