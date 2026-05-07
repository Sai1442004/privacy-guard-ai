# How It Works

## End-to-End Pipeline

```
User uploads image(s)
        │
        ▼
[POST /upload]  →  saved to uploads/ with UUID filename
        │
        ▼
[POST /scan]
  ├─ preprocessing/image_processor.py
  │    resize → grayscale → denoise → threshold → deskew → sharpen
  │    saves preprocessed copy to temp/
  │
  ├─ ai/classifier.py  (Stage 1: keyword voting)
  │    reads OCR text → checks for document keywords
  │    → doc_type + confidence
  │
  ├─ ocr/ocr_engine.py
  │    EasyOCR pass → [{text, bbox, confidence}]
  │    pytesseract pass → [{text, bbox, confidence}]
  │    merge results → raw_text + all_boxes
  │
  ├─ regex_detection/detector.py
  │    run 12 compiled patterns on raw_text
  │    → detections dict {entity_type: [matches]}
  │
  ├─ utils/risk_scorer.py
  │    doc_type score + entity scores → 0–100
  │    → risk_level + reasons
  │
  └─ build response JSON
        │
        ▼
[POST /blur]  (on demand)
  reads original from uploads/
  blur Gaussian kernel over sensitive bounding boxes
  returns PNG stream
```

---

## OCR Workflow

1. **Resize**: Scale up to ≥1200px width using cubic interpolation.  
   Why? Tesseract accuracy degrades below ~150 DPI effective resolution.

2. **Grayscale**: `cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)`  
   Removes colour channel noise; OCR is fundamentally a B&W task.

3. **Denoise**: `fastNlMeansDenoising` (Gaussian random noise) + `medianBlur` (salt-and-pepper noise from scanner CCD)

4. **Adaptive threshold**: `cv2.ADAPTIVE_THRESH_GAUSSIAN_C`  
   Each pixel is thresholded based on a local neighbourhood.  
   Handles shadows, creases, and uneven phone-camera lighting.

5. **Deskew**: `minAreaRect` on non-zero pixels → rotation angle → `warpAffine`  
   Skewed scans cause Tesseract's line-detection to fail silently.

6. **Sharpen**: Unsharp mask (addWeighted with Gaussian blur)  
   Crisper character edges → fewer OCR substitution errors.

---

## AI Classification Workflow

**Stage 1 – Keyword Voting**  
For each document type, a list of strong keywords is checked against the OCR output (uppercased). Score = number of keywords matched. Normalised to 0.5–0.95 confidence.

Confidence ≥ 0.6 → use Stage 1 result directly.

**Stage 2 – Visual Heuristics (fallback)**  
Uses OpenCV to measure:
- Aspect ratio (credit cards ≈ 1.586)
- Average HSV saturation (government IDs are colourful; PAN card is low-saturation)
- Average brightness

Both stages are merged: if they agree, confidence is boosted.  
For production, Stage 2 → fine-tuned MobileNetV2 from `ai/train_classifier.py`.

---

## Risk Scoring Logic

```python
score = doc_type_base_score[doc_type]          # e.g. 35 for aadhaar_card

for entity, matches in detections.items():
    score += int(entity_severity[entity] * 0.4)

score = min(score, 100)

if score >= 80: level = "CRITICAL"
elif score >= 60: level = "HIGH"
elif score >= 30: level = "MEDIUM"
else: level = "LOW"
```

Entity severity weights:

| Entity | Severity |
|--------|----------|
| aadhaar | 90 |
| pan | 85 |
| credit_debit_card | 85 |
| passport | 80 |
| ifsc / account_number | 70 |
| dob | 45 |
| phone | 40 |
| email | 35 |
| pincode | 15 |

---

## Regex Detection Logic

Each pattern is compiled at module load (`re.compile`) for performance.  
Detection runs on the OCR output with case normalisation (`.upper()` for most patterns).  
Deduplication preserves order using a seen-set rather than `list(set(...))`.

The `get_detection_summary()` function turns raw match counts into human-readable strings for the explainability UI.

---

## Blur / Masking Logic

1. For each bounding box from `bounding_boxes` (sensitive OCR tokens):
   - Extract ROI: `img[y1:y2, x1:x2]`
   - Apply `cv2.GaussianBlur(roi, (51,51), 0)` — strength 51 completely obscures text at normal viewing
   - Write ROI back: `img[y1:y2, x1:x2] = blurred_roi`
2. Save result to `temp/blurred_<uuid>.png`
3. Return as binary stream via `send_file`

The blur operates on the **original** (un-preprocessed) image to preserve visual quality.
