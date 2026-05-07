# Privacy Guard

Privacy Guard is a secure document risk scanner for reviewing images before they are shared or stored. It detects sensitive identifiers, scores privacy risk, and can generate a protected copy with risky regions masked.

The project is designed as a practical cybersecurity MVP: a React dashboard, Flask API, optimized OCR pipeline, rule-based sensitive data detection, and local image processing.

## Features

- Image upload and batch scanning
- Document risk classification
- Sensitive data detection for identity, finance, and contact fields
- Risk scoring with concise explanations
- Protected image generation with masked regions
- Duplicate scan caching and parallel batch processing
- Performance timing per scan and per image

## Quick Start

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py

# Frontend
cd frontend
npm install
npm start
```

Open `http://localhost:3000` and start a scan.

## Project Structure

```text
privacy-guard-ai/
  backend/
    app.py
    routes/
      upload_routes.py
      scan_routes.py
    ai/
      classifier.py
      model_runtime.py
      train_classifier.py
    ocr/
      ocr_engine.py
    preprocessing/
      image_processor.py
    regex_detection/
      detector.py
    utils/
      cache.py
      cleanup.py
      risk_scorer.py
    requirements.txt
  frontend/
    public/
      index.html
    src/
      components/
      pages/
      utils/
      App.js
      index.css
  docs/
```

## Detection Coverage

| Category | Examples |
| --- | --- |
| Identity | Aadhaar, PAN, passport, voter ID |
| Financial | IFSC, account number, payment card |
| Contact | Phone number, email address |
| Personal | Date of birth, PIN code, vehicle registration |

## Architecture

The scanner uses a staged pipeline to keep scans responsive:

```text
Image
-> document classification
-> risk estimation
-> OCR when required
-> sensitive entity detection
-> risk scoring
-> protected output metadata
```

Tesseract is used for fast text extraction, with EasyOCR available as a fallback for low-confidence images. Batch scans are processed with a bounded worker pool, and repeated images are reused from a hash-based cache.

## Documentation

| File | Contents |
| --- | --- |
| [docs/INSTALLATION.md](docs/INSTALLATION.md) | Setup and troubleshooting |
| [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) | API endpoints and response shapes |
| [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) | Pipeline and scoring details |
| [docs/PERFORMANCE_OPTIMIZATION.md](docs/PERFORMANCE_OPTIMIZATION.md) | Speed and scalability notes |
| [docs/FUTURE_IMPROVEMENTS.md](docs/FUTURE_IMPROVEMENTS.md) | Product roadmap ideas |

## Notes

This repository is intended for portfolio, internship, and MVP demonstrations. For production use, replace the in-memory cache with Redis or a database-backed job store, add authentication, and run the backend behind a production WSGI server.
