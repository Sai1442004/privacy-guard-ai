"""
Optimized scan routes.

Pipeline:
Image -> fast classifier -> risk estimate -> OCR when needed -> PII detection
-> risk scoring -> sensitive region masking metadata.
"""

from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import cv2
from flask import Blueprint, jsonify, request, send_file

from ai.classifier import classify_document, classify_document_fast
from ocr.ocr_engine import extract_text
from preprocessing.image_processor import blur_sensitive_regions, estimate_document_risk
from regex_detection.detector import detect_sensitive_info
from utils.cache import file_sha256, scan_cache
from utils.risk_scorer import compute_risk_score

scan_bp = Blueprint("scan", __name__)

MAX_SCAN_WORKERS = max(1, min(4, (os.cpu_count() or 2)))
_executor = ThreadPoolExecutor(max_workers=MAX_SCAN_WORKERS)
_results_store: dict[str, dict] = {}


@scan_bp.route("/scan", methods=["POST"])
def scan_images():
    body = request.get_json(silent=True)
    if not body or "file_ids" not in body:
        return jsonify({"error": "Missing file_ids in request body"}), 400

    file_ids = body["file_ids"]
    if not isinstance(file_ids, list) or not all(isinstance(fid, str) for fid in file_ids):
        return jsonify({"error": "file_ids must be a list of strings"}), 400

    futures = {
        _executor.submit(_run_pipeline, file_id): index
        for index, file_id in enumerate(file_ids)
    }
    results: list[dict | None] = [None] * len(file_ids)

    for future in as_completed(futures):
        index = futures[future]
        result = future.result()
        _results_store[result["file_id"]] = result
        results[index] = result

    return jsonify({
        "results": results,
        "workers": MAX_SCAN_WORKERS,
    }), 200


@scan_bp.route("/results/<file_id>", methods=["GET"])
def get_result(file_id: str):
    if file_id not in _results_store:
        return jsonify({"error": "Result not found. Run /scan first."}), 404
    return jsonify(_results_store[file_id]), 200


@scan_bp.route("/blur", methods=["POST"])
def blur_image():
    body = request.get_json(silent=True)
    if not body or "file_id" not in body:
        return jsonify({"error": "Missing file_id"}), 400

    file_id = body["file_id"]
    result = _results_store.get(file_id)
    if not result:
        return jsonify({"error": "Scan this image first via /scan"}), 404

    img_path = _find_file(file_id)
    if not img_path:
        return jsonify({"error": "Original image not found"}), 404

    blurred_path = blur_sensitive_regions(img_path, result.get("bounding_boxes", []))
    return send_file(blurred_path, mimetype="image/png")


def _run_pipeline(file_id: str) -> dict:
    started = time.perf_counter()
    img_path = _find_file(file_id)
    if not img_path:
        return _error_result(file_id, "File not found in uploads folder")

    try:
        image_hash = file_sha256(img_path)
        cached = scan_cache.get(image_hash)
        if cached:
            cached["file_id"] = file_id
            cached["cache_hit"] = True
            cached["performance_ms"] = 1
            return cached

        img = cv2.imread(img_path, cv2.IMREAD_COLOR)
        if img is None:
            return _error_result(file_id, "Unable to read image")

        fast_doc_type, fast_doc_confidence = classify_document_fast(img_path)
        risk_estimate = estimate_document_risk(img)

        should_ocr = _should_run_ocr(fast_doc_type, fast_doc_confidence, risk_estimate)
        if should_ocr:
            ocr_result = extract_text(img_path, allow_fallback=True, use_rois=True)
            raw_text = ocr_result["text"]
            text_boxes = ocr_result["boxes"]
            detections = detect_sensitive_info(raw_text)
            doc_type, doc_confidence = classify_document(img_path, raw_text)
        else:
            ocr_result = _skipped_ocr_result(risk_estimate)
            raw_text = ""
            text_boxes = []
            detections = {}
            doc_type, doc_confidence = fast_doc_type, fast_doc_confidence

        risk = compute_risk_score(doc_type, detections)
        sensitive_boxes = [
            _with_entity(box, detections)
            for box in text_boxes
            if _text_is_sensitive(box["text"], detections)
        ]

        result = {
            "file_id": file_id,
            "document_type": doc_type,
            "doc_confidence": round(doc_confidence, 3),
            "risk_level": risk["level"],
            "risk_score": risk["score"],
            "risk_reasons": _explain_reasons(risk["reasons"], risk_estimate, ocr_result),
            "detections": detections,
            "detected_entities": _entity_details(detections),
            "extracted_text": raw_text,
            "text_boxes": text_boxes,
            "bounding_boxes": sensitive_boxes,
            "ocr_confidence": ocr_result["avg_confidence"],
            "ocr_engine": ocr_result.get("engine", "none"),
            "ocr_skipped": not should_ocr,
            "cache_hit": False,
            "risk_estimate": risk_estimate,
            "performance_ms": int((time.perf_counter() - started) * 1000),
        }
        scan_cache.set(image_hash, result)
        return result
    except Exception as exc:
        return _error_result(file_id, str(exc))


