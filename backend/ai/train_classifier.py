"""
MobileNetV2 Document Classifier – Training Script
==================================================
Fine-tunes a pre-trained MobileNetV2 on your local dataset
to classify document images into 8 categories.

Dataset folder structure expected:
    dataset/
    ├── aadhaar_card/     (≥ 50 images recommended)
    ├── pan_card/
    ├── bank_passbook/
    ├── driving_license/
    ├── credit_card/
    ├── passport/
    ├── safe_document/
    └── unknown/

Usage:
    python ai/train_classifier.py --epochs 20 --batch 16
"""

import os
import argparse
import numpy as np
import tensorflow as tf
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras import layers, Model
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau

IMG_SIZE    = (224, 224)
NUM_CLASSES = 8
DATASET_DIR = os.path.join(os.path.dirname(__file__), "..", "dataset")
MODEL_OUT   = os.path.join(os.path.dirname(__file__), "..", "trained_models",
                            "doc_classifier.h5")


def build_model(num_classes: int) -> Model:
    """
    Transfer-learning architecture:
    - MobileNetV2 backbone (frozen initially)
    - GlobalAveragePooling2D
    - Dense(256) with ReLU + Dropout
    - Dense(num_classes) with Softmax
    """
    base = MobileNetV2(
        input_shape=(*IMG_SIZE, 3),
        include_top=False,
        weights="imagenet",
    )
    base.trainable = False   # freeze backbone initially

    x = base.output
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.4)(x)
    out = layers.Dense(num_classes, activation="softmax")(x)

    return Model(inputs=base.input, outputs=out)


def train(epochs: int = 20, batch_size: int = 16):
    # ── Data generators with augmentation ──────────────────────
    train_gen = ImageDataGenerator(
        rescale=1.0 / 255,
        rotation_range=10,
        width_shift_range=0.1,
        height_shift_range=0.1,
        shear_range=0.05,
        zoom_range=0.1,
        horizontal_flip=False,   # documents shouldn't be flipped
        validation_split=0.2,
    )

    train_data = train_gen.flow_from_directory(
        DATASET_DIR,
        target_size=IMG_SIZE,
        batch_size=batch_size,
        class_mode="categorical",
        subset="training",
        seed=42,
    )
    val_data = train_gen.flow_from_directory(
        DATASET_DIR,
        target_size=IMG_SIZE,
        batch_size=batch_size,
        class_mode="categorical",
        subset="validation",
        seed=42,
    )

    print(f"Classes: {train_data.class_indices}")

    model = build_model(num_classes=len(train_data.class_indices))
    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )

    callbacks = [
        ModelCheckpoint(MODEL_OUT, save_best_only=True, monitor="val_accuracy",
                        verbose=1),
        EarlyStopping(patience=5, restore_best_weights=True),
        ReduceLROnPlateau(factor=0.5, patience=3, verbose=1),
    ]

    # Phase 1 – head only
    print("\n[Phase 1] Training head only...")
    model.fit(train_data, validation_data=val_data, epochs=epochs // 2,
              callbacks=callbacks)

    # Phase 2 – unfreeze top 30 layers for fine-tuning
    print("\n[Phase 2] Fine-tuning top layers...")
    for layer in model.layers[-30:]:
        layer.trainable = True
    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-4),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    model.fit(train_data, validation_data=val_data, epochs=epochs // 2,
              callbacks=callbacks, initial_epoch=epochs // 2)

    os.makedirs(os.path.dirname(MODEL_OUT), exist_ok=True)
    model.save(MODEL_OUT)
    print(f"\n✅ Model saved to {MODEL_OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch",  type=int, default=16)
    args = parser.parse_args()
    train(epochs=args.epochs, batch_size=args.batch)
