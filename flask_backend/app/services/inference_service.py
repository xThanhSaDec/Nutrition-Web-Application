from __future__ import annotations
import io
import json
import os
from dataclasses import dataclass
from typing import Dict, Any, Optional

import numpy as np
from PIL import Image
import tensorflow as tf

# Default locations for model and mapping
THIS_DIR = os.path.dirname(__file__)
# Try Flask backend ml_models first, then project root ml_models
CANDIDATE_MODEL_DIRS = [
    os.path.abspath(os.path.join(THIS_DIR, "..", "ml_models")),
    os.path.abspath(os.path.join(THIS_DIR, "..", "..", "..", "ml_models")),
]

MODEL_FILENAME = "best_model_phase2.keras"
CLASS_MAP_FILENAME = "final_class_mapping.json"


def _first_existing(*paths: str) -> Optional[str]:
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


@dataclass
class _InferenceState:
    model: Optional[tf.keras.Model] = None
    class_map: Optional[Dict[int, str]] = None
    input_size: int = 224

_state = _InferenceState()


def _load_class_map(path: str) -> Dict[int, str]:
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    # keys may be strings of ints
    return {int(k): v for k, v in raw.items()}


def _ensure_loaded() -> None:
    if _state.model is not None and _state.class_map is not None:
        return
    # Resolve paths
    model_path = None
    class_map_path = None
    for base in CANDIDATE_MODEL_DIRS:
        model_path = _first_existing(os.path.join(base, MODEL_FILENAME)) or model_path
        class_map_path = _first_existing(os.path.join(base, CLASS_MAP_FILENAME)) or class_map_path
    if not model_path:
        raise FileNotFoundError("Model file not found: best_model_phase2.keras in ml_models")
    if not class_map_path:
        raise FileNotFoundError("Class mapping not found: final_class_mapping.json in ml_models")

    # Lazy-load model and mapping
    _state.model = tf.keras.models.load_model(model_path)
    _state.class_map = _load_class_map(class_map_path)


def _preprocess(img_bytes: bytes, size: int) -> np.ndarray:
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB").resize((size, size))
    arr = np.asarray(img, dtype=np.float32) / 255.0
    arr = np.expand_dims(arr, axis=0)
    return arr


class InferenceService:
    def __init__(self) -> None:
        _ensure_loaded()
        self.model = _state.model  # type: ignore
        self.class_map = _state.class_map  # type: ignore
        self.input_size = _state.input_size

    def predict(self, img_bytes: bytes) -> Dict[str, Any]:
        try:
            x = _preprocess(img_bytes, self.input_size)
            preds = self.model.predict(x, verbose=0)
            if isinstance(preds, list):
                preds = preds[0]
            preds = np.array(preds).reshape(-1)
            idx = int(np.argmax(preds))
            conf = float(np.max(preds))
            class_name = self.class_map.get(idx, str(idx))
            # Pretty food name
            food_name = class_name.replace("_", " ").title()
            return {"success": True, "class_name": class_name, "food_name": food_name, "confidence": conf}
        except Exception as e:
            return {"success": False, "error": str(e)}


_singleton: Optional[InferenceService] = None

def get_inference_service() -> InferenceService:
    global _singleton
    if _singleton is None:
        _singleton = InferenceService()
    return _singleton
