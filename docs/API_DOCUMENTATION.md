# API Documentation

Base URL: `http://127.0.0.1:5000/api`

All responses are JSON unless noted.

---

## POST /upload

Upload one or more image files for scanning.

**Request**
```
Content-Type: multipart/form-data
Body: files[] = <image files>
```

**Response 200**
```json
{
  "uploaded": [
    {
      "id": "3f7a9c2d-...",
      "original_name": "aadhaar.jpg",
      "path": "uploads/3f7a9c2d-....jpg",
      "extension": "jpg"
    }
  ],
  "count": 1
}
```

**Error 400**
```json
{ "error": "No files part in request" }
```

---

## POST /scan

Run the full privacy detection pipeline on uploaded file IDs.

**Request**
```json
{ "file_ids": ["3f7a9c2d-...", "7b2e1f4a-..."] }
```

**Response 200**
```json
{
  "results": [
    {
      "file_id":        "3f7a9c2d-...",
      "document_type":  "aadhaar_card",
      "doc_confidence": 0.87,
      "risk_level":     "CRITICAL",
      "risk_score":     92,
      "risk_reasons": [
        "Document classified as Aadhaar Card",
        "Aadhaar card number detected (1 instance)",
        "Phone number detected (1 instance)"
      ],
      "detections": {
        "aadhaar": ["1234 5678 9012"],
        "phone":   ["9876543210"]
      },
      "extracted_text":  "UNIQUE IDENTIFICATION AUTHORITY OF INDIA ...",
      "text_boxes": [
        { "text": "AADHAAR", "bbox": [30, 40, 180, 65], "confidence": 0.97, "engine": "easyocr" }
      ],
      "bounding_boxes": [
        { "text": "1234 5678 9012", "bbox": [80, 210, 310, 240], "confidence": 0.91, "engine": "easyocr" }
      ],
      "ocr_confidence": 0.88,
      "ocr_engine": "tesseract",
      "ocr_skipped": false,
      "cache_hit": false,
      "performance_ms": 742
    }
  ],
  "workers": 4
}
```

`/scan` keeps the original result fields used by the frontend and adds
performance/explainability metadata. Multi-image batches are processed in
parallel with a bounded local worker pool.

---

## GET /results/{file_id}

Retrieve cached scan result for a previously scanned file.

**Response 200**  Same structure as a single result object above.

**Response 404**
```json
{ "error": "Result not found. Run /scan first." }
```

---

## POST /blur

Return a blurred (protected) version of a scanned image.

**Request**
```json
{ "file_id": "3f7a9c2d-..." }
```

**Response 200**  PNG image binary stream (`Content-Type: image/png`)

**Response 404**
```json
{ "error": "Scan this image first via /scan" }
```

---

## Risk Level Reference

| Level    | Score   | Meaning |
|----------|---------|---------|
| CRITICAL | 80–100  | Government ID + financial information both present |
| HIGH     | 60–79   | Government ID or financial data present |
| MEDIUM   | 30–59   | Minor PII (phone, email, DOB) detected |
| LOW      | 0–29    | No sensitive patterns found |

---

## Entity Types in `detections`

| Key | What it matches |
|-----|-----------------|
| `aadhaar` | 12-digit Aadhaar number |
| `pan` | PAN card (ABCDE1234F) |
| `ifsc` | IFSC bank code |
| `account_number` | 9–18 digit bank account number |
| `credit_debit_card` | 13–19 digit card number |
| `phone` | Indian mobile number |
| `email` | Email address |
| `dob` | Date of birth |
| `vehicle_registration` | Indian vehicle reg (MH12AB1234) |
| `voter_id` | Voter ID (ABC1234567) |
| `passport` | Indian passport (A1234567) |
| `pincode` | 6-digit PIN code |
