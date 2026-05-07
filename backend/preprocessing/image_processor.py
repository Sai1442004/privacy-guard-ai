"""Adaptive image preprocessing and masking utilities."""

import os
import uuid
import cv2
import numpy as np
from typing import Optional

TEMP_DIR = "temp"


def preprocess_image(input_path: str) -> str:
    """
    Apply full preprocessing pipeline to an image.
    Saves the result to the temp folder and returns the new path.
    """
    img = cv2.imread(input_path)
    if img is None:
        raise ValueError(f"Cannot read image: {input_path}")

    img = prepare_for_ocr(img)["image"]

    out_path = os.path.join(TEMP_DIR, f"pre_{uuid.uuid4()}.png")
    cv2.imwrite(out_path, img)
    return out_path


def prepare_for_ocr(img: np.ndarray, target_width: int = 1400) -> dict:
    """
    Fast adaptive OCR preprocessing.

    Heavy denoising, thresholding, and sharpening are only applied when simple
    image statistics suggest they are useful. This keeps clean screenshots and
    scans on the cheap path while still helping noisy phone photos.
    """
    if img is None:
        raise ValueError("Cannot preprocess an empty image")

    original_h, original_w = img.shape[:2]
    scale = 1.0
    if original_w > target_width:
        scale = target_width / original_w
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    elif original_w < 900:
        scale = 900 / original_w
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    gray = _to_grayscale(img)
    stats = image_quality_stats(gray)

    processed = gray
    steps: list[str] = ["grayscale", f"scale:{scale:.3f}"]

    if stats["noise"] > 18:
        processed = cv2.medianBlur(processed, 3)
        steps.append("median_blur")

    if stats["contrast"] < 45 or stats["illumination_variance"] > 22:
        processed = _threshold(processed)
        steps.append("adaptive_threshold")

    if stats["sharpness"] < 80:
        processed = _sharpen(processed)
        steps.append("sharpen")

    return {
        "image": processed,
        "scale": scale,
        "original_size": (original_w, original_h),
        "processed_size": (processed.shape[1], processed.shape[0]),
        "quality": stats,
        "steps": steps,
    }


def image_quality_stats(gray: np.ndarray) -> dict[str, float]:
    """Compute cheap quality metrics used by the adaptive OCR path."""
    if len(gray.shape) == 3:
        gray = _to_grayscale(gray)
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    small = cv2.resize(gray, (64, 64), interpolation=cv2.INTER_AREA)
    return {
        "sharpness": float(lap.var()),
        "contrast": float(gray.std()),
        "brightness": float(gray.mean()),
        "noise": float(np.mean(np.abs(lap))),
        "illumination_variance": float(np.std(small.mean(axis=1))),
    }


def estimate_document_risk(img: np.ndarray) -> dict:
    """
    OCR-free risk estimate used to decide whether text extraction is worthwhile.
    It favours likely documents/cards and skips very low-information images.
    """
    if img is None:
        return {"requires_ocr": False, "score": 0, "reasons": ["Unreadable image"]}

    h, w = img.shape[:2]
    gray = _to_grayscale(img)
    stats = image_quality_stats(gray)
    aspect = w / h if h else 1.0
    edges = cv2.Canny(gray, 80, 180)
    edge_density = float(np.count_nonzero(edges) / edges.size)

    score = 0
    reasons: list[str] = []
    if 1.35 <= aspect <= 1.85 or 0.55 <= aspect <= 0.75:
        score += 25
        reasons.append("Document/card-like aspect ratio")
    if edge_density > 0.035:
        score += 30
        reasons.append("Dense edges suggest printed text")
    if stats["contrast"] > 28:
        score += 15
        reasons.append("Readable contrast")
    if stats["sharpness"] > 35:
        score += 10
        reasons.append("Enough sharpness for OCR")

    return {
        "requires_ocr": score >= 35,
        "score": min(score, 100),
        "reasons": reasons or ["Low text/document likelihood"],
        "edge_density": round(edge_density, 4),
        "quality": stats,
    }


