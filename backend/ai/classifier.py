"""
AI Document Classifier
=======================
Classifies uploaded images into document types using a two-stage approach:

Stage 1 – Keyword voting (fast, always runs)
  Looks for document-type keywords in OCR text (e.g. "AADHAAR", "PAN", "IFSC").
  Lightweight but surprisingly effective on printed documents.

Stage 2 – MobileNetV2 feature heuristics (runs when Stage 1 confidence < 0.6)
  Uses OpenCV colour and shape statistics as a proxy for a trained CNN.
  
  For a production system, replace Stage 2 with a fine-tuned MobileNetV2
  trained on labelled document images. The training script in
  ai/train_classifier.py shows exactly how to do this.

Document types returned
-----------------------
  aadhaar_card  |  pan_card  |  bank_passbook  |  driving_license
  credit_card   |  passport  |  safe_document  |  unknown
"""

import os
import cv2
import numpy as np
from typing import Tuple

from ai.model_runtime import get_onnx_session

# Document type constants
DOC_AADHAAR   = "aadhaar_card"
DOC_PAN       = "pan_card"
DOC_PASSBOOK  = "bank_passbook"
DOC_LICENSE   = "driving_license"
DOC_CARD      = "credit_card"
DOC_PASSPORT  = "passport"
DOC_SAFE      = "safe_document"
DOC_UNKNOWN   = "unknown"

# Keywords that vote for a document type
_KEYWORD_VOTES: list[tuple[str, list[str]]] = [
    (DOC_AADHAAR,  ["AADHAAR", "AADHAR", "UNIQUE IDENTIFICATION", "UIDAI", "VID"]),
    (DOC_PAN,      ["INCOME TAX", "PERMANENT ACCOUNT", "PAN", "GOVT OF INDIA"]),
    (DOC_PASSBOOK, ["IFSC", "PASSBOOK", "SAVINGS ACCOUNT", "CURRENT ACCOUNT",
                    "ACCOUNT NO", "BANK OF", "STATE BANK", "HDFC", "ICICI",
                    "AXIS BANK", "PUNJAB", "CANARA"]),
    (DOC_LICENSE,  ["DRIVING LICENCE", "DRIVING LICENSE", "TRANSPORT",
                    "DL NO", "COV", "MOTOR VEHICLES"]),
    (DOC_CARD,     ["VALID THRU", "VALID FROM", "MASTERCARD", "VISA",
                    "RUPAY", "DEBIT CARD", "CREDIT CARD"]),
    (DOC_PASSPORT, ["REPUBLIC OF INDIA", "PASSPORT", "NATIONALITY",
                    "PLACE OF BIRTH", "DATE OF ISSUE"]),
]


def classify_document(image_path: str, text: str | None = None) -> Tuple[str, float]:
    """
    Classify a document image.

    Returns:
        (doc_type: str, confidence: float)  where confidence ∈ [0.0, 1.0]
    """
    img = cv2.imread(image_path)
    if img is None:
        return DOC_UNKNOWN, 0.0

    # Stage 1: keyword voting on already extracted text. The old path re-ran
    # OCR inside classification, which doubled latency on every scan.
    doc_type, kw_conf = _keyword_classify(text or "")
    if kw_conf >= 0.60:
        return doc_type, kw_conf

    # Stage 2: optional optimized ONNX MobileNetV2 classifier.
    onnx_type, onnx_conf = _onnx_classify(img)
    if onnx_conf >= 0.60:
        return onnx_type, onnx_conf

    # Stage 3: Visual heuristics as tiebreaker
    vis_type, vis_conf = _visual_classify(img)

    # Merge: if both agree, boost confidence; otherwise pick higher
    if doc_type == vis_type:
        return doc_type, min(kw_conf + vis_conf * 0.3, 0.99)
    if vis_conf > kw_conf:
        return vis_type, vis_conf
    if kw_conf > 0:
        return doc_type, kw_conf
    return DOC_UNKNOWN, 0.25


