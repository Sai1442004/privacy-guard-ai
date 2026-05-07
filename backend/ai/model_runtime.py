"""
Optional optimized model runtime helpers.

The project can run without downloaded model files, but this module gives the
pipeline CPU-friendly hooks for ONNX/MobileNet/YOLO models when they are added
under trained_models/.
"""

from __future__ import annotations

import os
import threading
from functools import lru_cache
from typing import Any


_MODEL_LOCK = threading.Lock()


@lru_cache(maxsize=4)
def get_onnx_session(model_path: str) -> Any | None:
    """Lazy-load an ONNX Runtime session using conservative CPU settings."""
    if not os.path.exists(model_path):
        return None
    try:
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = max(1, min(4, os.cpu_count() or 1))
        options.inter_op_num_threads = 1
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        with _MODEL_LOCK:
            return ort.InferenceSession(
                model_path,
                sess_options=options,
                providers=["CPUExecutionProvider"],
            )
    except Exception:
        return None


@lru_cache(maxsize=1)
def get_yolov8n(model_path: str = "trained_models/yolov8n.pt") -> Any | None:
    """Lazy-load YOLOv8n only when a local model exists and ultralytics is installed."""
    if not os.path.exists(model_path):
        return None
    try:
        from ultralytics import YOLO

        with _MODEL_LOCK:
            return YOLO(model_path)
    except Exception:
        return None
