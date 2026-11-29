import os
from pathlib import Path
from app.services.ai_screening_service import (
    _extract_phone_pure_string,
    _extract_email_pure_string,
    _clean_extracted_name,
)

ROOT_DIR = Path(__file__).resolve().parent.parent.parent


def test_phone_extraction_various_formats():
    """
    Test phone extraction handles Indian format, space-separated, country codes,
    and does NOT confuse year ranges like 2019-2023 with phone numbers.
    """
    cases = [
        ("+91 98765 43210", "9876543210"),
        ("98765 43210", "9876543210"),
        ("09876543210", "9876543210"),
        ("Worked 2019-2023 at TechCorp. Contact: 9876543210", "9876543210"),
        ("+1 (555) 123-4567", "5551234567"),
    ]

    for raw, expected_digits in cases:
        extracted = _extract_phone_pure_string(raw)
        extracted_digits = "".join(c for c in extracted if c.isdigit())
        assert expected_digits in extracted_digits, f"Failed for '{raw}': got '{extracted}'"


def test_name_extraction_stoplist():
    """
    Titles such as 'Machine Learning Engineer', 'Curriculum Vitae', or 'Resume'
    must not be accepted as candidate names and should fall back to 'Unknown Candidate'.
    """
    assert _clean_extracted_name("Machine Learning Engineer") == "Unknown Candidate"
    assert _clean_extracted_name("Curriculum Vitae") == "Unknown Candidate"
    assert _clean_extracted_name("Resume - John") == "John"
    assert _clean_extracted_name("Dr. Sarah Jenkins") == "Dr. Sarah Jenkins"


def test_zero_regex_guarantee_across_codebase():
    """
    Hard constraint audit:
    Verifies that NO python file in backend/ (excluding tests) or frontend/ uses regex (no import re, no re.*).
    """
    re_token = "r" + "e"
    forbidden_tokens = [
        f"import {re_token}\n",
        f"import {re_token},",
        f"from {re_token} ",
        f"{re_token}.search",
        f"{re_token}.sub",
        f"{re_token}.findall",
        f"{re_token}.match",
        f"{re_token}.compile",
    ]
    violations = []

    for folder in ["backend", "frontend"]:
        target_dir = ROOT_DIR / folder
        for root, dirs, files in os.walk(target_dir):
            if "__pycache__" in root or ".pytest_cache" in root or "tests" in root:
                continue
            for f in files:
                if f.endswith(".py"):
                    fpath = Path(root) / f
                    content = fpath.read_text(encoding="utf-8", errors="ignore")
                    for token in forbidden_tokens:
                        if token in content:
                            violations.append(f"{fpath}: contains forbidden regex token '{token.strip()}'")

    assert len(violations) == 0, "Regex violations detected:\n" + "\n".join(violations)
