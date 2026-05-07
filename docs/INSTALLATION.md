# Installation Guide

## Prerequisites

| Tool | Version | Download |
|------|---------|----------|
| Python | 3.10 or 3.11 | https://python.org |
| Node.js | 18 LTS or newer | https://nodejs.org |
| Git | any | https://git-scm.com |
| Tesseract OCR | 5.x | see below |

---

## Step 1 – Install Tesseract OCR

Tesseract must be installed at the **system level** (not via pip).

### Windows
1. Download the installer from: https://github.com/UB-Mannheim/tesseract/wiki
2. Install to `C:\Program Files\Tesseract-OCR\`
3. Add `C:\Program Files\Tesseract-OCR\` to your `PATH` environment variable.
4. Verify: `tesseract --version`

### Ubuntu / Debian
```bash
sudo apt update
sudo apt install tesseract-ocr -y
tesseract --version
```

### macOS
```bash
brew install tesseract
tesseract --version
```

---

## Step 2 – Clone / Download the project
```bash
git clone https://github.com/yourname/privacy-guard-ai.git
cd privacy-guard-ai
```
Or extract the ZIP and navigate to the folder.

---

## Step 3 – Set up the Python backend

```bash
cd backend

# Create a virtual environment (keeps dependencies isolated)
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

# Install all Python dependencies
pip install -r requirements.txt
```

> **Note:** The first time `easyocr` runs it will download its language model (~100 MB).
> This happens automatically and only once.

---

## Step 4 – Set up the React frontend

```bash
cd ../frontend
npm install
```

---

## Step 5 – Run the project

**Terminal 1 – Backend**
```bash
cd backend
source venv/bin/activate   # (or venv\Scripts\activate on Windows)
python app.py
```
You should see:
```
🛡️  Privacy Guard AI Backend
   Running at → http://127.0.0.1:5000
```

**Terminal 2 – Frontend**
```bash
cd frontend
npm start
```
Browser opens automatically at `http://localhost:3000`.

---

## Step 6 – Verify everything works

1. Open http://localhost:3000
2. Go to **Scanner**
3. Upload any image (a photo of text, a document scan, etc.)
4. Click **Scan** — results appear in a few seconds

---

## Optional: Train the AI classifier

If you have a dataset of document images:

```bash
cd backend
python ai/train_classifier.py --epochs 20 --batch 16
```

See `docs/HOW_IT_WORKS.md` for dataset folder structure.

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `TesseractNotFoundError` | Add Tesseract to PATH or set `pytesseract.pytesseract.tesseract_cmd = r"C:\path\to\tesseract.exe"` in `ocr_engine.py` |
| `CORS error` in browser | Make sure backend is running on port 5000 |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` inside the virtual env |
| EasyOCR GPU warning | Normal on CPU — just slower. Set `gpu=False` (already done) |
| Port 5000 in use | Change `port=5000` in `app.py` and `baseURL` in `frontend/src/utils/api.js` |