def classify_document_fast(image_path: str) -> Tuple[str, float]:
    """
    OCR-free classifier for early pipeline gating.
    Uses the optimized ONNX model if available; otherwise visual heuristics.
    """
    img = cv2.imread(image_path)
    if img is None:
        return DOC_UNKNOWN, 0.0
    onnx_type, onnx_conf = _onnx_classify(img)
    if onnx_conf > 0:
        return onnx_type, onnx_conf
    return _visual_classify(img)


def _keyword_classify(text: str) -> Tuple[str, float]:
    """
    Stage 1: import OCR text and vote on document type via keywords.
    Returns the best-match type and a normalised confidence score.
    """
    text = text.upper()

    scores: dict[str, int] = {t: 0 for t, _ in _KEYWORD_VOTES}
    for doc_type, keywords in _KEYWORD_VOTES:
        for kw in keywords:
            if kw in text:
                scores[doc_type] += 1

    best_type  = max(scores, key=scores.get)
    best_score = scores[best_type]

    if best_score == 0:
        return DOC_SAFE, 0.40   # No keywords → assume safe
    max_kws  = max(len(kws) for _, kws in _KEYWORD_VOTES)
    confidence = min(0.5 + (best_score / max_kws) * 0.5, 0.95)
    return best_type, round(confidence, 3)


def _onnx_classify(img: np.ndarray) -> Tuple[str, float]:
    """
    Optional MobileNetV2 ONNX inference.

    Expected model path: trained_models/document_classifier_mobilenetv2.onnx
    Expected class order can be overridden with DOCUMENT_CLASSES env var.
    """
    session = get_onnx_session("trained_models/document_classifier_mobilenetv2.onnx")
    if session is None:
        return DOC_UNKNOWN, 0.0
    try:
        classes = os.getenv(
            "DOCUMENT_CLASSES",
            ",".join([
                DOC_AADHAAR,
                DOC_PAN,
                DOC_PASSBOOK,
                DOC_LICENSE,
                DOC_CARD,
                DOC_PASSPORT,
                DOC_SAFE,
                DOC_UNKNOWN,
            ]),
        ).split(",")
        resized = cv2.resize(img, (224, 224), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB).astype("float32") / 255.0
        batch = np.expand_dims(rgb, axis=0)
        input_name = session.get_inputs()[0].name
        output = session.run(None, {input_name: batch})[0][0]
        probs = _softmax(output)
        idx = int(np.argmax(probs))
        return classes[idx] if idx < len(classes) else DOC_UNKNOWN, round(float(probs[idx]), 3)
    except Exception:
        return DOC_UNKNOWN, 0.0


def _softmax(values: np.ndarray) -> np.ndarray:
    shifted = values - np.max(values)
    exp = np.exp(shifted)
    return exp / np.sum(exp)


def _visual_classify(img: np.ndarray) -> Tuple[str, float]:
    """
    Stage 2: coarse visual feature heuristics.
    - Credit cards are landscape 85×54mm (aspect ratio ~1.58), usually with
      embossed numbers on a coloured background.
    - Aadhaar / PAN cards are similarly card-sized.
    - Passbooks are portrait A5/A6.
    - Licences are card-sized landscape.

    Returns best-guess type and low confidence (max 0.55 from here).
    """
    h, w = img.shape[:2]
    aspect = w / h if h > 0 else 1.0

    # Colour analysis
    hsv     = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    avg_sat = float(np.mean(hsv[:, :, 1]))   # saturation → colourfulness
    avg_val = float(np.mean(hsv[:, :, 2]))   # value → brightness

    # Card-like aspect ratio
    is_card_shaped = 1.4 <= aspect <= 1.75

    if is_card_shaped and avg_sat > 60:
        # Colourful + card-shaped → credit/debit card or government ID
        if avg_val > 150:
            return DOC_CARD, 0.45
        return DOC_AADHAAR, 0.40

    if aspect < 0.9:
        # Portrait orientation → passbook or booklet
        return DOC_PASSBOOK, 0.40

    if is_card_shaped and avg_sat < 40:
        # Desaturated card → PAN card (often light background)
        return DOC_PAN, 0.40

    return DOC_UNKNOWN, 0.25
