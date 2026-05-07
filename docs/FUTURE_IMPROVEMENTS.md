# Future Improvements

## Near-Term (v1.1)

### PDF Report Export
Use `reportlab` to generate a downloadable PDF summary after each batch scan. Include risk level, detections table, and a thumbnail.

### Real-Time Webcam Scanning
Use `navigator.mediaDevices.getUserMedia` in the frontend. Send frames to a `/stream-scan` WebSocket endpoint every 2 seconds. Display live risk overlay.

### Named Entity Recognition
Add a spaCy `en_core_web_sm` pass after OCR to detect person names, organisation names, and addresses that regex can't catch.

---

## Medium-Term (v2.0)

### Trained MobileNetV2 Classifier
Replace the visual-heuristic Stage 2 with a proper fine-tuned model. Accuracy should reach >95% on Indian government IDs with even 200 training images per class.

### Database Audit Log
Add optional SQLite logging (scan timestamp, file hash, risk level) for enterprise audit trail without storing images.

### PDF / Multi-Page Document Support
Use `PyMuPDF (fitz)` to rasterise PDF pages to images, then run each through the existing pipeline.

### Heatmap Visualisation
Use Grad-CAM on the MobileNetV2 model to generate attention heatmaps showing **which visual region** drove the classification decision.

---

## Long-Term (v3.0)

### Mobile App
React Native app with on-device inference using TensorFlow Lite. No server needed.

### Edge AI Deployment
Convert the trained TF model to TensorFlow Lite with INT8 quantisation for deployment on Raspberry Pi or similar embedded hardware.

### Enterprise Features
- Active Directory / LDAP authentication
- Role-based access control (RBAC)
- S3-compatible encrypted storage backend
- Scheduled bulk scanning of network shares
- Compliance reports (DPDPA / GDPR mapping)

### Multi-Language OCR
Add Hindi (`hi`) to the EasyOCR reader for better extraction from regional-language documents.

### Adversarial Robustness
Some users may intentionally obfuscate PII (spacing hacks, font colour tricks). Add adversarial preprocessing: invert colours, try multiple threshold parameters, combine results.
