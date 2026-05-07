"""
Fast OCR engine.

Tesseract is the primary path because it is much lighter on CPU. EasyOCR is
lazy-loaded only when the fast pass is low-confidence or nearly empty.
"""

from __future__ import annotations

import threading
from typing import Any

import cv2
import numpy as np
import pytesseract
from pytesseract import Output

from preprocessing.image_processor import detect_text_rois, prepare_for_ocr


TESSERACT_CONFIDENCE_THRESHOLD = 0.48
MIN_USEFUL_WORDS = 4

_reader = None
_reader_lock = threading.Lock()


def _get_reader():
    global _reader
    if _reader is None:
        with _reader_lock:
            if _reader is None:
                import easyocr

                _reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    return _reader


def extract_text(
    image_path: str,
    *,
    allow_fallback: bool = True,
    use_rois: bool = True,
) -> dict:
    """
    Extract text with bbox/confidence metadata.

    Returns the same response shape as the old OCR engine, plus diagnostic
    fields that help explain whether the scan used the fast or fallback path.
    """
    img = cv2.imread(image_path)
    if img is None:
        return _empty_result("unreadable")

    prep = prepare_for_ocr(img)
    ocr_img = prep["image"]
    rois = detect_text_rois(ocr_img) if use_rois else []

    tess_boxes = _run_tesseract_regions(ocr_img, rois)
    tess_text = " ".join(b["text"] for b in tess_boxes)
    avg_conf = _avg_confidence(tess_boxes)

    used_fallback = False
    all_boxes = tess_boxes
    merged_text = tess_text

    if allow_fallback and _needs_easyocr_fallback(tess_boxes, avg_conf):
        easy_boxes = _run_easyocr(ocr_img, rois)
        easy_text = " ".join(b["text"] for b in easy_boxes)
        merged_text = _merge_texts(tess_text, easy_text)
        all_boxes = _merge_boxes(tess_boxes, easy_boxes)
        avg_conf = _avg_confidence(all_boxes)
        used_fallback = bool(easy_boxes)

    all_boxes = [_scale_box_to_original(box, prep["scale"]) for box in all_boxes]

    return {
        "text": merged_text.strip(),
        "boxes": all_boxes,
        "avg_confidence": round(avg_conf, 3),
        "engine": "tesseract+easyocr" if used_fallback else "tesseract",
        "used_fallback": used_fallback,
        "preprocessing": prep["steps"],
        "roi_count": len(rois),
    }


def _run_tesseract_regions(img: np.ndarray, rois: list[list[int]]) -> list[dict]:
    regions = rois or [[0, 0, img.shape[1], img.shape[0]]]
    boxes: list[dict] = []
    for region in regions:
        x1, y1, x2, y2 = region
        crop = img[y1:y2, x1:x2]
        boxes.extend(_run_tesseract(crop, offset=(x1, y1)))
    return boxes


def _run_tesseract(img: np.ndarray, offset: tuple[int, int] = (0, 0)) -> list[dict]:
    try:
        data = pytesseract.image_to_data(
            img,
            output_type=Output.DICT,
            config="--oem 1 --psm 6",
        )
    except Exception:
        return []

    boxes: list[dict] = []
    ox, oy = offset
    for i, word in enumerate(data.get("text", [])):
        text = word.strip()
        if not text:
            continue
        try:
            conf = float(data["conf"][i])
        except (ValueError, TypeError):
            continue
        if conf < 35:
            continue
        x = int(data["left"][i]) + ox
        y = int(data["top"][i]) + oy
        w = int(data["width"][i])
        h = int(data["height"][i])
        boxes.append({
            "text": text,
            "bbox": [x, y, x + w, y + h],
            "confidence": round(conf / 100.0, 3),
            "engine": "tesseract",
        })
    return boxes


def _run_easyocr(img: np.ndarray, rois: list[list[int]]) -> list[dict]:
    try:
        reader = _get_reader()
    except Exception:
        return []

    regions = rois or [[0, 0, img.shape[1], img.shape[0]]]
    boxes: list[dict] = []
    for region in regions:
        x1, y1, x2, y2 = region
        crop = img[y1:y2, x1:x2]
        try:
            results = reader.readtext(crop, detail=1, paragraph=False)
        except Exception:
            continue
        for bbox, text, conf in results:
            cleaned = text.strip()
            if not cleaned or float(conf) < 0.25:
                continue
            bx1 = int(bbox[0][0]) + x1
            by1 = int(bbox[0][1]) + y1
            bx2 = int(bbox[2][0]) + x1
            by2 = int(bbox[2][1]) + y1
            boxes.append({
                "text": cleaned,
                "bbox": [bx1, by1, bx2, by2],
                "confidence": round(float(conf), 3),
                "engine": "easyocr",
            })
    return boxes


def _needs_easyocr_fallback(boxes: list[dict], avg_confidence: float) -> bool:
    if len(boxes) < MIN_USEFUL_WORDS:
        return True
    return avg_confidence < TESSERACT_CONFIDENCE_THRESHOLD


def _avg_confidence(boxes: list[dict]) -> float:
    if not boxes:
        return 0.0
    return sum(float(b["confidence"]) for b in boxes) / len(boxes)


def _scale_box_to_original(box: dict, scale: float) -> dict:
    if scale == 1.0:
        return box
    scaled = dict(box)
    scaled["bbox"] = [int(round(v / scale)) for v in box["bbox"]]
    return scaled


def _merge_boxes(primary: list[dict], secondary: list[dict]) -> list[dict]:
    seen = {(b["text"].lower(), tuple(b["bbox"])) for b in primary}
    merged = list(primary)
    for box in secondary:
        key = (box["text"].lower(), tuple(box["bbox"]))
        if key not in seen:
            seen.add(key)
            merged.append(box)
    return merged


def _merge_texts(primary: str, secondary: str) -> str:
    primary_tokens = set(primary.lower().split())
    extras = [t for t in secondary.split() if t.lower() not in primary_tokens]
    return (primary + " " + " ".join(extras)).strip()


def _empty_result(reason: str) -> dict[str, Any]:
    return {
        "text": "",
        "boxes": [],
        "avg_confidence": 0.0,
        "engine": "none",
        "used_fallback": False,
        "preprocessing": [],
        "roi_count": 0,
        "reason": reason,
    }
