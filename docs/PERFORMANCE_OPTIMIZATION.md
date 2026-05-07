# Performance Optimization Notes

## Why the App Was Slow

The original backend performed the most expensive work for every image:

- OCR ran on all uploads, even screenshots or photos with little document/text likelihood.
- Classification called OCR internally, then the scan pipeline called OCR again.
- EasyOCR ran before Tesseract, loading a heavier deep-learning OCR path for routine clean images.
- Full preprocessing always ran: resize, denoise, threshold, deskew, and sharpen.
- Multi-image scans were processed sequentially.
- Duplicate images were rescanned because there was no hash-based result cache.

## Optimized Pipeline

The backend now follows a staged pipeline:

```text
Image
-> fast OCR-free document classifier
-> image risk estimate
-> OCR only when needed
-> Tesseract fast pass on resized ROI crops
-> EasyOCR fallback only for weak/empty OCR
-> validated regex entity detection
-> confidence/risk explanation
-> sensitive bbox metadata for blur/masking
```

## Applied Optimizations

- Parallel scanning: `/api/scan` uses a bounded `ThreadPoolExecutor` so batches can process several images at once without overwhelming localhost CPUs.
- OCR-first efficiency: Tesseract is now the primary OCR engine; EasyOCR is lazy-loaded only when confidence is low.
- ROI OCR: the OCR engine looks for text-heavy regions and scans those crops before falling back to the full image.
- Adaptive preprocessing: clean images skip expensive denoising/thresholding/sharpening, while noisy images still get enhanced.
- Duplicate cache: SHA-256 image hashes reuse previous scan results for repeat uploads.
- Lazy models: optional ONNX MobileNetV2 and YOLOv8n helpers only load if local model files exist.
- CPU control: OpenCV thread count is capped to reduce oversubscription during parallel scans.
- Better validation: Aadhaar/card/account/phone/PIN matches are filtered to reduce obvious false positives.
- Explainability: results now include OCR engine, ROI count, risk estimate reasons, entity confidence, cache status, and elapsed processing time.

## Expected Improvements

Actual speedup depends on image quality and CPU, but the expected local behavior is:

- Duplicate uploads: near-instant cache hits.
- Clean text images: faster because they use Tesseract only.
- Low-text images: faster because OCR can be skipped.
- Multi-image batches: better wall-clock time from concurrent processing.
- Noisy images: similar or better accuracy because EasyOCR remains available as fallback.

## CPU vs GPU Recommendations

- CPU localhost: keep Tesseract as the primary path and use ONNX Runtime CPU models. This is the best default for laptops.
- GPU available: EasyOCR can be switched to GPU, but only if CUDA/PyTorch is configured correctly. Otherwise GPU setup overhead often hurts reliability.
- Model choice: use MobileNetV2 or YOLOv8n/YOLOv8n-ONNX for document/ROI tasks. Avoid large CNNs or transformer OCR models for localhost scans unless you add a background worker queue.

## Scaling Later

- Replace the in-memory result cache with Redis when multiple backend processes are used.
- Move scan jobs to Celery/RQ for long-running asynchronous processing.
- Store uploaded files in object storage if the app moves beyond localhost.
- Export trained classifiers to ONNX and quantize them for faster CPU inference.
- Add a streaming progress endpoint or WebSocket if you want true partial result rendering in the existing frontend flow.
