"""
Privacy Risk Scorer
===================
Computes a 0–100 risk score and assigns a risk level based on:
  - Detected document type (e.g., Aadhaar → +35 pts)
  - Regex-detected entities (e.g., PAN number → +25 pts)

Risk Levels
-----------
  CRITICAL  80–100  Financial + government ID
  HIGH      60–79   Government ID or financial info
  MEDIUM    30–59   Names, phones, or minor PII
  LOW        0–29   No sensitive information

Also returns human-readable reasons for explainability.
"""

from regex_detection.detector import ENTITY_SEVERITY, get_detection_summary

# Points contributed by document type alone
_DOC_TYPE_SCORES: dict[str, int] = {
    "aadhaar_card":    35,
    "pan_card":        30,
    "credit_card":     35,
    "passport":        30,
    "driving_license": 25,
    "bank_passbook":   30,
    "safe_document":    0,
    "unknown":          5,
}


def compute_risk_score(doc_type: str, detections: dict[str, list]) -> dict:
    """
    Compute an overall privacy risk score for one image.

    Args:
        doc_type:   string from classifier (e.g. "aadhaar_card")
        detections: dict from regex detector  (entity → [matches])

    Returns:
        {
          "score":   int,          # 0–100
          "level":   str,          # CRITICAL / HIGH / MEDIUM / LOW
          "reasons": list[str],    # why this score was assigned
        }
    """
    score   = 0
    reasons = []

    # ── Document-type contribution ─────────────────────────────
    doc_pts = _DOC_TYPE_SCORES.get(doc_type, 0)
    if doc_pts > 0:
        score += doc_pts
        reasons.append(f"Document classified as {doc_type.replace('_', ' ').title()}")

    # ── Per-entity contributions ───────────────────────────────
    for entity, matches in detections.items():
        entity_pts = int(ENTITY_SEVERITY.get(entity, 20) * 0.4)
        score     += entity_pts

    # ── Explainability strings ────────────────────────────────
    reasons.extend(get_detection_summary(detections))

    # Clamp to [0, 100]
    score = min(int(score), 100)

    # Determine level
    if score >= 80:
        level = "CRITICAL"
    elif score >= 60:
        level = "HIGH"
    elif score >= 30:
        level = "MEDIUM"
    else:
        level = "LOW"

    if not detections and doc_type == "safe_document":
        reasons.append("No sensitive patterns detected")

    return {"score": score, "level": level, "reasons": reasons}