def _should_run_ocr(doc_type: str, confidence: float, risk_estimate: dict) -> bool:
    if doc_type not in ("safe_document", "unknown") and confidence >= 0.35:
        return True
    return bool(risk_estimate.get("requires_ocr"))


def _skipped_ocr_result(risk_estimate: dict) -> dict:
    return {
        "text": "",
        "boxes": [],
        "avg_confidence": 0.0,
        "engine": "skipped",
        "used_fallback": False,
        "preprocessing": [],
        "roi_count": 0,
        "skip_reason": "; ".join(risk_estimate.get("reasons", [])),
    }


def _find_file(file_id: str) -> str | None:
    for ext in ["png", "jpg", "jpeg", "bmp", "tiff", "webp"]:
        path = os.path.join("uploads", f"{file_id}.{ext}")
        if os.path.exists(path):
            return path
    return None


def _text_is_sensitive(text: str, detections: dict) -> bool:
    normalized = "".join(ch for ch in text.upper() if ch.isalnum())
    if not normalized:
        return False
    for matches in detections.values():
        for match in matches:
            clean_match = "".join(ch for ch in str(match).upper() if ch.isalnum())
            if normalized and normalized in clean_match:
                return True
    return False


def _with_entity(box: dict, detections: dict) -> dict:
    enriched = dict(box)
    for entity, matches in detections.items():
        if _text_is_sensitive(box["text"], {entity: matches}):
            enriched["entity"] = entity
            enriched["why"] = f"Text matched {entity.replace('_', ' ')} pattern"
            break
    return enriched


def _entity_details(detections: dict[str, list[str]]) -> list[dict]:
    details = []
    for entity, matches in detections.items():
        details.append({
            "entity": entity,
            "count": len(matches),
            "matches": matches,
            "confidence": _entity_confidence(entity),
            "reason": f"Matched validated {entity.replace('_', ' ')} pattern",
        })
    return details


def _entity_confidence(entity: str) -> float:
    high = {"aadhaar", "pan", "ifsc", "credit_debit_card", "passport", "voter_id"}
    medium = {"account_number", "phone", "email", "vehicle_registration", "dob"}
    if entity in high:
        return 0.92
    if entity in medium:
        return 0.82
    return 0.65


def _explain_reasons(reasons: list[str], risk_estimate: dict, ocr_result: dict) -> list[str]:
    output = list(reasons)
    if ocr_result.get("engine") == "skipped":
        output.append("OCR skipped because the fast risk estimate found low text/document likelihood")
    else:
        output.append(
            f"OCR engine: {ocr_result.get('engine', 'unknown')} "
            f"({round(ocr_result.get('avg_confidence', 0) * 100)}% confidence)"
        )
        if ocr_result.get("roi_count"):
            output.append(f"OCR focused on {ocr_result['roi_count']} text-heavy region(s)")
    if risk_estimate.get("reasons"):
        output.append("Fast risk estimate: " + ", ".join(risk_estimate["reasons"]))
    return output


def _error_result(file_id: str, message: str) -> dict:
    return {
        "file_id": file_id,
        "error": message,
        "risk_level": "UNKNOWN",
        "risk_score": 0,
        "detections": {},
        "bounding_boxes": [],
        "text_boxes": [],
        "extracted_text": "",
        "ocr_confidence": 0.0,
    }
