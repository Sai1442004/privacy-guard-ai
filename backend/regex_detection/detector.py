"""
Sensitive Information Detector
================================
Regex-based detection of Indian PII patterns in OCR-extracted text.

Each pattern is compiled once at module load for performance.
Returns a dict mapping entity type → list of detected strings.

Patterns covered
----------------
  aadhaar         – 12-digit number in XXXX XXXX XXXX format (or no spaces)
  pan             – ABCDE1234F format (10-char alphanumeric)
  ifsc            – SBIN0001234 style bank codes
  account_number  – 9–18 digit numeric sequences (bank account numbers)
  credit_debit    – 13–19 digit card numbers (Luhn-like length)
  phone           – Indian mobile numbers (+91 / 10-digit)
  email           – standard email addresses
  dob             – date-of-birth patterns (DD/MM/YYYY, DD-MM-YYYY etc.)
  vehicle_reg     – Indian vehicle registration (MH12AB1234)
  voter_id        – ECI voter ID format (ABC1234567)
  passport        – Indian passport number (A1234567)
  pincode         – 6-digit PIN codes
"""

import re
from typing import Any

# ─── Compiled patterns ──────────────────────────────────────────
_PATTERNS: dict[str, re.Pattern] = {
    # Aadhaar: 12 digits, optionally space/dash separated in groups of 4
    "aadhaar": re.compile(
        r"\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b"
    ),
    # PAN Card: 5 uppercase letters + 4 digits + 1 uppercase letter
    "pan": re.compile(
        r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"
    ),
    # IFSC Code: 4 alpha chars + 0 + 6 alphanumeric
    "ifsc": re.compile(
        r"\b[A-Z]{4}0[A-Z0-9]{6}\b"
    ),
    # Bank account number: 9–18 consecutive digits
    "account_number": re.compile(
        r"\b\d{9,18}\b"
    ),
    # Credit / Debit card: 13–19 digit number (with optional spaces/dashes every 4)
    "credit_debit_card": re.compile(
        r"\b(?:\d[ -]?){13,19}\b"
    ),
    # Indian mobile: optional +91/0, then 10 digits starting with 6-9
    "phone": re.compile(
        r"(?:\+91|0)?[6-9]\d{9}\b"
    ),
    # Email addresses
    "email": re.compile(
        r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"
    ),
    # Date of birth: DD/MM/YYYY or DD-MM-YYYY or DD.MM.YYYY
    "dob": re.compile(
        r"\b(0?[1-9]|[12]\d|3[01])[\/\-\.](0?[1-9]|1[0-2])[\/\-\.](19|20)\d{2}\b"
    ),
    # Indian vehicle registration: MH12AB1234 (state code + RTO + series + number)
    "vehicle_registration": re.compile(
        r"\b[A-Z]{2}\d{2}[A-Z]{1,2}\d{4}\b"
    ),
    # Voter ID: 3 uppercase letters + 7 digits
    "voter_id": re.compile(
        r"\b[A-Z]{3}\d{7}\b"
    ),
    # Indian passport: letter + 7 digits
    "passport": re.compile(
        r"\b[A-Z]\d{7}\b"
    ),
    # 6-digit PIN code
    "pincode": re.compile(
        r"\b[1-9]\d{5}\b"
    ),
}

# Severity weights per entity type (used by risk_scorer)
ENTITY_SEVERITY: dict[str, int] = {
    "aadhaar":            90,
    "pan":                85,
    "credit_debit_card":  85,
    "passport":           80,
    "voter_id":           75,
    "ifsc":               70,
    "account_number":     70,
    "vehicle_registration": 50,
    "dob":                45,
    "phone":              40,
    "email":              35,
    "pincode":            15,
}


def detect_sensitive_info(text: str) -> dict[str, list[str]]:
    """
    Scan extracted text for all known PII patterns.

    Args:
        text: raw string from OCR

    Returns:
        dict mapping entity_type → list of matched strings
        Only types with at least one match are included.
    """
    results: dict[str, list[str]] = {}
    clean   = text.upper()        # normalise case for uppercase patterns

    for entity, pattern in _PATTERNS.items():
        # Use original text for case-sensitive patterns (email, dob)
        search_text = text if entity in ("email", "dob", "phone") else clean
        matches     = [match.group(0) for match in pattern.finditer(search_text)]
        # Deduplicate while preserving order
        seen  = set()
        dedup = []
        for m in matches:
            key = m.strip()
            if _is_valid_entity(entity, key) and key not in seen:
                seen.add(key)
                dedup.append(key)
        if dedup:
            results[entity] = dedup

    return _remove_overlapping_entities(results)


def _remove_overlapping_entities(results: dict[str, list[str]]) -> dict[str, list[str]]:
    """Prefer specific validated entities over broad digit-only patterns."""
    protected_digit_values = []
    for entity in ("credit_debit_card", "aadhaar", "phone"):
        for value in results.get(entity, []):
            protected_digit_values.append((entity, re.sub(r"\D", "", value)))

    for broad_entity in ("account_number", "aadhaar"):
        filtered = []
        for value in results.get(broad_entity, []):
            digits = re.sub(r"\D", "", value)
            overlaps_specific = any(
                entity != broad_entity and digits and digits in specific_digits
                for entity, specific_digits in protected_digit_values
            )
            if not overlaps_specific:
                filtered.append(value)
        if filtered:
            results[broad_entity] = filtered
        else:
            results.pop(broad_entity, None)

    return results


def _is_valid_entity(entity: str, value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    if entity == "aadhaar":
        return len(digits) == 12 and len(set(digits)) > 1
    if entity == "credit_debit_card":
        return 13 <= len(digits) <= 19 and _luhn_valid(digits)
    if entity == "account_number":
        return len(digits) >= 9 and len(set(digits)) > 1
    if entity == "phone":
        return len(digits[-10:]) == 10 and digits[-10] in "6789"
    if entity == "pincode":
        return len(digits) == 6 and not digits.startswith("0")
    return True


def _luhn_valid(number: str) -> bool:
    total = 0
    reverse_digits = number[::-1]
    for i, char in enumerate(reverse_digits):
        digit = int(char)
        if i % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def get_detection_summary(detections: dict[str, list[str]]) -> list[str]:
    """
    Human-readable summary of what was detected.
    Used in the explainability / risk-reasons output.
    """
    labels = {
        "aadhaar":            "Aadhaar card number",
        "pan":                "PAN card number",
        "credit_debit_card":  "Credit/Debit card number",
        "passport":           "Passport number",
        "voter_id":           "Voter ID",
        "ifsc":               "Bank IFSC code",
        "account_number":     "Bank account number",
        "vehicle_registration": "Vehicle registration",
        "dob":                "Date of birth",
        "phone":              "Phone number",
        "email":              "Email address",
        "pincode":            "PIN code",
    }
    return [
        f"{labels.get(k, k)} detected ({len(v)} instance{'s' if len(v)>1 else ''})"
        for k, v in detections.items()
    ]