def detect_text_rois(img: np.ndarray, max_regions: int = 6) -> list[list[int]]:
    """
    Return coarse text-heavy regions for ROI OCR. If no confident regions are
    found, callers should OCR the full resized image.
    """
    gray = _to_grayscale(img)
    h, w = gray.shape[:2]
    grad = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    _, thresh = cv2.threshold(grad, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 5))
    closed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    rois: list[tuple[int, list[int]]] = []
    min_area = max(500, int(w * h * 0.004))
    for contour in contours:
        x, y, rw, rh = cv2.boundingRect(contour)
        area = rw * rh
        if area < min_area or rw < 40 or rh < 12:
            continue
        pad_x = int(rw * 0.08)
        pad_y = int(rh * 0.35)
        box = [
            max(0, x - pad_x),
            max(0, y - pad_y),
            min(w, x + rw + pad_x),
            min(h, y + rh + pad_y),
        ]
        rois.append((area, box))

    rois.sort(reverse=True, key=lambda item: item[0])
    return [box for _, box in rois[:max_regions]]


def blur_sensitive_regions(
    input_path: str,
    bboxes: list[dict],
    blur_strength: int = 51,
) -> str:
    """
    Apply Gaussian blur over sensitive regions (bounding boxes).

    Args:
        input_path:    path to the original uploaded image
        bboxes:        list of {bbox: [x1,y1,x2,y2]} dicts from scan result
        blur_strength: kernel size for GaussianBlur (must be odd)

    Returns:
        Path to the blurred output image stored in temp/
    """
    img = cv2.imread(input_path)
    if img is None:
        raise ValueError(f"Cannot read image: {input_path}")

    for box in bboxes:
        coords = box.get("bbox")
        if not coords or len(coords) < 4:
            continue
        x1, y1, x2, y2 = [int(c) for c in coords]
        # Clamp to image bounds
        x1 = max(0, x1); y1 = max(0, y1)
        x2 = min(img.shape[1], x2); y2 = min(img.shape[0], y2)
        if x2 > x1 and y2 > y1:
            roi = img[y1:y2, x1:x2]
            img[y1:y2, x1:x2] = cv2.GaussianBlur(
                roi, (blur_strength, blur_strength), 0
            )

    out_path = os.path.join(TEMP_DIR, f"blurred_{uuid.uuid4()}.png")
    cv2.imwrite(out_path, img)
    return out_path


# ─── Internal helpers ──────────────────────────────────────────

def _resize(img: np.ndarray, target_width: int = 1200) -> np.ndarray:
    """Upscale small images; leave large ones alone. OCR works best ~1200px."""
    h, w = img.shape[:2]
    if w < target_width:
        scale = target_width / w
        img   = cv2.resize(img, None, fx=scale, fy=scale,
                           interpolation=cv2.INTER_CUBIC)
    return img


def _to_grayscale(img: np.ndarray) -> np.ndarray:
    """Convert BGR to single-channel grayscale."""
    if len(img.shape) == 3:
        return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return img


def _denoise(img: np.ndarray) -> np.ndarray:
    """
    Two-pass denoising:
      - fastNlMeansDenoising removes random pixel noise
      - medianBlur removes salt-and-pepper noise from scanned docs
    """
    img = cv2.fastNlMeansDenoising(img, h=10)
    img = cv2.medianBlur(img, 3)
    return img


def _threshold(img: np.ndarray) -> np.ndarray:
    """
    Adaptive Gaussian thresholding binarises the image.
    Works well for documents with uneven illumination (shadows, folds).
    """
    return cv2.adaptiveThreshold(
        img, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=11,
        C=2,
    )


def _deskew(img: np.ndarray) -> np.ndarray:
    """
    Estimate and correct rotation angle using minAreaRect on non-zero pixels.
    Skewed document scans can cause Tesseract to fail silently.
    """
    coords = np.column_stack(np.where(img > 0))
    if len(coords) < 5:
        return img
    angle = cv2.minAreaRect(coords)[-1]
    # minAreaRect returns angles in [-90, 0); convert to useful range
    if angle < -45:
        angle = 90 + angle
    (h, w) = img.shape[:2]
    center = (w // 2, h // 2)
    M      = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(
        img, M, (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )


def _sharpen(img: np.ndarray) -> np.ndarray:
    """Unsharp mask to make character edges crisper for OCR."""
    blurred = cv2.GaussianBlur(img, (0, 0), 3)
    return cv2.addWeighted(img, 1.5, blurred, -0.5, 0)
